import uuid

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.core.security import password_policy_violations


def _check_password(value: str) -> str:
    problems = password_policy_violations(value)
    if problems:
        raise ValueError("Password " + " and ".join(problems))
    return value


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=10)


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str

    _validate = field_validator("new_password")(_check_password)


class RegisterRequest(BaseModel):
    organization_name: str = Field(min_length=2, max_length=150)
    slug: str = Field(min_length=2, max_length=100, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    admin_email: EmailStr
    admin_name: str = Field(min_length=2, max_length=150)
    password: str

    _validate = field_validator("password")(_check_password)


class TenantSummary(BaseModel):
    id: uuid.UUID
    name: str
    slug: str


class MeResponse(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    supplier_id: uuid.UUID | None
    tenant: TenantSummary
    roles: list[str]
    permissions: list[str]
