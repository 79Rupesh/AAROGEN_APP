import uuid
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, ConfigDict


class ResourceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    resource_type: str = Field(min_length=2, max_length=64)
    data: Optional[Dict[str, Any]] = None


class ResourceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    laboratory_id: uuid.UUID
    name: str
    resource_type: str
    data: Optional[Dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime
