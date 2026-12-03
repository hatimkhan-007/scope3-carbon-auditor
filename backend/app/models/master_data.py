import uuid
from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.enums import SupplierSubmissionStatus
from app.models.mixins import (
    TenantOwnedMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
    enum_column,
)


class Supplier(UUIDPrimaryKeyMixin, TenantOwnedMixin, TimestampMixin, Base):
    __tablename__ = "suppliers"
    __table_args__ = (UniqueConstraint("tenant_id", "code", name="uq_suppliers_tenant_code"),)

    code: Mapped[str] = mapped_column(String(80), nullable=False)  # source-system supplier id, e.g. LIFNR
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    country_code: Mapped[str | None] = mapped_column(String(2))
    industry: Mapped[str | None] = mapped_column(String(120))
    contact_name: Mapped[str | None] = mapped_column(String(150))
    contact_email: Mapped[str | None] = mapped_column(String(255))
    submission_status: Mapped[SupplierSubmissionStatus] = mapped_column(
        enum_column(SupplierSubmissionStatus, "supplier_submission_status"),
        default=SupplierSubmissionStatus.NOT_REQUESTED,
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Material(UUIDPrimaryKeyMixin, TenantOwnedMixin, TimestampMixin, Base):
    __tablename__ = "materials"
    __table_args__ = (UniqueConstraint("tenant_id", "code", name="uq_materials_tenant_code"),)

    code: Mapped[str] = mapped_column(String(80), nullable=False)  # source-system material id, e.g. MATNR
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    material_group: Mapped[str | None] = mapped_column(String(120))
    default_unit: Mapped[str | None] = mapped_column(String(20))


class SupplierEvidence(UUIDPrimaryKeyMixin, TenantOwnedMixin, Base):
    """Evidence documents attached to a supplier. Files live in the storage abstraction."""

    __tablename__ = "supplier_evidence"

    supplier_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("suppliers.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    reporting_period_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("reporting_periods.id", ondelete="SET NULL"), index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    document_type: Mapped[str] = mapped_column(String(60), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str | None] = mapped_column(String(120))
    storage_key: Mapped[str] = mapped_column(String(500), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    checksum_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    uploaded_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
