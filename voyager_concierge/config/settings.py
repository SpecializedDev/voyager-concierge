"""Application settings, read from environment variables and ``.env``."""

from __future__ import annotations

from functools import lru_cache

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class VoyagerSettings(BaseSettings):
    """Runtime configuration. Fields map to ``VOYAGER_<NAME>`` unless aliased."""

    model_config = SettingsConfigDict(
        env_prefix="VOYAGER_",
        env_file=".env",
        env_ignore_empty=True,
        extra="ignore",
        populate_by_name=True,
    )

    app_name: str = "voyager_concierge"
    log_level: str = "INFO"

    # Google Cloud
    gcp_project_id: str | None = Field(
        default=None, validation_alias=AliasChoices("GOOGLE_CLOUD_PROJECT", "GCP_PROJECT_ID")
    )
    use_vertexai: bool = Field(default=False, validation_alias="GOOGLE_GENAI_USE_VERTEXAI")
    api_key_secret_id: str = "voyager-google-api-key"
    enable_cloud_dlp: bool = False
    enable_cloud_trace: bool = False

    # Models
    fast_model: str = "gemini-3.8-flash"
    planning_model: str = "gemini-4-helium"

    # Memory and context
    session_db_url: str = "sqlite+aiosqlite:///./voyager_sessions.db"
    preferences_db_path: str = "./voyager_preferences.db"
    max_context_tokens: int = Field(default=20_000, ge=500)
    compaction_interval: int = Field(default=6, ge=2)
    compaction_overlap: int = Field(default=2, ge=1)
    compaction_event_retention: int = Field(default=10, ge=1)

    # Policy
    max_trip_budget_usd: float = Field(default=25_000.0, gt=0)


@lru_cache(maxsize=1)
def get_settings() -> VoyagerSettings:
    """Return the shared settings."""
    return VoyagerSettings()
