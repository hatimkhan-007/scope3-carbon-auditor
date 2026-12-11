"""Development seed data. ALL DATA CREATED HERE IS ILLUSTRATIVE and exists only to explore
the application locally. It is refused outside the development environment.

Run from the backend directory:  python -m app.seed
"""
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.core.security import hash_password
from app.core.tenant_context import apply_context
from app.database import SessionLocal
from app.models import ReportingEntity, ReportingPeriod, Role, Supplier, Tenant, User, UserRole
from app.models.enums import ConsolidationApproach
from app.services.audit_service import AuditService
from app.services.provisioning_service import ProvisioningService

DEMO_SLUG = "northwind-demo"
DEMO_ORGANIZATION = "Northwind Industries (illustrative)"
# Development-only credential shared by every seeded user. Never use it anywhere else.
DEMO_PASSWORD = "OmniScope-Dev-2026!"
DEMO_DOMAIN = "northwind-demo.example"

DEMO_USERS = [
    ("lead", "Lena Lead", "sustainability_lead"),
    ("analyst", "Arun Analyst", "analyst"),
    ("viewer", "Vera Viewer", "viewer"),
    ("auditor", "Aidan Auditor", "auditor"),
    ("service", "Ingestion Service", "system_service"),
]

DEMO_SUPPLIERS = [
    ("NWS-001", "Alpine Steel Works (illustrative)", "AT", "Metals"),
    ("NWS-002", "Baltic Packaging Co (illustrative)", "LT", "Packaging"),
    ("NWS-003", "Cascade Logistics (illustrative)", "US", "Freight transport"),
    ("NWS-004", "Delta Chemicals (illustrative)", "NL", "Chemicals"),
    ("NWS-005", "Eastern Electronics (illustrative)", "TW", "Electronics"),
]


def seed(db: Session) -> dict[str, str]:
    if not settings.is_development:
        raise RuntimeError("Seed data may only be loaded when APP_ENV is development or test")
    apply_context(db, bypass=True)
    if db.scalar(select(Tenant).where(Tenant.slug == DEMO_SLUG)):
        return {"status": "already_seeded", "tenant": DEMO_SLUG}

    tenant, admin = ProvisioningService(db).provision_tenant(
        organization_name=DEMO_ORGANIZATION,
        slug=DEMO_SLUG,
        admin_email=f"admin@{DEMO_DOMAIN}",
        admin_name="Ava Admin",
        admin_password=DEMO_PASSWORD,
    )
    apply_context(db, bypass=True)
    roles = {r.name: r for r in db.scalars(select(Role).where(Role.tenant_id == tenant.id))}

    suppliers = {}
    for code, name, country, industry in DEMO_SUPPLIERS:
        supplier = Supplier(tenant_id=tenant.id, code=code, name=name, country_code=country, industry=industry)
        db.add(supplier)
        suppliers[code] = supplier
    db.flush()

    hashed = hash_password(DEMO_PASSWORD)
    for local, full_name, role in DEMO_USERS:
        user = User(tenant_id=tenant.id, email=f"{local}@{DEMO_DOMAIN}", full_name=full_name, hashed_password=hashed)
        db.add(user)
        db.flush()
        db.add(UserRole(user_id=user.id, role_id=roles[role].id, assigned_by=admin.id))
    supplier_user = User(
        tenant_id=tenant.id, email=f"supplier@{DEMO_DOMAIN}", full_name="Sasha Supplier",
        hashed_password=hashed, supplier_id=suppliers["NWS-001"].id,
    )
    db.add(supplier_user)
    db.flush()
    db.add(UserRole(user_id=supplier_user.id, role_id=roles["supplier"].id, assigned_by=admin.id))

    group = db.scalar(select(ReportingEntity).where(ReportingEntity.tenant_id == tenant.id))
    europe = ReportingEntity(
        tenant_id=tenant.id, name="Northwind Europe GmbH (illustrative)", country_code="DE",
        parent_entity_id=group.id, consolidation_approach=ConsolidationApproach.OPERATIONAL_CONTROL,
    )
    db.add(europe)
    db.flush()
    period = ReportingPeriod(
        tenant_id=tenant.id, entity_id=group.id, name="FY2026", fiscal_year=2026,
        start_date=date(2026, 1, 1), end_date=date(2026, 12, 31),
        consolidation_approach=ConsolidationApproach.OPERATIONAL_CONTROL,
    )
    db.add(period)
    db.flush()
    AuditService(db).record(
        tenant_id=tenant.id, action="seed.loaded", entity_type="tenant", entity_id=tenant.id,
        user_id=admin.id, user_email=admin.email, new_value={"note": "Illustrative development data"},
    )
    db.commit()
    return {"status": "seeded", "tenant": DEMO_SLUG, "password": DEMO_PASSWORD}


def main() -> None:
    with SessionLocal() as db:
        result = seed(db)
    if result["status"] == "already_seeded":
        print(f"Seed data already present for '{DEMO_SLUG}'. Nothing changed.")
        return
    print("Illustrative development data created (do not use in production).")
    print(f"Organization: {DEMO_ORGANIZATION}")
    print(f"Password for every seeded user: {DEMO_PASSWORD}")
    for local in ["admin", *[u[0] for u in DEMO_USERS], "supplier"]:
        print(f"  {local}@{DEMO_DOMAIN}")


if __name__ == "__main__":
    main()
