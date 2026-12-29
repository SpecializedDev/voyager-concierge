"""Preference storage and tools."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from voyager_concierge.memory.async_memory import AsyncMemoryConsolidator
from voyager_concierge.memory.preference_store import PreferenceStore
from voyager_concierge.schemas.travel import TravelerPreferenceInput
from voyager_concierge.tools import preferences


@pytest.fixture
def store(tmp_path: Path) -> PreferenceStore:
    return PreferenceStore(tmp_path / "preferences.db")


def test_preferences_survive_reopening_and_are_ranked(tmp_path: Path) -> None:
    path = tmp_path / "preferences.db"
    first = PreferenceStore(path)
    first.save_preference(user_id="alex", category="seating", preference_text="Window seat")
    first.save_preference(user_id="alex", category="hotel", preference_text="Quiet hotel by metro")

    results = PreferenceStore(path).search_preferences(user_id="alex", query="quiet metro hotel")
    assert [r.category for r in results] == ["hotel", "seating"]
    assert results[0].similarity_score > results[1].similarity_score


def test_duplicates_are_stored_once(store: PreferenceStore) -> None:
    for text in ("Window seat", "window SEAT"):
        store.save_preference(user_id="alex", category="seating", preference_text=text)
    assert len(store.search_preferences(user_id="alex", query="seat")) == 1


async def test_background_save_scrubs_pii(store: PreferenceStore) -> None:
    consolidator = AsyncMemoryConsolidator(store)
    preference = TravelerPreferenceInput(
        category="general", preference_text="Aisle seat, email alex@example.com"
    )
    consolidator.enqueue_preference(user_id="alex", preference=preference)
    await consolidator.flush()
    (record,) = store.search_preferences(user_id="alex", query="aisle")
    assert record.preference_text == "Aisle seat, email [REDACTED_EMAIL]"


async def test_failed_background_save_is_logged(
    store: PreferenceStore, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def fail(**_: Any) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(store, "save_preference", fail)
    consolidator = AsyncMemoryConsolidator(store)
    preference = TravelerPreferenceInput(category="general", preference_text="Aisle seat")
    consolidator.enqueue_preference(user_id="alex", preference=preference)
    await consolidator.flush()
    assert "memory.async.failed" in capsys.readouterr().out


async def test_tools_only_see_the_session_user(
    store: PreferenceStore, monkeypatch: pytest.MonkeyPatch, make_context: Any
) -> None:
    consolidator = AsyncMemoryConsolidator(store)
    monkeypatch.setattr(preferences, "get_preference_store", lambda: store)
    monkeypatch.setattr(preferences, "get_memory_consolidator", lambda: consolidator)

    await preferences.schedule_traveler_preference_consolidation(
        "seating", "Window seat", make_context(user_id="alex")
    )
    await consolidator.flush()

    alex = await preferences.retrieve_traveler_preferences("seat", make_context(user_id="alex"))
    sam = await preferences.retrieve_traveler_preferences("seat", make_context(user_id="sam"))
    assert len(alex["preferences"]) == 1
    assert sam["preferences"] == []
