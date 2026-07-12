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
