"""Gemini credentials: Vertex AI identity, environment variable, or Secret Manager."""

from __future__ import annotations

import os

import structlog

from voyager_concierge.config.settings import VoyagerSettings

logger = structlog.get_logger(__name__)

API_KEY_ENV_VAR = "GOOGLE_API_KEY"


def read_secret(project_id: str, secret_id: str, version: str = "latest") -> str:
    """Read a secret value from Google Cloud Secret Manager."""
    # Optional dependency: installed with the ``gcp`` extra.
    from google.cloud import secretmanager  # noqa: PLC0415

    name = f"projects/{project_id}/secrets/{secret_id}/versions/{version}"
    response = secretmanager.SecretManagerServiceClient().access_secret_version(name=name)
    return str(response.payload.data.decode("utf-8")).strip()


def ensure_model_credentials(settings: VoyagerSettings) -> None:
    """Load the Gemini API key from Secret Manager when nothing else provides credentials.

    Vertex AI uses the runtime identity and needs no key. Locally, the key comes from ``.env``.
    """
    if settings.use_vertexai or os.getenv(API_KEY_ENV_VAR) or not settings.gcp_project_id:
        return
    os.environ[API_KEY_ENV_VAR] = read_secret(settings.gcp_project_id, settings.api_key_secret_id)
    logger.info("secrets.api_key_loaded", secret_id=settings.api_key_secret_id)
