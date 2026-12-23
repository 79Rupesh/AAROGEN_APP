"""Restricted provider operational status endpoint (zero secret or PII exposure)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.models.laboratory import LaboratoryMembership, LaboratoryRole
from app.models.user import User
from app.services.provider_registry import get_provider_status_summary


router = APIRouter()


class ProviderStatusItem(BaseModel):
    category: str
    mode: str
    configured: bool
    live_enabled: bool
    connectivity_ok: bool | None = None
    auth_ok: bool | None = None
    last_success_at: str | None = None
    last_failure_at: str | None = None
    last_error_code: str | None = None
    queue_backlog: int = 0
    retry_count: int = 0
    dead_letter_count: int = 0
    synthetic_accepted: bool = False
    live_accepted: bool = False


class ProviderStatusResponse(BaseModel):
    environment: str
    providers: list[ProviderStatusItem]


@router.get(
    "/status",
    response_model=ProviderStatusResponse,
    summary="Restricted Provider Operational Status",
    description="Returns redacted configuration and live-enablement state for external provider adapters.",
)
async def read_provider_status(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProviderStatusResponse:
    # Restrict monitoring visibility to active LAB_ADMIN staff members.
    is_admin = await db.scalar(
        select(LaboratoryMembership.id).where(
            LaboratoryMembership.user_id == user.id,
            LaboratoryMembership.role == LaboratoryRole.LAB_ADMIN,
            LaboratoryMembership.is_active.is_(True),
        )
    )
    if not is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Active laboratory administrator membership required",
        )

    entries = get_provider_status_summary()
    return ProviderStatusResponse(
        environment=settings.ENVIRONMENT,
        providers=[
            ProviderStatusItem(
                category=entry.category,
                mode=entry.mode,
                configured=entry.configured,
                live_enabled=entry.live_enabled,
                connectivity_ok=entry.connectivity_ok,
                auth_ok=entry.auth_ok,
                last_success_at=entry.last_success_at,
                last_failure_at=entry.last_failure_at,
                last_error_code=entry.last_error_code,
                queue_backlog=entry.queue_backlog,
                retry_count=entry.retry_count,
                dead_letter_count=entry.dead_letter_count,
                synthetic_accepted=entry.synthetic_accepted,
                live_accepted=entry.live_accepted,
            )
            for entry in entries
        ],
    )
