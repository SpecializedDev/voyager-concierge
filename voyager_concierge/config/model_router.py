"""Routes each agent role to a fast or a planning model."""

from __future__ import annotations

from enum import StrEnum

from voyager_concierge.config.settings import VoyagerSettings


class TaskType(StrEnum):
    """Kinds of work an agent does."""

    LOOKUP = "lookup"
    COORDINATION = "coordination"
    PLANNING = "planning"
    BOOKING = "booking"


# Tool lookups are simple and frequent; everything else needs stronger reasoning.
_FAST_TASKS = frozenset({TaskType.LOOKUP})


def select_model(task: TaskType, settings: VoyagerSettings) -> str:
    """Return the model ID to use for a task."""
    return settings.fast_model if task in _FAST_TASKS else settings.planning_model
