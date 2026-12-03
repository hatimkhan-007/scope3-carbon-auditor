import uuid
from typing import Any

from sqlalchemy import BigInteger, ForeignKey, Index, Integer, String, Text, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.enums import ConnectionType, DataSourceType, IngestionStatus
from app.models.mixins import (
    TenantOwnedMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
    enum_column,
)


class DataSource(UUIDPrimaryKeyMixin, TenantOwnedMixin, TimestampMixin, Base):
    """A registered source of activity data. Only file uploads are processed today;
    registered API sources hold metadata and have no live connector."""

    __tablename__ = "data_sources"
    __table_args__ = (UniqueConstraint("tenant_id", "name", name="uq_data_sources_tenant_name"),)

    name: Mapped[str] = mapped_column(String(150), nullable=False)
    source_type: Mapped[DataSourceType] = mapped_column(
        enum_column(DataSourceType, "data_source_type"), nullable=False
    )
    connection_type: Mapped[ConnectionType] = mapped_column(
        enum_column(ConnectionType, "connection_type"), default=ConnectionType.FILE_UPLOAD, nullable=False
    )
    description: Mapped[str | None] = mapped_column(Text)
    config: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)


class IngestionJob(UUIDPrimaryKeyMixin, TenantOwnedMixin, TimestampMixin, Base):
    __tablename__ = "ingestion_jobs"

    data_source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data_sources.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    reporting_period_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("reporting_periods.id", ondelete="SET NULL"), index=True
    )
    uploaded_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_type: Mapped[str] = mapped_column(String(10), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    checksum_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[IngestionStatus] = mapped_column(
        enum_column(IngestionStatus, "ingestion_status"),
        default=IngestionStatus.UPLOADED,
        nullable=False,
        index=True,
    )
    default_category: Mapped[int | None] = mapped_column(Integer)
    total_records: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    valid_records: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    rejected_records: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duplicate_records: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    report: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    error_message: Mapped[str | None] = mapped_column(Text)


class FieldMapping(UUIDPrimaryKeyMixin, TenantOwnedMixin, TimestampMixin, Base):
    """Maps a source column to a canonical field. A row with ingestion_job_id NULL is a reusable
    template for the data source; a row with a job id is the mapping actually applied to that job."""

    __tablename__ = "field_mappings"
    __table_args__ = (
        Index(
            "uq_field_mappings_source_template",
            "data_source_id",
            "source_field",
            unique=True,
            postgresql_where=text("ingestion_job_id IS NULL"),
        ),
        Index(
            "uq_field_mappings_job_field",
            "ingestion_job_id",
            "source_field",
            unique=True,
            postgresql_where=text("ingestion_job_id IS NOT NULL"),
        ),
    )

    data_source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data_sources.id", ondelete="CASCADE"), nullable=False, index=True
    )
    ingestion_job_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ingestion_jobs.id", ondelete="CASCADE"), index=True
    )
    source_field: Mapped[str] = mapped_column(String(120), nullable=False)
    canonical_field: Mapped[str] = mapped_column(String(80), nullable=False)
    transformation: Mapped[str | None] = mapped_column(String(80))
