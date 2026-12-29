"""Search, visa, and budget tools."""

from __future__ import annotations

import inspect

import pytest

from voyager_concierge import tools
from voyager_concierge.schemas.travel import (
    BookingRequestInput,
    FlightSearchInput,
    HotelSearchInput,
)

DATES = ("2027-05-10", "2027-05-15")


@pytest.mark.parametrize("name", tools.__all__)
def test_docstring_describes_every_argument(name: str) -> None:
    function = getattr(tools, name)
    doc = inspect.getdoc(function) or ""
    assert "Returns:" in doc
    for parameter in inspect.signature(function).parameters:
        if parameter != "tool_context":
            assert f"{parameter}:" in doc


@pytest.mark.parametrize("model", [FlightSearchInput, HotelSearchInput, BookingRequestInput])
def test_schemas_reject_unknown_fields(model: type) -> None:
    assert model.model_json_schema()["additionalProperties"] is False


def test_flight_search_returns_matching_offers() -> None:
    result = tools.search_roundtrip_flights("sfo", "NRT", *DATES)
    assert [o["flight_offer_id"] for o in result["options"]] == ["FLT-SFO-NRT-101"]


@pytest.mark.parametrize(
    ("args", "code"),
    [
        (("ZZZ", "NRT", *DATES), "UNSUPPORTED_IATA_CODE"),
        (("SFO", "NRT", *reversed(DATES)), "SCHEMA_VALIDATION_ERROR"),
        (("SFO", "NRT", *DATES, "economy", 10.0), "NO_FLIGHTS_MATCHED"),
    ],
)
def test_flight_search_errors_are_guided(args: tuple, code: str) -> None:
    result = tools.search_roundtrip_flights(*args)
    assert result["error_code"] == code
    assert result["recovery_instructions"]


def test_hotel_search_prices_the_stay_and_sorts_by_rating() -> None:
    result = tools.search_boutique_hotels("tokyo", *DATES)
    assert result["nights"] == 5
    assert [o["total_stay_usd"] for o in result["options"]] == [1300.0, 875.0]


@pytest.mark.parametrize(
    ("args", "required"),
    [(("US", "JP", 90), False), (("US", "JP", 91), True), (("US", "BR", 5), True)],
)
def test_visa_rules(args: tuple, required: bool) -> None:
    assert tools.check_destination_visa_requirements(*args)["visa_required"] is required


def test_budget_breakdown() -> None:
    result = tools.calculate_trip_budget_breakdown(940.0, 1300.0, 5, target_budget_usd=3000.0)
    assert result["taxes_and_fees_usd"] == 268.8
    assert result["grand_total_usd"] == 3108.8
    assert result["within_budget"] is False
    assert result["budget_variance_usd"] == -108.8
