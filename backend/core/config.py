"""
Centralized Backend Configuration using Pydantic Settings.

Loads environment variables securely from the root .env file (or backend/.env)
without ever hardcoding secrets or exposing credentials in logs or API responses.
"""

from functools import lru_cache
from pathlib import Path
import secrets
from typing import List, Optional

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = Path(__file__).resolve().parents[1]

# Ephemeral per-process fallback secret only used in non-production environments
# when JWT_SECRET_KEY is omitted locally (never hardcoded).
_EPHEMERAL_DEV_JWT_SECRET = secrets.token_urlsafe(48)


def _resolve_env_files() -> tuple[str, ...]:
    candidates = [ROOT_DIR / ".env", BACKEND_DIR / ".env"]
    return tuple(str(path) for path in candidates if path.exists())


class Settings(BaseSettings):
    """Application, Database, Auth & LLM configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=_resolve_env_files(),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # Application metadata
    APP_NAME: str = Field(default="The Research Desk API")
    APP_VERSION: str = Field(default="1.0.0")
    ENVIRONMENT: str = Field(default="development")
    LOG_LEVEL: str = Field(default="INFO")
    CORS_ORIGINS: str = Field(default="http://localhost:5173,http://127.0.0.1:5173")

    # Database configuration (PostgreSQL in production/Docker; SQLite supported for local/tests)
    DATABASE_URL: str = Field(
        default="sqlite+aiosqlite:///./research_desk.db",
        description="Async SQLAlchemy database URL (postgresql+asyncpg://... or sqlite+aiosqlite:///...)",
    )
    DB_POOL_SIZE: int = Field(default=10, ge=1, le=100)
    DB_MAX_OVERFLOW: int = Field(default=20, ge=0, le=100)
    DB_POOL_TIMEOUT: int = Field(default=30, ge=5, le=120)
    DB_ECHO: bool = Field(default=False)

    # JWT & Authentication security (stored strictly as SecretStr)
    JWT_SECRET_KEY: Optional[SecretStr] = Field(default=None)
    JWT_ALGORITHM: str = Field(default="HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30, ge=5, le=1440)
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=7, ge=1, le=90)

    # Production API protection
    RATE_LIMIT_REQUESTS: int = Field(default=120, ge=10, le=5000)
    RATE_LIMIT_WINDOW_SECONDS: int = Field(default=60, ge=10, le=3600)
    MAX_REQUEST_BODY_BYTES: int = Field(default=1_048_576, ge=1024, le=10_485_760)

    # Provider API keys stored strictly as SecretStr
    GEMINI_API_KEY: Optional[SecretStr] = Field(default=None)
    OPENROUTER_API_KEY: Optional[SecretStr] = Field(default=None)
    GROQ_API_KEY: Optional[SecretStr] = Field(default=None)
    NEWS_API_KEY: Optional[SecretStr] = Field(default=None)
    TAVILY_API_KEY: Optional[SecretStr] = Field(default=None)

    # Configurable LLM model identifiers
    GEMINI_MODEL: str = Field(default="gemini-2.5-flash")
    OPENROUTER_MODEL: str = Field(default="meta-llama/llama-3.3-70b-instruct")
    GROQ_MODEL: str = Field(default="llama-3.3-70b-versatile")
    OPENROUTER_BASE_URL: str = Field(default="https://openrouter.ai/api/v1")

    # Execution, timeout, and retry settings
    LLM_REQUEST_TIMEOUT: float = Field(default=30.0, gt=0.5, le=180.0)
    LLM_HEALTHCHECK_TIMEOUT: float = Field(default=6.0, gt=0.5, le=30.0)
    LLM_MAX_RETRIES: int = Field(default=1, ge=0, le=5)
    LLM_RETRY_MIN_WAIT: float = Field(default=0.5, ge=0.0, le=10.0)
    LLM_RETRY_MAX_WAIT: float = Field(default=1.5, ge=0.0, le=30.0)
    LLM_DEFAULT_TEMPERATURE: float = Field(default=0.7, ge=0.0, le=2.0)
    LLM_DEFAULT_MAX_TOKENS: int = Field(default=1000, ge=1, le=32768)

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def _normalize_database_url(cls, value: str) -> str:
        if isinstance(value, str):
            url = value.strip()
            if url.startswith("postgres://"):
                return url.replace("postgres://", "postgresql+asyncpg://", 1)
            if url.startswith("postgresql://"):
                return url.replace("postgresql://", "postgresql+asyncpg://", 1)
            return url
        return value

    @field_validator(
        "GEMINI_API_KEY",
        "OPENROUTER_API_KEY",
        "GROQ_API_KEY",
        "NEWS_API_KEY",
        "TAVILY_API_KEY",
        "JWT_SECRET_KEY",
        mode="before",
    )
    @classmethod
    def _empty_string_to_none(cls, value):
        if isinstance(value, str):
            cleaned = value.strip().strip('"').strip("'").strip()
            if not cleaned:
                return None
            return cleaned
        return value

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.strip().lower() == "production"

    @property
    def sync_database_url(self) -> str:
        """Convert async DB URL to sync driver URL for Alembic migrations."""
        url = self.DATABASE_URL
        if url.startswith("postgresql+asyncpg://"):
            return url.replace("postgresql+asyncpg://", "postgresql+psycopg2://", 1)
        if url.startswith("sqlite+aiosqlite://"):
            return url.replace("sqlite+aiosqlite://", "sqlite://", 1)
        return url

    def get_jwt_secret(self) -> str:
        if self.JWT_SECRET_KEY is not None:
            raw = self.JWT_SECRET_KEY.get_secret_value().strip()
            if raw and not raw.startswith("your-"):
                return raw
        if self.is_production:
            raise ValueError("JWT_SECRET_KEY must be explicitly configured in production.")
        return _EPHEMERAL_DEV_JWT_SECRET

    def has_valid_key(self, attr_name: str) -> bool:
        secret = getattr(self, attr_name, None)
        if secret is None:
            return False
        raw = secret.get_secret_value().strip()
        if not raw or raw.startswith("your-"):
            return False
        return True

    def get_secret_values(self) -> List[str]:
        """Return raw secret strings solely for log redaction filters."""
        values: List[str] = []
        for field_name in (
            "GEMINI_API_KEY",
            "OPENROUTER_API_KEY",
            "GROQ_API_KEY",
            "NEWS_API_KEY",
            "TAVILY_API_KEY",
            "JWT_SECRET_KEY",
        ):
            secret = getattr(self, field_name, None)
            if secret is not None:
                raw = secret.get_secret_value().strip()
                if raw:
                    values.append(raw)
        values.append(_EPHEMERAL_DEV_JWT_SECRET)
        return values


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
