from fastapi.testclient import TestClient

from tests.conftest import Org


def assert_envelope(response, status: int, code: str) -> dict:
    assert response.status_code == status
    body = response.json()
    assert set(body) == {"error"} and set(body["error"]) == {"code", "message", "details"}
    assert body["error"]["code"] == code
    return body["error"]


def test_unknown_route_uses_the_envelope(client: TestClient) -> None:
    assert_envelope(client.get("/api/v1/nope"), 404, "not_found")


def test_wrong_method_uses_the_envelope(client: TestClient) -> None:
    assert_envelope(client.delete("/api/v1/system/status"), 405, "method_not_allowed")


def test_validation_errors_list_the_failing_fields(client: TestClient, admin_headers: dict) -> None:
    error = assert_envelope(client.post("/api/v1/entities", headers=admin_headers, json={"name": "x", "country_code": "zz"}), 422, "validation_error")
    assert {d["field"] for d in error["details"]} == {"name", "country_code"}


def test_unauthenticated_and_forbidden_use_the_envelope(client: TestClient, org: Org) -> None:
    assert_envelope(client.get("/api/v1/users"), 401, "unauthorized")
    viewer = client.post("/api/v1/auth/token", data={"username": org.add_user("v", "viewer"), "password": "Str0ng-Test-Passw0rd!"}).json()
    forbidden = client.get("/api/v1/users", headers={"Authorization": f"Bearer {viewer['access_token']}"})
    assert_envelope(forbidden, 403, "forbidden")


def test_malformed_uuid_is_a_validation_error(client: TestClient, admin_headers: dict) -> None:
    assert_envelope(client.get("/api/v1/reporting-periods/not-a-uuid", headers=admin_headers), 422, "validation_error")


def test_unexpected_errors_do_not_leak_internals(org: Org, connection) -> None:
    from fastapi.testclient import TestClient as Client
    from app.main import app

    def boom() -> None:
        raise RuntimeError("secret internal detail")

    app.add_api_route("/__boom", boom)
    try:
        response = Client(app, raise_server_exceptions=False).get("/__boom")
    finally:
        app.router.routes.pop()
    error = assert_envelope(response, 500, "internal_error")
    assert "secret" not in error["message"]
