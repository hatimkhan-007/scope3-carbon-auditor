"""Static checks on the model metadata. No database required."""
import app.models  # noqa: F401
from app.database import Base

REQUIRED_TABLES = {
    "tenants", "users", "roles", "permissions", "user_roles", "reporting_entities",
    "reporting_periods", "suppliers", "materials", "data_sources", "ingestion_jobs",
    "field_mappings", "activity_records", "emission_factors", "calculations",
    "calculation_lineage", "audit_events", "exceptions", "approvals", "disclosures",
    "restatements", "supplier_evidence", "notifications",
}

# Global catalogs and association tables that are not tenant-owned business records.
NOT_TENANT_OWNED = {"tenants", "permissions", "role_permissions", "user_roles", "emission_factors"}


def test_all_required_tables_exist() -> None:
    assert REQUIRED_TABLES <= set(Base.metadata.tables)


def test_tenant_owned_tables_have_non_null_indexed_tenant_id() -> None:
    for name, table in Base.metadata.tables.items():
        if name in NOT_TENANT_OWNED:
            continue
        column = table.c.get("tenant_id")
        assert column is not None, f"{name} is missing tenant_id"
        assert column.nullable is False, f"{name}.tenant_id must be NOT NULL"
        assert column.index, f"{name}.tenant_id must be indexed"


def test_emission_factor_tenant_id_is_nullable_for_shared_library() -> None:
    assert Base.metadata.tables["emission_factors"].c.tenant_id.nullable is True


def test_primary_keys_are_uuid_where_expected() -> None:
    for name in REQUIRED_TABLES - {"user_roles"}:
        pk = Base.metadata.tables[name].c.id
        assert pk.type.__class__.__name__ in {"UUID", "Uuid"}, name


def test_activity_record_has_required_indexes() -> None:
    indexed = {
        column.name
        for index in Base.metadata.tables["activity_records"].indexes
        for column in index.columns
    }
    assert {"tenant_id", "reporting_period_id", "supplier_id", "activity_date",
            "scope3_category", "status", "emission_factor_id"} <= indexed
