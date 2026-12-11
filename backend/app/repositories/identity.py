import uuid
from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, selectinload

from app.models import Permission, RefreshToken, Role, RolePermission, User, UserRole
from app.repositories.base import paginate
from app.schemas.common import PageParams


def find_user_by_email(db: Session, email: str) -> User | None:
    """Cross-tenant lookup used only at sign-in, under a trusted (bypass) database context."""
    return db.scalar(select(User).where(func.lower(User.email) == email.strip().lower()))


class UserRepository:
    def __init__(self, db: Session, tenant_id: uuid.UUID) -> None:
        self.db = db
        self.tenant_id = tenant_id

    def _base(self):
        return (
            select(User)
            .where(User.tenant_id == self.tenant_id)
            .options(selectinload(User.roles).selectinload(UserRole.role))
        )

    def get(self, user_id: uuid.UUID) -> User | None:
        return self.db.scalar(self._base().where(User.id == user_id))

    def list(self, params: PageParams, search: str | None = None, is_active: bool | None = None):
        statement = self._base().order_by(User.full_name)
        if search:
            like = f"%{search.strip()}%"
            statement = statement.where(User.full_name.ilike(like) | User.email.ilike(like))
        if is_active is not None:
            statement = statement.where(User.is_active == is_active)
        return paginate(self.db, statement, params)

    def count_active_with_role(self, role_name: str, exclude_user_id: uuid.UUID | None = None) -> int:
        statement = (
            select(func.count(func.distinct(User.id)))
            .join(UserRole, UserRole.user_id == User.id)
            .join(Role, Role.id == UserRole.role_id)
            .where(User.tenant_id == self.tenant_id, User.is_active.is_(True), Role.name == role_name)
        )
        if exclude_user_id:
            statement = statement.where(User.id != exclude_user_id)
        return self.db.scalar(statement) or 0


class RoleRepository:
    def __init__(self, db: Session, tenant_id: uuid.UUID) -> None:
        self.db = db
        self.tenant_id = tenant_id

    def _base(self):
        return (
            select(Role)
            .where(Role.tenant_id == self.tenant_id)
            .options(selectinload(Role.permissions).selectinload(RolePermission.permission))
        )

    def get(self, role_id: uuid.UUID) -> Role | None:
        return self.db.scalar(self._base().where(Role.id == role_id))

    def get_by_name(self, name: str) -> Role | None:
        return self.db.scalar(self._base().where(Role.name == name))

    def list_all(self) -> list[Role]:
        return list(self.db.scalars(self._base().order_by(Role.is_system.desc(), Role.name)).unique().all())

    def by_names(self, names: list[str]) -> dict[str, Role]:
        rows = self.db.scalars(self._base().where(Role.name.in_(names))).unique().all()
        return {role.name: role for role in rows}


def list_permissions(db: Session) -> list[Permission]:
    return list(db.scalars(select(Permission).order_by(Permission.module, Permission.code)).all())


def permissions_by_code(db: Session, codes: list[str]) -> dict[str, Permission]:
    rows = db.scalars(select(Permission).where(Permission.code.in_(codes))).all()
    return {permission.code: permission for permission in rows}


class RefreshTokenRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_hash(self, token_hash: str) -> RefreshToken | None:
        return self.db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))

    def revoke_family(self, family_id: uuid.UUID, now: datetime) -> None:
        self.db.execute(
            update(RefreshToken)
            .where(RefreshToken.family_id == family_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=now)
        )

    def revoke_all_for_user(self, user_id: uuid.UUID, now: datetime) -> None:
        self.db.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=now)
        )
