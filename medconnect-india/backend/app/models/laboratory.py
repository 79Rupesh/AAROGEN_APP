import enum
import uuid
from typing import List, Optional
from sqlalchemy import String, Boolean, ForeignKey, UniqueConstraint, Enum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class LaboratoryRole(str, enum.Enum):
    """Hierarchical roles within a specific laboratory tenant."""
    LAB_ADMIN = "LAB_ADMIN"
    PATHOLOGIST = "PATHOLOGIST"
    PHLEBOTOMIST = "PHLEBOTOMIST"
    TECHNICIAN = "TECHNICIAN"
    RECEPTIONIST = "RECEPTIONIST"


class Laboratory(Base, TimestampMixin):
    """Independent pathology laboratory tenant environment."""
    __tablename__ = "laboratories"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )
    code: Mapped[str] = mapped_column(
        String(64),
        unique=True,
        nullable=False,
        index=True
    )
    license_number: Mapped[str] = mapped_column(
        String(128),
        nullable=False
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    # Relationships
    memberships: Mapped[List["LaboratoryMembership"]] = relationship(
        "LaboratoryMembership",
        back_populates="laboratory",
        cascade="all, delete-orphan"
    )
    resources: Mapped[List["LaboratoryResource"]] = relationship(
        "LaboratoryResource",
        back_populates="laboratory",
        cascade="all, delete-orphan"
    )


class LaboratoryMembership(Base, TimestampMixin):
    """Association table mapping users to laboratory tenants with an explicit role."""
    __tablename__ = "laboratory_memberships"
    __table_args__ = (
        UniqueConstraint("laboratory_id", "user_id", name="uq_lab_user_membership"),
    )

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
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    role: Mapped[LaboratoryRole] = mapped_column(
        Enum(LaboratoryRole, name="laboratory_role_enum", native_enum=False),
        nullable=False,
        index=True
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    # Relationships
    laboratory: Mapped["Laboratory"] = relationship("Laboratory", back_populates="memberships")
    user: Mapped["User"] = relationship("User", back_populates="memberships")
