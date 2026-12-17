import uuid
from datetime import date, datetime
from typing import Annotated, Optional, Dict, Any, List, Literal
from pydantic import AfterValidator, BaseModel, Field, ConfigDict, EmailStr, field_validator, model_validator


def valid_birth_year(year: int) -> int:
    if year > date.today().year:
        raise ValueError("Birth year cannot be in the future.")
    return year


def valid_birth_date(value: date) -> date:
    if value > date.today():
        raise ValueError("Birth date cannot be in the future.")
    return value


BirthYear = Annotated[int, Field(ge=1900), AfterValidator(valid_birth_year)]


class PatientCreate(BaseModel):
    dob: Optional[Annotated[date, AfterValidator(valid_birth_date)]] = None
    permanent_patient_id: Optional[str] = Field(default=None, max_length=64, description="14-digit Health ID or printed legacy card ID")
    full_name: str = Field(min_length=2, max_length=255)
    phone_number: Optional[str] = Field(default=None, max_length=32)
    birth_year: Optional[BirthYear] = Field(default=None)
    gender: Optional[str] = Field(default=None, max_length=16)
    blood_group: Optional[str] = Field(default=None, max_length=8)
    address: Optional[str] = None


class PatientProfile(BaseModel):
    dob: date | None = None
    gender: Literal["FEMALE", "MALE", "OTHER"] | None = None
    address: str = Field(default="", max_length=500)
    emergency_contact: str = Field(default="", pattern=r"^(?:\+?[0-9]{10,15})?$")

    @field_validator("dob")
    @classmethod
    def validate_birth_date(cls, value):
        if value and value > date.today():
            raise ValueError("Date of birth must be today or earlier")
        return value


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
    create_only: bool = False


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
    report_version: int | None = None
    signer_key_status: str | None = None
    issuance: dict | None = None
    tenant_id: uuid.UUID | None = None
    order_id: uuid.UUID | None = None
    lifecycle: str | None = None


class DemoReportGenerateRequest(BaseModel):
    patient_x25519_public_b64: Optional[str] = None
    test_title: Optional[str] = "Complete Blood Count (CBC) with Differential"


# ----------------- PHASE 5: PATIENT IDENTITY, OTP & DIGITAL CARD SCHEMAS -----------------

OTPPurpose = Literal["REGISTRATION", "ID_RECOVERY", "PHONE_CHANGE", "CONSENT"]


class OTPRequestSchema(BaseModel):
    phone_number: str = Field(min_length=10, max_length=20, description="10-digit Indian or E.164 mobile number")
    purpose: OTPPurpose = "REGISTRATION"


class OTPRequestResponse(BaseModel):
    success: Literal[True] = True
    message: str
    resend_after_seconds: int


class OTPVerifySchema(BaseModel):
    phone_number: str = Field(min_length=10, max_length=20)
    otp_code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")
    purpose: OTPPurpose = "REGISTRATION"


class PatientSelfRegister(BaseModel):
    full_name: str = Field(min_length=2, max_length=255)
    phone_number: str = Field(min_length=10, max_length=20)
    otp_code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")
    email: Optional[EmailStr] = None
    password: Optional[str] = Field(default=None, min_length=8, max_length=128)

    @model_validator(mode="after")
    def validate_login_pair(self):
        if bool(self.email) != bool(self.password):
            raise ValueError("Provide both email and password to create a portal login")
        return self
    blood_group: Optional[str] = None
    birth_year: Optional[BirthYear] = Field(default=None)
    gender: Optional[str] = None


class PatientCardResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    permanent_patient_id: str = Field(pattern=r"^[0-9]{14}$", description="Permanent AAROGEN Health ID, including leading zeroes")
    full_name: str
    card_status: str
    card_issued_at: Optional[datetime] = None
    qr_payload: Dict[str, Any]
    disclaimer: str = "This card identifies the MedConnect patient account and does not independently authorize medical data access."


class PatientRecoveryRequest(BaseModel):
    phone_number: str = Field(min_length=10, max_length=20)
    otp_code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")
    legal_name_challenge: Optional[str] = Field(default=None, description="Registered legal name for recycled SIM ownership verification")
    birth_year_challenge: Optional[BirthYear] = Field(default=None, description="Registered birth year for secondary factor verification")


class PatientRecoveryResponse(BaseModel):
    found: bool
    requires_challenge: bool = False
    challenge_type: Optional[str] = None
    permanent_patient_id: Optional[str] = Field(default=None, pattern=r"^[0-9]{14}$")
    full_name: Optional[str] = None
    card_status: Optional[str] = None
    message: str


class QRResolveRequest(BaseModel):
    pid: str = Field(min_length=10, max_length=64, description="14-digit Health ID or printed legacy card ID from the QR payload")


class QRResolveResponse(BaseModel):
    valid: bool
    permanent_patient_id: Optional[str] = Field(default=None, pattern=r"^[0-9]{14}$")
    patient_name: Optional[str] = None
    card_status: Optional[str] = None
    consent_required: bool = True
    message: str
