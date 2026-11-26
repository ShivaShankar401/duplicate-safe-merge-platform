"""Application configuration loaded from environment variables."""
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator
from functools import lru_cache
import os


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # App
    APP_NAME: str = "Duplicate-Safe Merge Platform"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # PostgreSQL Database URL exclusively
    DATABASE_URL: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/duplicate_safe_merge"

    # CORS origins (comma-separated)
    ALLOWED_ORIGINS: str = "http://localhost:5173,http://localhost:3000"

    # Upload settings
    UPLOAD_DIR: str = "data/uploads"
    MAX_UPLOAD_SIZE_MB: int = 50

    @field_validator("DATABASE_URL")
    @classmethod
    def validate_postgresql(cls, v: str) -> str:
        if not v.startswith(("postgresql://", "postgresql+psycopg2://")):
            raise ValueError(
                "PostgreSQL is required exclusively. SQLite and other databases are not permitted. "
                "DATABASE_URL must start with 'postgresql://' or 'postgresql+psycopg2://'."
            )
        return v

    @property
    def allowed_origins_list(self) -> list[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",")]


@lru_cache()
def get_settings() -> Settings:
    return Settings()
