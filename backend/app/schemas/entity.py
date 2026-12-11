import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import ConsolidationApproach


class EntityCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    legal_name: str | None = Field(default=None, max_length=255)
    country_code: str | None = Field(default=None, pattern=r"^[A-Z]{2}$")
    parent_entity_id: uuid.UUID | None = None
    consolidation_approach: ConsolidationApproach = ConsolidationApproach.OPERATIONAL_CONTROL


class EntityUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    legal_name: str | None = Field(default=None, max_length=255)
    country_code: str | None = Field(default=None, pattern=r"^[A-Z]{2}$")
    consolidation_approach: ConsolidationApproach | None = None
    is_active: bool | None = None


class EntityRead(BaseModel):
    id: uuid.UUID
    name: str
    legal_name: str | None
    country_code: str | None
    parent_entity_id: uuid.UUID | None
    consolidation_approach: ConsolidationApproach
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
