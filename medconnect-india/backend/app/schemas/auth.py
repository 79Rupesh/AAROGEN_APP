import uuid
from datetime import datetime
from typing import Literal, Optional, List
from pydantic import BaseModel, EmailStr, Field, ConfigDict, field_validator
from app.core.public_keys import public_vault_key


AccountType = Literal["PATIENT", "DOCTOR", "STAFF"]


class RegisterRequest(BaseModel):
    account_type: AccountType = "PATIENT"
    email: EmailStr
    password: str = Field(min_length=8, max_length=128, description="Minimum 8 characters password")
    full_name: str = Field(min_length=2, max_length=255)
    phone_number: Optional[str] = Field(default=None, max_length=32)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    active_laboratory_id: Optional[uuid.UUID] = Field(default=None, description="Optional target laboratory context")


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"  # noqa: S105  # Standard OAuth2 token_type constant
    expires_in_seconds: int = 900  # 15 minutes
    refresh_token: str
    active_laboratory_id: Optional[uuid.UUID] = None


class CookieSessionResponse(BaseModel):
    authenticated: Literal[True] = True


class RefreshTokenRequest(BaseModel):
    refresh_token: Optional[str] = None


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    token: str = Field(min_length=1, max_length=256)
    new_password: str = Field(min_length=8, max_length=128)


class UserMembershipSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    laboratory_id: uuid.UUID
    laboratory_name: str
    laboratory_code: str
    role: str
    is_active: bool


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    full_name: str
    phone_number: Optional[str] = None
    is_active: bool
    is_platform_admin: bool
    is_doctor: bool = False
    is_doctor_verified: bool = False
    is_phone_verified: bool = False
    global_patient_id: Optional[uuid.UUID] = None
    created_at: datetime
    account_type: AccountType = "PATIENT"
    demo_reports_enabled: bool = False
    patient_public_key: Optional[str] = None
    doctor_public_key: Optional[str] = None
    memberships: List[UserMembershipSummary] = Field(default_factory=list)

    @field_validator("patient_public_key", "doctor_public_key")
    @classmethod
    def public_vault_key(cls, value: Optional[str]) -> Optional[str]:
        return public_vault_key(value, preserve_encoding=True)
