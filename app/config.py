"""Validated application settings and configuration values."""

from enum import StrEnum
from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class StorageBackend(StrEnum):
    """Presistence implementations supported by the application decided by the STORAGE_BACKEND setting."""

    DATABASE = "database"
    MEMORY = "memory"

class Settings(BaseSettings):
    """Typed application settings exposed via environment variables."""

    database_url: str | None = None
    database_echo_sql: bool = False
    storage_backend: StorageBackend = StorageBackend.DATABASE

    default_user_token: str = "user-default-token"
    default_provider_token: str = "provider-default-token"
    default_admin_token: str = "admin-default-token"

    model_config = SettingsConfigDict(
        env_file = ".env",
        env_file_encoding = "utf-8",
        extra="ignore",
    )

    @model_validator(mode="after")
    def require_database_url_for_database_backend(self) -> "Settings":
        """Require database credentials only when PostgreSQL is used as the storage backend."""

        if self.storage_backend is StorageBackend.DATABASE and not self.database_url:
            raise ValueError(
                "Database URL is required when using the database storage backend."
            )
        return self

@lru_cache
def get_settings() -> Settings:
    """Return one shared instance of the application settings."""
    return Settings()
