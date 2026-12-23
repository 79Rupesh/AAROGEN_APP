import enum
import secrets
import uuid
from datetime import datetime, timezone
from typing import Optional, List, Dict, Set
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.core.database import get_db, set_tenant_context
from app.core.security import decode_access_token
from app.models.user import User
from app.models.laboratory import Laboratory, LaboratoryMembership, LaboratoryRole
from app.models.auth import UserSession
from app.services.audit import record_audit_event

security_bearer = HTTPBearer(auto_error=False)


class Permission(str, enum.Enum):
    VIEW_PATIENT = "VIEW_PATIENT"
    REGISTER_PATIENT = "REGISTER_PATIENT"
    VIEW_ORDER = "VIEW_ORDER"
    CREATE_ORDER = "CREATE_ORDER"
    MANAGE_ORDER = "MANAGE_ORDER"
    COLLECT_SAMPLE = "COLLECT_SAMPLE"
    RECEIVE_SAMPLE = "RECEIVE_SAMPLE"
    REJECT_SAMPLE = "REJECT_SAMPLE"
    ENTER_RESULT = "ENTER_RESULT"
    REVIEW_RESULT = "REVIEW_RESULT"
    VERIFY_RESULTS = "VERIFY_RESULTS"
    SIGN_REPORT = "SIGN_REPORT"
    MANAGE_INVENTORY = "MANAGE_INVENTORY"
    MANAGE_STAFF = "MANAGE_STAFF"
    MANAGE_EQUIPMENT = "MANAGE_EQUIPMENT"
    VIEW_QC = "VIEW_QC"
    MANAGE_QC = "MANAGE_QC"


# Centralized Role-Based Access Control (RBAC) Permission Matrix
ROLE_PERMISSIONS: Dict[LaboratoryRole, Set[Permission]] = {
    LaboratoryRole.LAB_ADMIN: {
        Permission.VIEW_PATIENT, Permission.REGISTER_PATIENT,
        Permission.VIEW_ORDER, Permission.CREATE_ORDER, Permission.MANAGE_ORDER,
        Permission.COLLECT_SAMPLE, Permission.RECEIVE_SAMPLE, Permission.REJECT_SAMPLE,
        Permission.MANAGE_INVENTORY, Permission.MANAGE_STAFF,
        Permission.MANAGE_EQUIPMENT, Permission.VIEW_QC, Permission.MANAGE_QC,
    },
    LaboratoryRole.PATHOLOGIST: {
        Permission.VIEW_PATIENT, Permission.VIEW_ORDER,
        Permission.REVIEW_RESULT,
        Permission.VERIFY_RESULTS,
        Permission.SIGN_REPORT, Permission.VIEW_QC,
    },
    LaboratoryRole.TECHNICIAN: {
        Permission.VIEW_PATIENT, Permission.VIEW_ORDER,
        Permission.RECEIVE_SAMPLE, Permission.REJECT_SAMPLE,
        Permission.ENTER_RESULT, Permission.REVIEW_RESULT,
    },
    LaboratoryRole.PHLEBOTOMIST: {Permission.COLLECT_SAMPLE, Permission.VIEW_ORDER},
    LaboratoryRole.RECEPTIONIST: {
        Permission.VIEW_PATIENT, Permission.REGISTER_PATIENT,
        Permission.VIEW_ORDER, Permission.CREATE_ORDER,
        Permission.COLLECT_SAMPLE,
    },
}


class TenantContext:
    """Encapsulates the verified tenant context and role for the active request."""
    def __init__(
        self,
        laboratory_id: uuid.UUID,
        user_role: Optional[LaboratoryRole],
        is_platform_admin: bool = False
    ):
        self.laboratory_id = laboratory_id
        self.user_role = user_role
        self.is_platform_admin = is_platform_admin

    def has_permission(self, permission: Permission) -> bool:
        if not self.user_role:
            return False
        return permission in ROLE_PERMISSIONS.get(self.user_role, set())


async def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_bearer),
    session: AsyncSession = Depends(get_db)
) -> User:
    """Authenticates the user from Authorization Bearer token or HttpOnly cookie (with CSRF check)."""
    token: Optional[str] = None
    used_cookie_auth = False
    if credentials:
        token = credentials.credentials
    elif "access_token" in request.cookies:
        token = request.cookies.get("access_token")
        used_cookie_auth = True

    if used_cookie_auth and request.method.upper() in {"POST", "PUT", "PATCH", "DELETE"}:
        csrf_cookie = request.cookies.get("csrf_token") or ""
        csrf_header = request.headers.get("x-csrf-token") or ""
        if not csrf_cookie or not csrf_header or not secrets.compare_digest(csrf_cookie, csrf_header):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="CSRF validation failed"
            )

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"}
        )

    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"}
        )

    user_id_str = payload.get("sub")
    try:
        user_id = uuid.UUID(user_id_str)
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed token subject"
        )

    # One identity per request. Load its memberships in the same read, including
    # users without a lab. Session revocation and expiry still get a fresh read.
    stmt = select(User).where(User.id == user_id).options(
        joinedload(User.memberships).joinedload(LaboratoryMembership.laboratory)
    )
    result = await session.execute(stmt)
    user = result.unique().scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated"
        )

    try:
        session_id = uuid.UUID(payload.get("session_id") or "")
    except (TypeError, ValueError, AttributeError):
        raise HTTPException(status_code=401, detail="Please sign in again")
    active_session = await session.scalar(select(UserSession.id).where(
        UserSession.id == session_id,
        UserSession.user_id == user.id,
        UserSession.is_revoked.is_(False),
        UserSession.expires_at > datetime.now(timezone.utc),
    ))
    if not active_session:
        raise HTTPException(status_code=401, detail="Session has been revoked or expired")

    if user.is_doctor and user.is_doctor_verified and await session.scalar(
        text("SELECT to_regclass('booking_sandbox.safety_review') IS NOT NULL")
    ):
        # Keep the persisted profile intact. Expired evidence cannot authorize this request.
        expired = await session.scalar(text("""SELECT review_due IS NOT NULL AND review_due<=clock_timestamp()
            FROM admin_doctor_verifications WHERE doctor_user_id=:uid AND status='VERIFIED'
            ORDER BY updated_at DESC,id DESC LIMIT 1"""), {"uid":user.id})
        if expired:
            from sqlalchemy.orm.attributes import set_committed_value
            set_committed_value(user, "is_doctor_verified", False)
    request.state.session_id = session_id
    return user


async def require_platform_admin(
    user: User = Depends(get_current_user)
) -> User:
    """Enforces that the current authenticated user has platform administrator privileges."""
    if not user.is_platform_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Platform administrator privileges required"
        )
    return user


class TenantSecurityDependency:
    """Dependency factory that validates active laboratory membership and sets PostgreSQL RLS."""
    def __init__(self, permission: Optional[Permission] = None):
        self.permission = permission

    async def __call__(
        self,
        laboratory_id: uuid.UUID,
        request: Request,
        user: User = Depends(get_current_user),
        session: AsyncSession = Depends(get_db)
    ) -> TenantContext:
        user_role: Optional[LaboratoryRole] = None

        # Clinical tenant access always requires an explicit active laboratory
        # membership. Platform administration is intentionally handled by its
        # dedicated dependency and never implies patient-data access.
        membership = next(
            (m for m in user.memberships if m.laboratory_id == laboratory_id and m.is_active and m.laboratory.is_active),
            None
        )
        if not membership:
            client_ip = request.client.host if request.client else None
            await record_audit_event(
                session,
                event_type="AUTHZ_CROSS_TENANT_BLOCKED",
                user_id=user.id,
                laboratory_id=laboratory_id,
                ip_address=client_ip,
                details={"reason": "no_active_membership", "platform_admin": user.is_platform_admin}
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: You are not an active member of this laboratory"
            )
        user_role = membership.role
        context = TenantContext(
            laboratory_id=laboratory_id,
            user_role=user_role,
            is_platform_admin=user.is_platform_admin
        )

        # Enforce RBAC permission check if specified
        if self.permission and not context.has_permission(self.permission):
            client_ip = request.client.host if request.client else None
            await record_audit_event(
                session,
                event_type="AUTHZ_PERMISSION_DENIED",
                user_id=user.id,
                laboratory_id=laboratory_id,
                ip_address=client_ip,
                details={
                    "required_permission": self.permission.value,
                    "user_role": user_role.value if user_role else "none"
                }
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions: '{self.permission.value}' required"
            )

        # Set transaction-scoped PostgreSQL session-local variable for Row-Level Security (RLS)
        await set_tenant_context(session, laboratory_id)

        return context
