import uuid
from datetime import datetime
from typing import Optional, List
from sqlalchemy import String, Boolean, Integer, DateTime, ForeignKey, UniqueConstraint, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class GlobalPatient(Base, TimestampMixin):
    """Global synthetic patient identity holding permanent Patient ID, zero-knowledge public keys and blind indexes."""
    __tablename__ = "global_patients"
    __table_args__ = (
        CheckConstraint("aarogen_valid_health_id(permanent_patient_id)", name="ck_global_health_id"),
        CheckConstraint("legacy_patient_id IS NULL OR (legacy_patient_id LIKE 'MC-P-%' AND permanent_patient_id IS NOT NULL)",
                        name="ck_global_legacy_card"),
    )

    legacy_patient_id: Mapped[Optional[str]] = mapped_column(String(64), unique=True, index=True)

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    permanent_patient_id: Mapped[Optional[str]] = mapped_column(
        String(64),
        unique=True,
        nullable=True,
        index=True,
        comment="Permanent 14-digit AAROGEN Health ID"
    )
    full_name: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        comment="Patient full legal name"
    )
    birth_year: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Patient birth year for identity challenge"
    )
    blind_index_phone: Mapped[Optional[str]] = mapped_column(
        String(64),
        unique=False,
        nullable=True,
        index=True
    )
    is_mobile_verified: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        comment="Flag indicating verified mobile ownership via OTP"
    )
    patient_public_key: Mapped[Optional[str]] = mapped_column(
        String(128),
        nullable=True,
        comment="X25519 public key base64 for record encryption"
    )
    recovery_capsule: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True
    )
    card_issued_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Timestamp when digital patient card was first generated"
    )
    card_status: Mapped[str] = mapped_column(
        String(32),
        default="ACTIVE",
        nullable=False,
        comment="ACTIVE, SUSPENDED, REVOKED"
    )

    # Relationships
    lab_records: Mapped[List["LabPatientRecord"]] = relationship(
        "LabPatientRecord",
        back_populates="global_patient"
    )
    recovery_events: Mapped[List["PatientRecoveryEvent"]] = relationship(
        "PatientRecoveryEvent",
        back_populates="global_patient",
        cascade="all, delete-orphan"
    )


class OTPVerification(Base, TimestampMixin):
    """Database-backed secure OTP storage storing HMAC-SHA256 verifiers instead of plaintext OTPs."""
    __tablename__ = "otp_verifications"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    phone_blind_index: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True
    )
    otp_verifier_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        comment="HMAC-SHA256 hash of phone:otp:purpose using server pepper"
    )
    purpose: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        index=True,
        comment="REGISTRATION, ID_RECOVERY, PHONE_CHANGE, CONSENT"
    )
    attempts: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )
    max_attempts: Mapped[int] = mapped_column(
        Integer,
        default=5,
        nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True
    )
    resend_after: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )
    is_verified: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False
    )
    verified_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )


class PatientRecoveryEvent(Base, TimestampMixin):
    """Immutable audit log for patient health ID recovery and contact changes."""
    __tablename__ = "patient_recovery_events"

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
    event_type: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        comment="SELF_SERVICE_OTP_RETRIEVAL, ASSISTED_SUPPORT_CHANGE"
    )
    ip_address: Mapped[Optional[str]] = mapped_column(
        String(64),
        nullable=True
    )
    user_agent: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True
    )
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="SUCCESS"
    )

    # Relationships
    global_patient: Mapped["GlobalPatient"] = relationship(
        "GlobalPatient",
        back_populates="recovery_events"
    )


class LabPatientRecord(Base, TimestampMixin):
    """Tenant-isolated patient profile and local Medical Record Number (MRN), protected by RLS."""
    __tablename__ = "lab_patient_records"
    __table_args__ = (
        UniqueConstraint("tenant_id", "lab_mrn", name="uq_tenant_lab_mrn"),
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
    global_patient_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("global_patients.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    lab_mrn: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True
    )
    full_name_encrypted: Mapped[str] = mapped_column(
        String(512),
        nullable=False,
        comment="AES-GCM encrypted patient name"
    )
    demographics_encrypted: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Encrypted DOB, gender, address payload + nonce"
    )
    wrapped_dek: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Tenant-wrapped AES-256 DEK capsule for demographic decryption"
    )
    blood_group: Mapped[Optional[str]] = mapped_column(
        String(8),
        nullable=True,
        index=True,
        comment="ABO/Rh blood group (e.g. O+, A+, B-, AB+)"
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    # Relationships
    global_patient: Mapped[Optional["GlobalPatient"]] = relationship(
        "GlobalPatient",
        back_populates="lab_records"
    )
    orders: Mapped[List["TestOrder"]] = relationship(
        "TestOrder",
        back_populates="patient",
        cascade="all, delete-orphan"
    )


class IPRateLimit(Base, TimestampMixin):
    """Distributed cross-worker IP rate limiting table."""
    __tablename__ = "ip_rate_limits"

    ip_address: Mapped[str] = mapped_column(
        String(64),
        primary_key=True
    )
    request_count: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False
    )
    window_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True
    )
