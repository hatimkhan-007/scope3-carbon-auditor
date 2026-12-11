"""Creates tenants with their system roles and first administrator, and keeps the
permission catalog in sync with the code."""
import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.current_user import RequestMeta
from app.core.errors import ConflictError
from app.core.permissions import DEFAULT_ROLE_PERMISSIONS, PERMISSIONS, ROLE_DESCRIPTIONS
from app.core.security import hash_password
from app.core.tenant_context import apply_context
from app.models import Permission, ReportingEntity, Role, RolePermission, Tenant, User, UserRole
from app.models.enums import SystemRole
from app.services.audit_service import AuditService


def sync_permission_catalog(db: Session) -> dict[str, Permission]:
    """Insert missing permissions and refresh descriptions. Idempotent; never deletes."""
    existing = {p.code: p for p in db.scalars(select(Permission)).all()}
    for code, (module, description) in PERMISSIONS.items():
        row = existing.get(code)
        if row is None:
            row = Permission(code=code, module=module, description=description)
            db.add(row)
            existing[code] = row
        else:
            row.module, row.description = module, description
    db.flush()
    return existing


def create_system_roles(db: Session, tenant_id: uuid.UUID, catalog: dict[str, Permission]) -> dict[SystemRole, Role]:
    roles: dict[SystemRole, Role] = {}
    for system_role, codes in DEFAULT_ROLE_PERMISSIONS.items():
        role = Role(
            tenant_id=tenant_id,
            name=system_role.value,
            description=ROLE_DESCRIPTIONS[system_role],
            is_system=True,
        )
        db.add(role)
        db.flush()
        for code in sorted(codes):
            db.add(RolePermission(role_id=role.id, permission_id=catalog[code].id))
        roles[system_role] = role
    db.flush()
    return roles


class ProvisioningService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def provision_tenant(
        self,
        *,
        organization_name: str,
        slug: str,
        admin_email: str,
        admin_name: str,
        admin_password: str,
        meta: RequestMeta | None = None,
    ) -> tuple[Tenant, User]:
        """Create a tenant, its seven system roles, a first administrator and a default entity."""
        apply_context(self.db, bypass=True)
        catalog = sync_permission_catalog(self.db)
        try:
            with self.db.begin_nested():
                tenant = Tenant(name=organization_name, slug=slug)
                self.db.add(tenant)
                self.db.flush()
                roles = create_system_roles(self.db, tenant.id, catalog)
                admin = User(
                    tenant_id=tenant.id,
                    email=admin_email.strip().lower(),
                    full_name=admin_name,
                    hashed_password=hash_password(admin_password),
                )
                self.db.add(admin)
                self.db.flush()
                self.db.add(UserRole(user_id=admin.id, role_id=roles[SystemRole.ADMINISTRATOR].id))
                self.db.add(ReportingEntity(tenant_id=tenant.id, name=organization_name))
                self.db.flush()
        except IntegrityError as error:
            self.db.rollback()
            raise ConflictError("That organization identifier or email address is already in use") from error
        AuditService(self.db).record(
            tenant_id=tenant.id,
            action="tenant.registered",
            entity_type="tenant",
            entity_id=tenant.id,
            user_id=admin.id,
            user_email=admin.email,
            user_role=SystemRole.ADMINISTRATOR.value,
            meta=meta,
            new_value={"name": tenant.name, "slug": tenant.slug},
        )
        self.db.commit()
        return tenant, admin
