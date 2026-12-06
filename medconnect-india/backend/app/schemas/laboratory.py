import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, EmailStr, ConfigDict
from app.models.laboratory import LaboratoryRole


class LaboratoryCreate(BaseModel):
    owner_email: Optional[EmailStr] = None
    name: str = Field(min_length=2, max_length=255)
    code: str = Field(min_length=2, max_length=64, description="Unique lab code, e.g. LAB-DEL-01")
    license_number: str = Field(min_length=2, max_length=128)


class LaboratoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    code: str
    license_number: str
    is_active: bool
    created_at: datetime


class LaboratoryMemberAdd(BaseModel):
    email: EmailStr
    role: LaboratoryRole = LaboratoryRole.TECHNICIAN


class LaboratoryMemberUpdate(BaseModel):
    role: Optional[LaboratoryRole] = None
    is_active: Optional[bool] = None


class LaboratoryMemberResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    laboratory_id: uuid.UUID
    user_id: uuid.UUID
    user_email: str
    user_full_name: str
    role: LaboratoryRole
    is_active: bool
    created_at: datetime
