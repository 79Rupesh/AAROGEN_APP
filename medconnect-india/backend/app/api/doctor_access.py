"""Doctor assurance shared by the main API and the isolated booking service."""
from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, Request
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limit import check_rate_limit
from app.models.audit import AuditEvent
from app.models.user import User
from app.services.audit import record_audit_event


async def assurance(db, user, session_id):
    enabled = await db.scalar(text(
        "SELECT is_enabled FROM user_mfa_factors WHERE user_id=:uid"
    ), {"uid": user.id})
    if not enabled:
        return {"enabled": False, "verified": False, "expires_at": None}
    # Only trusted MFA handlers issue these append-only audit events. Scope the
    # evidence to the live login, never to an account or a client-provided claim.
    verified = await db.scalar(select(AuditEvent.created_at).where(
        AuditEvent.user_id == user.id,
        AuditEvent.event_type.in_(("MFA_ENABLED", "MFA_VERIFIED", "MFA_RECOVERY_USED")),
        AuditEvent.details["session_id"].astext == str(session_id),
    ).order_by(AuditEvent.created_at.desc()).limit(1))
    until = verified + timedelta(minutes=15) if verified else None
    return {"enabled": True, "verified": bool(until and until > datetime.now(timezone.utc)), "expires_at": until}


async def require_doctor_session(
    request: Request, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db),
) -> User:
    if not user.is_doctor:
        raise HTTPException(403, "Doctor account required")
    if not user.is_doctor_verified and (settings.ENVIRONMENT!="testing" or await db.scalar(text(
        "SELECT to_regclass('public.admin_doctor_verifications') IS NOT NULL"
    ))):
        raise HTTPException(403,"Current independent professional verification required")
    read = request.method == "GET"
    is_capsule = request.url.path.endswith(("/capsule", "/encrypted"))
    bucket = "pdf" if is_capsule else "read" if read else "write"
    result = await check_rate_limit(
        f"doctor-{bucket}-{user.id}", 20 if is_capsule or not read else 120, 60,
        session=db, fail_closed_on_redis_outage=True,
    )
    if not result.allowed:
        await db.commit()
        raise HTTPException(429, "Try again later", headers={"Retry-After": str(result.retry_after_seconds)})
    state = await assurance(db, user, request.state.session_id)
    if not state["verified"]:
        await record_audit_event(db, "DOCTOR_STEP_UP_DENIED", user_id=user.id)
        await db.commit()
        raise HTTPException(403, "Doctor session verification required", headers={"X-Aarogen-Step-Up": "required"})
    # Persist the PostgreSQL rate bucket even for read-only calls. This dependency
    # runs before endpoint tenant context or transaction-scoped locks are set.
    await db.commit()
    return user
