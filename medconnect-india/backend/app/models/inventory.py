import uuid
from datetime import date
from typing import List, Optional
from sqlalchemy import String, Boolean, Numeric, Date, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class ReagentItem(Base, TimestampMixin):
    """Reagent catalog master tracking thresholds and stock levels, protected by RLS."""
    __tablename__ = "reagent_items"
    __table_args__ = (
        UniqueConstraint("tenant_id", "catalog_number", name="uq_tenant_reagent_cat"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("laboratories.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    catalog_number: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True
    )
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )
    department: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True
    )
    unit: Mapped[str] = mapped_column(
        String(32),
        nullable=False
    )
    minimum_threshold: Mapped[float] = mapped_column(
        Numeric(10, 2),
        default=10.0,
        nullable=False
    )
    current_stock: Mapped[float] = mapped_column(
        Numeric(10, 2),
        default=0.0,
        nullable=False
    )

    # Relationships
    lots: Mapped[List["ReagentLot"]] = relationship(
        "ReagentLot",
        back_populates="reagent",
        cascade="all, delete-orphan"
    )


class ReagentLot(Base, TimestampMixin):
    """Specific batch/lot of a reagent with expiry date and remaining quantity, protected by RLS."""
    __tablename__ = "reagent_lots"
    __table_args__ = (
        UniqueConstraint("tenant_id", "reagent_item_id", "lot_number", name="uq_tenant_reagent_lot"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("laboratories.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    reagent_item_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("reagent_items.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    lot_number: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True
    )
    expiry_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True
    )
    quantity_received: Mapped[float] = mapped_column(
        Numeric(10, 2),
        nullable=False
    )
    quantity_remaining: Mapped[float] = mapped_column(
        Numeric(10, 2),
        nullable=False
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    # Relationships
    reagent: Mapped["ReagentItem"] = relationship("ReagentItem", back_populates="lots")
