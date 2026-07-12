"""Application configuration: local paths, database URL, and model settings."""
from pathlib import Path

from pydantic_settings import BaseSettings

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    database_url: str = (
        "postgresql+psycopg2://postgres@/erp_release_intel?host=/tmp"
    )
    data_dir: Path = PROJECT_ROOT / "data"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"
    embedding_dim: int = 384
    max_upload_bytes: int = 200 * 1024 * 1024

    model_config = {"env_file": str(PROJECT_ROOT / ".env"), "extra": "ignore"}

    @property
    def landing_dir(self) -> Path:
        return self.data_dir / "landing"

    @property
    def bronze_dir(self) -> Path:
        return self.data_dir / "bronze"


settings = Settings()
settings.landing_dir.mkdir(parents=True, exist_ok=True)
settings.bronze_dir.mkdir(parents=True, exist_ok=True)

# Settings that may be overridden from the app_settings table.
# Precedence: environment/.env value wins, then DB row, then class default.
DB_TUNABLE_KEYS = ("openai_api_key", "openai_model", "embedding_model")
_env_pinned = {
    key for key in DB_TUNABLE_KEYS
    if getattr(settings, key) != Settings.model_fields[key].default
}


def refresh_runtime_settings(db) -> None:
    """Overlay DB-stored settings onto the live settings object."""
    from app.models import AppSetting

    for row in db.query(AppSetting).filter(AppSetting.key.in_(DB_TUNABLE_KEYS)):
        if row.key not in _env_pinned and row.value:
            setattr(settings, row.key, row.value)
