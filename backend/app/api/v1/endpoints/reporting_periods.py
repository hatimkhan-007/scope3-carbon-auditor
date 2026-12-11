import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.core.current_user import CurrentUser
from app.dependencies import DbSession, Meta, require_permissions
from app.models.enums import PeriodStatus
from app.schemas.common import Page, Pagination
from app.schemas.period import PeriodCreate, PeriodRead, PeriodTransition, PeriodUpdate
from app.services.period_service import PeriodService

router = APIRouter(prefix="/reporting-periods", tags=["Reporting periods"])

Reader = Annotated[CurrentUser, Depends(require_permissions("periods:read"))]
Writer = Annotated[CurrentUser, Depends(require_permissions("periods:write"))]
Locker = Annotated[CurrentUser, Depends(require_permissions("periods:lock"))]


@router.get("", response_model=Page[PeriodRead])
def list_periods(
    actor: Reader, db: DbSession, meta: Meta, params: Pagination,
    entity_id: uuid.UUID | None = None, fiscal_year: int | None = None, status: PeriodStatus | None = None,
) -> Page[PeriodRead]:
    service = PeriodService(db, actor, meta)
    items, total = service.list_periods(params, entity_id=entity_id, fiscal_year=fiscal_year, status=status)
    return Page[PeriodRead](
        items=[service.to_read(p) for p in items], total=total, page=params.page, page_size=params.page_size
    )


@router.post("", response_model=PeriodRead, status_code=status.HTTP_201_CREATED)
def create_period(body: PeriodCreate, actor: Writer, db: DbSession, meta: Meta) -> PeriodRead:
    service = PeriodService(db, actor, meta)
    return service.to_read(service.create(body))


@router.get("/{period_id}", response_model=PeriodRead)
def get_period(period_id: uuid.UUID, actor: Reader, db: DbSession, meta: Meta) -> PeriodRead:
    service = PeriodService(db, actor, meta)
    return service.to_read(service.get(period_id))


@router.patch("/{period_id}", response_model=PeriodRead)
def update_period(period_id: uuid.UUID, body: PeriodUpdate, actor: Writer, db: DbSession, meta: Meta) -> PeriodRead:
    service = PeriodService(db, actor, meta)
    return service.to_read(service.update(period_id, body))


@router.post("/{period_id}/transition", response_model=PeriodRead)
def transition_period(period_id: uuid.UUID, body: PeriodTransition, actor: Reader, db: DbSession, meta: Meta) -> PeriodRead:
    """Move a period along its lifecycle. The permission needed depends on the target status."""
    service = PeriodService(db, actor, meta)
    return service.to_read(service.transition(period_id, body.target_status, body.comment))


@router.post("/{period_id}/lock", response_model=PeriodRead)
def lock_period(period_id: uuid.UUID, actor: Locker, db: DbSession, meta: Meta) -> PeriodRead:
    """Lock an approved period. Snapshot generation is added in Phase 6."""
    service = PeriodService(db, actor, meta)
    return service.to_read(service.transition(period_id, PeriodStatus.LOCKED))
