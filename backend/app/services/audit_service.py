"""Writes audit events and verifies the per-tenant hash chain.

Every event stores the hash of the previous event for the same tenant plus its own hash, so
changing or removing a historical event breaks the chain. The database additionally rejects
UPDATE, DELETE and TRUNCATE on audit_events (migration 0001), and the application role has
no such privileges (migration 0003).
"""
import hashlib
import ipaddress
import json
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.current_user import CurrentUser, RequestMeta
from app.models import AuditEvent


def to_jsonable(value: Any) -> Any:
    """Convert values (UUIDs, dates, enums) into plain JSON data."""
    if value is None:
        return None
    return json.loads(json.dumps(value, default=lambda o: o.value if hasattr(o, "value") else str(o)))


def normalize_ip(value: Any) -> str | None:
    if value is None:
        return None
    try:
        return str(ipaddress.ip_address(str(value).split("/")[0]))
    except ValueError:
        return None


def _iso(moment: datetime) -> str:
    return moment.astimezone(UTC).isoformat(timespec="microseconds")


def _hash_payload(fields: dict[str, Any]) -> str:
    canonical = json.dumps(fields, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def event_hash(event: AuditEvent) -> str:
    return _hash_payload(
        {
            "tenant_id": str(event.tenant_id),
            "occurred_at": _iso(event.occurred_at),
            "user_id": str(event.user_id) if event.user_id else None,
            "user_email": event.user_email,
            "user_role": event.user_role,
            "action": event.action,
            "entity_type": event.entity_type,
            "entity_id": event.entity_id,
            "reporting_period_id": str(event.reporting_period_id) if event.reporting_period_id else None,
            "record_identifier": event.record_identifier,
            "previous_value": event.previous_value,
            "new_value": event.new_value,
            "calculation_version": event.calculation_version,
            "emission_factor_id": str(event.emission_factor_id) if event.emission_factor_id else None,
            "emission_factor_version": event.emission_factor_version,
            "engine_version": event.engine_version,
            "ip_address": normalize_ip(event.ip_address),
            "previous_hash": event.previous_hash,
        }
    )


@dataclass(frozen=True)
class ChainResult:
    ok: bool
    events_checked: int
    first_invalid_sequence: int | None = None


class AuditService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def record(
        self,
        *,
        tenant_id: uuid.UUID,
        action: str,
        entity_type: str,
        entity_id: str | uuid.UUID | None = None,
        actor: CurrentUser | None = None,
        meta: RequestMeta | None = None,
        user_id: uuid.UUID | None = None,
        user_email: str | None = None,
        user_role: str | None = None,
        reporting_period_id: uuid.UUID | None = None,
        record_identifier: str | None = None,
        previous_value: Any = None,
        new_value: Any = None,
        calculation_version: int | None = None,
        emission_factor_id: uuid.UUID | None = None,
        emission_factor_version: str | None = None,
        engine_version: str | None = None,
    ) -> AuditEvent:
        if actor is not None:
            user_id, user_email, user_role = actor.id, actor.email, actor.role_label
        # Serialize chain writes for this tenant until the transaction ends.
        self.db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"), {"key": str(tenant_id)})
        previous_hash = self.db.scalar(
            select(AuditEvent.record_hash)
            .where(AuditEvent.tenant_id == tenant_id)
            .order_by(AuditEvent.sequence.desc())
            .limit(1)
        )
        event = AuditEvent(
            tenant_id=tenant_id,
            occurred_at=datetime.now(UTC),
            user_id=user_id,
            user_email=user_email,
            user_role=user_role,
            action=action,
            entity_type=entity_type,
            entity_id=str(entity_id) if entity_id is not None else None,
            reporting_period_id=reporting_period_id,
            record_identifier=record_identifier,
            previous_value=to_jsonable(previous_value),
            new_value=to_jsonable(new_value),
            calculation_version=calculation_version,
            emission_factor_id=emission_factor_id,
            emission_factor_version=emission_factor_version,
            engine_version=engine_version,
            ip_address=normalize_ip(meta.ip) if meta else None,
            previous_hash=previous_hash,
        )
        event.record_hash = event_hash(event)
        self.db.add(event)
        self.db.flush()
        return event

    def verify_chain(self, tenant_id: uuid.UUID) -> ChainResult:
        events = self.db.scalars(
            select(AuditEvent).where(AuditEvent.tenant_id == tenant_id).order_by(AuditEvent.sequence)
        ).all()
        expected_previous: str | None = None
        for event in events:
            if event.previous_hash != expected_previous or event.record_hash != event_hash(event):
                return ChainResult(False, len(events), event.sequence)
            expected_previous = event.record_hash
        return ChainResult(True, len(events))
