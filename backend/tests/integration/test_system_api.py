from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_db_health_connected(migrated_database: None) -> None:
    response = client.get("/db-health")
    assert response.status_code == 200
    assert response.json()["status"] == "connected"


def test_system_status_reports_database(migrated_database: None) -> None:
    response = client.get("/api/v1/system/status")
    body = response.json()
    assert response.status_code == 200
    assert body["status"] == "ok"
    assert body["database"]["connected"] is True


def test_openapi_docs_are_served() -> None:
    assert client.get("/docs").status_code == 200
    assert "/api/v1/system/status" in client.get("/openapi.json").json()["paths"]
