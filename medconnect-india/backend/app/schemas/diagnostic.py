import base64
import uuid
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict, model_validator
from app.schemas.patient import KeyCapsuleSchema
from app.models.diagnostic import OrderStatus, SampleStatus, ResultStatus, ResultFlag, ReportStatus


class TestCatalogCreate(BaseModel):
    code: str = Field(min_length=2, max_length=32)
    name: str = Field(min_length=2, max_length=255)
    department: str = Field(min_length=2, max_length=64)
    specimen_type: str = Field(min_length=2, max_length=32)
    reference_ranges: Dict[str, Any] = Field(default_factory=dict, description="Limits: low, high, panic_low, panic_high, unit")
    price: float = Field(default=0.0, ge=0.0,allow_inf_nan=False)

    @model_validator(mode="after")
    def check_ranges(self):
        from app.services.reference_intervals import Interval
        for key in ("low","high","panic_low","panic_high"):
            if key in self.reference_ranges and self.reference_ranges[key] is not None:
                self.reference_ranges[key]=float(self.reference_ranges[key])
        Interval.model_validate({k:v for k,v in self.reference_ranges.items() if k in Interval.model_fields})
        if "strata" in self.reference_ranges:
            rows=self.reference_ranges["strata"]
            if not isinstance(rows,list) or not 1<=len(rows)<=100:
                raise ValueError("Use one to 100 configured reference intervals.")
            self.reference_ranges["strata"]=[Interval.model_validate(row).model_dump(exclude_none=True) for row in rows]
        return self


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
    test_codes: List[str] = Field(min_length=1, max_length=100)
    referring_doctor: Optional[str] = None
    clinical_notes: Optional[str] = Field(default=None, max_length=128)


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
    remark: Optional[str] = Field(default=None,max_length=500)
    barcode: str
    parameter_code: str
    parameter_name: str
    raw_value: str
    numeric_value: Optional[float] = None
    unit: Optional[str] = None
    analyzer_serial: Optional[str] = None


class ResultReviewRequest(BaseModel):
    result_ids: List[uuid.UUID] = Field(min_length=1, max_length=100)
    technician_comment: Optional[str] = None


class ResultVerifyRequest(BaseModel):
    result_ids: List[uuid.UUID] = Field(min_length=1, max_length=100)
    override_flags: Optional[Dict[str, str]] = None


class ReportSignRequest(BaseModel):
    supersedes: Optional[uuid.UUID] = None
    amendment_reason: Optional[str] = Field(default=None, min_length=3, max_length=480)
    order_id: uuid.UUID
    report_pdf_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    signature_ed25519: str = Field(min_length=80, max_length=100)
    recipient_public_key: str = Field(max_length=64)
    ciphertext: str = Field(min_length=24, max_length=8_000_000)
    nonce: str = Field(min_length=16, max_length=16)
    key_capsule: KeyCapsuleSchema

    @model_validator(mode="after")
    def validate_envelope(self):
        for value, expected in [(self.nonce, 12), (self.recipient_public_key, 32),
                                (self.key_capsule.nonce, 12), (self.key_capsule.encrypted_dek, 48),
                                (self.key_capsule.ephemeral_public_key, 32), (self.signature_ed25519, 64)]:
            if len(value) > 100 or len(base64.b64decode(value, validate=True)) != expected:
                raise ValueError("Invalid report envelope")
        if len(base64.b64decode(self.ciphertext, validate=True)) < 17:
            raise ValueError("Missing encrypted PDF")
        return self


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
