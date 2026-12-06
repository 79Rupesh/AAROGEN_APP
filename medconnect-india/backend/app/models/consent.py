import enum
import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import String, DateTime, ForeignKey, Enum, Integer, Boolean, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class ConsentStatus(str, enum.Enum):
    PENDING = "PENDING"
    ACTIVE = "ACTIVE"
    REJECTED = "REJECTED"
    REVOKED = "REVOKED"
    EXPIRED = "EXPIRED"


class ConsentScope(str, enum.Enum):
    SINGLE_ORDER = "SINGLE_ORDER"
    FULL_HISTORY = "FULL_HISTORY"
    EMERGENCY_SUMMARY = "EMERGENCY_SUMMARY"


class ConsentGrant(Base, TimestampMixin):
    """Explicit patient-authorized cross-laboratory record sharing grant."""
    __tablename__ = "consent_grants"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    global_patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("global_patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    requesting_tenant_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("laboratories.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )
    requesting_doctor_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    disclosing_tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("laboratories.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    scope: Mapped[ConsentScope] = mapped_column(
        Enum(ConsentScope, name="consent_scope_enum", native_enum=False),
        default=ConsentScope.SINGLE_ORDER,
        nullable=False
    )
    order_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("test_orders.id", ondelete="SET NULL"),
        nullable=True
    )
    clinical_access: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    purpose: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True
    )
    re_encrypted_key_capsule: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Re-encrypted symmetric key capsule wrapped for requesting laboratory or doctor"
    )
    status: Mapped[ConsentStatus] = mapped_column(
        Enum(ConsentStatus, name="consent_status_enum", native_enum=False),
        default=ConsentStatus.ACTIVE,
        nullable=False,
        index=True
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True
    )
    revoked_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    rejected_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )


class DoctorEncryptionKey(Base, TimestampMixin):
    """Doctor X25519 encryption public key registry with versioned rotation and revocation."""
    __tablename__ = "doctor_encryption_keys"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    public_key_b64: Mapped[str] = mapped_column(
        String(128),
        nullable=False
    )
    key_fingerprint: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        index=True
    )
    key_version: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(16),
        default="ACTIVE",
        nullable=False,
        index=True,
        comment="ACTIVE, ROTATED, REVOKED"
    )
    revoked_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )


class DoctorKeyChallenge(Base, TimestampMixin):
    """Single-use X25519 ECDH Proof-of-Possession challenge for doctor key enrollment."""
    __tablename__ = "doctor_key_challenges"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    public_key_b64: Mapped[str] = mapped_column(
        String(128),
        nullable=False
    )
    server_ephemeral_public_b64: Mapped[str] = mapped_column(
        String(128),
        nullable=False
    )
    server_ephemeral_private_wrapped: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False
    )
    challenge_nonce_b64: Mapped[str] = mapped_column(
        String(64),
        nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )
    used_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )


class DoctorReportKeyCapsule(Base, TimestampMixin):
    """Patient-to-Doctor zero-knowledge re-encrypted DEK capsule bound to consent, report, and key version."""
    __tablename__ = "doctor_report_key_capsules"
    __table_args__ = (
        UniqueConstraint("consent_grant_id", "report_id", "doctor_key_id", name="uq_consent_report_doc_key"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    consent_grant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("consent_grants.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    report_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("diagnostic_reports.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    global_patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("global_patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    doctor_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    doctor_key_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("doctor_encryption_keys.id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )
    doctor_key_version: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )
    patient_key_version: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False
    )
    encrypted_dek: Mapped[str] = mapped_column(
        String(512),
        nullable=False
    )
    nonce: Mapped[str] = mapped_column(
        String(64),
        nullable=False
    )
    ephemeral_public_key: Mapped[str] = mapped_column(
        String(128),
        nullable=False
    )
    aad_context: Mapped[str] = mapped_column(
        String(512),
        nullable=False
    )
    is_revoked: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        index=True
    )
