"""Import every model so that Base.metadata is complete for Alembic and tests."""
from app.models.audit import AuditEvent
from app.models.auth import RefreshToken
from app.models.emissions import ActivityRecord, Calculation, CalculationLineage, EmissionFactor
from app.models.ingestion import DataSource, FieldMapping, IngestionJob
from app.models.master_data import Material, Supplier, SupplierEvidence
from app.models.organization import ReportingEntity, ReportingPeriod
from app.models.reporting import Disclosure
from app.models.tenant import Tenant
from app.models.user import Permission, Role, RolePermission, User, UserRole
from app.models.workflow import Approval, ExceptionRecord, Notification, Restatement

__all__ = [
    "ActivityRecord",
    "Approval",
    "AuditEvent",
    "Calculation",
    "CalculationLineage",
    "DataSource",
    "Disclosure",
    "EmissionFactor",
    "ExceptionRecord",
    "FieldMapping",
    "IngestionJob",
    "Material",
    "Notification",
    "Permission",
    "RefreshToken",
    "ReportingEntity",
    "ReportingPeriod",
    "Restatement",
    "Role",
    "RolePermission",
    "Supplier",
    "SupplierEvidence",
    "Tenant",
    "User",
    "UserRole",
]
