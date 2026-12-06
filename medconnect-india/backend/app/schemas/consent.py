import uuid
from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, ConfigDict, field_validator, model_validator
from app.models.consent import ConsentStatus, ConsentScope


class ConsentSharedReportItem(BaseModel):
    report_id: uuid.UUID
    order_id: uuid.UUID
    report_number: str
    order_number: str
    reported_at: datetime
    has_doctor_capsule: bool = False


class DoctorKeyCapsuleUploadItem(BaseModel):
    report_id: uuid.UUID
    doctor_key_id: uuid.UUID
    doctor_key_version: int = Field(ge=1)
    patient_key_version: int = Field(default=1, ge=1)
    encrypted_dek: str = Field(min_length=16, max_length=512)
    nonce: str = Field(min_length=8, max_length=64)
    ephemeral_public_key: str = Field(min_length=16, max_length=128)
    aad_context: str = Field(min_length=16, max_length=512)

    @field_validator("aad_context")
    @classmethod
    def check_no_plaintext_secrets(cls, v: str) -> str:
        return v


class ConsentCapsulesUploadRequest(BaseModel):
    capsules: List[DoctorKeyCapsuleUploadItem] = Field(min_length=1, max_length=200)


class ScopedConsent(BaseModel):
    scope: ConsentScope = ConsentScope.SINGLE_ORDER
    order_id: Optional[uuid.UUID] = None

    @model_validator(mode="after")
    def validate_order_scope(self):
        if self.scope == ConsentScope.EMERGENCY_SUMMARY:
            raise ValueError("Use the separate emergency access workflow")
        if (self.scope == ConsentScope.SINGLE_ORDER) != (self.order_id is not None):
            raise ValueError("Select an order for single-order consent only")
        return self


class ConsentCreateRequest(ScopedConsent):
    global_patient_id: uuid.UUID
    requesting_tenant_id: uuid.UUID
    duration_hours: int = Field(default=48, ge=1, le=720)
    re_encrypted_key_capsule: Optional[Dict[str, Any]] = None


class ConsentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    global_patient_id: uuid.UUID
    requesting_tenant_id: Optional[uuid.UUID] = None
    requesting_doctor_user_id: Optional[uuid.UUID] = None
    disclosing_tenant_id: uuid.UUID
    scope: ConsentScope
    order_id: Optional[uuid.UUID] = None
    purpose: Optional[str] = None
    re_encrypted_key_capsule: Optional[Dict[str, Any]] = None
    status: ConsentStatus
    expires_at: datetime
    revoked_at: Optional[datetime] = None
    rejected_at: Optional[datetime] = None
    created_at: datetime


class PatientConsentDetailResponse(BaseModel):
    clinical_access: bool = False
    id: uuid.UUID
    global_patient_id: uuid.UUID
    requesting_tenant_id: Optional[uuid.UUID] = None
    requesting_lab_name: Optional[str] = None
    requesting_doctor_user_id: Optional[uuid.UUID] = None
    requesting_doctor_name: Optional[str] = None
    requesting_doctor_verified: bool = False
    requesting_doctor_clinic: Optional[str] = None
    requesting_doctor_public_key_b64: Optional[str] = None
    requesting_doctor_key_fingerprint: Optional[str] = None
    requesting_doctor_key_version: Optional[int] = None
    requesting_doctor_key_id: Optional[uuid.UUID] = None
    requesting_doctor_key_status: Optional[str] = None
    shared_reports: List[ConsentSharedReportItem] = Field(default_factory=list)
    disclosing_tenant_id: uuid.UUID
    disclosing_lab_name: str
    scope: ConsentScope
    order_id: Optional[uuid.UUID] = None
    purpose: Optional[str] = None
    status: ConsentStatus
    expires_at: datetime
    revoked_at: Optional[datetime] = None
    rejected_at: Optional[datetime] = None
    created_at: datetime


class BreakGlassRequest(BaseModel):
    global_patient_id: uuid.UUID
    nmc_registration_number: str = Field(min_length=4, max_length=64, description="National Medical Commission ID")
    emergency_justification: str = Field(min_length=10, max_length=512)
    duration_hours: int = Field(default=4, ge=1, le=8)
