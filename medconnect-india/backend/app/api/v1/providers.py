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
            )
            for entry in entries
        ],
    )
