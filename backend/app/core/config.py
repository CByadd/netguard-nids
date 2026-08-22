"""Environment-based configuration. No hard-coded secrets — everything comes from env vars."""
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Local dev: backend/app/core/config.py -> parents[3] is the repo root, so
# this resolves to <repo>/ml/models. In Docker, ML_MODELS_DIR is set
# explicitly (see docker-compose.yml) since the image layout differs.
_DEFAULT_MODELS_DIR = Path(__file__).resolve().parents[3] / "ml" / "models"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Network Intrusion Deduction System"
    environment: str = "development"

    database_url: str = "postgresql+psycopg://nids:nids@localhost:5432/nids"

    cors_origins: list[str] = ["http://localhost:5173"]

    log_level: str = "INFO"

    ml_models_dir: str = str(_DEFAULT_MODELS_DIR)
    random_forest_version: str = "1.0.0"
    isolation_forest_version: str = "1.0.0"


settings = Settings()
