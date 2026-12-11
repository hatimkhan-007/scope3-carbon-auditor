import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.core.current_user import CurrentUser, RequestMeta
from app.core.errors import UnauthorizedError
from app.core.rate_limit import login_limiter
from app.core.security import (
    burn_password_check,
    create_access_token,
    decode_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.core.tenant_context import apply_context
from app.models import Permission, RefreshToken, Role, RolePermission, Tenant, User, UserRole
from app.repositories.identity import RefreshTokenRepository, find_user_by_email
from app.schemas.auth import TokenResponse
from app.services.audit_service import AuditService, normalize_ip

INVALID_LOGIN = "Incorrect email or password"


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.tokens = RefreshTokenRepository(db)

    # -- sign in -----------------------------------------------------------------------------

    def authenticate(self, email: str, password: str, meta: RequestMeta) -> TokenResponse:
        limiter_key = f"{meta.ip or 'unknown'}|{email.strip().lower()}"
        login_limiter.ensure_allowed(limiter_key)

        apply_context(self.db, bypass=True)
        user = find_user_by_email(self.db, email)
        if user is None:
            burn_password_check(password)
            login_limiter.register_failure(limiter_key)
            raise UnauthorizedError(INVALID_LOGIN)

        tenant = self.db.get(Tenant, user.tenant_id)
        valid = verify_password(password, user.hashed_password)
        if not (valid and user.is_active and tenant is not None and tenant.is_active):
            login_limiter.register_failure(limiter_key)
            AuditService(self.db).record(
                tenant_id=user.tenant_id,
                action="auth.login_failed",
                entity_type="user",
                entity_id=user.id,
                user_id=user.id,
                user_email=user.email,
                meta=meta,
                new_value={"reason": "bad_password" if not valid else "account_disabled"},
            )
            self.db.commit()  # persist the audit event even though the request fails
            raise UnauthorizedError(INVALID_LOGIN)

        apply_context(self.db, tenant_id=user.tenant_id)
        user.last_login_at = datetime.now(UTC)
        response = self._issue_tokens(user, family_id=uuid.uuid4(), meta=meta)
        AuditService(self.db).record(
            tenant_id=user.tenant_id, action="auth.login", entity_type="user", entity_id=user.id,
            user_id=user.id, user_email=user.email, meta=meta,
        )
        self.db.commit()
        login_limiter.reset(limiter_key)
        return response

    # -- refresh and sign out ----------------------------------------------------------------

    def refresh(self, raw_token: str, meta: RequestMeta) -> TokenResponse:
        now = datetime.now(UTC)
        apply_context(self.db, bypass=True)
        stored = self.tokens.get_by_hash(hash_refresh_token(raw_token))
        if stored is None:
            raise UnauthorizedError("Invalid refresh token")
        if stored.revoked_at is not None:
            # A used token was presented again: assume theft and end the whole session family.
            self.tokens.revoke_family(stored.family_id, now)
            AuditService(self.db).record(
                tenant_id=stored.tenant_id, action="auth.refresh_reuse_detected", entity_type="user",
                entity_id=stored.user_id, user_id=stored.user_id, meta=meta,
                new_value={"family_id": str(stored.family_id)},
            )
            self.db.commit()
            raise UnauthorizedError("Refresh token has already been used")
        if stored.expires_at <= now:
            raise UnauthorizedError("Refresh token has expired")

        user = self.db.get(User, stored.user_id)
        tenant = self.db.get(Tenant, stored.tenant_id)
        if user is None or not user.is_active or tenant is None or not tenant.is_active:
            raise UnauthorizedError("Account is not active")

        apply_context(self.db, tenant_id=stored.tenant_id)
        response, new_row = self._issue_tokens(user, family_id=stored.family_id, meta=meta, return_row=True)
        stored.revoked_at = now
        stored.replaced_by_id = new_row.id
        self.db.commit()
        return response

    def logout(self, raw_token: str, meta: RequestMeta) -> None:
        """Revoke the session family. Silent when the token is unknown, so it reveals nothing."""
        apply_context(self.db, bypass=True)
        stored = self.tokens.get_by_hash(hash_refresh_token(raw_token))
        if stored is None:
            return
        self.tokens.revoke_family(stored.family_id, datetime.now(UTC))
        AuditService(self.db).record(
            tenant_id=stored.tenant_id, action="auth.logout", entity_type="user", entity_id=stored.user_id,
            user_id=stored.user_id, meta=meta,
        )
        self.db.commit()

    def change_password(self, actor: CurrentUser, current_password: str, new_password: str, meta: RequestMeta) -> None:
        user = self.db.get(User, actor.id)
        if user is None or not verify_password(current_password, user.hashed_password):
            raise UnauthorizedError("Current password is incorrect")
        user.hashed_password = hash_password(new_password)
        self.tokens.revoke_all_for_user(user.id, datetime.now(UTC))  # sign out every session
        AuditService(self.db).record(
            tenant_id=actor.tenant_id, action="auth.password_changed", entity_type="user", entity_id=user.id,
            actor=actor, meta=meta,
        )
        self.db.commit()

    # -- access token resolution -------------------------------------------------------------

    def resolve_access_token(self, token: str) -> CurrentUser:
        claims = decode_access_token(token)
        try:
            user_id, tenant_id = uuid.UUID(claims["sub"]), uuid.UUID(claims["tid"])
        except ValueError as error:
            raise UnauthorizedError("Invalid access token") from error
        apply_context(self.db, tenant_id=tenant_id)
        user = self.db.get(User, user_id)
        tenant = self.db.get(Tenant, tenant_id)
        if user is None or user.tenant_id != tenant_id or not user.is_active or tenant is None or not tenant.is_active:
            raise UnauthorizedError("Account is not active")
        return self.load_current_user(user)

    def load_current_user(self, user: User) -> CurrentUser:
        rows = self.db.execute(
            select(Role.name, Permission.code)
            .select_from(UserRole)
            .join(Role, Role.id == UserRole.role_id)
            .outerjoin(RolePermission, RolePermission.role_id == Role.id)
            .outerjoin(Permission, Permission.id == RolePermission.permission_id)
            .where(UserRole.user_id == user.id, Role.tenant_id == user.tenant_id)
        ).all()
        return CurrentUser(
            id=user.id,
            tenant_id=user.tenant_id,
            email=user.email,
            full_name=user.full_name,
            supplier_id=user.supplier_id,
            roles=frozenset(name for name, _ in rows),
            permissions=frozenset(code for _, code in rows if code),
        )

    # -- internals ---------------------------------------------------------------------------

    def _issue_tokens(self, user: User, *, family_id: uuid.UUID, meta: RequestMeta, return_row: bool = False):
        access, expires_in = create_access_token(user.id, user.tenant_id)
        raw, token_hash = generate_refresh_token()
        row = RefreshToken(
            tenant_id=user.tenant_id,
            user_id=user.id,
            family_id=family_id,
            token_hash=token_hash,
            expires_at=datetime.now(UTC) + timedelta(days=settings.refresh_token_expire_days),
            user_agent=(meta.user_agent or "")[:255] or None,
            ip_address=normalize_ip(meta.ip),
        )
        self.db.add(row)
        self.db.flush()
        response = TokenResponse(access_token=access, refresh_token=raw, expires_in=expires_in)
        return (response, row) if return_row else response
