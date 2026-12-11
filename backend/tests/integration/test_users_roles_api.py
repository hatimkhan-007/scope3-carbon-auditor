from fastapi.testclient import TestClient

from app.models import Supplier
from app.core.tenant_context import apply_context
from tests.conftest import PASSWORD, Org, new_session, reset_rls

NEW_USER = {"email": "casey@acme.example", "full_name": "Casey Analyst", "password": PASSWORD, "role_names": ["analyst"]}


def make_supplier(org: Org) -> str:
    session = new_session(org.connection)
    apply_context(session, bypass=True)
    supplier = Supplier(tenant_id=org.tenant_id, code="S9", name="Nine Supply (illustrative)")
    session.add(supplier)
    session.commit()
    sid = str(supplier.id)
    session.close()
    reset_rls(org.connection)
    return sid


def test_create_and_read_user(client: TestClient, admin_headers: dict) -> None:
    created = client.post("/api/v1/users", headers=admin_headers, json=NEW_USER)
    assert created.status_code == 201
    body = created.json()
    assert body["roles"] == ["analyst"] and body["is_active"] is True and "password" not in body and "hashed_password" not in body
    assert client.get(f"/api/v1/users/{body['id']}", headers=admin_headers).json()["email"] == NEW_USER["email"]


def test_email_is_normalised_and_must_be_unique(client: TestClient, admin_headers: dict) -> None:
    client.post("/api/v1/users", headers=admin_headers, json={**NEW_USER, "email": "Mixed.Case@Acme.example"})
    duplicate = client.post("/api/v1/users", headers=admin_headers, json={**NEW_USER, "email": "mixed.case@acme.example"})
    assert duplicate.status_code == 409 and duplicate.json()["error"]["code"] == "conflict"


def test_user_creation_validates_input(client: TestClient, admin_headers: dict) -> None:
    assert client.post("/api/v1/users", headers=admin_headers, json={**NEW_USER, "password": "weak"}).status_code == 422
    assert client.post("/api/v1/users", headers=admin_headers, json={**NEW_USER, "email": "not-an-email"}).status_code == 422
    assert client.post("/api/v1/users", headers=admin_headers, json={**NEW_USER, "role_names": []}).status_code == 422
    unknown = client.post("/api/v1/users", headers=admin_headers, json={**NEW_USER, "role_names": ["wizard"]})
    assert unknown.status_code == 422 and "wizard" in unknown.json()["error"]["message"]


def test_supplier_role_rules(client: TestClient, org: Org, admin_headers: dict) -> None:
    sid = make_supplier(org)
    base = {**NEW_USER, "email": "sup@acme.example"}
    assert client.post("/api/v1/users", headers=admin_headers, json={**base, "role_names": ["supplier"]}).status_code == 422
    assert client.post("/api/v1/users", headers=admin_headers, json={**base, "role_names": ["analyst"], "supplier_id": sid}).status_code == 422
    assert client.post("/api/v1/users", headers=admin_headers, json={**base, "role_names": ["supplier", "viewer"], "supplier_id": sid}).status_code == 422
    ok = client.post("/api/v1/users", headers=admin_headers, json={**base, "role_names": ["supplier"], "supplier_id": sid})
    assert ok.status_code == 201 and ok.json()["supplier_id"] == sid


def test_list_filters_search_and_paginates(client: TestClient, admin_headers: dict) -> None:
    for i in range(3):
        client.post("/api/v1/users", headers=admin_headers, json={**NEW_USER, "email": f"user{i}@acme.example", "full_name": f"Person {i}"})
    page = client.get("/api/v1/users?page=1&page_size=2", headers=admin_headers).json()
    assert page["total"] == 4 and len(page["items"]) == 2 and page["page_size"] == 2
    found = client.get("/api/v1/users?search=person 1", headers=admin_headers).json()
    assert [u["email"] for u in found["items"]] == ["user1@acme.example"]
    assert client.get("/api/v1/users?page_size=1000", headers=admin_headers).status_code == 422


def test_update_user_and_self_protection(client: TestClient, admin_headers: dict) -> None:
    me = client.get("/api/v1/users", headers=admin_headers).json()["items"][0]
    assert client.patch(f"/api/v1/users/{me['id']}", headers=admin_headers, json={"is_active": False}).status_code == 409
    other = client.post("/api/v1/users", headers=admin_headers, json=NEW_USER).json()
    updated = client.patch(f"/api/v1/users/{other['id']}", headers=admin_headers, json={"full_name": "Casey Renamed", "is_active": False})
    assert updated.json()["full_name"] == "Casey Renamed" and updated.json()["is_active"] is False


def test_set_roles_replaces_roles_and_protects_last_administrator(client: TestClient, admin_headers: dict) -> None:
    admin_id = client.get("/api/v1/users", headers=admin_headers).json()["items"][0]["id"]
    blocked = client.put(f"/api/v1/users/{admin_id}/roles", headers=admin_headers, json={"role_names": ["viewer"]})
    assert blocked.status_code == 409 and "administrator" in blocked.json()["error"]["message"]
    other = client.post("/api/v1/users", headers=admin_headers, json=NEW_USER).json()
    changed = client.put(f"/api/v1/users/{other['id']}/roles", headers=admin_headers, json={"role_names": ["auditor", "viewer"]})
    assert changed.json()["roles"] == ["auditor", "viewer"]
    client.put(f"/api/v1/users/{other['id']}/roles", headers=admin_headers, json={"role_names": ["administrator"]})
    assert client.put(f"/api/v1/users/{admin_id}/roles", headers=admin_headers, json={"role_names": ["viewer"]}).status_code == 200


def test_roles_and_permissions_catalog(client: TestClient, admin_headers: dict) -> None:
    roles = client.get("/api/v1/roles", headers=admin_headers).json()
    assert {r["name"] for r in roles if r["is_system"]} == {
        "viewer", "analyst", "supplier", "sustainability_lead", "auditor", "administrator", "system_service"}
    admin_role = next(r for r in roles if r["name"] == "administrator")
    catalog = client.get("/api/v1/permissions", headers=admin_headers).json()
    assert len(admin_role["permissions"]) == len(catalog) == 34


def test_custom_roles_and_system_role_protection(client: TestClient, admin_headers: dict) -> None:
    created = client.post("/api/v1/roles", headers=admin_headers, json={"name": "data_steward", "description": "Loads data", "permissions": ["ingestion:upload", "activity:read"]})
    assert created.status_code == 201 and created.json()["permissions"] == ["activity:read", "ingestion:upload"]
    assert client.post("/api/v1/roles", headers=admin_headers, json={"name": "data_steward", "permissions": []}).status_code == 409
    rid = created.json()["id"]
    updated = client.put(f"/api/v1/roles/{rid}/permissions", headers=admin_headers, json={"permissions": ["reports:read"]})
    assert updated.json()["permissions"] == ["reports:read"]
    assert client.put(f"/api/v1/roles/{rid}/permissions", headers=admin_headers, json={"permissions": ["made:up"]}).status_code == 422
    system_id = next(r["id"] for r in client.get("/api/v1/roles", headers=admin_headers).json() if r["name"] == "viewer")
    assert client.put(f"/api/v1/roles/{system_id}/permissions", headers=admin_headers, json={"permissions": []}).status_code == 409
    assert client.post("/api/v1/roles", headers=admin_headers, json={"name": "Bad Name!", "permissions": []}).status_code == 422
