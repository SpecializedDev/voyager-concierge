"""ADK entry point, loaded by ``adk web``, ``adk run``, and ``adk api_server``."""

from __future__ import annotations

from voyager_concierge.agents.orchestrator import build_voyager_app
from voyager_concierge.config.secrets import ensure_model_credentials
from voyager_concierge.config.settings import get_settings
from voyager_concierge.observability.logging import configure_structured_logging
from voyager_concierge.observability.tracing import configure_tracing

_settings = get_settings()
configure_structured_logging(_settings.log_level)
configure_tracing(_settings)
ensure_model_credentials(_settings)

app = build_voyager_app(_settings)
root_agent = app.root_agent
