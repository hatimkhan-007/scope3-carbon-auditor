import pytest
from sqlalchemy import select

from app import seed
from app.config import settings
from app.models import Supplier, User
from tests.conftest import new_session, reset_rls


def run_seed(connection) -> dict:
    session = new_session(connection)
    try:
        return seed.seed(session)
    finally:
        session.close()
        reset_rls(connection)


def test_seed_creates_illustrative_data_and_is_idempotent(client, connection, db) -> None:
    assert run_seed(connection)["status"] == "seeded"
    assert run_seed(connection)["status"] == "already_seeded"
    users = db.scalars(select(User).where(User.email.like("%@northwind-demo.example"))).all()
    assert len(users) == 7
    assert db.scalars(select(Supplier)).all().__len__() == 5
    assert all("illustrative" in s.name for s in db.scalars(select(Supplier)))
    login = client.post("/api/v1/auth/token", data={"username": "lead@northwind-demo.example", "password": seed.DEMO_PASSWORD})
    assert login.status_code == 200


def test_seed_is_refused_outside_development(connection, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "app_env", "production")
    with pytest.raises(RuntimeError, match="development"):
        run_seed(connection)
