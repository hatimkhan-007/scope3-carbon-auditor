from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from app.config import settings
from app.core.errors import ForbiddenError
from app.dependencies import AuthenticatedUser, DbSession, Meta
from app.models import Tenant
from app.schemas.auth import (
    ChangePasswordRequest,
    MeResponse,
    RefreshRequest,
    RegisterRequest,
    TenantSummary,
    TokenResponse,
)
from app.schemas.tenant import TenantResponse
from app.services.auth_service import AuthService
from app.services.provisioning_service import ProvisioningService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/token", response_model=TokenResponse)
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession, meta: Meta) -> TokenResponse:
    """Exchange email and password (OAuth2 password form) for an access and refresh token."""
    return AuthService(db).authenticate(form.username, form.password, meta)


@router.post("/refresh", response_model=TokenResponse)
def refresh(body: RefreshRequest, db: DbSession, meta: Meta) -> TokenResponse:
    """Rotate a refresh token. Each refresh token works once."""
    return AuthService(db).refresh(body.refresh_token, meta)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(body: RefreshRequest, db: DbSession, meta: Meta) -> None:
    AuthService(db).logout(body.refresh_token, meta)


@router.get("/me", response_model=MeResponse)
def me(user: AuthenticatedUser, db: DbSession) -> MeResponse:
    tenant = db.get(Tenant, user.tenant_id)
    return MeResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        supplier_id=user.supplier_id,
        tenant=TenantSummary(id=tenant.id, name=tenant.name, slug=tenant.slug),
        roles=sorted(user.roles),
        permissions=sorted(user.permissions),
    )


@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(body: ChangePasswordRequest, user: AuthenticatedUser, db: DbSession, meta: Meta) -> None:
    AuthService(db).change_password(user, body.current_password, body.new_password, meta)


@router.post("/register", response_model=TenantResponse, status_code=status.HTTP_201_CREATED)
def register(body: RegisterRequest, db: DbSession, meta: Meta) -> Tenant:
    """Create a new organization and its first administrator. Disabled unless
    ALLOW_SELF_REGISTRATION is true."""
    if not settings.allow_self_registration:
        raise ForbiddenError("Self-registration is disabled. Ask an administrator to create your account.")
    tenant, _ = ProvisioningService(db).provision_tenant(
        organization_name=body.organization_name,
        slug=body.slug,
        admin_email=body.admin_email,
        admin_name=body.admin_name,
        admin_password=body.password,
        meta=meta,
    )
    return tenant
