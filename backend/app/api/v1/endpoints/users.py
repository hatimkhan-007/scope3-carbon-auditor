import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.core.current_user import CurrentUser
from app.dependencies import DbSession, Meta, require_permissions
from app.schemas.common import Page, Pagination
from app.schemas.user import UserCreate, UserRead, UserRolesUpdate, UserUpdate
from app.services.user_service import UserService, to_read

router = APIRouter(prefix="/users", tags=["Users"])

Reader = Annotated[CurrentUser, Depends(require_permissions("users:read"))]
Manager = Annotated[CurrentUser, Depends(require_permissions("users:manage"))]


@router.get("", response_model=Page[UserRead])
def list_users(
    actor: Reader, db: DbSession, meta: Meta, params: Pagination,
    search: str | None = Query(None, max_length=100), is_active: bool | None = None,
) -> Page[UserRead]:
    items, total = UserService(db, actor, meta).list_users(params, search, is_active)
    return Page[UserRead](items=items, total=total, page=params.page, page_size=params.page_size)


@router.post("", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def create_user(body: UserCreate, actor: Manager, db: DbSession, meta: Meta) -> UserRead:
    return to_read(UserService(db, actor, meta).create(body))


@router.get("/{user_id}", response_model=UserRead)
def get_user(user_id: uuid.UUID, actor: Reader, db: DbSession, meta: Meta) -> UserRead:
    return to_read(UserService(db, actor, meta).get(user_id))


@router.patch("/{user_id}", response_model=UserRead)
def update_user(user_id: uuid.UUID, body: UserUpdate, actor: Manager, db: DbSession, meta: Meta) -> UserRead:
    return to_read(UserService(db, actor, meta).update(user_id, body))


@router.put("/{user_id}/roles", response_model=UserRead)
def set_user_roles(user_id: uuid.UUID, body: UserRolesUpdate, actor: Manager, db: DbSession, meta: Meta) -> UserRead:
    return to_read(UserService(db, actor, meta).set_roles(user_id, body.role_names))
