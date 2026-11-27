"""Application configuration.

All settings come from environment variables (or a local `.env` file), so the same code
runs against local Docker Postgres today and a hosted Postgres later with no code change.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# SKILLMATCH_ROOT lets an installed (non-editable) package find alembic.ini and docs/,
# e.g. inside the Docker image where the code lives in site-packages.
REPO_ROOT = Path(os.environ.get("SKILLMATCH_ROOT") or Path(__file__).resolve().parent.parent)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    # --- Database ---
    database_url: str = Field(
        default="postgresql+psycopg://skillmatch:skillmatch@localhost:5432/skillmatch",
        description="SQLAlchemy URL. Any Postgres works; SQLite is used only in tests.",
    )

    # --- Paths ---
    data_dir: Path = Field(default=REPO_ROOT / "data")

    # --- Collection ---
    user_agent: str = Field(
        default="SkillMatch/0.1 (student portfolio project; contact: set CONTACT_EMAIL)",
    )
    contact_email: str = ""
    request_delay_seconds: float = 1.5
    request_timeout_seconds: float = 30.0
    enabled_sources: str = Field(
        default="remoteok,jobicy,hn_whoishiring,adzuna",
        description="Comma-separated collector keys. Arbeitnow is off until you approve it.",
    )
    jobicy_industries: str = "engineering,data-science,cybersecurity"
    adzuna_app_id: str = ""
    adzuna_app_key: str = ""
    adzuna_country: str = "in"
    adzuna_queries: str = "software engineer,data scientist,data engineer,machine learning,devops"
    adzuna_max_pages: int = 2

    # --- ML ---
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    use_embeddings: bool = True
    mlflow_tracking_uri: str = ""

    # --- API ---
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    match_rate_limit: str = "20/minute"
    default_rate_limit: str = "120/minute"
    max_upload_mb: int = 5
    log_level: str = "INFO"
    # Ephemeral-disk hosts: pull published indexes from Postgres at startup and check for
    # newer ones every `artifact_check_seconds` (see ml/bundle.py).
    pull_artifacts_on_start: bool = False
    artifact_check_seconds: int = 600

    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"

    @property
    def artifacts_dir(self) -> Path:
        return self.data_dir / "artifacts"

    @property
    def gold_dir(self) -> Path:
        return self.data_dir / "gold"

    @property
    def ratings_dir(self) -> Path:
        return self.data_dir / "ratings"

    @property
    def reports_dir(self) -> Path:
        return self.data_dir / "reports"

    @property
    def enabled_source_keys(self) -> list[str]:
        return [s.strip() for s in self.enabled_sources.split(",") if s.strip()]

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def full_user_agent(self) -> str:
        if self.contact_email:
            return f"SkillMatch/0.1 (student portfolio project; +mailto:{self.contact_email})"
        return self.user_agent


@lru_cache
def get_settings() -> Settings:
    return Settings()
