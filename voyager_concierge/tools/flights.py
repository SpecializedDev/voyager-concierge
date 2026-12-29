"""Flight search tool."""

from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from voyager_concierge.schemas.travel import FlightOption, FlightSearchInput, FlightSearchOutput
from voyager_concierge.tools.catalog import SYNTHETIC_AIRPORTS, SYNTHETIC_FLIGHTS
from voyager_concierge.tools.errors import tool_error, validation_error


def search_roundtrip_flights(
    origin_iata: str,
    destination_iata: str,
    departure_date: str,
    return_date: str,
    cabin_class: str = "economy",
    max_price_usd: float | None = None,
) -> dict[str, Any]:
    """Search synthetic roundtrip flight offers between two airports.

    Use this whenever a traveler asks for flight options, airfares, or route comparisons.

    Args:
        origin_iata: 3-letter IATA code of the departure airport (e.g., ``SFO``).
        destination_iata: 3-letter IATA code of the destination airport (e.g., ``NRT``).
        departure_date: Outbound date in ISO format (``YYYY-MM-DD``).
        return_date: Return date in ISO format, strictly after ``departure_date``.
        cabin_class: ``economy``, ``premium_economy``, or ``business``.
        max_price_usd: Optional ceiling on the roundtrip fare in USD.

    Returns:
        ``status="success"`` with ``options`` sorted by price, or ``status="error"`` with
        ``recovery_instructions``.
    """
    try:
        req = FlightSearchInput.model_validate(
            {
                "origin_iata": origin_iata.strip().upper(),
                "destination_iata": destination_iata.strip().upper(),
                "departure_date": departure_date,
                "return_date": return_date,
                "cabin_class": cabin_class.strip().lower(),
                "max_price_usd": max_price_usd,
            }
        )
    except ValidationError as exc:
        return validation_error(exc, "search_roundtrip_flights")

    unknown = {req.origin_iata, req.destination_iata} - SYNTHETIC_AIRPORTS
    if unknown:
        supported = ", ".join(sorted(SYNTHETIC_AIRPORTS))
        return tool_error(
            "UNSUPPORTED_IATA_CODE",
            f"Unsupported airport code(s): {', '.join(sorted(unknown))}.",
            f"Use one of the supported codes ({supported}) or ask for a nearby major hub.",
            "Call search_roundtrip_flights again with supported codes.",
        )

    options = [
        FlightOption.model_validate(
            {**row, "departure_date": departure_date, "return_date": return_date}
        )
        for row in SYNTHETIC_FLIGHTS
        if row["origin_iata"] == req.origin_iata
        and row["destination_iata"] == req.destination_iata
        and row["cabin_class"] == req.cabin_class
        and (req.max_price_usd is None or row["price_usd"] <= req.max_price_usd)
    ]
    if not options:
        return tool_error(
            "NO_FLIGHTS_MATCHED",
            f"No {req.cabin_class} flights from {req.origin_iata} to {req.destination_iata} "
            "match the filters.",
            "Relax max_price_usd or try another cabin class. If the route has no flights in any "
            "cabin, tell the traveler it is not available.",
            "Call search_roundtrip_flights with relaxed filters.",
        )

    return FlightSearchOutput(
        origin_iata=req.origin_iata,
        destination_iata=req.destination_iata,
        options=sorted(options, key=lambda option: option.price_usd),
    ).model_dump(mode="json")
