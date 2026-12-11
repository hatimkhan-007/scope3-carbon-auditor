"""Test configuration.

Integration tests run against a real PostgreSQL database, never the development database.
The schema is rebuilt from the Alembic migrations at the start of the session, which also
verifies that the migrations work. Each test runs inside a transaction that is rolled back.
"""
import os
import uuid
from collections.abc import Generator
from pathlib import Path

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://omniscope:omniscope@localhost:5432/omniscope_test",
)
# Must be set before the application modules are imported.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["APP_ENV"] = "test"
os.environ["SECRET_KEY"] = "test-secret-key-that-is-long-enough-for-hs256-signing"
os.environ["BCRYPT_ROUNDS"] = "4"  # fast hashing for tests only
os.environ["ALLOW_SELF_REGISTRATION"] = "false"

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select, text  # noqa: E402
from sqlalchemy.engine import Connection  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.rate_limit import login_limiter  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.core.tenant_context import apply_context  # noqa: E402
from app.database import engine, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Role, Tenant, User, UserRole  # noqa: E402
from app.services.provisioning_service import ProvisioningService  # noqa: E402

BACKEND_DIR = Path(__file__).resolve().parent.parent
PASSWORD = "Str0ng-Test-Passw0rd!"


def alembic_config() -> Config:
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    return config


@pytest.fixture(scope="session")
def migrated_database() -> Generator[None, None, None]:
    with engine.begin() as connection:
        connection.execute(text("DROP SCHEMA public CASCADE"))
        connection.execute(text("CREATE SCHEMA public"))
    command.upgrade(alembic_config(), "head")
    yield


def new_session(connection: Connection) -> Session:
    return Session(bind=connection, join_transaction_mode="create_savepoint")


def reset_rls(connection: Connection) -> None:
    """Return the shared test connection to a plain superuser context."""
    connection.exec_driver_sql("RESET ROLE")
    connection.exec_driver_sql("SELECT set_config('app.current_tenant', '', true), set_config('app.bypass_rls', 'off', true)")


@pytest.fixture
def connection(migrated_database: None) -> Generator[Connection, None, None]:
    conn = engine.connect()
    transaction = conn.begin()
    try:
        yield conn
    finally:
        transaction.rollback()
        conn.close()


@pytest.fixture
def db(connection: Connection) -> Generator[Session, None, None]:
    """A superuser session (row-level security does not apply) for arranging test data."""
    session = new_session(connection)
    try:
        yield session
    finally:
        session.close()


@pytest.fixture(autouse=True)
def _reset_rate_limiter() -> None:
    login_limiter.reset()


@pytest.fixture
def client(connection: Connection) -> Generator[TestClient, None, None]:
    """API client whose requests run as the restricted application role inside the test transaction."""

    def override_get_db() -> Generator[Session, None, None]:
        session = new_session(connection)
        try:
            yield session
        finally:
            session.close()
            reset_rls(connection)

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


# -- data helpers -----------------------------------------------------------------------------


class Org:
    def __init__(self, tenant_id: uuid.UUID, slug: str, connection: Connection) -> None:
        self.tenant_id, self.slug, self.connection = tenant_id, slug, connection
        self.admin_email = f"admin@{slug}.example"

    def add_user(self, local: str, role: str, supplier_id: uuid.UUID | None = None, active: bool = True) -> str:
        email = f"{local}@{self.slug}.example"
        session = new_session(self.connection)
        try:
            apply_context(session, bypass=True)
            user = User(
                tenant_id=self.tenant_id, email=email, full_name=local.title(), supplier_id=supplier_id,
                hashed_password=hash_password(PASSWORD), is_active=active,
            )
            session.add(user)
            session.flush()
            role_row = session.scalar(select(Role).where(Role.tenant_id == self.tenant_id, Role.name == role))
            session.add(UserRole(user_id=user.id, role_id=role_row.id))
            session.commit()
        finally:
            session.close()
            reset_rls(self.connection)
        return email


def make_org(connection: Connection, slug: str = "acme") -> Org:
    session = new_session(connection)
    try:
        tenant, _ = ProvisioningService(session).provision_tenant(
            organization_name=f"{slug.title()} Ltd", slug=slug, admin_email=f"admin@{slug}.example",
            admin_name="Admin User", admin_password=PASSWORD,
        )
        tenant_id = tenant.id
    finally:
        session.close()
        reset_rls(connection)
    return Org(tenant_id, slug, connection)


@pytest.fixture
def org(connection: Connection) -> Org:
    return make_org(connection, "acme")


@pytest.fixture
def other_org(connection: Connection) -> Org:
    return make_org(connection, "globex")


def login(client: TestClient, email: str, password: str = PASSWORD) -> dict:
    response = client.post("/api/v1/auth/token", data={"username": email, "password": password})
    assert response.status_code == 200, response.text
    return response.json()


def auth_headers(client: TestClient, email: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {login(client, email)['access_token']}"}


@pytest.fixture
def admin_headers(client: TestClient, org: Org) -> dict[str, str]:
    return auth_headers(client, org.admin_email)


def tenant_row(db: Session, tenant_id: uuid.UUID) -> Tenant:
    return db.get(Tenant, tenant_id)
