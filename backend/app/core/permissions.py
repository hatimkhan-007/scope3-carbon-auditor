"""Permission catalog and the default permissions of each system role.

Permissions are defined in code and synchronized into the `permissions` table. Roles are
tenant-owned rows; the seven system roles are created per tenant from DEFAULT_ROLE_PERMISSIONS.
"""
from app.models.enums import SystemRole

# code -> (module, description)
PERMISSIONS: dict[str, tuple[str, str]] = {
    "dashboard:read": ("dashboard", "View dashboards and summaries"),
    "users:read": ("settings", "View users"),
    "users:manage": ("settings", "Create and update users and assign roles"),
    "roles:read": ("settings", "View roles and permissions"),
    "roles:manage": ("settings", "Create custom roles and change role permissions"),
    "settings:manage": ("settings", "Change organization settings"),
    "entities:read": ("entities", "View reporting entities"),
    "entities:manage": ("entities", "Create and update reporting entities"),
    "periods:read": ("reporting_periods", "View reporting periods"),
    "periods:write": ("reporting_periods", "Create and update reporting periods"),
    "periods:submit": ("reporting_periods", "Submit a period for review"),
    "periods:approve": ("reporting_periods", "Approve a reporting period"),
    "periods:lock": ("reporting_periods", "Lock an approved reporting period"),
    "suppliers:read": ("suppliers", "View suppliers"),
    "suppliers:write": ("suppliers", "Create and update suppliers"),
    "evidence:read": ("suppliers", "View supplier evidence documents"),
    "evidence:upload": ("suppliers", "Upload supplier evidence documents"),
    "factors:read": ("emission_factors", "View emission factors"),
    "factors:write": ("emission_factors", "Create and edit emission factors"),
    "factors:approve": ("emission_factors", "Approve emission factors"),
    "activity:read": ("inventory", "View activity records"),
    "ingestion:read": ("data_sources", "View data sources and ingestion jobs"),
    "ingestion:upload": ("data_sources", "Upload and process data files"),
    "calculations:read": ("calculations", "View calculation results and lineage"),
    "calculations:run": ("calculations", "Run and rerun calculations"),
    "exceptions:read": ("exceptions", "View exceptions"),
    "exceptions:resolve": ("exceptions", "Resolve and reprocess exceptions"),
    "approvals:read": ("approvals", "View approvals"),
    "approvals:decide": ("approvals", "Approve or reject submitted results"),
    "restatements:create": ("reporting_periods", "Create restatements of locked periods"),
    "restatements:approve": ("reporting_periods", "Approve restatements"),
    "audit:read": ("audit", "View the audit trail"),
    "reports:read": ("reports", "View reports"),
    "reports:export": ("reports", "Export reports and evidence packages"),
}

_VIEWER = {
    "dashboard:read", "entities:read", "periods:read", "suppliers:read", "factors:read",
    "activity:read", "ingestion:read", "calculations:read", "exceptions:read",
    "approvals:read", "reports:read",
}
_ANALYST = _VIEWER | {
    "periods:write", "periods:submit", "suppliers:write", "evidence:read", "evidence:upload",
    "factors:write", "ingestion:upload", "calculations:run", "exceptions:resolve", "reports:export",
}
_LEAD = _ANALYST | {
    "entities:manage", "periods:approve", "periods:lock", "factors:approve", "approvals:decide",
    "restatements:create", "restatements:approve", "users:read", "roles:read",
}

DEFAULT_ROLE_PERMISSIONS: dict[SystemRole, set[str]] = {
    SystemRole.VIEWER: set(_VIEWER),
    SystemRole.ANALYST: set(_ANALYST),
    # Suppliers see and submit only their own data; row-level scoping is applied by services.
    SystemRole.SUPPLIER: {"suppliers:read", "evidence:read", "evidence:upload", "activity:read"},
    SystemRole.SUSTAINABILITY_LEAD: set(_LEAD),
    SystemRole.AUDITOR: _VIEWER | {"audit:read", "evidence:read", "reports:export", "users:read", "roles:read"},
    SystemRole.ADMINISTRATOR: set(PERMISSIONS),
    SystemRole.SYSTEM_SERVICE: {
        "ingestion:read", "ingestion:upload", "calculations:read", "calculations:run",
        "activity:read", "factors:read", "exceptions:read",
    },
}

ROLE_DESCRIPTIONS: dict[SystemRole, str] = {
    SystemRole.VIEWER: "Read-only access to inventory, results and reports.",
    SystemRole.ANALYST: "Loads data, runs calculations, resolves exceptions and submits results for review.",
    SystemRole.SUPPLIER: "External supplier account limited to its own records and evidence.",
    SystemRole.SUSTAINABILITY_LEAD: "Approves results, reporting periods and factors, and locks periods.",
    SystemRole.AUDITOR: "Read-only access including the audit trail and evidence.",
    SystemRole.ADMINISTRATOR: "Full access including users, roles and settings.",
    SystemRole.SYSTEM_SERVICE: "Non-interactive service account for ingestion and calculation jobs.",
}

assert all(perms <= set(PERMISSIONS) for perms in DEFAULT_ROLE_PERMISSIONS.values()), "Unknown permission in role map"
