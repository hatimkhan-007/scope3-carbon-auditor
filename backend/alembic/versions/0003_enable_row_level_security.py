"""Enable row-level security and create the restricted application role

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-04 00:10:00

Tenant isolation is enforced primarily by tenant-scoped queries in the application. This
migration adds PostgreSQL row-level security as a second safeguard.

How it works:
- Each request transaction runs `SET LOCAL ROLE omniscope_app` and sets
  `app.current_tenant` to the caller's tenant id.
- Policies only expose rows whose tenant_id equals that setting.
- `app.bypass_rls = 'on'` is a deliberate escape hatch for system tasks (login lookup,
  tenant provisioning, seeding, data migrations). It is set only by trusted server code.

Limits: PostgreSQL superusers bypass row-level security, so the safeguard is effective only
for sessions that run as (or assume) the non-superuser `omniscope_app` role.
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

APP_ROLE = "omniscope_app"

# Tables with a NOT NULL tenant_id column.
TENANT_TABLES = [
    "users", "roles", "reporting_entities", "reporting_periods", "suppliers", "materials",
    "data_sources", "ingestion_jobs", "field_mappings", "activity_records", "calculations",
    "calculation_lineage", "audit_events", "exceptions", "approvals", "disclosures",
    "restatements", "supplier_evidence", "notifications", "refresh_tokens",
]

BYPASS = "current_setting('app.bypass_rls', true) = 'on'"
CURRENT_TENANT = "NULLIF(current_setting('app.current_tenant', true), '')::uuid"


def _enable(table: str) -> None:
    op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
    op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")


def upgrade() -> None:
    # Restricted role assumed by the application. NOLOGIN, so it holds no credentials.
    op.execute(
        f"""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{APP_ROLE}') THEN
                CREATE ROLE {APP_ROLE} NOLOGIN NOSUPERUSER NOBYPASSRLS;
            END IF;
            EXECUTE format('GRANT {APP_ROLE} TO %I', current_user);
        END
        $$;
        """
    )
    op.execute(f"GRANT USAGE ON SCHEMA public TO {APP_ROLE}")
    op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {APP_ROLE}")
    op.execute(f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {APP_ROLE}")
    op.execute(f"ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO {APP_ROLE}")
    op.execute(f"ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO {APP_ROLE}")
    # Audit history can only be appended to, and the migration table is not for the app.
    op.execute(f"REVOKE UPDATE, DELETE, TRUNCATE ON audit_events FROM {APP_ROLE}")
    op.execute(f"REVOKE ALL ON alembic_version FROM {APP_ROLE}")

    for table in TENANT_TABLES:
        _enable(table)
        op.execute(
            f"""
            CREATE POLICY tenant_isolation ON {table}
            USING ({BYPASS} OR tenant_id = {CURRENT_TENANT})
            WITH CHECK ({BYPASS} OR tenant_id = {CURRENT_TENANT})
            """
        )

    # A tenant can only see its own row.
    _enable("tenants")
    op.execute(
        f"""
        CREATE POLICY tenant_isolation ON tenants
        USING ({BYPASS} OR id = {CURRENT_TENANT})
        WITH CHECK ({BYPASS} OR id = {CURRENT_TENANT})
        """
    )

    # The shared factor library (tenant_id NULL) is readable by everyone; tenant factors only
    # by their tenant. Writes always need a matching tenant (or bypass for the shared library).
    _enable("emission_factors")
    op.execute(
        f"""
        CREATE POLICY tenant_isolation ON emission_factors
        USING ({BYPASS} OR tenant_id IS NULL OR tenant_id = {CURRENT_TENANT})
        WITH CHECK ({BYPASS} OR tenant_id = {CURRENT_TENANT})
        """
    )

    # Join tables carry no tenant_id; they inherit visibility from their parent rows, which are
    # themselves protected by the policies above.
    _enable("user_roles")
    op.execute(
        f"""
        CREATE POLICY tenant_isolation ON user_roles
        USING ({BYPASS} OR EXISTS (SELECT 1 FROM users u WHERE u.id = user_roles.user_id))
        WITH CHECK ({BYPASS} OR EXISTS (SELECT 1 FROM users u WHERE u.id = user_roles.user_id))
        """
    )
    _enable("role_permissions")
    op.execute(
        f"""
        CREATE POLICY tenant_isolation ON role_permissions
        USING ({BYPASS} OR EXISTS (SELECT 1 FROM roles r WHERE r.id = role_permissions.role_id))
        WITH CHECK ({BYPASS} OR EXISTS (SELECT 1 FROM roles r WHERE r.id = role_permissions.role_id))
        """
    )


def downgrade() -> None:
    for table in [*TENANT_TABLES, "tenants", "emission_factors", "user_roles", "role_permissions"]:
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation ON {table}")
        op.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")
    op.execute(f"ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON TABLES FROM {APP_ROLE}")
    op.execute(f"ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON SEQUENCES FROM {APP_ROLE}")
    op.execute(f"REVOKE ALL ON ALL TABLES IN SCHEMA public FROM {APP_ROLE}")
    op.execute(f"REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM {APP_ROLE}")
    op.execute(f"REVOKE USAGE ON SCHEMA public FROM {APP_ROLE}")
    # The NOLOGIN role is cluster-wide and is intentionally left in place.
