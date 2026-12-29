"""Booking tool and human approval."""

from __future__ import annotations

import inspect
from typing import Any

import pytest

from voyager_concierge.config.settings import get_settings
from voyager_concierge.tools import reserve_confirmed_itinerary
from voyager_concierge.tools.booking import BOOKING_STATE_KEY

BOOKING = {
    "flight_offer_id": "FLT-SFO-NRT-101",
    "hotel_offer_id": "HTL-TYO-001",
    "traveler_display_name": "Alex Rivera",
    "check_in_date": "2027-05-10",
    "check_out_date": "2027-05-15",
}


def test_first_call_asks_the_human_and_books_nothing(make_context: Any) -> None:
    context = make_context()
    result = reserve_confirmed_itinerary(**BOOKING, tool_context=context)
    assert result["status"] == "pending_human_approval"
    assert result["booking_reference"] is None
    assert "$2,508.80" in context.hints[0]
    assert context.actions.skip_summarization is True
    assert BOOKING_STATE_KEY not in context.state


def test_repeating_the_call_does_not_approve_it(make_context: Any) -> None:
    context = make_context()
    for _ in range(3):
        result = reserve_confirmed_itinerary(**BOOKING, tool_context=context)
        assert result["status"] == "pending_human_approval"


def test_model_has_no_argument_for_approval_or_price() -> None:
    parameters = set(inspect.signature(reserve_confirmed_itinerary).parameters)
    assert parameters == {*BOOKING, "tool_context"}


def test_human_approval_books_at_the_catalog_price(make_context: Any) -> None:
    context = make_context(confirmed=True)
    result = reserve_confirmed_itinerary(**BOOKING, tool_context=context)
    assert result["status"] == "confirmed"
    assert result["total_usd"] == 2508.8
    assert context.state[BOOKING_STATE_KEY] == result["booking_reference"]


def test_human_rejection_books_nothing(make_context: Any) -> None:
    context = make_context(confirmed=False)
    result = reserve_confirmed_itinerary(**BOOKING, tool_context=context)
    assert result["status"] == "rejected_by_human"
    assert BOOKING_STATE_KEY not in context.state


@pytest.mark.parametrize(
    ("override", "code"),
    [
        ({"flight_offer_id": "FLT-FAKE"}, "UNKNOWN_OFFER_ID"),
        ({"hotel_offer_id": "HTL-FAKE"}, "UNKNOWN_OFFER_ID"),
        ({"check_out_date": "2027-05-10"}, "SCHEMA_VALIDATION_ERROR"),
        ({"traveler_display_name": "Alex 123456789"}, "SCHEMA_VALIDATION_ERROR"),
    ],
)
def test_invalid_bookings_fail_even_when_approved(
    override: dict[str, str], code: str, make_context: Any
) -> None:
    result = reserve_confirmed_itinerary(
        **{**BOOKING, **override}, tool_context=make_context(confirmed=True)
    )
    assert result["error_code"] == code


def test_budget_ceiling(monkeypatch: pytest.MonkeyPatch, make_context: Any) -> None:
    monkeypatch.setattr(get_settings(), "max_trip_budget_usd", 1000.0)
    result = reserve_confirmed_itinerary(**BOOKING, tool_context=make_context(confirmed=True))
    assert result["error_code"] == "POLICY_BUDGET_CEILING_EXCEEDED"
