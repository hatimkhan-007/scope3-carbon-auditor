import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.core.current_user import CurrentUser
from app.dependencies import DbSession, Meta, require_permissions
from app.models import ReportingEntity
from app.schemas.common import Page, Pagination
from app.schemas.entity import EntityCreate, EntityRead, EntityUpdate
from app.services.entity_service import EntityService

router = APIRouter(prefix="/entities", tags=["Reporting entities"])

Reader = Annotated[CurrentUser, Depends(require_permissions("entities:read"))]
Manager = Annotated[CurrentUser, Depends(require_permissions("entities:manage"))]


@router.get("", response_model=Page[EntityRead])
def list_entities(
    actor: Reader, db: DbSession, meta: Meta, params: Pagination,
    search: str | None = Query(None, max_length=100), active_only: bool = False,
) -> Page[EntityRead]:
    items, total = EntityService(db, actor, meta).list_entities(params, search, active_only)
    return Page[EntityRead](items=items, total=total, page=params.page, page_size=params.page_size)


@router.post("", response_model=EntityRead, status_code=status.HTTP_201_CREATED)
def create_entity(body: EntityCreate, actor: Manager, db: DbSession, meta: Meta) -> ReportingEntity:
    return EntityService(db, actor, meta).create(body)


@router.get("/{entity_id}", response_model=EntityRead)
def get_entity(entity_id: uuid.UUID, actor: Reader, db: DbSession, meta: Meta) -> ReportingEntity:
    return EntityService(db, actor, meta).get(entity_id)


@router.patch("/{entity_id}", response_model=EntityRead)
def update_entity(entity_id: uuid.UUID, body: EntityUpdate, actor: Manager, db: DbSession, meta: Meta) -> ReportingEntity:
    return EntityService(db, actor, meta).update(entity_id, body)
