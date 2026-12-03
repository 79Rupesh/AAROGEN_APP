import uuid
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict
from app.models.diagnostic import OrderStatus, SampleStatus, ResultStatus, ResultFlag, ReportStatus


class TestCatalogCreate(BaseModel):
    code: str = Field(min_length=2, max_length=32)
    name: str = Field(min_length=2, max_length=255)
    department: str = Field(min_length=2, max_length=64)
    specimen_type: str = Field(min_length=2, max_length=32)
    reference_ranges: Dict[str, Any] = Field(description="Limits: low, high, panic_low, panic_high, unit")
    price: float = Field(default=0.0, ge=0.0)


class TestCatalogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    code: str
    name: str
    department: str
    specimen_type: str
    reference_ranges: Dict[str, Any]
    price: float
    is_active: bool
    created_at: datetime


class OrderCreate(BaseModel):
    lab_patient_record_id: uuid.UUID
    test_codes: List[str]
    referring_doctor: Optional[str] = None
    clinical_notes: Optional[str] = None


class SampleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    order_id: uuid.UUID
    barcode: str
    specimen_type: str
    status: SampleStatus
    rejection_reason: Optional[str] = None
    collected_at: Optional[datetime] = None


class TestResultResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    order_id: uuid.UUID
    sample_id: Optional[uuid.UUID] = None
    parameter_code: str
    parameter_name: str
    raw_machine_value: Optional[str] = None
    clinical_value: str
    numeric_value: Optional[float] = None
    unit: Optional[str] = None
    flag: ResultFlag
    status: ResultStatus
    technician_id: Optional[uuid.UUID] = None
    verified_by_id: Optional[uuid.UUID] = None
    verified_at: Optional[datetime] = None
    delta_flag: bool = False
    delta_change_percent: Optional[float] = None


class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    lab_patient_record_id: uuid.UUID
    order_number: str
    referring_doctor: Optional[str] = None
    status: OrderStatus
    created_at: datetime
    samples: List[SampleResponse] = []
    results: List[TestResultResponse] = []


class MachineResultIngest(BaseModel):
    barcode: str
    parameter_code: str
    parameter_name: str
    raw_value: str
    numeric_value: Optional[float] = None
    unit: Optional[str] = None
    analyzer_serial: Optional[str] = None


class ResultReviewRequest(BaseModel):
    result_ids: List[uuid.UUID]
    technician_comment: Optional[str] = None


class ResultVerifyRequest(BaseModel):
    result_ids: List[uuid.UUID]
    override_flags: Optional[Dict[str, str]] = None


class ReportSignRequest(BaseModel):
    order_id: uuid.UUID
    report_pdf_hash: str = Field(description="SHA-256 hash of report PDF")
    signature_ed25519: str = Field(description="Base64 Ed25519 signature by Pathologist")
    encrypted_s3_key: str = Field(description="Path to AES-GCM encrypted PDF in object store")


class ReportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    order_id: uuid.UUID
    version: int
    status: ReportStatus
    content_sha256: str
    signature_ed25519: str
    signed_at: datetime
    s3_storage_key: str
