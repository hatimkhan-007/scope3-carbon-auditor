from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.models import ReportingPeriod
from app.models.enums import PeriodStatus
from tests.conftest import Org, auth_headers

BODY = {"fiscal_year": 2026, "start_date": "2026-01-01", "end_date": "2026-12-31"}


@pytest.fixture
def entity(client: TestClient, admin_headers: dict) -> str:
    return client.get("/api/v1/entities", headers=admin_headers).json()["items"][0]["id"]


@pytest.fixture
def period(client: TestClient, admin_headers: dict, entity: str) -> dict:
    return client.post("/api/v1/reporting-periods", headers=admin_headers, json={**BODY, "entity_id": entity}).json()


def force_status(db, period_id: str, status: PeriodStatus) -> None:
    row = db.get(ReportingPeriod, period_id)
    row.status = status
    db.commit()


# -- entities ----------------------------------------------------------------------------------


def test_default_entity_is_created_with_the_organization(client: TestClient, admin_headers: dict) -> None:
    items = client.get("/api/v1/entities", headers=admin_headers).json()["items"]
    assert [e["name"] for e in items] == ["Acme Ltd"]


def test_entity_crud_and_validation(client: TestClient, admin_headers: dict, entity: str) -> None:
    created = client.post("/api/v1/entities", headers=admin_headers, json={
        "name": "Acme Europe GmbH", "country_code": "DE", "parent_entity_id": entity, "consolidation_approach": "equity_share"})
    assert created.status_code == 201 and created.json()["consolidation_approach"] == "equity_share"
    assert client.post("/api/v1/entities", headers=admin_headers, json={"name": "Acme Europe GmbH"}).status_code == 409
    assert client.post("/api/v1/entities", headers=admin_headers, json={"name": "Bad", "country_code": "deu"}).status_code == 422
    eid = created.json()["id"]
    renamed = client.patch(f"/api/v1/entities/{eid}", headers=admin_headers, json={"name": "Acme DACH GmbH", "is_active": False})
    assert renamed.json()["name"] == "Acme DACH GmbH" and renamed.json()["is_active"] is False
    assert client.get("/api/v1/entities?active_only=true", headers=admin_headers).json()["total"] == 1
    assert client.get("/api/v1/entities?search=dach", headers=admin_headers).json()["total"] == 1


# -- periods -----------------------------------------------------------------------------------


def test_create_period_defaults(client: TestClient, period: dict) -> None:
    assert period["name"] == "FY2026" and period["status"] == "draft"
    assert period["calculation_status"] == "not_started" and period["approval_status"] == "not_requested"
    assert period["consolidation_approach"] == "operational_control" and period["locked_at"] is None
    assert period["allowed_next_statuses"] == ["data_collection"]


def test_period_validation(client: TestClient, admin_headers: dict, entity: str, period: dict) -> None:
    dup = client.post("/api/v1/reporting-periods", headers=admin_headers, json={**BODY, "entity_id": entity})
    assert dup.status_code == 409 and "2026" in dup.json()["error"]["message"]
    backwards = client.post("/api/v1/reporting-periods", headers=admin_headers, json={**BODY, "fiscal_year": 2027, "end_date": "2026-01-01", "entity_id": entity})
    assert backwards.status_code == 422
    assert client.post("/api/v1/reporting-periods", headers=admin_headers, json={**BODY, "fiscal_year": 1900, "entity_id": entity}).status_code == 422


def test_period_cannot_be_created_for_an_inactive_entity(client: TestClient, admin_headers: dict, entity: str) -> None:
    other = client.post("/api/v1/entities", headers=admin_headers, json={"name": "Dormant Ltd"}).json()["id"]
    client.patch(f"/api/v1/entities/{other}", headers=admin_headers, json={"is_active": False})
    assert client.post("/api/v1/reporting-periods", headers=admin_headers, json={**BODY, "entity_id": other}).status_code == 422


def test_list_filters(client: TestClient, admin_headers: dict, entity: str, period: dict) -> None:
    client.post("/api/v1/reporting-periods", headers=admin_headers, json={**BODY, "fiscal_year": 2025, "start_date": "2025-01-01", "end_date": "2025-12-31", "entity_id": entity})
    assert [p["fiscal_year"] for p in client.get("/api/v1/reporting-periods", headers=admin_headers).json()["items"]] == [2026, 2025]
    assert client.get("/api/v1/reporting-periods?fiscal_year=2025", headers=admin_headers).json()["total"] == 1
    assert client.get("/api/v1/reporting-periods?status=draft", headers=admin_headers).json()["total"] == 2
    assert client.get("/api/v1/reporting-periods?status=locked", headers=admin_headers).json()["total"] == 0
    assert client.get("/api/v1/reporting-periods?status=bogus", headers=admin_headers).status_code == 422


def test_update_period(client: TestClient, admin_headers: dict, period: dict) -> None:
    pid = period["id"]
    assert client.patch(f"/api/v1/reporting-periods/{pid}", headers=admin_headers, json={"name": "Fiscal 2026"}).json()["name"] == "Fiscal 2026"
    assert client.patch(f"/api/v1/reporting-periods/{pid}", headers=admin_headers, json={"end_date": "2025-01-01"}).status_code == 422


def test_forward_lifecycle_is_enforced_one_step_at_a_time(client: TestClient, admin_headers: dict, period: dict) -> None:
    pid = period["id"]
    def go(target: str):
        return client.post(f"/api/v1/reporting-periods/{pid}/transition", headers=admin_headers, json={"target_status": target})
    assert go("approved").status_code == 409
    assert go("locked").status_code == 409
    moved = go("data_collection")
    assert moved.status_code == 200 and moved.json()["status"] == "data_collection"
    assert go("calculated").status_code == 409 and "calculation run" in go("calculated").json()["error"]["message"]
    assert go("pending_review").status_code == 409


def test_structure_is_frozen_once_calculated(client: TestClient, admin_headers: dict, period: dict, db) -> None:
    pid = period["id"]
    force_status(db, pid, PeriodStatus.CALCULATED)
    assert client.patch(f"/api/v1/reporting-periods/{pid}", headers=admin_headers, json={"start_date": "2026-02-01"}).status_code == 409
    assert client.patch(f"/api/v1/reporting-periods/{pid}", headers=admin_headers, json={"name": "Renamed"}).status_code == 200


def test_transition_permissions_follow_roles(client: TestClient, org: Org, admin_headers: dict, period: dict, db) -> None:
    pid = period["id"]
    analyst = auth_headers(client, org.add_user("ana", "analyst"))
    lead = auth_headers(client, org.add_user("lea", "sustainability_lead"))
    force_status(db, pid, PeriodStatus.CALCULATED)
    submit = client.post(f"/api/v1/reporting-periods/{pid}/transition", headers=analyst, json={"target_status": "pending_review"})
    assert submit.status_code == 200 and submit.json()["approval_status"] == "pending"
    assert submit.json()["allowed_next_statuses"] == []  # analyst cannot approve or reject
    denied = client.post(f"/api/v1/reporting-periods/{pid}/transition", headers=analyst, json={"target_status": "approved"})
    assert denied.status_code == 403 and "periods:approve" in denied.json()["error"]["message"]
    approved = client.post(f"/api/v1/reporting-periods/{pid}/transition", headers=lead, json={"target_status": "approved"})
    assert approved.json()["status"] == "approved" and approved.json()["approval_status"] == "approved"
    assert approved.json()["allowed_next_statuses"] == ["locked"]


def test_rejecting_a_period_in_review_returns_it_to_data_collection(client: TestClient, org: Org, period: dict, db) -> None:
    lead = auth_headers(client, org.add_user("lea", "sustainability_lead"))
    force_status(db, period["id"], PeriodStatus.PENDING_REVIEW)
    rejected = client.post(f"/api/v1/reporting-periods/{period['id']}/transition", headers=lead, json={"target_status": "data_collection", "comment": "Missing freight data"})
    assert rejected.json()["status"] == "data_collection" and rejected.json()["approval_status"] == "rejected"


def test_lock_requires_approval_and_permission(client: TestClient, org: Org, admin_headers: dict, period: dict, db) -> None:
    pid = period["id"]
    analyst = auth_headers(client, org.add_user("ana", "analyst"))
    lead = auth_headers(client, org.add_user("lea", "sustainability_lead"))
    assert client.post(f"/api/v1/reporting-periods/{pid}/lock", headers=lead).status_code == 409  # still a draft
    force_status(db, pid, PeriodStatus.APPROVED)
    assert client.post(f"/api/v1/reporting-periods/{pid}/lock", headers=analyst).status_code == 403
    locked = client.post(f"/api/v1/reporting-periods/{pid}/lock", headers=lead)
    assert locked.status_code == 200
    body = locked.json()
    assert body["status"] == "locked" and body["locked_at"] is not None and body["locked_by"] is not None
    assert body["allowed_next_statuses"] == []


def test_locked_periods_are_immutable(client: TestClient, admin_headers: dict, period: dict, db) -> None:
    pid = period["id"]
    force_status(db, pid, PeriodStatus.LOCKED)
    assert client.patch(f"/api/v1/reporting-periods/{pid}", headers=admin_headers, json={"name": "Edited"}).status_code == 409
    for target in ("data_collection", "approved", "locked"):
        response = client.post(f"/api/v1/reporting-periods/{pid}/transition", headers=admin_headers, json={"target_status": target})
        assert response.status_code == 409 and "locked" in response.json()["error"]["message"]
    assert client.post(f"/api/v1/reporting-periods/{pid}/lock", headers=admin_headers).status_code == 409
