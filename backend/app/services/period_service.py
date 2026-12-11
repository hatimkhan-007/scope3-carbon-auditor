import uuid
from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.current_user import CurrentUser, RequestMeta
from app.core.errors import ConflictError, ForbiddenError, NotFoundError, UnprocessableError
from app.engines.period_lifecycle import LifecycleError, can_edit_structure, next_statuses, validate_transition
from app.models import ReportingPeriod
from app.models.enums import ApprovalStatus, PeriodStatus
from app.repositories.organization import EntityRepository, PeriodRepository
from app.schemas.common import PageParams
from app.schemas.period import PeriodCreate, PeriodRead, PeriodUpdate
from app.services.audit_service import AuditService, to_jsonable


class PeriodService:
    def __init__(self, db: Session, actor: CurrentUser, meta: RequestMeta) -> None:
        self.db, self.actor, self.meta = db, actor, meta
        self.periods = PeriodRepository(db, actor.tenant_id)
        self.entities = EntityRepository(db, actor.tenant_id)
        self.audit = AuditService(db)

    # -- reads -------------------------------------------------------------------------------

    def list_periods(self, params: PageParams, **filters):
        return self.periods.list(params, **filters)

    def get(self, period_id: uuid.UUID) -> ReportingPeriod:
        period = self.periods.get(period_id)
        if period is None:
            raise NotFoundError("Reporting period")
        return period

    def to_read(self, period: ReportingPeriod) -> PeriodRead:
        """Include only the next statuses this caller is actually permitted to request."""
        allowed = []
        for target in next_statuses(period.status):
            try:
                needed = validate_transition(period.status, target)
            except LifecycleError:
                continue
            if self.actor.has(needed):
                allowed.append(target)
        return PeriodRead.model_validate(period).model_copy(update={"allowed_next_statuses": allowed})

    # -- writes ------------------------------------------------------------------------------

    def create(self, data: PeriodCreate) -> ReportingPeriod:
        entity = self.entities.get(data.entity_id)
        if entity is None:
            raise UnprocessableError("Reporting entity not found")
        if not entity.is_active:
            raise UnprocessableError("Reporting entity is inactive")
        period = ReportingPeriod(
            tenant_id=self.actor.tenant_id,
            entity_id=entity.id,
            name=data.name or f"FY{data.fiscal_year}",
            fiscal_year=data.fiscal_year,
            start_date=data.start_date,
            end_date=data.end_date,
            consolidation_approach=data.consolidation_approach or entity.consolidation_approach,
        )
        try:
            with self.db.begin_nested():
                self.db.add(period)
                self.db.flush()
        except IntegrityError as error:
            raise ConflictError(f"A reporting period for fiscal year {data.fiscal_year} already exists for this entity") from error
        self.audit.record(
            tenant_id=self.actor.tenant_id, action="period.created", entity_type="reporting_period",
            entity_id=period.id, reporting_period_id=period.id, actor=self.actor, meta=self.meta,
            record_identifier=period.name, new_value=self._snapshot(period),
        )
        self.db.commit()
        self.db.refresh(period)
        return period

    def update(self, period_id: uuid.UUID, data: PeriodUpdate) -> ReportingPeriod:
        period = self.get(period_id)
        if period.status == PeriodStatus.LOCKED:
            raise ConflictError("A locked period cannot be edited. Use a restatement to correct it.")
        changes = data.model_dump(exclude_unset=True)
        structural = {k for k in changes if k != "name"}
        if structural and not can_edit_structure(period.status):
            raise ConflictError("Dates and consolidation approach can only change before calculation")
        start = changes.get("start_date", period.start_date)
        end = changes.get("end_date", period.end_date)
        if end <= start:
            raise UnprocessableError("end_date must be after start_date")
        before = self._snapshot(period)
        for field, value in changes.items():
            if value is not None:
                setattr(period, field, value)
        self.db.flush()
        self.audit.record(
            tenant_id=self.actor.tenant_id, action="period.updated", entity_type="reporting_period",
            entity_id=period.id, reporting_period_id=period.id, actor=self.actor, meta=self.meta,
            record_identifier=period.name, previous_value=before, new_value=self._snapshot(period),
        )
        self.db.commit()
        self.db.refresh(period)
        return period

    def transition(self, period_id: uuid.UUID, target: PeriodStatus, comment: str | None = None, *, system: bool = False) -> ReportingPeriod:
        period = self.get(period_id)
        try:
            needed_permission = validate_transition(period.status, target, system=system)
        except LifecycleError as error:
            raise ConflictError(str(error)) from error
        if not system and not self.actor.has(needed_permission):
            raise ForbiddenError(f"Missing permission: {needed_permission}")

        previous = period.status
        period.status = target
        if target == PeriodStatus.PENDING_REVIEW:
            period.approval_status = ApprovalStatus.PENDING
        elif target == PeriodStatus.APPROVED:
            period.approval_status = ApprovalStatus.APPROVED
        elif target == PeriodStatus.DATA_COLLECTION and previous == PeriodStatus.PENDING_REVIEW:
            period.approval_status = ApprovalStatus.REJECTED
        elif target == PeriodStatus.LOCKED:
            # Phase 6 adds the engine version, factor versions and inventory snapshot here.
            period.locked_at = datetime.now(UTC)
            period.locked_by = self.actor.id
        self.db.flush()
        self.audit.record(
            tenant_id=self.actor.tenant_id,
            action="period.locked" if target == PeriodStatus.LOCKED else "period.status_changed",
            entity_type="reporting_period", entity_id=period.id, reporting_period_id=period.id,
            actor=self.actor, meta=self.meta, record_identifier=period.name,
            previous_value={"status": previous}, new_value={"status": target, "comment": comment},
        )
        self.db.commit()
        self.db.refresh(period)
        return period

    @staticmethod
    def _snapshot(period: ReportingPeriod) -> dict:
        return to_jsonable({
            "name": period.name, "fiscal_year": period.fiscal_year, "start_date": period.start_date,
            "end_date": period.end_date, "consolidation_approach": period.consolidation_approach,
            "status": period.status,
        })
