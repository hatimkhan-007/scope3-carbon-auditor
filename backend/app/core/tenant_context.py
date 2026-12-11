"""Binds a database session to a tenant so PostgreSQL row-level security applies.

The context lives in `session.info` and is re-applied at the start of every transaction,
because SET LOCAL only lasts until commit or rollback.
"""
import uuid

from sqlalchemy import event, text
from sqlalchemy.engine import Connection
from sqlalchemy.orm import Session

from app.config import settings

_KEY = "rls_context"


def _apply(connection: Connection, context: dict[str, str]) -> None:
    if settings.db_app_role:
        # The role name is validated as a simple identifier in Settings.
        connection.execute(text(f'SET LOCAL ROLE "{settings.db_app_role}"'))
    connection.execute(
        text("SELECT set_config('app.current_tenant', :tenant, true), set_config('app.bypass_rls', :bypass, true)"),
        {"tenant": context["tenant"], "bypass": context["bypass"]},
    )


@event.listens_for(Session, "after_begin")
def _reapply_context(session: Session, transaction: object, connection: Connection) -> None:
    context = session.info.get(_KEY)
    if context:
        _apply(connection, context)


def apply_context(session: Session, *, tenant_id: uuid.UUID | str | None = None, bypass: bool = False) -> None:
    """Scope the session to a tenant, or (for trusted system code only) bypass tenant policies."""
    context = {"tenant": str(tenant_id) if tenant_id else "", "bypass": "on" if bypass else "off"}
    session.info[_KEY] = context
    if session.in_transaction():
        _apply(session.connection(), context)
    else:
        session.connection()  # begins the transaction; the after_begin hook applies the context


def clear_context(session: Session) -> None:
    session.info.pop(_KEY, None)
