from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.current_user import CurrentUser
from app.core.errors import NotFoundError
from app.dependencies import AuthenticatedUser, DbSession, Meta, require_permissions
from app.models import Tenant
from app.schemas.tenant import TenantResponse, TenantUpdate
from app.services.audit_service import AuditService

router = APIRouter(prefix="/tenant", tags=["Organization"])


@router.get("", response_model=TenantResponse)
def get_current_tenant(user: AuthenticatedUser, db: DbSession) -> Tenant:
    tenant = db.get(Tenant, user.tenant_id)
    if tenant is None:
        raise NotFoundError("Organization")
    return tenant


@router.patch("", response_model=TenantResponse)
def update_current_tenant(
    body: TenantUpdate,
    actor: Annotated[CurrentUser, Depends(require_permissions("settings:manage"))],
    db: DbSession,
    meta: Meta,
) -> Tenant:
    tenant = db.get(Tenant, actor.tenant_id)
    if tenant is None:
        raise NotFoundError("Organization")
    before = {"name": tenant.name}
    tenant.name = body.name
    AuditService(db).record(
        tenant_id=actor.tenant_id, action="tenant.updated", entity_type="tenant", entity_id=tenant.id,
        actor=actor, meta=meta, previous_value=before, new_value={"name": tenant.name},
    )
    db.commit()
    db.refresh(tenant)
    return tenant
