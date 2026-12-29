"""Persistent ADK session storage."""

from __future__ import annotations

from google.adk.sessions import DatabaseSessionService

from voyager_concierge.config.settings import VoyagerSettings, get_settings


def build_session_service(settings: VoyagerSettings | None = None) -> DatabaseSessionService:
    """Create a database-backed session service.

    Raises instead of falling back to memory, so lost persistence is never silent. ``adk web``
    and ``adk api_server`` build the same service from ``--session_service_uri``.
    """
    return DatabaseSessionService(db_url=(settings or get_settings()).session_db_url)
