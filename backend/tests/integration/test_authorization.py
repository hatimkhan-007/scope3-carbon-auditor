import uuid

import pytest
from fastapi.testclient import TestClient

from app.models import Supplier
from app.core.tenant_context import apply_context
from tests.conftest import Org, auth_headers, new_session, reset_rls

PERIOD = {"fiscal_year": 2026, "start_date": "2026-01-01", "end_date": "2026-12-31"}


def entity_id(client: TestClient, headers: dict) -> str:
    return client.get("/api/v1/entities", headers=headers).json()["items"][0]["id"]


@pytest.fixture
def people(client: TestClient, org: Org) -> dict[str, dict]:
    roles = {"viewer": "viewer", "analyst": "analyst", "lead": "sustainability_lead", "auditor": "auditor", "service": "system_service"}
    emails = {name: org.add_user(name, role) for name, role in roles.items()}
    session = new_session(org.connection)
    apply_context(session, bypass=True)
    supplier = Supplier(tenant_id=org.tenant_id, code="S1", name="Supplier One (illustrative)")
    session.add(supplier)
    session.commit()
    supplier_id = supplier.id
    session.close()
    reset_rls(org.connection)
    emails["supplier"] = org.add_user("supplier", "supplier", supplier_id=supplier_id)
    people = {name: auth_headers(client, email) for name, email in emails.items()}
    people["admin"] = auth_headers(client, org.admin_email)
    return people


def test_viewer_can_read_but_not_create_periods(client: TestClient, people: dict) -> None:
    eid = entity_id(client, people["viewer"])
    assert client.get("/api/v1/reporting-periods", headers=people["viewer"]).status_code == 200
    response = client.post("/api/v1/reporting-periods", headers=people["viewer"], json={**PERIOD, "entity_id": eid})
    assert response.status_code == 403 and "periods:write" in response.json()["error"]["message"]


def test_analyst_can_create_periods_but_not_manage_entities_or_users(client: TestClient, people: dict) -> None:
    eid = entity_id(client, people["analyst"])
    assert client.post("/api/v1/reporting-periods", headers=people["analyst"], json={**PERIOD, "entity_id": eid}).status_code == 201
    assert client.post("/api/v1/entities", headers=people["analyst"], json={"name": "Nope Ltd"}).status_code == 403
    assert client.get("/api/v1/users", headers=people["analyst"]).status_code == 403


def test_only_lead_and_admin_manage_entities(client: TestClient, people: dict) -> None:
    for who, expected in (("lead", 201), ("admin", 201), ("auditor", 403), ("viewer", 403)):
        response = client.post("/api/v1/entities", headers=people[who], json={"name": f"Entity by {who}"})
        assert response.status_code == expected, who


def test_user_management_is_administrator_only(client: TestClient, people: dict) -> None:
    body = {"email": "new@acme.example", "full_name": "New Person", "password": "Str0ng-Test-Passw0rd!", "role_names": ["viewer"]}
    assert client.post("/api/v1/users", headers=people["lead"], json=body).status_code == 403
    assert client.get("/api/v1/users", headers=people["lead"]).status_code == 200  # lead may read
    assert client.post("/api/v1/users", headers=people["admin"], json=body).status_code == 201


def test_role_management_is_administrator_only(client: TestClient, people: dict) -> None:
    assert client.get("/api/v1/roles", headers=people["auditor"]).status_code == 200
    assert client.post("/api/v1/roles", headers=people["lead"], json={"name": "custom", "permissions": []}).status_code == 403
    assert client.post("/api/v1/roles", headers=people["admin"], json={"name": "custom", "permissions": []}).status_code == 201


def test_organization_settings_are_administrator_only(client: TestClient, people: dict) -> None:
    assert client.patch("/api/v1/tenant", headers=people["lead"], json={"name": "Renamed"}).status_code == 403
    assert client.patch("/api/v1/tenant", headers=people["admin"], json={"name": "Renamed Ltd"}).json()["name"] == "Renamed Ltd"
    assert client.get("/api/v1/tenant", headers=people["viewer"]).status_code == 200


def test_supplier_accounts_cannot_reach_internal_modules(client: TestClient, people: dict) -> None:
    supplier = people["supplier"]
    for path in ("/api/v1/reporting-periods", "/api/v1/entities", "/api/v1/users", "/api/v1/roles"):
        assert client.get(path, headers=supplier).status_code == 403, path
    me = client.get("/api/v1/auth/me", headers=supplier).json()
    assert me["supplier_id"] is not None and me["roles"] == ["supplier"]


def test_system_service_cannot_manage_organization(client: TestClient, people: dict) -> None:
    service = people["service"]
    assert client.get("/api/v1/users", headers=service).status_code == 403
    assert client.post("/api/v1/entities", headers=service, json={"name": "X Ltd"}).status_code == 403


def test_auditor_is_read_only(client: TestClient, people: dict) -> None:
    eid = entity_id(client, people["auditor"])
    assert client.get("/api/v1/reporting-periods", headers=people["auditor"]).status_code == 200
    assert client.post("/api/v1/reporting-periods", headers=people["auditor"], json={**PERIOD, "entity_id": eid}).status_code == 403
    assert client.post("/api/v1/entities", headers=people["auditor"], json={"name": "Aud Ltd"}).status_code == 403


def test_permissions_in_token_response_match_role(client: TestClient, people: dict) -> None:
    perms = client.get("/api/v1/auth/me", headers=people["analyst"]).json()["permissions"]
    assert "calculations:run" in perms and "periods:approve" not in perms
