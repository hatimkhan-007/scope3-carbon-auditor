import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.current_user import CurrentUser, RequestMeta
from app.core.errors import ConflictError, ForbiddenError, NotFoundError, UnprocessableError
from app.core.security import hash_password
from app.models import Supplier, User, UserRole
from app.models.enums import SystemRole
from app.repositories.identity import RoleRepository, UserRepository
from app.schemas.common import PageParams
from app.schemas.user import UserCreate, UserRead, UserUpdate
from app.services.audit_service import AuditService

ADMIN = SystemRole.ADMINISTRATOR.value
SUPPLIER = SystemRole.SUPPLIER.value


def to_read(user: User) -> UserRead:
    return UserRead(
        id=user.id, email=user.email, full_name=user.full_name, is_active=user.is_active,
        supplier_id=user.supplier_id, roles=sorted(link.role.name for link in user.roles),
        last_login_at=user.last_login_at, created_at=user.created_at,
    )


class UserService:
    def __init__(self, db: Session, actor: CurrentUser, meta: RequestMeta) -> None:
        self.db, self.actor, self.meta = db, actor, meta
        self.users = UserRepository(db, actor.tenant_id)
        self.roles = RoleRepository(db, actor.tenant_id)
        self.audit = AuditService(db)

    def list_users(self, params: PageParams, search: str | None, is_active: bool | None):
        items, total = self.users.list(params, search, is_active)
        return [to_read(u) for u in items], total

    def get(self, user_id: uuid.UUID) -> User:
        user = self.users.get(user_id)
        if user is None:
            raise NotFoundError("User")
        return user

    def create(self, data: UserCreate) -> User:
        roles = self._resolve_roles(data.role_names)
        self._validate_supplier_binding(data.role_names, data.supplier_id)
        user = User(
            tenant_id=self.actor.tenant_id,
            email=data.email.strip().lower(),
            full_name=data.full_name,
            hashed_password=hash_password(data.password),
            supplier_id=data.supplier_id,
        )
        try:
            with self.db.begin_nested():
                self.db.add(user)
                self.db.flush()
                for role in roles:
                    self.db.add(UserRole(user_id=user.id, role_id=role.id, assigned_by=self.actor.id))
                self.db.flush()
        except IntegrityError as error:
            raise ConflictError("A user with that email address already exists") from error
        self.audit.record(
            tenant_id=self.actor.tenant_id, action="user.created", entity_type="user", entity_id=user.id,
            actor=self.actor, meta=self.meta, record_identifier=user.email,
            new_value={"email": user.email, "roles": sorted(data.role_names), "supplier_id": data.supplier_id},
        )
        self.db.commit()
        self.db.expire_all()
        return self.get(user.id)

    def update(self, user_id: uuid.UUID, data: UserUpdate) -> User:
        user = self.get(user_id)
        before = {"full_name": user.full_name, "is_active": user.is_active}
        if data.is_active is False and user.is_active:
            if user.id == self.actor.id:
                raise ConflictError("You cannot deactivate your own account")
            self._ensure_not_last_admin(user)
        if data.full_name is not None:
            user.full_name = data.full_name
        if data.is_active is not None:
            user.is_active = data.is_active
        self.audit.record(
            tenant_id=self.actor.tenant_id, action="user.updated", entity_type="user", entity_id=user.id,
            actor=self.actor, meta=self.meta, record_identifier=user.email, previous_value=before,
            new_value={"full_name": user.full_name, "is_active": user.is_active},
        )
        self.db.commit()
        self.db.expire_all()
        return self.get(user_id)

    def set_roles(self, user_id: uuid.UUID, role_names: list[str]) -> User:
        user = self.get(user_id)
        roles = self._resolve_roles(role_names)
        self._validate_supplier_binding(role_names, user.supplier_id)
        before = sorted(link.role.name for link in user.roles)
        if ADMIN in before and ADMIN not in role_names and user.is_active:
            self._ensure_not_last_admin(user)
        user.roles.clear()
        self.db.flush()
        for role in roles:
            self.db.add(UserRole(user_id=user.id, role_id=role.id, assigned_by=self.actor.id))
        self.audit.record(
            tenant_id=self.actor.tenant_id, action="user.roles_changed", entity_type="user", entity_id=user.id,
            actor=self.actor, meta=self.meta, record_identifier=user.email,
            previous_value={"roles": before}, new_value={"roles": sorted(role_names)},
        )
        self.db.commit()
        self.db.expire_all()
        return self.get(user_id)

    # -- rules -------------------------------------------------------------------------------

    def _resolve_roles(self, names: list[str]):
        unique = sorted(set(names))
        found = self.roles.by_names(unique)
        missing = [n for n in unique if n not in found]
        if missing:
            raise UnprocessableError(f"Unknown role: {', '.join(missing)}")
        return [found[n] for n in unique]

    def _validate_supplier_binding(self, role_names: list[str], supplier_id: uuid.UUID | None) -> None:
        is_supplier_role = SUPPLIER in role_names
        if is_supplier_role and len(set(role_names)) > 1:
            raise UnprocessableError("The supplier role cannot be combined with other roles")
        if is_supplier_role and supplier_id is None:
            raise UnprocessableError("Supplier users must be linked to a supplier")
        if not is_supplier_role and supplier_id is not None:
            raise UnprocessableError("Only supplier users can be linked to a supplier")
        if supplier_id is not None:
            supplier = self.db.get(Supplier, supplier_id)
            if supplier is None or supplier.tenant_id != self.actor.tenant_id:
                raise UnprocessableError("Supplier not found")

    def _ensure_not_last_admin(self, user: User) -> None:
        if ADMIN in {link.role.name for link in user.roles} and self.users.count_active_with_role(ADMIN, user.id) == 0:
            raise ConflictError("The organization must keep at least one active administrator")


def require_manage_scope(actor: CurrentUser) -> None:
    if actor.is_supplier_user:
        raise ForbiddenError("Supplier accounts cannot manage users")
