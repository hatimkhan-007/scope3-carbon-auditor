import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.enums import (
    ActivityStatus,
    CalculationMethod,
    CalculationResultStatus,
    DataQualityTier,
    FactorApprovalStatus,
    FactorType,
)
from app.models.mixins import (
    TenantOwnedMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
    enum_column,
)


class EmissionFactor(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A versioned emission factor.

    tenant_id is NULL for the shared reference library and set for tenant-owned or
    supplier-specific factors. A factor is never edited once approved; a new version
    is created and the old one is marked superseded.
    """

    __tablename__ = "emission_factors"
    __table_args__ = (
        CheckConstraint("valid_to IS NULL OR valid_to >= valid_from", name="valid_range"),
        Index(
            "uq_emission_factors_tenant_code_version",
            "tenant_id",
            "factor_code",
            "version",
            unique=True,
            postgresql_where=text("tenant_id IS NOT NULL"),
        ),
        Index(
            "uq_emission_factors_global_code_version",
            "factor_code",
            "version",
            unique=True,
            postgresql_where=text("tenant_id IS NULL"),
        ),
        Index("ix_emission_factors_lookup", "factor_type", "scope3_category", "activity_unit"),
    )

    tenant_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="RESTRICT"), index=True
    )
    factor_code: Mapped[str] = mapped_column(String(120), nullable=False)
    version: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    factor_type: Mapped[FactorType] = mapped_column(enum_column(FactorType, "factor_type"), nullable=False)
    scope3_category: Mapped[int | None] = mapped_column(Integer)
    activity_unit: Mapped[str] = mapped_column(String(40), nullable=False)
    co2e_per_unit: Mapped[Decimal] = mapped_column(Numeric(24, 10), nullable=False)
    factor_unit: Mapped[str] = mapped_column(String(60), nullable=False)  # e.g. kgCO2e/kg
    co2_per_unit: Mapped[Decimal | None] = mapped_column(Numeric(24, 10))
    ch4_per_unit: Mapped[Decimal | None] = mapped_column(Numeric(24, 10))
    n2o_per_unit: Mapped[Decimal | None] = mapped_column(Numeric(24, 10))
    geography: Mapped[str | None] = mapped_column(String(10))  # ISO country code, region or GLOBAL
    valid_from: Mapped[date] = mapped_column(Date, nullable=False)
    valid_to: Mapped[date | None] = mapped_column(Date)
    publisher: Mapped[str | None] = mapped_column(String(255))
    dataset_name: Mapped[str | None] = mapped_column(String(255))
    publication_date: Mapped[date | None] = mapped_column(Date)
    source_reference: Mapped[str | None] = mapped_column(Text)
    data_quality_tier: Mapped[DataQualityTier] = mapped_column(
        enum_column(DataQualityTier, "factor_data_quality_tier"), nullable=False
    )
    uncertainty_pct: Mapped[Decimal | None] = mapped_column(Numeric(7, 2))
    supplier_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("suppliers.id", ondelete="RESTRICT"), index=True
    )
    material_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("materials.id", ondelete="RESTRICT"), index=True
    )
    approval_status: Mapped[FactorApprovalStatus] = mapped_column(
        enum_column(FactorApprovalStatus, "factor_approval_status"),
        default=FactorApprovalStatus.DRAFT,
        nullable=False,
        index=True,
    )
    approved_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    supersedes_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("emission_factors.id", ondelete="SET NULL")
    )
    # Development seed factors are flagged so they can never be mistaken for verified data.
    is_illustrative: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class ActivityRecord(UUIDPrimaryKeyMixin, TenantOwnedMixin, TimestampMixin, Base):
    """Normalized activity data. Original source values are preserved for traceability."""

    __tablename__ = "activity_records"
    __table_args__ = (
        UniqueConstraint("tenant_id", "dedupe_key", name="uq_activity_records_tenant_dedupe"),
        CheckConstraint("scope3_category BETWEEN 1 AND 15", name="category_range"),
    )

    reporting_period_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("reporting_periods.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    ingestion_job_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ingestion_jobs.id", ondelete="SET NULL"), index=True
    )
    data_source_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data_sources.id", ondelete="SET NULL")
    )
    supplier_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("suppliers.id", ondelete="RESTRICT"), index=True
    )
    material_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("materials.id", ondelete="RESTRICT"), index=True
    )
    source_system: Mapped[str | None] = mapped_column(String(80))
    source_record_id: Mapped[str] = mapped_column(String(120), nullable=False)
    dedupe_key: Mapped[str] = mapped_column(String(128), nullable=False)
    scope3_category: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    activity_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text)
    quantity: Mapped[Decimal | None] = mapped_column(Numeric(24, 6))
    activity_unit: Mapped[str | None] = mapped_column(String(40))
    spend_amount: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    currency: Mapped[str | None] = mapped_column(String(3))
    distance_km: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    geography: Mapped[str | None] = mapped_column(String(10))
    calculation_method: Mapped[CalculationMethod | None] = mapped_column(
        enum_column(CalculationMethod, "activity_calculation_method")
    )
    emission_factor_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("emission_factors.id", ondelete="RESTRICT"), index=True
    )
    emissions_tco2e: Mapped[Decimal | None] = mapped_column(Numeric(24, 8))
    data_quality_tier: Mapped[DataQualityTier | None] = mapped_column(
        enum_column(DataQualityTier, "activity_data_quality_tier")
    )
    status: Mapped[ActivityStatus] = mapped_column(
        enum_column(ActivityStatus, "activity_status"), default=ActivityStatus.PENDING, nullable=False, index=True
    )
    source_values: Mapped[dict[str, Any] | None] = mapped_column(JSONB)


class Calculation(UUIDPrimaryKeyMixin, TenantOwnedMixin, TimestampMixin, Base):
    """One calculation result for one activity record. Recalculation creates a new version
    and marks the previous one superseded, so history is never overwritten."""

    __tablename__ = "calculations"
    __table_args__ = (
        UniqueConstraint("activity_record_id", "version", name="uq_calculations_record_version"),
        Index(
            "uq_calculations_one_current",
            "activity_record_id",
            unique=True,
            postgresql_where=text("is_current"),
        ),
    )

    reporting_period_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("reporting_periods.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    activity_record_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("activity_records.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_current: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    method: Mapped[CalculationMethod] = mapped_column(
        enum_column(CalculationMethod, "calculation_method"), nullable=False
    )
    input_quantity: Mapped[Decimal | None] = mapped_column(Numeric(24, 6))
    input_unit: Mapped[str | None] = mapped_column(String(40))
    conversion_applied: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    emission_factor_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("emission_factors.id", ondelete="RESTRICT"), index=True
    )
    factor_version: Mapped[str | None] = mapped_column(String(40))
    factor_source: Mapped[str | None] = mapped_column(Text)
    selection_rationale: Mapped[str | None] = mapped_column(Text)
    emissions_kgco2e: Mapped[Decimal | None] = mapped_column(Numeric(28, 6))
    emissions_tco2e: Mapped[Decimal | None] = mapped_column(Numeric(24, 8))
    data_quality_tier: Mapped[DataQualityTier | None] = mapped_column(
        enum_column(DataQualityTier, "calculation_data_quality_tier")
    )
    status: Mapped[CalculationResultStatus] = mapped_column(
        enum_column(CalculationResultStatus, "calculation_result_status"),
        default=CalculationResultStatus.CALCULATED,
        nullable=False,
        index=True,
    )
    error_message: Mapped[str | None] = mapped_column(Text)
    engine_version: Mapped[str] = mapped_column(String(40), nullable=False)
    calculated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    calculated_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )


class CalculationLineage(UUIDPrimaryKeyMixin, TenantOwnedMixin, Base):
    """Ordered steps that explain exactly how a calculation result was produced."""

    __tablename__ = "calculation_lineage"
    __table_args__ = (UniqueConstraint("calculation_id", "step_order", name="uq_lineage_calculation_step"),)

    calculation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("calculations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    step_order: Mapped[int] = mapped_column(Integer, nullable=False)
    step_type: Mapped[str] = mapped_column(String(60), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    input_values: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    output_values: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
