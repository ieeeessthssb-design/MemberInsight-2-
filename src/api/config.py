from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    APP_NAME: str = "MemberInsight API"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/memberinsight"
    DATABASE_ECHO: bool = False

    # CORS
    CORS_ORIGINS: list[str] = ["*"]

    # Auth (JWT) — override in .env for any real deployment
    SECRET_KEY: str = "dev-secret-change-me-0123456789abcdef0123456789abcdef"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24

    # Initial officer seeded by `python -m src.api.seed`
    OFFICER_EMAIL: str = "admin@memberinsight.local"
    OFFICER_PASSWORD: str = "admin1234"

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": True,
    }


@lru_cache
def get_settings() -> Settings:
    """Cached singleton for app settings."""
    return Settings()
