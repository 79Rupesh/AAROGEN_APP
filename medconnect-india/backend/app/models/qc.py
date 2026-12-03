import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Float, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class QualityControlLot(Base):
    """Quality control material lot with known target mean and standard deviation."""
    __tablename__ = "qc_lots"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("laboratories.id", ondelete="CASCADE"), nullable=False, index=True)
    analyzer_serial: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    parameter_code: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    control_level: Mapped[str] = mapped_column(String(16), nullable=False)  # LOW, NORMAL, HIGH
    lot_number: Mapped[str] = mapped_column(String(64), nullable=False)
    target_mean: Mapped[float] = mapped_column(Float, nullable=False)
    target_sd: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(32), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    runs: Mapped[list["QualityControlRun"]] = relationship("QualityControlRun", back_populates="lot", cascade="all, delete-orphan")


class QualityControlRun(Base):
    """Individual QC measurement run evaluated against Westgard multirules."""
    __tablename__ = "qc_runs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("laboratories.id", ondelete="CASCADE"), nullable=False, index=True)
    qc_lot_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("qc_lots.id", ondelete="CASCADE"), nullable=False, index=True)
    observed_value: Mapped[float] = mapped_column(Float, nullable=False)
    z_score: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)  # IN_CONTROL, WARNING_1_2S, OUT_OF_CONTROL
    violated_rules: Mapped[str] = mapped_column(Text, default="")    # Comma-separated Westgard rules
    operator_notes: Mapped[str] = mapped_column(Text, nullable=True)
    run_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True)

    lot: Mapped["QualityControlLot"] = relationship("QualityControlLot", back_populates="runs")
