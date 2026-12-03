"""Enumerations shared by models, schemas and services.

Enums are persisted as VARCHAR with a CHECK constraint rather than native PostgreSQL
enum types, so adding a value is a simple constraint change in a migration.
"""
from enum import Enum


class ConsolidationApproach(str, Enum):
    OPERATIONAL_CONTROL = "operational_control"
    FINANCIAL_CONTROL = "financial_control"
    EQUITY_SHARE = "equity_share"


class PeriodStatus(str, Enum):
    DRAFT = "draft"
    DATA_COLLECTION = "data_collection"
    CALCULATED = "calculated"
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    LOCKED = "locked"


class CalculationStatus(str, Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    COMPLETED_WITH_ERRORS = "completed_with_errors"
    FAILED = "failed"


class ApprovalStatus(str, Enum):
    NOT_REQUESTED = "not_requested"
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class SupplierSubmissionStatus(str, Enum):
    NOT_REQUESTED = "not_requested"
    REQUESTED = "requested"
    SUBMITTED = "submitted"
    OVERDUE = "overdue"


class DataSourceType(str, Enum):
    ERP = "erp"
    PROCUREMENT = "procurement"
    INVOICE = "invoice"
    SUPPLIER_MASTER = "supplier_master"
    MATERIAL_MASTER = "material_master"
    LOGISTICS = "logistics"
    BUSINESS_TRAVEL = "business_travel"
    HR = "hr"
    OTHER = "other"


class ConnectionType(str, Enum):
    FILE_UPLOAD = "file_upload"
    REGISTERED_API = "registered_api"  # metadata only; no live connector is implemented


class IngestionStatus(str, Enum):
    UPLOADED = "uploaded"
    PREVIEW_READY = "preview_ready"
    MAPPED = "mapped"
    PROCESSING = "processing"
    COMPLETED = "completed"
    COMPLETED_WITH_ERRORS = "completed_with_errors"
    FAILED = "failed"


class CalculationMethod(str, Enum):
    ACTIVITY_BASED = "activity_based"
    SPEND_BASED = "spend_based"
    DISTANCE_BASED = "distance_based"
    SUPPLIER_SPECIFIC = "supplier_specific"
    HYBRID = "hybrid"


class DataQualityTier(str, Enum):
    A = "A"  # Supplier-specific primary data
    B = "B"  # Primary activity data with secondary factor
    C = "C"  # Industry-average data
    D = "D"  # Proxy data (for example revenue-based)
    E = "E"  # Placeholder or extrapolated data


class ActivityStatus(str, Enum):
    PENDING = "pending"
    VALIDATED = "validated"
    CALCULATED = "calculated"
    EXCEPTION = "exception"
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    REJECTED = "rejected"


class FactorType(str, Enum):
    """Factor selection priority, highest first. See the selection engine."""

    SUPPLIER_SPECIFIC = "supplier_specific"
    PRODUCT_SPECIFIC = "product_specific"
    MATERIAL_SPECIFIC = "material_specific"
    ACTIVITY_SPECIFIC = "activity_specific"
    INDUSTRY_AVERAGE_GEO = "industry_average_geo"
    INDUSTRY_AVERAGE_GLOBAL = "industry_average_global"
    SPEND_PROXY = "spend_proxy"


class FactorApprovalStatus(str, Enum):
    DRAFT = "draft"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    REJECTED = "rejected"
    SUPERSEDED = "superseded"


class CalculationResultStatus(str, Enum):
    CALCULATED = "calculated"
    FAILED = "failed"
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    SUPERSEDED = "superseded"


class ExceptionType(str, Enum):
    MISSING_EMISSION_FACTOR = "missing_emission_factor"
    INVALID_UNIT = "invalid_unit"
    MISSING_SUPPLIER_MAPPING = "missing_supplier_mapping"
    DUPLICATE_TRANSACTION = "duplicate_transaction"
    INVALID_CURRENCY = "invalid_currency"
    MISSING_ACTIVITY_QUANTITY = "missing_activity_quantity"
    INVALID_REPORTING_DATE = "invalid_reporting_date"
    MISSING_REQUIRED_FIELDS = "missing_required_fields"
    UNUSUAL_EMISSIONS_VALUE = "unusual_emissions_value"
    INVALID_CATEGORY_MAPPING = "invalid_category_mapping"


class Severity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ExceptionStatus(str, Enum):
    OPEN = "open"
    IN_REVIEW = "in_review"
    RESOLVED = "resolved"
    DISMISSED = "dismissed"
    REPROCESSED = "reprocessed"


class ApprovalType(str, Enum):
    CALCULATION = "calculation"
    REPORTING_PERIOD = "reporting_period"
    EMISSION_FACTOR = "emission_factor"
    RESTATEMENT = "restatement"


class ReviewStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class RestatementStatus(str, Enum):
    DRAFT = "draft"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    PUBLISHED = "published"


class DisclosureFramework(str, Enum):
    GENERAL = "general"
    CSRD = "csrd"
    SB253 = "sb253"


class ExportFormat(str, Enum):
    CSV = "csv"
    XLSX = "xlsx"
    PDF = "pdf"
    JSON = "json"


class SystemRole(str, Enum):
    """Documented platform roles. Seeded per tenant as system roles."""

    VIEWER = "viewer"
    ANALYST = "analyst"
    SUPPLIER = "supplier"
    SUSTAINABILITY_LEAD = "sustainability_lead"
    AUDITOR = "auditor"
    ADMINISTRATOR = "administrator"
    SYSTEM_SERVICE = "system_service"
