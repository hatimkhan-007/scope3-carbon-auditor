import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.core.current_user import CurrentUser
from app.dependencies import DbSession, Meta, require_permissions
from app.schemas.role import PermissionRead, RoleCreate, RolePermissionsUpdate, RoleRead
from app.services.role_service import RoleService

router = APIRouter(tags=["Roles and permissions"])

Reader = Annotated[CurrentUser, Depends(require_permissions("roles:read"))]
Manager = Annotated[CurrentUser, Depends(require_permissions("roles:manage"))]


@router.get("/roles", response_model=list[RoleRead])
def list_roles(actor: Reader, db: DbSession, meta: Meta) -> list[RoleRead]:
    return RoleService(db, actor, meta).list_roles()


@router.get("/permissions", response_model=list[PermissionRead])
def list_permissions(actor: Reader, db: DbSession, meta: Meta):
    return RoleService(db, actor, meta).list_permissions()


@router.post("/roles", response_model=RoleRead, status_code=status.HTTP_201_CREATED)
def create_role(body: RoleCreate, actor: Manager, db: DbSession, meta: Meta) -> RoleRead:
    return RoleService(db, actor, meta).create(body)


@router.put("/roles/{role_id}/permissions", response_model=RoleRead)
def set_role_permissions(role_id: uuid.UUID, body: RolePermissionsUpdate, actor: Manager, db: DbSession, meta: Meta) -> RoleRead:
    return RoleService(db, actor, meta).set_permissions(role_id, body.permissions)
