import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, ProgrammingError
from sqlalchemy.orm import Session

from app.dependencies import AuthenticatedUser, DbSession
from app.main import app
from tests.conftest import Org, auth_headers, new_session, reset_rls

PERIOD = {"fiscal_year": 2026, "start_date": "2026-01-01", "end_date": "2026-12-31"}


@pytest.fixture
def two_orgs(client: TestClient, org: Org, other_org: Org):
    a, b = auth_headers(client, org.admin_email), auth_headers(client, other_org.admin_email)
    ea = client.get("/api/v1/entities", headers=a).json()["items"][0]["id"]
    eb = client.get("/api/v1/entities", headers=b).json()["items"][0]["id"]
    pa = client.post("/api/v1/reporting-periods", headers=a, json={**PERIOD, "entity_id": ea}).json()["id"]
    pb = client.post("/api/v1/reporting-periods", headers=b, json={**PERIOD, "entity_id": eb}).json()["id"]
    return {"a": a, "b": b, "entity_a": ea, "entity_b": eb, "period_a": pa, "period_b": pb}


# -- API level ---------------------------------------------------------------------------------


def test_lists_only_contain_own_tenant_records(client: TestClient, two_orgs: dict) -> None:
    periods = client.get("/api/v1/reporting-periods", headers=two_orgs["a"]).json()
    assert [p["id"] for p in periods["items"]] == [two_orgs["period_a"]] and periods["total"] == 1
    entities = client.get("/api/v1/entities", headers=two_orgs["a"]).json()["items"]
    assert {e["id"] for e in entities} == {two_orgs["entity_a"]}
    emails = {u["email"] for u in client.get("/api/v1/users", headers=two_orgs["a"]).json()["items"]}
    assert emails == {"admin@acme.example"}


def test_other_tenants_records_look_like_they_do_not_exist(client: TestClient, two_orgs: dict) -> None:
    a = two_orgs["a"]
    assert client.get(f"/api/v1/reporting-periods/{two_orgs['period_b']}", headers=a).status_code == 404
    assert client.get(f"/api/v1/entities/{two_orgs['entity_b']}", headers=a).status_code == 404
    assert client.patch(f"/api/v1/reporting-periods/{two_orgs['period_b']}", headers=a, json={"name": "Hijacked"}).status_code == 404
    assert client.post(f"/api/v1/reporting-periods/{two_orgs['period_b']}/transition", headers=a,
                       json={"target_status": "data_collection"}).status_code == 404
    assert client.patch(f"/api/v1/entities/{two_orgs['entity_b']}", headers=a, json={"name": "Hijacked"}).status_code == 404
    unknown = client.get(f"/api/v1/reporting-periods/{uuid.uuid4()}", headers=a)
    assert unknown.status_code == 404  # same answer as a record in another tenant


def test_cannot_attach_records_to_another_tenants_entity(client: TestClient, two_orgs: dict) -> None:
    response = client.post("/api/v1/reporting-periods", headers=two_orgs["a"],
                           json={**PERIOD, "fiscal_year": 2027, "entity_id": two_orgs["entity_b"]})
    assert response.status_code == 422
    child = client.post("/api/v1/entities", headers=two_orgs["a"], json={"name": "Child", "parent_entity_id": two_orgs["entity_b"]})
    assert child.status_code == 422


def test_user_and_role_endpoints_do_not_cross_tenants(client: TestClient, org: Org, other_org: Org, two_orgs: dict) -> None:
    foreign_user = client.get("/api/v1/users", headers=two_orgs["b"]).json()["items"][0]["id"]
    assert client.get(f"/api/v1/users/{foreign_user}", headers=two_orgs["a"]).status_code == 404
    assert client.put(f"/api/v1/users/{foreign_user}/roles", headers=two_orgs["a"], json={"role_names": ["viewer"]}).status_code == 404
    foreign_role = client.get("/api/v1/roles", headers=two_orgs["b"]).json()[0]["id"]
    assert client.put(f"/api/v1/roles/{foreign_role}/permissions", headers=two_orgs["a"], json={"permissions": []}).status_code == 404


def test_same_names_can_exist_in_different_tenants(client: TestClient, two_orgs: dict) -> None:
    for headers in (two_orgs["a"], two_orgs["b"]):
        assert client.post("/api/v1/entities", headers=headers, json={"name": "Shared Name"}).status_code == 201


# -- database level (row-level security) -------------------------------------------------------


def as_app_role(session: Session, tenant_id: uuid.UUID | None, bypass: bool = False) -> None:
    session.execute(text("SET LOCAL ROLE omniscope_app"))
    session.execute(text("SELECT set_config('app.current_tenant', :t, true), set_config('app.bypass_rls', :b, true)"),
                    {"t": str(tenant_id) if tenant_id else "", "b": "on" if bypass else "off"})


def test_rls_exposes_only_the_current_tenants_rows(connection, org: Org, other_org: Org) -> None:
    session = new_session(connection)
    try:
        as_app_role(session, org.tenant_id)
        for table in ("users", "roles", "reporting_entities", "audit_events"):
            tenants = set(session.execute(text(f"SELECT DISTINCT tenant_id FROM {table}")).scalars())
            assert tenants == {org.tenant_id}, table
        assert session.scalar(text("SELECT count(*) FROM tenants")) == 1
        assert session.scalar(text("SELECT count(*) FROM user_roles")) == 1  # only this tenant's admin
        assert session.scalar(text("SELECT count(*) FROM role_permissions")) > 0
    finally:
        session.close()
        reset_rls(connection)


def test_rls_fails_closed_without_a_tenant(connection, org: Org, other_org: Org) -> None:
    session = new_session(connection)
    try:
        as_app_role(session, None)
        for table in ("users", "reporting_entities", "audit_events", "tenants", "user_roles"):
            assert session.scalar(text(f"SELECT count(*) FROM {table}")) == 0, table
    finally:
        session.close()
        reset_rls(connection)


def test_rls_blocks_writing_into_another_tenant(connection, org: Org, other_org: Org) -> None:
    session = new_session(connection)
    try:
        as_app_role(session, org.tenant_id)
        with pytest.raises(DBAPIError, match="row-level security"):
            with session.begin_nested():
                session.execute(text(
                    "INSERT INTO reporting_entities (id, tenant_id, name, consolidation_approach, is_active) "
                    "VALUES (gen_random_uuid(), :t, 'Smuggled', 'operational_control', true)"), {"t": other_org.tenant_id})
        updated = session.execute(text("UPDATE reporting_entities SET name = 'Hijacked' WHERE tenant_id = :t"), {"t": other_org.tenant_id})
        assert updated.rowcount == 0
    finally:
        session.close()
        reset_rls(connection)


def test_bypass_is_required_to_see_all_tenants(connection, org: Org, other_org: Org) -> None:
    session = new_session(connection)
    try:
        as_app_role(session, None, bypass=True)
        assert session.scalar(text("SELECT count(*) FROM tenants")) == 2
    finally:
        session.close()
        reset_rls(connection)


def test_application_role_cannot_modify_audit_history(connection, org: Org) -> None:
    session = new_session(connection)
    try:
        as_app_role(session, org.tenant_id)
        with pytest.raises(ProgrammingError, match="permission denied"):
            with session.begin_nested():
                session.execute(text("UPDATE audit_events SET action = 'tampered'"))
        with pytest.raises(ProgrammingError, match="permission denied"):
            with session.begin_nested():
                session.execute(text("DELETE FROM audit_events"))
        with pytest.raises(ProgrammingError, match="permission denied"):
            with session.begin_nested():
                session.execute(text("TRUNCATE audit_events"))
    finally:
        session.close()
        reset_rls(connection)


def test_api_requests_run_as_the_restricted_role(client: TestClient, org: Org) -> None:
    """A request authenticated through the real dependency is bound to the caller's tenant
    and executes as the restricted role, so row-level security is active for every endpoint."""
    seen: dict[str, str | None] = {}

    def probe(user: AuthenticatedUser, db: DbSession) -> dict[str, bool]:
        seen["role"] = db.scalar(text("SELECT current_user"))
        seen["tenant"] = db.scalar(text("SELECT current_setting('app.current_tenant', true)"))
        return {"ok": True}

    app.add_api_route("/__probe", probe)
    try:
        assert client.get("/__probe", headers=auth_headers(client, org.admin_email)).status_code == 200
    finally:
        app.router.routes.pop()
    assert seen == {"role": "omniscope_app", "tenant": str(org.tenant_id)}
