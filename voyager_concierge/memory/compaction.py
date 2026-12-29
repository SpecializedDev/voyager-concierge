"""Conversation history compaction, performed by ADK."""

from __future__ import annotations

from google.adk.apps.app import EventsCompactionConfig

from voyager_concierge.config.settings import VoyagerSettings


def build_compaction_config(settings: VoyagerSettings) -> EventsCompactionConfig:
    """Summarize old events every few turns, or sooner if the prompt grows too large."""
    return EventsCompactionConfig(
        compaction_interval=settings.compaction_interval,
        overlap_size=settings.compaction_overlap,
        token_threshold=settings.max_context_tokens,
        event_retention_size=settings.compaction_event_retention,
    )
