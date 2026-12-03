import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.enums import DisclosureFramework, ExportFormat
from app.models.mixins import TenantOwnedMixin, UUIDPrimaryKeyMixin, enum_column


class Disclosure(UUIDPrimaryKeyMixin, TenantOwnedMixin, Base):
    """A system-generated reporting output. These are working outputs, not legally
    validated disclosures; is_legally_validated stays false unless an external review
    is recorded by an authorized user."""

    __tablename__ = "disclosures"

    reporting_period_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("reporting_periods.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    framework: Mapped[DisclosureFramework] = mapped_column(
        enum_column(DisclosureFramework, "disclosure_framework"), nullable=False
    )
    report_type: Mapped[str] = mapped_column(String(80), nullable=False)
    export_format: Mapped[ExportFormat] = mapped_column(enum_column(ExportFormat, "export_format"), nullable=False)
    storage_key: Mapped[str | None] = mapped_column(String(500))
    checksum_sha256: Mapped[str | None] = mapped_column(String(64))
    size_bytes: Mapped[int | None] = mapped_column(BigInteger)
    content_summary: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    is_legally_validated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    disclaimer: Mapped[str | None] = mapped_column(Text)
    generated_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
