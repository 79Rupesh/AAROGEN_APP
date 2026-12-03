import uuid
from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, ConfigDict


class PatientCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=255)
    phone_number: Optional[str] = Field(default=None, max_length=32)
    birth_year: Optional[int] = Field(default=None, ge=1900, le=2026)
    gender: Optional[str] = Field(default=None, max_length=16)
    blood_group: Optional[str] = Field(default=None, max_length=8)
    address: Optional[str] = None


class PatientResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    lab_mrn: str
    full_name_encrypted: str
    blood_group: Optional[str] = None
    is_active: bool
    created_at: datetime
    global_patient_id: Optional[uuid.UUID] = None


class PatientLookupRequest(BaseModel):
    phone_number: str


class PatientPublicKeyUpdate(BaseModel):
    public_key: str = Field(min_length=40, max_length=64, description="Base64 encoded 32-byte X25519 public key")


class KeyCapsuleSchema(BaseModel):
    encrypted_dek: str
    nonce: str
    ephemeral_public_key: str


class PatientReportListItem(BaseModel):
    report_id: uuid.UUID
    order_id: uuid.UUID
    tenant_id: uuid.UUID
    report_number: str
    test_title: str
    laboratory_name: str
    reported_at: datetime
    status: str
    has_patient_capsule: bool


class EncryptedReportResponse(BaseModel):
    report_id: uuid.UUID
    report_number: str
    test_title: str
    laboratory_name: str
    ciphertext: str
    nonce: str
    key_capsule: KeyCapsuleSchema
    content_sha256: str
    signature_ed25519: str
    signer_public_key_hex: str
    metadata_payload: str
    reported_at: datetime


class DemoReportGenerateRequest(BaseModel):
    patient_x25519_public_b64: Optional[str] = None
    test_title: Optional[str] = "Complete Blood Count (CBC) with Differential"


# ----------------- PHASE 5: PATIENT IDENTITY, OTP & DIGITAL CARD SCHEMAS -----------------

class OTPRequestSchema(BaseModel):
    phone_number: str = Field(min_length=10, max_length=20, description="10-digit Indian or E.164 mobile number")
    purpose: str = Field(default="REGISTRATION", description="REGISTRATION, ID_RECOVERY, PHONE_CHANGE, CONSENT")


class OTPVerifySchema(BaseModel):
    phone_number: str = Field(min_length=10, max_length=20)
    otp_code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")
    purpose: str = Field(default="REGISTRATION")


class PatientSelfRegister(BaseModel):
    full_name: str = Field(min_length=2, max_length=255)
    phone_number: str = Field(min_length=10, max_length=20)
    otp_code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")
    email: Optional[str] = None
    password: Optional[str] = None
    blood_group: Optional[str] = None
    birth_year: Optional[int] = Field(default=None, ge=1900, le=2026)
    gender: Optional[str] = None


class PatientCardResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    permanent_patient_id: str
    full_name: str
    card_status: str
    card_issued_at: Optional[datetime] = None
    qr_payload: Dict[str, Any]
    disclaimer: str = "This card identifies the MedConnect patient account and does not independently authorize medical data access."


class PatientRecoveryRequest(BaseModel):
    phone_number: str = Field(min_length=10, max_length=20)
    otp_code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")
    legal_name_challenge: Optional[str] = Field(default=None, description="Registered legal name for recycled SIM ownership verification")
    birth_year_challenge: Optional[int] = Field(default=None, ge=1900, le=2026, description="Registered birth year for secondary factor verification")


class PatientRecoveryResponse(BaseModel):
    found: bool
    requires_challenge: bool = False
    challenge_type: Optional[str] = None
    permanent_patient_id: Optional[str] = None
    full_name: Optional[str] = None
    card_status: Optional[str] = None
    message: str


class QRResolveRequest(BaseModel):
    pid: str = Field(min_length=10, max_length=64, description="Opaque Permanent Patient ID from QR payload")


class QRResolveResponse(BaseModel):
    valid: bool
    permanent_patient_id: Optional[str] = None
    patient_name: Optional[str] = None
    card_status: Optional[str] = None
    consent_required: bool = True
    message: str
