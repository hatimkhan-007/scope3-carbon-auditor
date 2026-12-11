import uuid
from dataclasses import dataclass, field


@dataclass(frozen=True)
class CurrentUser:
    """The authenticated caller, resolved from a verified access token and the database."""

    id: uuid.UUID
    tenant_id: uuid.UUID
    email: str
    full_name: str
    supplier_id: uuid.UUID | None = None
    roles: frozenset[str] = field(default_factory=frozenset)
    permissions: frozenset[str] = field(default_factory=frozenset)

    @property
    def is_supplier_user(self) -> bool:
        return self.supplier_id is not None

    @property
    def role_label(self) -> str:
        return ",".join(sorted(self.roles))

    def has(self, permission: str) -> bool:
        return permission in self.permissions


@dataclass(frozen=True)
class RequestMeta:
    """Network details of the request, recorded in audit events and refresh tokens."""

    ip: str | None = None
    user_agent: str | None = None
