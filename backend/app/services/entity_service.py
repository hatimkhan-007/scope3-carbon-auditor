import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.current_user import CurrentUser, RequestMeta
from app.core.errors import ConflictError, NotFoundError, UnprocessableError
from app.models import ReportingEntity
from app.repositories.organization import EntityRepository
from app.schemas.common import PageParams
from app.schemas.entity import EntityCreate, EntityUpdate
from app.services.audit_service import AuditService, to_jsonable


def _snapshot(entity: ReportingEntity) -> dict:
    return to_jsonable({
        "name": entity.name, "legal_name": entity.legal_name, "country_code": entity.country_code,
        "consolidation_approach": entity.consolidation_approach, "is_active": entity.is_active,
    })


class EntityService:
    def __init__(self, db: Session, actor: CurrentUser, meta: RequestMeta) -> None:
        self.db, self.actor, self.meta = db, actor, meta
        self.entities = EntityRepository(db, actor.tenant_id)
        self.audit = AuditService(db)

    def list_entities(self, params: PageParams, search: str | None, active_only: bool):
        return self.entities.list(params, search, active_only)

    def get(self, entity_id: uuid.UUID) -> ReportingEntity:
        entity = self.entities.get(entity_id)
        if entity is None:
            raise NotFoundError("Reporting entity")
        return entity

    def create(self, data: EntityCreate) -> ReportingEntity:
        if data.parent_entity_id and self.entities.get(data.parent_entity_id) is None:
            raise UnprocessableError("Parent entity not found")
        entity = ReportingEntity(tenant_id=self.actor.tenant_id, **data.model_dump())
        try:
            with self.db.begin_nested():
                self.db.add(entity)
                self.db.flush()
        except IntegrityError as error:
            raise ConflictError("An entity with that name already exists") from error
        self.audit.record(
            tenant_id=self.actor.tenant_id, action="entity.created", entity_type="reporting_entity",
            entity_id=entity.id, actor=self.actor, meta=self.meta, record_identifier=entity.name,
            new_value=_snapshot(entity),
        )
        self.db.commit()
        self.db.refresh(entity)
        return entity

    def update(self, entity_id: uuid.UUID, data: EntityUpdate) -> ReportingEntity:
        entity = self.get(entity_id)
        before = _snapshot(entity)
        try:
            with self.db.begin_nested():
                for field, value in data.model_dump(exclude_unset=True).items():
                    setattr(entity, field, value)
                self.db.flush()
        except IntegrityError as error:
            raise ConflictError("An entity with that name already exists") from error
        self.audit.record(
            tenant_id=self.actor.tenant_id, action="entity.updated", entity_type="reporting_entity",
            entity_id=entity.id, actor=self.actor, meta=self.meta, record_identifier=entity.name,
            previous_value=before, new_value=_snapshot(entity),
        )
        self.db.commit()
        self.db.refresh(entity)
        return entity
