"""Environment-backed application settings."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    app_name: str = "TRACE"
    database_url: str = "postgresql+psycopg://trace:trace@localhost:5432/trace"
    redis_url: str = "redis://localhost:6379/0"
    upload_dir: str = "../storage/uploads"
    max_upload_bytes: int = 25_000_000
    sql_timeout_seconds: int = 5
    sql_row_limit: int = 1000
    cors_origins: str = "http://localhost:3000"
    llm_provider: str = "ollama"
    llm_model: str = "llama3.2"
    llm_api_base: str | None = None
    llm_api_key: str | None = None

@lru_cache
def get_settings() -> Settings:
    """Return cached settings for dependency injection."""
    return Settings()
