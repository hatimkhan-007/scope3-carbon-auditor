import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import ApprovalStatus, CalculationStatus, ConsolidationApproach, PeriodStatus


class PeriodCreate(BaseModel):
    entity_id: uuid.UUID
    name: str | None = Field(default=None, min_length=2, max_length=150)
    fiscal_year: int = Field(ge=2000, le=2100)
    start_date: date
    end_date: date
    consolidation_approach: ConsolidationApproach | None = None

    @model_validator(mode="after")
    def check_dates(self) -> "PeriodCreate":
        if self.end_date <= self.start_date:
            raise ValueError("end_date must be after start_date")
        return self


class PeriodUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    start_date: date | None = None
    end_date: date | None = None
    consolidation_approach: ConsolidationApproach | None = None


class PeriodTransition(BaseModel):
    target_status: PeriodStatus
    comment: str | None = Field(default=None, max_length=1000)


class PeriodRead(BaseModel):
    id: uuid.UUID
    entity_id: uuid.UUID
    name: str
    fiscal_year: int
    start_date: date
    end_date: date
    consolidation_approach: ConsolidationApproach
    status: PeriodStatus
    calculation_status: CalculationStatus
    approval_status: ApprovalStatus
    locked_at: datetime | None
    locked_by: uuid.UUID | None
    engine_version: str | None
    allowed_next_statuses: list[PeriodStatus] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
