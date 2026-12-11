import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.current_user import CurrentUser, RequestMeta
from app.core.errors import ConflictError, NotFoundError, UnprocessableError
from app.models import Role, RolePermission
from app.repositories.identity import RoleRepository, list_permissions, permissions_by_code
from app.schemas.role import RoleCreate, RoleRead
from app.services.audit_service import AuditService


def to_read(role: Role) -> RoleRead:
    return RoleRead(
        id=role.id, name=role.name, description=role.description, is_system=role.is_system,
        permissions=sorted(link.permission.code for link in role.permissions),
    )


class RoleService:
    def __init__(self, db: Session, actor: CurrentUser, meta: RequestMeta) -> None:
        self.db, self.actor, self.meta = db, actor, meta
        self.roles = RoleRepository(db, actor.tenant_id)
        self.audit = AuditService(db)

    def list_roles(self) -> list[RoleRead]:
        return [to_read(r) for r in self.roles.list_all()]

    def list_permissions(self):
        return list_permissions(self.db)

    def create(self, data: RoleCreate) -> RoleRead:
        catalog = self._catalog(data.permissions)
        role = Role(tenant_id=self.actor.tenant_id, name=data.name, description=data.description, is_system=False)
        try:
            with self.db.begin_nested():
                self.db.add(role)
                self.db.flush()
                for code in sorted(set(data.permissions)):
                    self.db.add(RolePermission(role_id=role.id, permission_id=catalog[code].id))
                self.db.flush()
        except IntegrityError as error:
            raise ConflictError("A role with that name already exists") from error
        self.audit.record(
            tenant_id=self.actor.tenant_id, action="role.created", entity_type="role", entity_id=role.id,
            actor=self.actor, meta=self.meta, record_identifier=role.name,
            new_value={"name": role.name, "permissions": sorted(set(data.permissions))},
        )
        self.db.commit()
        self.db.expire_all()
        return to_read(self._get(role.id))

    def set_permissions(self, role_id: uuid.UUID, codes: list[str]) -> RoleRead:
        role = self._get(role_id)
        if role.is_system:
            raise ConflictError("System roles cannot be modified. Create a custom role instead.")
        catalog = self._catalog(codes)
        before = sorted(link.permission.code for link in role.permissions)
        role.permissions.clear()
        self.db.flush()
        for code in sorted(set(codes)):
            self.db.add(RolePermission(role_id=role.id, permission_id=catalog[code].id))
        self.audit.record(
            tenant_id=self.actor.tenant_id, action="role.permissions_changed", entity_type="role", entity_id=role.id,
            actor=self.actor, meta=self.meta, record_identifier=role.name,
            previous_value={"permissions": before}, new_value={"permissions": sorted(set(codes))},
        )
        self.db.commit()
        self.db.expire_all()
        return to_read(self._get(role_id))

    def _get(self, role_id: uuid.UUID) -> Role:
        role = self.roles.get(role_id)
        if role is None:
            raise NotFoundError("Role")
        return role

    def _catalog(self, codes: list[str]):
        unique = sorted(set(codes))
        found = permissions_by_code(self.db, unique)
        missing = [c for c in unique if c not in found]
        if missing:
            raise UnprocessableError(f"Unknown permission: {', '.join(missing)}")
        return found
