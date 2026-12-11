import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ReportingEntity, ReportingPeriod
from app.models.enums import PeriodStatus
from app.repositories.base import paginate
from app.schemas.common import PageParams


class EntityRepository:
    def __init__(self, db: Session, tenant_id: uuid.UUID) -> None:
        self.db = db
        self.tenant_id = tenant_id

    def get(self, entity_id: uuid.UUID) -> ReportingEntity | None:
        return self.db.scalar(
            select(ReportingEntity).where(ReportingEntity.id == entity_id, ReportingEntity.tenant_id == self.tenant_id)
        )

    def list(self, params: PageParams, search: str | None = None, active_only: bool = False):
        statement = select(ReportingEntity).where(ReportingEntity.tenant_id == self.tenant_id).order_by(ReportingEntity.name)
        if search:
            statement = statement.where(ReportingEntity.name.ilike(f"%{search.strip()}%"))
        if active_only:
            statement = statement.where(ReportingEntity.is_active.is_(True))
        return paginate(self.db, statement, params)


class PeriodRepository:
    def __init__(self, db: Session, tenant_id: uuid.UUID) -> None:
        self.db = db
        self.tenant_id = tenant_id

    def get(self, period_id: uuid.UUID) -> ReportingPeriod | None:
        return self.db.scalar(
            select(ReportingPeriod).where(ReportingPeriod.id == period_id, ReportingPeriod.tenant_id == self.tenant_id)
        )

    def list(
        self,
        params: PageParams,
        entity_id: uuid.UUID | None = None,
        fiscal_year: int | None = None,
        status: PeriodStatus | None = None,
    ):
        statement = (
            select(ReportingPeriod)
            .where(ReportingPeriod.tenant_id == self.tenant_id)
            .order_by(ReportingPeriod.fiscal_year.desc(), ReportingPeriod.name)
        )
        if entity_id:
            statement = statement.where(ReportingPeriod.entity_id == entity_id)
        if fiscal_year:
            statement = statement.where(ReportingPeriod.fiscal_year == fiscal_year)
        if status:
            statement = statement.where(ReportingPeriod.status == status)
        return paginate(self.db, statement, params)
