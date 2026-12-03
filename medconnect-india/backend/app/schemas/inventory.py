import uuid
from datetime import date, datetime
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict


class ReagentLotResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    reagent_item_id: uuid.UUID
    lot_number: str
    expiry_date: date
    quantity_received: float
    quantity_remaining: float
    is_active: bool


class ReagentItemCreate(BaseModel):
    catalog_number: str = Field(min_length=2, max_length=64)
    name: str = Field(min_length=2, max_length=255)
    department: str = Field(min_length=2, max_length=64)
    unit: str = Field(min_length=1, max_length=32)
    minimum_threshold: float = Field(default=10.0, ge=0.0)


class ReagentItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    catalog_number: str
    name: str
    department: str
    unit: str
    minimum_threshold: float
    current_stock: float
    is_low_stock: bool = False
    lots: List[ReagentLotResponse] = []


class ReagentLotAdd(BaseModel):
    lot_number: str = Field(min_length=2, max_length=64)
    expiry_date: date
    quantity_received: float = Field(gt=0.0)


class ReagentConsumeRequest(BaseModel):
    reagent_item_id: uuid.UUID
    lot_id: uuid.UUID
    quantity_used: float = Field(gt=0.0)
