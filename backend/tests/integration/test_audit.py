from fastapi.testclient import TestClient
from sqlalchemy import select, text

from app.models import AuditEvent
from app.services.audit_service import AuditService
from tests.conftest import PASSWORD, Org, auth_headers


def events(db, org: Org) -> list[AuditEvent]:
    return list(db.scalars(select(AuditEvent).where(AuditEvent.tenant_id == org.tenant_id).order_by(AuditEvent.sequence)))


def actions(db, org: Org) -> list[str]:
    return [e.action for e in events(db, org)]


def test_privileged_operations_are_audited_with_actor_and_values(client: TestClient, org: Org, admin_headers: dict, db) -> None:
    entity = client.get("/api/v1/entities", headers=admin_headers).json()["items"][0]["id"]
    period = client.post("/api/v1/reporting-periods", headers=admin_headers,
                         json={"entity_id": entity, "fiscal_year": 2026, "start_date": "2026-01-01", "end_date": "2026-12-31"}).json()
    client.post(f"/api/v1/reporting-periods/{period['id']}/transition", headers=admin_headers, json={"target_status": "data_collection", "comment": "Kick-off"})
    client.post("/api/v1/users", headers=admin_headers, json={"email": "n@acme.example", "full_name": "New Person", "password": PASSWORD, "role_names": ["viewer"]})
    assert actions(db, org) == ["tenant.registered", "auth.login", "period.created", "period.status_changed", "user.created"]

    transition = events(db, org)[3]
    assert transition.user_email == org.admin_email and transition.user_role == "administrator"
    assert transition.previous_value == {"status": "draft"}
    assert transition.new_value == {"status": "data_collection", "comment": "Kick-off"}
    assert str(transition.reporting_period_id) == period["id"] and transition.entity_id == period["id"]


def test_failed_logins_are_audited_even_though_the_request_fails(client: TestClient, org: Org, db) -> None:
    client.post("/api/v1/auth/token", data={"username": org.admin_email, "password": "wrong"})
    failed = [e for e in events(db, org) if e.action == "auth.login_failed"]
    assert len(failed) == 1 and failed[0].new_value == {"reason": "bad_password"}


def test_unknown_email_does_not_create_events_in_any_tenant(client: TestClient, org: Org, db) -> None:
    before = len(events(db, org))
    client.post("/api/v1/auth/token", data={"username": "ghost@nowhere.example", "password": "x"})
    assert len(events(db, org)) == before


def test_refresh_token_reuse_is_audited(client: TestClient, org: Org, db) -> None:
    first = client.post("/api/v1/auth/token", data={"username": org.admin_email, "password": PASSWORD}).json()
    client.post("/api/v1/auth/refresh", json={"refresh_token": first["refresh_token"]})
    client.post("/api/v1/auth/refresh", json={"refresh_token": first["refresh_token"]})
    assert "auth.refresh_reuse_detected" in actions(db, org)


def test_hash_chain_links_events_and_verifies(client: TestClient, org: Org, admin_headers: dict, db) -> None:
    client.patch("/api/v1/tenant", headers=admin_headers, json={"name": "Acme Renamed"})
    chain = events(db, org)
    assert chain[0].previous_hash is None
    for earlier, later in zip(chain, chain[1:]):
        assert later.previous_hash == earlier.record_hash
    result = AuditService(db).verify_chain(org.tenant_id)
    assert result.ok and result.events_checked == len(chain) >= 3


def test_chains_are_separate_per_tenant(client: TestClient, org: Org, other_org: Org, db) -> None:
    assert events(db, other_org)[0].previous_hash is None
    assert AuditService(db).verify_chain(org.tenant_id).ok and AuditService(db).verify_chain(other_org.tenant_id).ok


def test_tampering_with_history_is_detected(org: Org, db) -> None:
    """Even a superuser who bypasses the immutability trigger cannot do so undetected."""
    AuditService(db).record(tenant_id=org.tenant_id, action="test.event", entity_type="x", new_value={"amount": 1})
    db.commit()
    assert AuditService(db).verify_chain(org.tenant_id).ok
    victim = events(db, org)[0]
    db.execute(text("ALTER TABLE audit_events DISABLE TRIGGER USER"))
    db.execute(text("UPDATE audit_events SET new_value = '{\"name\": \"forged\"}' WHERE id = :id"), {"id": victim.id})
    db.execute(text("ALTER TABLE audit_events ENABLE TRIGGER USER"))
    db.expire_all()
    result = AuditService(db).verify_chain(org.tenant_id)
    assert not result.ok and result.first_invalid_sequence == victim.sequence


def test_deleting_an_event_breaks_the_chain(org: Org, db) -> None:
    for i in range(2):
        AuditService(db).record(tenant_id=org.tenant_id, action=f"test.{i}", entity_type="x")
    db.commit()
    middle = events(db, org)[1]
    db.execute(text("ALTER TABLE audit_events DISABLE TRIGGER USER"))
    db.execute(text("DELETE FROM audit_events WHERE id = :id"), {"id": middle.id})
    db.execute(text("ALTER TABLE audit_events ENABLE TRIGGER USER"))
    db.expire_all()
    assert not AuditService(db).verify_chain(org.tenant_id).ok


def test_api_exposes_no_way_to_edit_or_delete_audit_events(client: TestClient, admin_headers: dict) -> None:
    for method in ("put", "patch", "delete"):
        assert getattr(client, method)("/api/v1/audit-events", headers=admin_headers).status_code in (404, 405)
