"""CLINICAL-004 normalized models: consultations, prescriptions, doctor signing keys, and appointments."""
import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class ClinicalConsultation(Base, TimestampMixin):
    __tablename__ = "clinical_consultations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    consent_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("consent_grants.id"), nullable=False, index=True)
    global_patient_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("global_patients.id"), nullable=False, index=True)
    doctor_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    organization_name: Mapped[str] = mapped_column(String(255), nullable=False)
    consultation_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="DRAFT", index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    parent_consultation_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("clinical_consultations.id"), nullable=True
    )
    root_consultation_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("clinical_consultations.id"), nullable=True, index=True
    )
    amendment_reason: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    encrypted_payload: Mapped[dict] = mapped_column(JSONB, nullable=False)
    finalized_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    cancelled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class DoctorSigningKey(Base):
    __tablename__ = "doctor_signing_keys"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    public_key_hex: Mapped[str] = mapped_column(String(64), nullable=False)
    key_fingerprint: Mapped[str] = mapped_column(String(128), nullable=False)
    key_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="ACTIVE", index=True)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    revocation_reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ClinicalPrescription(Base, TimestampMixin):
    __tablename__ = "clinical_prescriptions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    prescription_number: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    consent_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("consent_grants.id"), nullable=False, index=True)
    consultation_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("clinical_consultations.id"), nullable=True, index=True
    )
    global_patient_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("global_patients.id"), nullable=False, index=True)
    doctor_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    parent_prescription_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("clinical_prescriptions.id"), nullable=True
    )
    root_prescription_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("clinical_prescriptions.id"), nullable=True, index=True
    )
    amendment_reason: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="DRAFT", index=True)
    encrypted_content: Mapped[dict] = mapped_column(JSONB, nullable=False)
    pdf_encrypted: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    pdf_sha256: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    signing_key_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("doctor_signing_keys.id"), nullable=True
    )
    signature_ed25519: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    signed_payload_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    verification_code: Mapped[Optional[str]] = mapped_column(String(64), unique=True, nullable=True, index=True)
    issued_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    signed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class DoctorAvailabilitySlot(Base, TimestampMixin):
    __tablename__ = "doctor_availability_slots"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    doctor_user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    organization_name: Mapped[str] = mapped_column(String(255), nullable=False)
    slot_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    slot_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    timezone_name: Mapped[str] = mapped_column(String(64), nullable=False, default="Asia/Kolkata")
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="AVAILABLE", index=True)


class DoctorAppointment(Base, TimestampMixin):
    __tablename__ = "doctor_appointments"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slot_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("doctor_availability_slots.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    doctor_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    global_patient_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("global_patients.id"), nullable=False, index=True)
    patient_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="CONFIRMED", index=True)
    reason: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    cancellation_reason: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    rescheduled_from_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("doctor_appointments.id"), nullable=True
    )
    idempotency_key: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
