"""Agent hierarchy.

voyager_coordinator (planning model)
├── trip_planning_pipeline (sequential)
│   ├── flight_and_hotel_researcher (fast model)
│   ├── visa_and_budget_analyst (fast model)
│   └── itinerary_planner (planning model)
└── booking_executor (planning model, human approval required)
"""

from __future__ import annotations

from google.adk.agents import LlmAgent, SequentialAgent
from google.adk.agents.context_cache_config import ContextCacheConfig
from google.adk.apps.app import App

from voyager_concierge.config.model_router import TaskType, select_model
from voyager_concierge.config.settings import VoyagerSettings
from voyager_concierge.guardrails.policy_plugin import VoyagerPolicyPlugin
from voyager_concierge.memory.compaction import build_compaction_config
from voyager_concierge.prompts import constitution
from voyager_concierge.tools import (
    calculate_trip_budget_breakdown,
    check_destination_visa_requirements,
    reserve_confirmed_itinerary,
    retrieve_traveler_preferences,
    schedule_traveler_preference_consolidation,
    search_boutique_hotels,
    search_roundtrip_flights,
)

# Gemini does not cache prefixes shorter than this.
_MIN_CACHE_TOKENS = 4096


def _build_planning_pipeline(settings: VoyagerSettings) -> SequentialAgent:
    """Build the pipeline that turns a trip request into a costed itinerary."""
    researcher = LlmAgent(
        name="flight_and_hotel_researcher",
        model=select_model(TaskType.LOOKUP, settings),
        description="Finds flights and boutique hotels for the traveler's route and dates.",
        instruction=constitution.RESEARCHER_INSTRUCTION,
        tools=[search_roundtrip_flights, search_boutique_hotels],
        output_key="research_options",
    )
    analyst = LlmAgent(
        name="visa_and_budget_analyst",
        model=select_model(TaskType.LOOKUP, settings),
        description="Checks visa rules and calculates the itemized trip budget.",
        instruction=constitution.ANALYST_INSTRUCTION,
        tools=[check_destination_visa_requirements, calculate_trip_budget_breakdown],
        output_key="visa_and_budget",
    )
    planner = LlmAgent(
        name="itinerary_planner",
        model=select_model(TaskType.PLANNING, settings),
        description="Writes the day-by-day itinerary from the research and budget.",
        instruction=constitution.PLANNER_INSTRUCTION,
        tools=[retrieve_traveler_preferences],
        output_key="proposed_itinerary",
    )
    return SequentialAgent(
        name="trip_planning_pipeline",
        description="Plans a trip: flights, hotels, visa, budget, then a full itinerary.",
        sub_agents=[researcher, analyst, planner],
    )


def _build_booking_executor(settings: VoyagerSettings) -> LlmAgent:
    """Build the agent that books an itinerary once the traveler approves."""
    return LlmAgent(
        name="booking_executor",
        model=select_model(TaskType.BOOKING, settings),
        description="Books a chosen flight and hotel after the traveler approves.",
        instruction=constitution.BOOKING_INSTRUCTION,
        tools=[reserve_confirmed_itinerary],
    )


def build_voyager_coordinator(settings: VoyagerSettings) -> LlmAgent:
    """Build the root agent and its specialists."""
    return LlmAgent(
        name="voyager_coordinator",
        model=select_model(TaskType.COORDINATION, settings),
        description="Talks to the traveler and delegates planning and booking.",
        instruction=constitution.COORDINATOR_INSTRUCTION,
        tools=[retrieve_traveler_preferences, schedule_traveler_preference_consolidation],
        sub_agents=[_build_planning_pipeline(settings), _build_booking_executor(settings)],
    )


def build_voyager_app(settings: VoyagerSettings) -> App:
    """Build the ADK app with guardrails, history compaction, and context caching."""
    return App(
        name=settings.app_name,
        root_agent=build_voyager_coordinator(settings),
        plugins=[VoyagerPolicyPlugin()],
        events_compaction_config=build_compaction_config(settings),
        context_cache_config=ContextCacheConfig(min_tokens=_MIN_CACHE_TOKENS),
    )
