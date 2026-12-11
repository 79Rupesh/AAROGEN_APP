import secrets
import uuid
from typing import Optional
from fastapi import BackgroundTasks, APIRouter, Body, Depends, HTTPException, Request, Response, status
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.auth import UserSession
from app.models.audit import AuditEvent
from app.models.patient import GlobalPatient
from app.models.consent import DoctorEncryptionKey
from app.schemas.auth import (
    RegisterRequest,
    LoginRequest,
    TokenResponse,
    CookieSessionResponse,
    RefreshTokenRequest,
    UserResponse,
    UserMembershipSummary,
    PasswordResetRequest,
    PasswordResetConfirm,
)
from app.services.auth_service import (
    register_user,
    authenticate_user,
    refresh_user_tokens,
    revoke_user_session,
)
from app.services.reset_mail import send_reset_code
from app.services.audit import record_audit_event
from app.core.config import settings
from app.core.security import generate_secure_token, hash_token, hash_password, extract_client_ip
from datetime import datetime, timedelta, timezone

router = APIRouter()


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account"
)
async def register(
    data: RegisterRequest,
    request: Request,
    session: AsyncSession = Depends(get_db)
) -> UserResponse:
    client_ip = extract_client_ip(request)
    user_agent = request.headers.get("user-agent")

    user = await register_user(
        session=session,
        data=data,
        ip_address=client_ip,
        user_agent=user_agent
    )
    await session.commit()
    return UserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        phone_number=user.phone_number,
        is_active=user.is_active,
        is_platform_admin=user.is_platform_admin,
        account_type=user.account_type,
        created_at=user.created_at,
        memberships=[]
    )


@router.post(
    "/login",
    response_model=TokenResponse | CookieSessionResponse,
    status_code=status.HTTP_200_OK,
    summary="Authenticate and receive access and refresh tokens"
)
async def login(
    data: LoginRequest,
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_db)
) -> TokenResponse | CookieSessionResponse:
    client_ip = extract_client_ip(request)
    user_agent = request.headers.get("user-agent")

    user, token_response = await authenticate_user(
        session=session,
        email=data.email,
        password=data.password,
        active_laboratory_id=data.active_laboratory_id,
        ip_address=client_ip,
        user_agent=user_agent
    )

    # Set secure HttpOnly auth cookies + Double-Submit CSRF token cookie
    is_prod = settings.ENVIRONMENT in {"production", "staging"}
    csrf_val = generate_secure_token(32)
    response.set_cookie(
        key="access_token",
        value=token_response.access_token,
        httponly=True,
        secure=is_prod,
        samesite="lax",
        max_age=token_response.expires_in_seconds
    )
    response.set_cookie(
        key="refresh_token",
        value=token_response.refresh_token,
        httponly=True,
        secure=is_prod,
        samesite="lax",
        path="/api/v1/auth/refresh",
        max_age=7 * 86400
    )
    response.set_cookie(
        key="csrf_token",
        value=csrf_val,
        httponly=False,
        secure=is_prod,
        samesite="lax",
        max_age=7 * 86400
    )
    if request.headers.get("sec-fetch-mode") or request.headers.get("origin") or "cookie-session" in request.headers.get("accept", ""):
        return CookieSessionResponse()
    return token_response


@router.post(
    "/refresh",
    response_model=TokenResponse | CookieSessionResponse,
    status_code=status.HTTP_200_OK,
    summary="Rotate refresh token and issue new access token"
)
async def refresh_tokens(
    request: Request,
    response: Response,
    data: Optional[RefreshTokenRequest] = Body(default=None),
    session: AsyncSession = Depends(get_db)
) -> TokenResponse | CookieSessionResponse:
    client_ip = extract_client_ip(request)
    user_agent = request.headers.get("user-agent")

    raw_refresh = data.refresh_token if (data and data.refresh_token) else None
    if not raw_refresh:
        raw_refresh = request.cookies.get("refresh_token")
        if raw_refresh:
            csrf_cookie = request.cookies.get("csrf_token") or ""
            csrf_header = request.headers.get("x-csrf-token") or ""
            if not csrf_cookie or not csrf_header or not secrets.compare_digest(csrf_cookie, csrf_header):
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF validation failed")

    if not raw_refresh:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token missing")

    token_response = await refresh_user_tokens(
        session=session,
        refresh_token_str=raw_refresh,
        ip_address=client_ip,
        user_agent=user_agent
    )

    is_prod = settings.ENVIRONMENT in {"production", "staging"}
    csrf_val = generate_secure_token(32)
    response.set_cookie(
        key="access_token",
        value=token_response.access_token,
        httponly=True,
        secure=is_prod,
        samesite="lax",
        max_age=token_response.expires_in_seconds
    )
    response.set_cookie(
        key="refresh_token",
        value=token_response.refresh_token,
        httponly=True,
        secure=is_prod,
        samesite="lax",
        path="/api/v1/auth/refresh",
        max_age=7 * 86400
    )
    response.set_cookie(
        key="csrf_token",
        value=csrf_val,
        httponly=False,
        secure=is_prod,
        samesite="lax",
        max_age=7 * 86400
    )
    if not data or not data.refresh_token or request.headers.get("sec-fetch-mode"):
        return CookieSessionResponse()
    return token_response


@router.post(
    "/logout",
    status_code=status.HTTP_200_OK,
    summary="Revoke active session and clear authentication cookies"
)
async def logout(
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    client_ip = extract_client_ip(request)
    user_agent = request.headers.get("user-agent")

    await revoke_user_session(
        session=session,
        user_id=current_user.id,
        session_id=request.state.session_id,
        ip_address=client_ip,
        user_agent=user_agent
    )

    is_prod = settings.ENVIRONMENT in {"production", "staging"}
    response.delete_cookie(key="access_token", httponly=True, secure=is_prod, samesite="lax", path="/")
    response.delete_cookie(key="refresh_token", httponly=True, secure=is_prod, samesite="lax", path="/api/v1/auth/refresh")
    response.delete_cookie(key="csrf_token", httponly=False, secure=is_prod, samesite="lax", path="/")
    return {"message": "Successfully logged out"}


@router.get("/sessions")
async def active_sessions(request: Request, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    sessions = await db.scalars(select(UserSession).where(
        UserSession.user_id == user.id, UserSession.is_revoked.is_(False),
        UserSession.expires_at > datetime.now(timezone.utc),
    ).order_by(UserSession.created_at.desc()))
    return [{"id": item.id, "user_agent": item.user_agent, "created_at": item.created_at,
             "current": item.id == request.state.session_id} for item in sessions]


@router.delete("/sessions/{session_id}", status_code=204)
async def end_other_session(session_id: uuid.UUID, request: Request, user: User = Depends(get_current_user),
                            db: AsyncSession = Depends(get_db)):
    if session_id == request.state.session_id:
        raise HTTPException(409, "Use Sign out to close this session.")
    owned = await db.scalar(select(UserSession.id).where(UserSession.id == session_id, UserSession.user_id == user.id))
    if not owned:
        raise HTTPException(404, "Session not found.")
    await revoke_user_session(db, user.id, session_id, extract_client_ip(request), request.headers.get("user-agent"))
    return Response(status_code=204)


@router.get("/login-history")
async def login_history(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rows = await db.execute(select(AuditEvent.id, AuditEvent.event_type, AuditEvent.created_at).where(
        AuditEvent.user_id == user.id, AuditEvent.event_type.in_(["LOGIN_SUCCESS", "LOGIN_FAILED", "LOGIN_LOCKED"]),
    ).order_by(AuditEvent.created_at.desc()).limit(20))
    return rows.mappings().all()


@router.get(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve current user profile and active laboratory memberships"
)
async def get_me(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> UserResponse:
    memberships_summary = [
        UserMembershipSummary(
            laboratory_id=m.laboratory_id,
            laboratory_name=m.laboratory.name if m.laboratory else "Unknown",
            laboratory_code=m.laboratory.code if m.laboratory else "UNK",
            role=m.role.value,
            is_active=m.is_active
        )
        for m in current_user.memberships if m.is_active and m.laboratory.is_active
    ]

    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        phone_number=current_user.phone_number,
        is_active=current_user.is_active,
        is_platform_admin=current_user.is_platform_admin,
        account_type=current_user.account_type,
        demo_reports_enabled=settings.ENVIRONMENT in {"development", "testing"},
        patient_public_key=await session.scalar(select(GlobalPatient.patient_public_key).where(
            GlobalPatient.id == current_user.global_patient_id)) if current_user.global_patient_id else None,
        doctor_public_key=await session.scalar(select(DoctorEncryptionKey.public_key_b64).where(
            DoctorEncryptionKey.user_id == current_user.id, DoctorEncryptionKey.status == "ACTIVE",
            DoctorEncryptionKey.revoked_at.is_(None))
            .order_by(DoctorEncryptionKey.key_version.desc()).limit(1)) if current_user.is_doctor else None,
        is_doctor=current_user.is_doctor,
        is_doctor_verified=current_user.is_doctor_verified,
        is_phone_verified=current_user.is_phone_verified,
        global_patient_id=current_user.global_patient_id,
        created_at=current_user.created_at,
        memberships=memberships_summary
    )


@router.post(
    "/password-reset/request",
    status_code=status.HTTP_200_OK,
    summary="Initiate a secure password reset"
)
async def request_password_reset(
    data: PasswordResetRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_db)
):
    if not settings.SMTP_HOST or not settings.SMTP_FROM:
        raise HTTPException(status_code=503, detail="Password reset email is unavailable. Contact your administrator.")
    clean_email = data.email.lower().strip()
    client_ip = extract_client_ip(request)
    user_agent = request.headers.get("user-agent")

    # Distributed IP rate limiting for password reset requests (max 5 per 60s per IP)
    if client_ip and client_ip != "unknown":
        is_test_local = settings.ENVIRONMENT.lower() in {"development", "testing"} and client_ip in {"127.0.0.1", "::1", "localhost", "testclient"}
        max_reset_req = 500 if is_test_local else 5
        now_dt = datetime.now(timezone.utc)
        cutoff_dt = now_dt - timedelta(seconds=60)
        try:
            rate_stmt = text("""
                INSERT INTO ip_rate_limits (ip_address, request_count, window_start, updated_at)
                VALUES (:ip, 1, :now, :now)
                ON CONFLICT (ip_address) DO UPDATE
                SET request_count = CASE
                        WHEN ip_rate_limits.window_start < :cutoff THEN 1
                        ELSE ip_rate_limits.request_count + 1
                    END,
                    window_start = CASE
                        WHEN ip_rate_limits.window_start < :cutoff THEN :now
                        ELSE ip_rate_limits.window_start
                    END,
                    updated_at = :now
                RETURNING request_count;
            """)
            rate_res = await session.execute(rate_stmt, {"ip": f"pwreset:{client_ip}", "now": now_dt, "cutoff": cutoff_dt})
            row = rate_res.fetchone()
            await session.commit()
            if row and row[0] > max_reset_req:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many password reset requests. Please wait a minute before retrying."
                )
        except HTTPException:
            raise
        except Exception:
            if settings.ENVIRONMENT in {"production", "staging"}:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Rate limiter unavailable. Please retry shortly."
                )

    stmt = select(User).where(User.email == clean_email)
    res = await session.execute(stmt)
    user = res.scalar_one_or_none()

    reset_token: Optional[str] = None
    if user and user.is_active:
        reset_token = generate_secure_token(32)
        user.password_reset_token_hash = hash_token(reset_token)
        user.password_reset_expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        await record_audit_event(session, event_type="PASSWORD_RESET_REQUESTED", user_id=user.id,
                                 ip_address=client_ip, user_agent=user_agent)
        await session.commit()
        background_tasks.add_task(send_reset_code, user.email, reset_token)

    return {"message": "If an active account exists, we will email a one-time reset code."}


@router.post(
    "/password-reset/confirm",
    status_code=status.HTTP_200_OK,
    summary="Confirm password reset with valid token"
)
async def confirm_password_reset(
    data: PasswordResetConfirm,
    request: Request,
    session: AsyncSession = Depends(get_db)
):
    token_h = hash_token(data.token)
    now = datetime.now(timezone.utc)
    client_ip = extract_client_ip(request)

    stmt = select(User).where(
        User.password_reset_token_hash == token_h,
        User.password_reset_expires_at > now,
        User.is_active.is_(True),
    ).with_for_update()
    res = await session.execute(stmt)
    user = res.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset token"
        )

    user.password_hash = hash_password(data.new_password)
    user.password_reset_token_hash = None
    user.password_reset_expires_at = None
    user.failed_login_attempts = 0
    user.locked_until = None

    await record_audit_event(session, event_type="PASSWORD_RESET_COMPLETED", user_id=user.id,
                             ip_address=client_ip)
    # Commit the password change and audit together with session revocation.
    await revoke_user_session(session=session, user_id=user.id, ip_address=client_ip)

    return {"message": "Password has been successfully updated"}
