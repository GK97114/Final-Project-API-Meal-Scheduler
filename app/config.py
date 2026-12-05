"""Validated application settings and configuration values."""

from enum import StrEnum
from functools import lru_cache

from pydantic import Field, model_validator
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

    default_user_token: str = Field(
        default="user-default-token",
        validation_alias="CLIENT_TEST_TOKEN",
    )
    default_provider_token: str = Field(
        default="provider-default-token",
        validation_alias="PROVIDER_TEST_TOKEN",
    )
    default_admin_token: str = Field(
        default="admin-default-token",
        validation_alias="ADMIN_TEST_TOKEN",
    )
    default_user_id: int = Field(
        default=1, gt=0, validation_alias="CLIENT_TEST_USER_ID"
    )
    default_provider_id: int = Field(
        default=2, gt=0, validation_alias="PROVIDER_TEST_USER_ID"
    )
    default_admin_id: int = Field(
        default=3, gt=0, validation_alias="ADMIN_TEST_USER_ID"
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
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
