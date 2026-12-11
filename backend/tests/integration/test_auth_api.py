from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.core.security import create_access_token
from tests.conftest import PASSWORD, Org, auth_headers, login


def test_login_returns_tokens_and_me_reflects_the_user(client: TestClient, org: Org) -> None:
    tokens = login(client, org.admin_email)
    assert tokens["token_type"] == "bearer" and tokens["expires_in"] == settings.access_token_expire_minutes * 60
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tokens['access_token']}"}).json()
    assert me["email"] == org.admin_email
    assert me["roles"] == ["administrator"]
    assert me["tenant"]["slug"] == "acme"
    assert "users:manage" in me["permissions"]


def test_login_email_is_case_insensitive(client: TestClient, org: Org) -> None:
    login(client, org.admin_email.upper())


def test_wrong_password_and_unknown_email_give_the_same_error(client: TestClient, org: Org) -> None:
    wrong = client.post("/api/v1/auth/token", data={"username": org.admin_email, "password": "Wrong-Password-1!"})
    unknown = client.post("/api/v1/auth/token", data={"username": "nobody@acme.example", "password": "Wrong-Password-1!"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()
    assert wrong.json()["error"]["code"] == "unauthorized"


def test_inactive_user_cannot_sign_in(client: TestClient, org: Org) -> None:
    email = org.add_user("dormant", "viewer", active=False)
    response = client.post("/api/v1/auth/token", data={"username": email, "password": PASSWORD})
    assert response.status_code == 401


def test_failed_login_is_rate_limited(client: TestClient, org: Org) -> None:
    for _ in range(settings.login_max_attempts):
        assert client.post("/api/v1/auth/token", data={"username": org.admin_email, "password": "bad"}).status_code == 401
    blocked = client.post("/api/v1/auth/token", data={"username": org.admin_email, "password": PASSWORD})
    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "rate_limited"
    assert int(blocked.headers["Retry-After"]) > 0


def test_protected_endpoints_require_a_valid_token(client: TestClient) -> None:
    missing = client.get("/api/v1/auth/me")
    assert missing.status_code == 401 and missing.headers["WWW-Authenticate"] == "Bearer"
    assert client.get("/api/v1/auth/me", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_expired_access_token_is_rejected(client: TestClient, org: Org, db) -> None:
    from sqlalchemy import select
    from app.models import User
    user = db.scalar(select(User).where(User.email == org.admin_email))
    token, _ = create_access_token(user.id, user.tenant_id, expires_in=timedelta(seconds=-1))
    response = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401 and "expired" in response.json()["error"]["message"]


def test_token_for_a_deactivated_user_stops_working(client: TestClient, org: Org, admin_headers: dict) -> None:
    email = org.add_user("temp", "viewer")
    headers = auth_headers(client, email)
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 200
    users = client.get("/api/v1/users", headers=admin_headers).json()["items"]
    uid = next(u["id"] for u in users if u["email"] == email)
    assert client.patch(f"/api/v1/users/{uid}", json={"is_active": False}, headers=admin_headers).status_code == 200
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401


def test_refresh_rotates_tokens(client: TestClient, org: Org) -> None:
    first = login(client, org.admin_email)
    second = client.post("/api/v1/auth/refresh", json={"refresh_token": first["refresh_token"]})
    assert second.status_code == 200
    assert second.json()["refresh_token"] != first["refresh_token"]
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {second.json()['access_token']}"}).status_code == 200


def test_reusing_a_refresh_token_revokes_the_whole_session_family(client: TestClient, org: Org) -> None:
    first = login(client, org.admin_email)
    second = client.post("/api/v1/auth/refresh", json={"refresh_token": first["refresh_token"]}).json()
    replay = client.post("/api/v1/auth/refresh", json={"refresh_token": first["refresh_token"]})
    assert replay.status_code == 401 and "already been used" in replay.json()["error"]["message"]
    legit_but_revoked = client.post("/api/v1/auth/refresh", json={"refresh_token": second["refresh_token"]})
    assert legit_but_revoked.status_code == 401


def test_unknown_refresh_token_is_rejected(client: TestClient, org: Org) -> None:
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": "x" * 40}).status_code == 401


def test_logout_revokes_the_refresh_token(client: TestClient, org: Org) -> None:
    tokens = login(client, org.admin_email)
    assert client.post("/api/v1/auth/logout", json={"refresh_token": tokens["refresh_token"]}).status_code == 204
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}).status_code == 401


def test_logout_with_unknown_token_reveals_nothing(client: TestClient) -> None:
    assert client.post("/api/v1/auth/logout", json={"refresh_token": "y" * 40}).status_code == 204


def test_change_password_signs_out_other_sessions(client: TestClient, org: Org) -> None:
    tokens = login(client, org.admin_email)
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    new_password = "Another-Str0ng-Passw0rd!"
    assert client.post("/api/v1/auth/change-password", headers=headers,
                       json={"current_password": PASSWORD, "new_password": new_password}).status_code == 204
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}).status_code == 401
    assert client.post("/api/v1/auth/token", data={"username": org.admin_email, "password": PASSWORD}).status_code == 401
    login(client, org.admin_email, new_password)


def test_change_password_requires_the_current_password_and_a_strong_new_one(client: TestClient, org: Org, admin_headers: dict) -> None:
    wrong = client.post("/api/v1/auth/change-password", headers=admin_headers,
                        json={"current_password": "nope", "new_password": "Another-Str0ng-Passw0rd!"})
    assert wrong.status_code == 401
    weak = client.post("/api/v1/auth/change-password", headers=admin_headers,
                       json={"current_password": PASSWORD, "new_password": "short"})
    assert weak.status_code == 422 and weak.json()["error"]["code"] == "validation_error"


def test_self_registration_is_disabled_by_default(client: TestClient) -> None:
    response = client.post("/api/v1/auth/register", json={
        "organization_name": "New Co", "slug": "new-co", "admin_email": "a@new-co.example",
        "admin_name": "New Admin", "password": PASSWORD})
    assert response.status_code == 403


def test_self_registration_when_enabled_creates_a_working_tenant(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "allow_self_registration", True)
    body = {"organization_name": "New Co", "slug": "new-co", "admin_email": "a@new-co.example",
            "admin_name": "New Admin", "password": PASSWORD}
    created = client.post("/api/v1/auth/register", json=body)
    assert created.status_code == 201 and created.json()["slug"] == "new-co"
    me = client.get("/api/v1/auth/me", headers=auth_headers(client, "a@new-co.example")).json()
    assert me["roles"] == ["administrator"] and me["tenant"]["name"] == "New Co"
    assert client.post("/api/v1/auth/register", json=body).status_code == 409


def test_registration_rejects_weak_passwords(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "allow_self_registration", True)
    response = client.post("/api/v1/auth/register", json={
        "organization_name": "Weak Co", "slug": "weak-co", "admin_email": "a@weak-co.example",
        "admin_name": "Weak Admin", "password": "password"})
    assert response.status_code == 422
