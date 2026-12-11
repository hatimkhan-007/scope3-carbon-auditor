"""Shared FastAPI dependencies. Endpoints receive collaborators through these."""
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.current_user import CurrentUser, RequestMeta
from app.core.errors import ForbiddenError, UnauthorizedError
from app.database import get_db

DbSession = Annotated[Session, Depends(get_db)]

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token", auto_error=False)


def get_request_meta(request: Request) -> RequestMeta:
    """Client address as seen by the server. Behind a reverse proxy, configure the proxy
    headers at the ASGI server rather than trusting X-Forwarded-For here."""
    return RequestMeta(
        ip=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )


Meta = Annotated[RequestMeta, Depends(get_request_meta)]


def get_current_user(db: DbSession, token: Annotated[str | None, Depends(oauth2_scheme)]) -> CurrentUser:
    """Verify the bearer token, load the user and bind the database session to their tenant."""
    from app.services.auth_service import AuthService  # local import avoids a circular dependency

    if not token:
        raise UnauthorizedError("Not authenticated")
    return AuthService(db).resolve_access_token(token)


AuthenticatedUser = Annotated[CurrentUser, Depends(get_current_user)]


def require_permissions(*codes: str):
    """Dependency factory: the caller must hold every listed permission."""

    def checker(user: AuthenticatedUser) -> CurrentUser:
        missing = [code for code in codes if not user.has(code)]
        if missing:
            raise ForbiddenError(f"Missing permission: {', '.join(missing)}")
        return user

    return checker
