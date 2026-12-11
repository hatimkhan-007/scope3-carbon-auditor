import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.schemas.auth import _check_password


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=150)
    password: str
    role_names: list[str] = Field(min_length=1)
    supplier_id: uuid.UUID | None = None

    _validate = field_validator("password")(_check_password)


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    is_active: bool | None = None


class UserRolesUpdate(BaseModel):
    role_names: list[str] = Field(min_length=1)


class UserRead(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    is_active: bool
    supplier_id: uuid.UUID | None
    roles: list[str]
    last_login_at: datetime | None
    created_at: datetime
