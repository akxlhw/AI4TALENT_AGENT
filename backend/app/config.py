"""
Pydantic Settings for AI4TALENTS-Agent-MVP
Phase: 0 — Environment variable management
"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    APP_NAME: str = "AI4TALENTS-Agent-MVP"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    # Redis / fakeredis
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_PASSWORD: str | None = None
    REDIS_NAMESPACE: str = "agent"
    USE_FAKEREDIS: bool = True

    # Hermes Agent — API Server integration (Scheme A)
    HERMES_API_BASE_URL: str = "http://localhost:8642"  # hermes gateway api-server default port
    HERMES_API_KEY: str | None = None  # Optional API key for hermes api-server
    HERMES_AGENT_NAME: str = "talent_discovery"
    HERMES_TIMEOUT: int = 60

    # Paths
    HERMES_CONFIG_PATH: Path = Path("backend/hermes/agents/hermes_config.yaml")

    @property
    def redis_url(self) -> str:
        auth = f":{self.REDIS_PASSWORD}@" if self.REDIS_PASSWORD else ""
        return f"redis://{auth}{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
