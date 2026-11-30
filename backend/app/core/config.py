from functools import lru_cache
import os
from pathlib import Path
import secrets
import tempfile
from typing import Annotated

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "MealRelay API"
    database_url: str | None = None
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    backend_cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    allocation_acceptance_timeout_minutes: int = Field(default=30, ge=1, le=1440)
    allocation_expiry_poll_seconds: int = Field(default=30, ge=5, le=3600)
    handover_code_secret: str | None = Field(default=None, min_length=32)
    storage_mode: str = "postgresql"

    model_config = SettingsConfigDict(env_file=("../.env", ".env"), env_file_encoding="utf-8", extra="ignore")

    @field_validator("backend_cors_origins", mode="before")
    @classmethod
    def parse_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @field_validator("backend_cors_origins")
    @classmethod
    def reject_wildcard_cors_with_credentials(cls, value: list[str]) -> list[str]:
        if "*" in value:
            raise ValueError("BACKEND_CORS_ORIGINS must list explicit origins; wildcard CORS is not supported")
        return value

    @field_validator("handover_code_secret")
    @classmethod
    def reject_placeholder_handover_secret(cls, value: str | None) -> str | None:
        if value is None:
            return value
        normalized = value.strip().lower()
        if normalized in {
            "mealrelay-local-handover-secret-change-me",
            "replace-this-with-a-long-random-local-secret",
            "change-me",
            "changeme",
        }:
            raise ValueError("HANDOVER_CODE_SECRET must be replaced with a unique random value")
        return value

    @model_validator(mode="after")
    def configure_storage(self) -> "Settings":
        if not self.database_url:
            demo_path = Path(tempfile.gettempdir()) / "mealrelay-demo.sqlite3"
            self.database_url = f"sqlite+pysqlite:///{demo_path.as_posix()}"
            self.storage_mode = "ephemeral_demo"
            if self.handover_code_secret is None:
                self.handover_code_secret = secrets.token_urlsafe(48)
            return self

        if self.handover_code_secret is None:
            raise ValueError("HANDOVER_CODE_SECRET is required when DATABASE_URL is configured")
        self.storage_mode = "persistent"
        return self


@lru_cache
def get_settings() -> Settings:
    # Vercel injects environment variables directly. Avoid accidentally reading
    # a development dotenv file from a bundled/repository working directory.
    return Settings(_env_file=None if os.getenv("VERCEL") else ("../.env", ".env"))
