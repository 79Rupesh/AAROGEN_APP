import uuid
from typing import Optional, Dict, Any
from sqlalchemy import String, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class LaboratoryResource(Base, TimestampMixin):
    """Tenant-owned laboratory operational resource protected by PostgreSQL Row-Level Security (RLS)."""
    __tablename__ = "laboratory_resources"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    laboratory_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("laboratories.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )
    resource_type: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True
    )
    data: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=True
    )

    # Relationships
    laboratory: Mapped["Laboratory"] = relationship("Laboratory", back_populates="resources")
