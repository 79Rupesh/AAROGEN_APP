import uuid
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict


class QCLotCreate(BaseModel):
    analyzer_serial: str = Field(min_length=2, max_length=64)
    parameter_code: str = Field(min_length=2, max_length=32)
    control_level: str = Field(pattern="^(LOW|NORMAL|HIGH)$")
    lot_number: str = Field(min_length=2, max_length=64)
    target_mean: float = Field(gt=0.0)
    target_sd: float = Field(gt=0.0)
    unit: str = Field(min_length=1, max_length=32)


class QCLotResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    analyzer_serial: str
    parameter_code: str
    control_level: str
    lot_number: str
    target_mean: float
    target_sd: float
    unit: str
    is_active: bool
    created_at: datetime


class QCRunCreate(BaseModel):
    qc_lot_id: uuid.UUID
    observed_value: float = Field(gt=0.0)
    operator_notes: Optional[str] = None


class QCRunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    qc_lot_id: uuid.UUID
    observed_value: float
    z_score: float
    status: str
    violated_rules: str
    operator_notes: Optional[str]
    run_timestamp: datetime
