import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.enums import (
    ApprovalStatus,
    CalculationStatus,
    ConsolidationApproach,
    PeriodStatus,
)
from app.models.mixins import (
    TenantOwnedMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
    enum_column,
)


class ReportingEntity(UUIDPrimaryKeyMixin, TenantOwnedMixin, TimestampMixin, Base):
    """A legal entity or group within a tenant."""

    __tablename__ = "reporting_entities"
    __table_args__ = (UniqueConstraint("tenant_id", "name", name="uq_reporting_entities_tenant_name"),)

    name: Mapped[str] = mapped_column(String(150), nullable=False)
    legal_name: Mapped[str | None] = mapped_column(String(255))
    country_code: Mapped[str | None] = mapped_column(String(2))
    parent_entity_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("reporting_entities.id", ondelete="SET NULL")
    )
    consolidation_approach: Mapped[ConsolidationApproach] = mapped_column(
        enum_column(ConsolidationApproach, "consolidation_approach"),
        default=ConsolidationApproach.OPERATIONAL_CONTROL,
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)


class ReportingPeriod(UUIDPrimaryKeyMixin, TenantOwnedMixin, TimestampMixin, Base):
    """A fiscal reporting period. Lifecycle: draft, data collection, calculated,
    pending review, approved, locked."""

    __tablename__ = "reporting_periods"
    __table_args__ = (
        UniqueConstraint("tenant_id", "entity_id", "fiscal_year", name="uq_reporting_periods_entity_year"),
        CheckConstraint("end_date > start_date", name="end_after_start"),
    )

    entity_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("reporting_entities.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    fiscal_year: Mapped[int] = mapped_column(Integer, nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    consolidation_approach: Mapped[ConsolidationApproach] = mapped_column(
        enum_column(ConsolidationApproach, "period_consolidation_approach"), nullable=False
    )
    status: Mapped[PeriodStatus] = mapped_column(
        enum_column(PeriodStatus, "period_status"), default=PeriodStatus.DRAFT, nullable=False, index=True
    )
    calculation_status: Mapped[CalculationStatus] = mapped_column(
        enum_column(CalculationStatus, "period_calculation_status"),
        default=CalculationStatus.NOT_STARTED,
        nullable=False,
    )
    approval_status: Mapped[ApprovalStatus] = mapped_column(
        enum_column(ApprovalStatus, "period_approval_status"),
        default=ApprovalStatus.NOT_REQUESTED,
        nullable=False,
    )
    # Populated when the period is locked.
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    locked_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    engine_version: Mapped[str | None] = mapped_column(String(40))
    factor_versions: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    inventory_snapshot: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    excluded_categories: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
