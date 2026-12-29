"""App wiring, model routing, credentials, and session storage."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from voyager_concierge.agents.orchestrator import build_voyager_app
from voyager_concierge.config import secrets
from voyager_concierge.config.settings import VoyagerSettings
from voyager_concierge.memory.sessions import build_session_service


def test_agent_hierarchy_and_model_routing() -> None:
    settings = VoyagerSettings(fast_model="fast", planning_model="smart")
    root = build_voyager_app(settings).root_agent
    pipeline, booking = root.sub_agents
    models = {agent.name: agent.model for agent in (root, *pipeline.sub_agents, booking)}
    assert models == {
        "voyager_coordinator": "smart",
        "flight_and_hotel_researcher": "fast",
        "visa_and_budget_analyst": "fast",
        "itinerary_planner": "smart",
        "booking_executor": "smart",
    }


def test_app_enables_guardrails_compaction_and_caching() -> None:
    app = build_voyager_app(VoyagerSettings(max_context_tokens=9000))
    assert [p.name for p in app.plugins] == ["voyager_policy_plugin"]
    assert app.events_compaction_config is not None
    assert app.events_compaction_config.token_threshold == 9000
    assert app.context_cache_config is not None


@pytest.mark.parametrize(
    ("vertex", "env_key", "expected"),
    [(False, None, "from-secret-manager"), (False, "local", "local"), (True, None, None)],
)
def test_api_key_source(
    vertex: bool, env_key: str | None, expected: str | None, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(secrets.API_KEY_ENV_VAR, env_key or "")
    monkeypatch.setattr(secrets, "read_secret", lambda *_: "from-secret-manager")
    secrets.ensure_model_credentials(VoyagerSettings(gcp_project_id="demo", use_vertexai=vertex))
    assert (os.environ[secrets.API_KEY_ENV_VAR] or None) == expected


async def test_sessions_survive_a_restart(tmp_path: Path) -> None:
    settings = VoyagerSettings(session_db_url=f"sqlite+aiosqlite:///{tmp_path}/sessions.db")
    created = await build_session_service(settings).create_session(app_name="a", user_id="u")
    loaded = await build_session_service(settings).get_session(
        app_name="a", user_id="u", session_id=created.id
    )
    assert loaded is not None
