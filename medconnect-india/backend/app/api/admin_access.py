"""ADMIN-001: Granular capability and mandatory MFA guard for central platform administration."""

from __future__ import annotations

from fastapi import Depends, HTTPException, Request
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.api.doctor_access import assurance
from app.core.database import get_db
from app.models.user import User


async def record_admin_audit(
    db: AsyncSession,
    *,
    actor_id,
    action: str,
    target_type: str,
    target_id: str,
    reason: str,
    outcome: str = "ALLOWED",
    request_id: str | None = None,
) -> None:
    await db.execute(
        text(
            """
            INSERT INTO admin_audit_logs (
                actor_id, action, target_type, target_id, reason, outcome, request_id
            ) VALUES (
                :actor_id, :action, :target_type, :target_id, :reason, :outcome, :request_id
            )
            """
        ),
        {
            "actor_id": actor_id,
            "action": action[:64],
            "target_type": target_type[:48],
            "target_id": target_id[:96],
            "reason": reason[:240],
            "outcome": outcome,
            "request_id": request_id[:64] if request_id else None,
        },
    )


def require_admin_capability(capability: str):
    """Requires active is_platform_admin, verified session MFA (15-min window), and active capability grant."""

    async def _guard(
        request: Request,
        user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ) -> User:
        req_id = request.headers.get("x-request-id")
        if not user.is_active or not user.is_platform_admin:
            raise HTTPException(403, "Platform administrator privileges required")

        mfa_state = await assurance(db, user, request.state.session_id)
        if not mfa_state["verified"]:
            await record_admin_audit(
                db,
                actor_id=user.id,
                action="ADMIN_MFA_DENIED",
                target_type="CAPABILITY",
                target_id=capability,
                reason="Missing or expired privileged MFA session verification",
                outcome="DENIED",
                request_id=req_id,
            )
            await db.commit()
            raise HTTPException(
                403,
                "Privileged administrator MFA verification required",
                headers={"X-Aarogen-Step-Up": "required"},
            )

        has_grant = await db.scalar(
            text(
                """
                SELECT id FROM admin_role_grants
                WHERE user_id = :uid AND capability = :cap AND revoked_at IS NULL
                LIMIT 1
                """
            ),
            {"uid": user.id, "cap": capability},
        )
        if not has_grant:
            await record_admin_audit(
                db,
                actor_id=user.id,
                action="ADMIN_CAPABILITY_DENIED",
                target_type="CAPABILITY",
                target_id=capability,
                reason="Missing active capability grant",
                outcome="DENIED",
                request_id=req_id,
            )
            await db.commit()
            raise HTTPException(403, f"Missing administrative capability: {capability}")

        return user

    return _guard
