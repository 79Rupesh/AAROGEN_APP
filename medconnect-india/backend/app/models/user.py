import uuid
from datetime import datetime
from typing import Optional, List
from sqlalchemy import String, Boolean, Integer, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class User(Base, TimestampMixin):
    """System user account representing laboratory staff, administrators, or patients."""
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    account_type: Mapped[str] = mapped_column(String(16), nullable=False, server_default="PATIENT")
    profile_encrypted: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True, deferred=True)

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True
    )
    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )
    full_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )
    phone_number: Mapped[Optional[str]] = mapped_column(
        String(32),
        nullable=True
    )
    is_phone_verified: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False
    )
    global_patient_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("global_patients.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    ed25519_public_key_hex: Mapped[Optional[str]] = mapped_column(
        String(64),
        nullable=True,
        comment="Trusted Ed25519 public key hex for Pathologist report signing"
    )
    is_doctor: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False
    )
    is_doctor_verified: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        comment="True only after trusted external NMC/HPR verification (never self-asserted)"
    )
    doctor_nmc_number: Mapped[Optional[str]] = mapped_column(
        String(64),
        nullable=True
    )
    doctor_specialization: Mapped[Optional[str]] = mapped_column(
        String(128),
        nullable=True
    )
    doctor_clinic_name: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )
    is_platform_admin: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False
    )
    failed_login_attempts: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )
    locked_until: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    password_reset_token_hash: Mapped[Optional[str]] = mapped_column(
        String(64),
        nullable=True,
        index=True
    )
    password_reset_expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    # Relationships
    memberships: Mapped[List["LaboratoryMembership"]] = relationship(
        "LaboratoryMembership",
        back_populates="user",
        cascade="all, delete-orphan"
    )
    sessions: Mapped[List["UserSession"]] = relationship(
        "UserSession",
        back_populates="user",
        cascade="all, delete-orphan"
    )
