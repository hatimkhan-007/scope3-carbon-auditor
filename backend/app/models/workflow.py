import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.enums import (
    ApprovalType,
    ExceptionStatus,
    ExceptionType,
    RestatementStatus,
    ReviewStatus,
    Severity,
)
from app.models.mixins import (
    TenantOwnedMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
    enum_column,
)


class ExceptionRecord(UUIDPrimaryKeyMixin, TenantOwnedMixin, TimestampMixin, Base):
    """A validation, mapping or calculation problem. Rejected records are stored here with
    their original values, never silently discarded."""

    __tablename__ = "exceptions"

    reporting_period_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("reporting_periods.id", ondelete="SET NULL"), index=True
    )
    ingestion_job_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ingestion_jobs.id", ondelete="SET NULL"), index=True
    )
    activity_record_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("activity_records.id", ondelete="SET NULL"), index=True
    )
    exception_type: Mapped[ExceptionType] = mapped_column(
        enum_column(ExceptionType, "exception_type"), nullable=False, index=True
    )
    severity: Mapped[Severity] = mapped_column(enum_column(Severity, "exception_severity"), nullable=False)
    status: Mapped[ExceptionStatus] = mapped_column(
        enum_column(ExceptionStatus, "exception_status"), default=ExceptionStatus.OPEN, nullable=False, index=True
    )
    is_material: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    record_reference: Mapped[str | None] = mapped_column(String(255))
    source_row_number: Mapped[int | None] = mapped_column(Integer)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    source_values: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    assigned_to: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    resolution_notes: Mapped[str | None] = mapped_column(Text)
    resolved_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Approval(UUIDPrimaryKeyMixin, TenantOwnedMixin, Base):
    """One review request and its decision. Rows are kept as the approval history."""

    __tablename__ = "approvals"
    __table_args__ = (
        CheckConstraint(
            "status = 'pending' OR (reviewed_by IS NOT NULL AND reviewed_at IS NOT NULL)",
            name="decision_has_reviewer",
        ),
    )

    reporting_period_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("reporting_periods.id", ondelete="RESTRICT"), index=True
    )
    approval_type: Mapped[ApprovalType] = mapped_column(
        enum_column(ApprovalType, "approval_type"), nullable=False
    )
    entity_type: Mapped[str] = mapped_column(String(60), nullable=False)
    entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    status: Mapped[ReviewStatus] = mapped_column(
        enum_column(ReviewStatus, "approval_review_status"), default=ReviewStatus.PENDING, nullable=False, index=True
    )
    requested_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    requested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    comments: Mapped[str | None] = mapped_column(Text)


class Restatement(UUIDPrimaryKeyMixin, TenantOwnedMixin, TimestampMixin, Base):
    """A versioned correction to a locked period. Locked data is never overwritten."""

    __tablename__ = "restatements"
    __table_args__ = (
        UniqueConstraint("reporting_period_id", "restatement_number", name="uq_restatements_period_number"),
    )

    reporting_period_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("reporting_periods.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    restatement_number: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[RestatementStatus] = mapped_column(
        enum_column(RestatementStatus, "restatement_status"),
        default=RestatementStatus.DRAFT,
        nullable=False,
        index=True,
    )
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    previous_snapshot: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    new_snapshot: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    delta_tco2e: Mapped[Decimal | None] = mapped_column(Numeric(24, 8))
    requested_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    approved_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Notification(UUIDPrimaryKeyMixin, TenantOwnedMixin, Base):
    __tablename__ = "notifications"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str | None] = mapped_column(Text)
    severity: Mapped[Severity] = mapped_column(
        enum_column(Severity, "notification_severity"), default=Severity.LOW, nullable=False
    )
    entity_type: Mapped[str | None] = mapped_column(String(60))
    entity_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
