"""Integration tests for the schema produced by the Alembic migrations."""
import uuid
from datetime import date

import pytest
from alembic import command
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from app.models import (
    ActivityRecord,
    AuditEvent,
    ReportingEntity,
    ReportingPeriod,
    Tenant,
)
from app.models.enums import ConsolidationApproach


def make_tenant(db: Session, slug: str = "acme") -> Tenant:
    tenant = Tenant(name="Acme (illustrative)", slug=slug)
    db.add(tenant)
    db.flush()
    return tenant


def make_period(db: Session, tenant: Tenant) -> ReportingPeriod:
    entity = ReportingEntity(tenant_id=tenant.id, name="Acme Group")
    db.add(entity)
    db.flush()
    period = ReportingPeriod(
        tenant_id=tenant.id,
        entity_id=entity.id,
        name="FY2026",
        fiscal_year=2026,
        start_date=date(2026, 1, 1),
        end_date=date(2026, 12, 31),
        consolidation_approach=ConsolidationApproach.OPERATIONAL_CONTROL,
    )
    db.add(period)
    db.flush()
    return period


def test_all_tables_created_by_migration(db: Session) -> None:
    rows = db.execute(
        text("SELECT table_name FROM information_schema.tables WHERE table_schema='public'")
    ).scalars().all()
    assert len(set(rows) - {"alembic_version"}) == 25


def test_period_end_date_must_follow_start_date(db: Session) -> None:
    tenant = make_tenant(db)
    entity = ReportingEntity(tenant_id=tenant.id, name="E")
    db.add(entity)
    db.flush()
    db.add(
        ReportingPeriod(
            tenant_id=tenant.id, entity_id=entity.id, name="bad", fiscal_year=2026,
            start_date=date(2026, 12, 31), end_date=date(2026, 1, 1),
            consolidation_approach=ConsolidationApproach.OPERATIONAL_CONTROL,
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()


def test_activity_category_must_be_between_1_and_15(db: Session) -> None:
    tenant = make_tenant(db)
    period = make_period(db, tenant)
    db.add(
        ActivityRecord(
            tenant_id=tenant.id, reporting_period_id=period.id, source_record_id="PO-1",
            dedupe_key="k1", scope3_category=16, activity_date=date(2026, 3, 14),
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()


def test_duplicate_transaction_is_rejected_per_tenant(db: Session) -> None:
    tenant = make_tenant(db)
    period = make_period(db, tenant)
    for _ in range(2):
        db.add(
            ActivityRecord(
                tenant_id=tenant.id, reporting_period_id=period.id, source_record_id="PO-1",
                dedupe_key="same", scope3_category=1, activity_date=date(2026, 3, 14),
            )
        )
    with pytest.raises(IntegrityError):
        db.flush()


def test_invalid_enum_value_is_rejected_by_check_constraint(db: Session) -> None:
    tenant = make_tenant(db)
    make_period(db, tenant)
    with pytest.raises(IntegrityError):
        db.execute(text("UPDATE reporting_periods SET status = 'not_a_status'"))


def test_audit_events_cannot_be_updated_or_deleted(db: Session) -> None:
    tenant = make_tenant(db)
    event = AuditEvent(tenant_id=tenant.id, action="TEST", entity_type="tenant", entity_id=str(tenant.id))
    db.add(event)
    db.flush()
    with pytest.raises(DBAPIError, match="append-only"):
        with db.begin_nested():
            db.execute(text("UPDATE audit_events SET action = 'TAMPERED'"))
    with pytest.raises(DBAPIError, match="append-only"):
        with db.begin_nested():
            db.execute(text("DELETE FROM audit_events"))


def test_audit_events_cannot_be_truncated(db: Session) -> None:
    with pytest.raises(DBAPIError, match="append-only"):
        with db.begin_nested():
            db.execute(text("TRUNCATE audit_events"))


def test_tenant_slug_is_unique(db: Session) -> None:
    make_tenant(db, "dup")
    db.add(Tenant(name="Other", slug="dup"))
    with pytest.raises(IntegrityError):
        db.flush()


def test_one_current_calculation_per_activity_record(db: Session) -> None:
    from app.models import Calculation
    from app.models.enums import CalculationMethod

    tenant = make_tenant(db)
    period = make_period(db, tenant)
    record = ActivityRecord(
        tenant_id=tenant.id, reporting_period_id=period.id, source_record_id="PO-9",
        dedupe_key="calc", scope3_category=1, activity_date=date(2026, 3, 14),
    )
    db.add(record)
    db.flush()
    for version in (1, 2):
        db.add(
            Calculation(
                tenant_id=tenant.id, reporting_period_id=period.id, activity_record_id=record.id,
                version=version, is_current=True, method=CalculationMethod.ACTIVITY_BASED,
                engine_version="test",
            )
        )
    with pytest.raises(IntegrityError):
        db.flush()


def test_migration_downgrade_and_upgrade_round_trip(migrated_database: None) -> None:
    from tests.conftest import alembic_config

    command.downgrade(alembic_config(), "base")
    command.upgrade(alembic_config(), "head")


def test_row_level_security_is_forced_on_tenant_tables(db: Session) -> None:
    rows = db.execute(text(
        "SELECT relname FROM pg_class WHERE relkind = 'r' AND relnamespace = 'public'::regnamespace "
        "AND NOT (relrowsecurity AND relforcerowsecurity) AND relname NOT IN ('permissions', 'alembic_version')"
    )).scalars().all()
    assert rows == []
