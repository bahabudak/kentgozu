from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Ortam değişkenlerinden okunan uygulama yapılandırması."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "KentGözü API"
    app_env: str = "development"
    debug: bool = True
    api_v1_prefix: str = "/api/v1"

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/kentgozu"

    upload_dir: str = "uploads"
    max_upload_size_mb: int = 10

    default_dedup_radius_m: int = 50
    dedup_lookback_days: int = 14

    admin_password: str = "kentgozu2026"

    anthropic_api_key: str = ""
    claude_model: str = "claude-opus-5-5"

    @property
    def upload_path(self) -> Path:
        return Path(self.upload_dir)


@lru_cache
def get_settings() -> Settings:
    """Önbelleğe alınmış Settings örneği döndürür."""
    return Settings()
