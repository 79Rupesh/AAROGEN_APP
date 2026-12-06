import enum
import uuid
from datetime import datetime
from typing import Optional, List, Dict, Any
from sqlalchemy import String, Boolean, Integer, Numeric, DateTime, ForeignKey, UniqueConstraint, Enum
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class OrderStatus(str, enum.Enum):
    PENDING = "PENDING"
    COLLECTED = "COLLECTED"
    PROCESSING = "PROCESSING"
    VERIFIED = "VERIFIED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class SampleStatus(str, enum.Enum):
    ORDERED = "ORDERED"
    COLLECTED = "COLLECTED"
    RECEIVED_LAB = "RECEIVED_LAB"
    REJECTED = "REJECTED"


class ResultStatus(str, enum.Enum):
    RAW_MACHINE_UNVERIFIED = "RAW_MACHINE_UNVERIFIED"
    TECH_REVIEWED = "TECH_REVIEWED"
    PATHOLOGIST_VERIFIED = "PATHOLOGIST_VERIFIED"


class ResultFlag(str, enum.Enum):
    UNASSESSED = "UNASSESSED"
    NORMAL = "NORMAL"
    LOW = "LOW"
    HIGH = "HIGH"
    CRITICAL_PANIC = "CRITICAL_PANIC"


class ReportStatus(str, enum.Enum):
    FINAL = "FINAL"
    AMENDED = "AMENDED"


class TestCatalog(Base, TimestampMixin):
    """Laboratory test & profile master catalog, protected by RLS."""
    __tablename__ = "test_catalog"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_tenant_test_code"),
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
    component_codes: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    code: Mapped[str] = mapped_column(
        String(32),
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
    specimen_type: Mapped[str] = mapped_column(
        String(32),
        nullable=False
    )
    reference_ranges: Mapped[Dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        comment="Structured limits: low, high, panic_low, panic_high, unit, age/sex rules"
    )
    price: Mapped[float] = mapped_column(
        Numeric(10, 2),
        default=0.0,
        nullable=False
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )


class TestOrder(Base, TimestampMixin):
    """Diagnostic test order placed for a patient, protected by RLS."""
    __tablename__ = "test_orders"
    __table_args__ = (
        UniqueConstraint("tenant_id", "order_number", name="uq_tenant_order_number"),
    )

    booked_items: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True, deferred=True)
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
    lab_patient_record_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("lab_patient_records.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    order_number: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True
    )
    referring_doctor: Mapped[Optional[str]] = mapped_column(
        String(128),
        nullable=True
    )
    clinical_notes_encrypted: Mapped[Optional[str]] = mapped_column(
        String(1024),
        nullable=True
    )
    status: Mapped[OrderStatus] = mapped_column(
        Enum(OrderStatus, name="order_status_enum", native_enum=False),
        default=OrderStatus.PENDING,
        nullable=False,
        index=True
    )

    # Relationships
    patient: Mapped["LabPatientRecord"] = relationship("LabPatientRecord", back_populates="orders")
    samples: Mapped[List["Sample"]] = relationship("Sample", back_populates="order", cascade="all, delete-orphan")
    results: Mapped[List["TestResult"]] = relationship("TestResult", back_populates="order", cascade="all, delete-orphan")
    reports: Mapped[List["DiagnosticReport"]] = relationship("DiagnosticReport", back_populates="order", cascade="all, delete-orphan")


class Sample(Base, TimestampMixin):
    """Physical specimen collection & accessioning tracking, protected by RLS."""
    __tablename__ = "samples"
    __table_args__ = (
        UniqueConstraint("tenant_id", "barcode", name="uq_tenant_sample_barcode"),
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
    order_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("test_orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    barcode: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True
    )
    specimen_type: Mapped[str] = mapped_column(
        String(32),
        nullable=False
    )
    status: Mapped[SampleStatus] = mapped_column(
        Enum(SampleStatus, name="sample_status_enum", native_enum=False),
        default=SampleStatus.ORDERED,
        nullable=False,
        index=True
    )
    replaces_sample_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("samples.id"), unique=True, nullable=True)
    rejection_reason: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True
    )
    collected_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    collected_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True
    )

    # Relationships
    order: Mapped["TestOrder"] = relationship("TestOrder", back_populates="samples")
    results: Mapped[List["TestResult"]] = relationship("TestResult", back_populates="sample")


class TestResult(Base, TimestampMixin):
    """Laboratory bench and analyzer results with clinical review state machine, protected by RLS."""
    __tablename__ = "test_results"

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
    order_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("test_orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    sample_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("samples.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    entry_remark: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    profile_code: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    applied_range: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    parameter_code: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        index=True
    )
    parameter_name: Mapped[str] = mapped_column(
        String(128),
        nullable=False
    )
    raw_machine_value: Mapped[Optional[str]] = mapped_column(
        String(64),
        nullable=True
    )
    clinical_value: Mapped[str] = mapped_column(
        String(64),
        nullable=False
    )
    numeric_value: Mapped[Optional[float]] = mapped_column(
        Numeric(12, 4),
        nullable=True
    )
    unit: Mapped[Optional[str]] = mapped_column(
        String(32),
        nullable=True
    )
    flag: Mapped[ResultFlag] = mapped_column(
        Enum(ResultFlag, name="result_flag_enum", native_enum=False),
        default=ResultFlag.NORMAL,
        nullable=False,
        index=True
    )
    status: Mapped[ResultStatus] = mapped_column(
        Enum(ResultStatus, name="result_status_enum", native_enum=False),
        default=ResultStatus.RAW_MACHINE_UNVERIFIED,
        nullable=False,
        index=True
    )
    technician_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True
    )
    verified_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True
    )
    verified_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    delta_flag: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False
    )
    delta_change_percent: Mapped[Optional[float]] = mapped_column(
        Numeric(6, 2),
        nullable=True
    )

    # Relationships
    order: Mapped["TestOrder"] = relationship("TestOrder", back_populates="results")
    sample: Mapped[Optional["Sample"]] = relationship("Sample", back_populates="results")


class DiagnosticReport(Base, TimestampMixin):
    """Certified, digitally signed diagnostic reports, protected by RLS."""
    __tablename__ = "diagnostic_reports"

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
    encrypted_payload: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True, deferred=True)
    order_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("test_orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    version: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False
    )
    status: Mapped[ReportStatus] = mapped_column(
        Enum(ReportStatus, name="report_status_enum", native_enum=False),
        default=ReportStatus.FINAL,
        nullable=False
    )
    amendment_reason: Mapped[Optional[str]] = mapped_column(
        String(512),
        nullable=True
    )
    content_sha256: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True
    )
    signature_ed25519: Mapped[str] = mapped_column(
        String(256),
        nullable=False
    )
    signer_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False
    )
    signed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )
    s3_storage_key: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    # Relationships
    order: Mapped["TestOrder"] = relationship("TestOrder", back_populates="reports")
    key_capsules: Mapped[List["ReportKeyCapsule"]] = relationship(
        "ReportKeyCapsule",
        back_populates="report",
        cascade="all, delete-orphan"
    )


class ReportKeyCapsule(Base, TimestampMixin):
    """Zero-knowledge encrypted symmetric DEK encapsulated for patient or staff."""
    __tablename__ = "report_key_capsules"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    report_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("diagnostic_reports.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    recipient_type: Mapped[str] = mapped_column(
        String(32),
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

    # Relationships
    report: Mapped["DiagnosticReport"] = relationship("DiagnosticReport", back_populates="key_capsules")


class PathologistSigningKey(Base, TimestampMixin):
    """Trusted registry of Pathologist Ed25519 signing keys with enrollment provenance, rotation, and revocation."""
    __tablename__ = "pathologist_signing_keys"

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
    laboratory_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("laboratories.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    public_key_hex: Mapped[str] = mapped_column(
        String(64),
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
        index=True
    )
    enrolled_by_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False
    )
    revoked_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
