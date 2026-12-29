"""Hotel search tool."""

from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from voyager_concierge.schemas.travel import HotelOption, HotelSearchInput, HotelSearchOutput
from voyager_concierge.tools.catalog import SYNTHETIC_HOTELS
from voyager_concierge.tools.errors import tool_error, validation_error


def search_boutique_hotels(
    city: str,
    check_in_date: str,
    check_out_date: str,
    max_nightly_rate_usd: float | None = None,
    min_rating: float = 4.0,
) -> dict[str, Any]:
    """Search synthetic boutique hotels in a city and price the full stay.

    Args:
        city: Destination city name (e.g., ``Tokyo``, ``Lisbon``, ``Paris``, ``Zurich``).
        check_in_date: Check-in date in ISO format (``YYYY-MM-DD``).
        check_out_date: Check-out date in ISO format, strictly after ``check_in_date``.
        max_nightly_rate_usd: Optional ceiling on the nightly rate in USD.
        min_rating: Minimum guest rating from 1.0 to 5.0.

    Returns:
        ``status="success"`` with ``options`` sorted by rating, or ``status="error"`` with
        ``recovery_instructions``.
    """
    try:
        req = HotelSearchInput.model_validate(
            {
                "city": city.strip(),
                "check_in_date": check_in_date,
                "check_out_date": check_out_date,
                "max_nightly_rate_usd": max_nightly_rate_usd,
                "min_rating": min_rating,
            }
        )
    except ValidationError as exc:
        return validation_error(exc, "search_boutique_hotels")

    options = [
        HotelOption.model_validate(
            {**row, "total_stay_usd": round(row["nightly_rate_usd"] * req.nights, 2)}
        )
        for row in SYNTHETIC_HOTELS
        if row["city"].lower() == req.city.lower()
        and row["rating"] >= req.min_rating
        and (
            req.max_nightly_rate_usd is None or row["nightly_rate_usd"] <= req.max_nightly_rate_usd
        )
    ]
    if not options:
        cities = ", ".join(sorted({row["city"] for row in SYNTHETIC_HOTELS}))
        return tool_error(
            "NO_HOTELS_MATCHED",
            f"No boutique hotels in '{req.city}' match the filters.",
            f"Check the city is one of {cities}, or relax max_nightly_rate_usd or min_rating.",
            "Call search_boutique_hotels with relaxed filters.",
        )

    return HotelSearchOutput(
        city=options[0].city,
        nights=req.nights,
        options=sorted(options, key=lambda option: (-option.rating, option.nightly_rate_usd)),
    ).model_dump()
