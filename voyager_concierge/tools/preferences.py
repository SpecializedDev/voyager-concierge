"""Traveler preference tools.

The user ID always comes from the ADK session, never from the model, so one traveler cannot
read or write another traveler's preferences.
"""

from __future__ import annotations

import asyncio
from typing import Any

from google.adk.tools import ToolContext
from pydantic import ValidationError

from voyager_concierge.memory.async_memory import get_memory_consolidator
from voyager_concierge.memory.preference_store import get_preference_store
from voyager_concierge.schemas.travel import TravelerPreferenceInput
from voyager_concierge.tools.errors import tool_error, validation_error

_MAX_RESULTS = 10


async def retrieve_traveler_preferences(
    query: str, tool_context: ToolContext, top_k: int = 5
) -> dict[str, Any]:
    """Retrieve the current traveler's saved preferences, most relevant first.

    Args:
        query: What is being planned (e.g., ``quiet hotel near the metro``).
        top_k: Maximum number of preferences to return (1 to 10).

    Returns:
        ``status="success"`` with a ranked ``preferences`` list, or ``status="error"`` with
        ``recovery_instructions``.
    """
    if not query.strip():
        return tool_error(
            "EMPTY_MEMORY_QUERY",
            "query must not be empty.",
            "Describe what is being planned.",
            "Call retrieve_traveler_preferences with a descriptive query.",
        )
    records = await asyncio.to_thread(
        get_preference_store().search_preferences,
        user_id=tool_context.session.user_id,
        query=query,
        top_k=max(1, min(top_k, _MAX_RESULTS)),
    )
    return {
        "status": "success",
        "preferences": [record.model_dump(exclude={"user_id"}) for record in records],
    }


async def schedule_traveler_preference_consolidation(
    category: str, preference_text: str, tool_context: ToolContext
) -> dict[str, Any]:
    """Remember a lasting preference of the current traveler without delaying the reply.

    PII is scrubbed before the preference is stored by a background task.

    Args:
        category: ``seating``, ``hotel``, ``dietary``, ``airline``, ``budget``, or ``general``.
        preference_text: Short description of the preference to remember across trips.

    Returns:
        ``status="queued_async"`` with a ``job_id``, or ``status="error"`` with
        ``recovery_instructions``.
    """
    try:
        preference = TravelerPreferenceInput.model_validate(
            {"category": category.strip().lower(), "preference_text": preference_text.strip()}
        )
    except ValidationError as exc:
        return validation_error(exc, "schedule_traveler_preference_consolidation")

    job_id = get_memory_consolidator().enqueue_preference(
        user_id=tool_context.session.user_id, preference=preference
    )
    return {"status": "queued_async", "job_id": job_id}
