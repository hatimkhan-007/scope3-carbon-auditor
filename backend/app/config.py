import re
from functools import lru_cache

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_SECRET_KEY = "change-me-in-production"


class Settings(BaseSettings):
    """Application settings loaded from environment variables or backend/.env."""

    app_env: str = "development"
    database_url: str = Field(
        default="postgresql+psycopg://omniscope:omniscope@localhost:5432/omniscope"
    )
    # Authentication
    secret_key: str = DEFAULT_SECRET_KEY
    jwt_algorithm: str = "HS256"
    jwt_issuer: str = "omniscope-ai"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7
    bcrypt_rounds: int = 12
    allow_self_registration: bool = False
    login_max_attempts: int = 5
    login_window_seconds: int = 900
    # PostgreSQL role the application assumes (SET LOCAL ROLE) for request transactions so
    # that row-level security applies. Leave empty to disable. Created by migration 0003.
    db_app_role: str = "omniscope_app"
    # HTTP
    cors_origins: str = "http://localhost:5173"
    # Storage and ingestion
    data_dir: str = "../data"
    storage_backend: str = "local"
    storage_local_path: str = "./storage"
    max_upload_size_mb: int = 25

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_development(self) -> bool:
        return self.app_env in {"development", "test"}

    @model_validator(mode="after")
    def validate_security(self) -> "Settings":
        if not self.is_development and (self.secret_key == DEFAULT_SECRET_KEY or len(self.secret_key) < 32):
            raise ValueError("SECRET_KEY must be set to a random value of at least 32 characters outside development")
        if self.db_app_role and not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", self.db_app_role):
            raise ValueError("DB_APP_ROLE must be a simple PostgreSQL identifier")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
