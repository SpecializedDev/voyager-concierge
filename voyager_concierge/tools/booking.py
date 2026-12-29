"""Booking tool, gated on human confirmation."""

from __future__ import annotations

import hashlib
from typing import Any

import structlog
from google.adk.tools import ToolContext
from pydantic import ValidationError

from voyager_concierge.config.settings import get_settings
from voyager_concierge.guardrails.hitl import ApprovalStatus, check_human_approval
from voyager_concierge.schemas.travel import BookingOutput, BookingRequestInput
from voyager_concierge.tools.catalog import find_flight, find_hotel
from voyager_concierge.tools.errors import tool_error, validation_error
from voyager_concierge.tools.pricing import booking_total

logger = structlog.get_logger(__name__)

BOOKING_STATE_KEY = "confirmed_booking_reference"


def reserve_confirmed_itinerary(
    flight_offer_id: str,
    hotel_offer_id: str,
    traveler_display_name: str,
    check_in_date: str,
    check_out_date: str,
    tool_context: ToolContext,
) -> dict[str, Any]:
    """Reserve a synthetic flight and hotel after the traveler confirms in the UI.

    HIGH-STAKES ACTION. The first call pauses and asks the traveler to confirm; the booking is
    made only if they accept. The price is computed from the catalog.

    Args:
        flight_offer_id: Offer ID returned by ``search_roundtrip_flights``.
        hotel_offer_id: Offer ID returned by ``search_boutique_hotels``.
        traveler_display_name: Traveler's name. Never include passport or card numbers.
        check_in_date: Hotel check-in date in ISO format (``YYYY-MM-DD``).
        check_out_date: Hotel check-out date in ISO format, after ``check_in_date``.

    Returns:
        ``status`` of ``pending_human_approval``, ``confirmed``, or ``rejected_by_human``, or
        ``status="error"`` with ``recovery_instructions``.
    """
    try:
        req = BookingRequestInput.model_validate(
            {
                "flight_offer_id": flight_offer_id.strip(),
                "hotel_offer_id": hotel_offer_id.strip(),
                "traveler_display_name": traveler_display_name,
                "check_in_date": check_in_date,
                "check_out_date": check_out_date,
            }
        )
    except ValidationError as exc:
        return validation_error(exc, "reserve_confirmed_itinerary")

    flight = find_flight(req.flight_offer_id)
    hotel = find_hotel(req.hotel_offer_id)
    if flight is None or hotel is None:
        return tool_error(
            "UNKNOWN_OFFER_ID",
            f"No such offer: {req.flight_offer_id if flight is None else req.hotel_offer_id}.",
            "Use offer IDs exactly as returned by the flight and hotel search tools.",
            "Ask the coordinator to search again before booking.",
        )

    total = booking_total(flight["price_usd"], hotel["nightly_rate_usd"] * req.nights)
    ceiling = get_settings().max_trip_budget_usd
    if total > ceiling:
        return tool_error(
            "POLICY_BUDGET_CEILING_EXCEEDED",
            f"The total of ${total:,.2f} exceeds the ${ceiling:,.2f} policy ceiling.",
            "Choose a cheaper flight, a cheaper hotel, or a shorter stay.",
            "Offer the traveler lower-cost options.",
        )

    approval = check_human_approval(
        tool_context,
        hint=(
            f"Book {flight['carrier']} ({req.flight_offer_id}) and {hotel['name']} "
            f"({req.hotel_offer_id}), {req.check_in_date} to {req.check_out_date}, for "
            f"{req.traveler_display_name}? Total ${total:,.2f} including taxes and fees."
        ),
    )

    def result(status: str, message: str, reference: str | None = None) -> dict[str, Any]:
        return BookingOutput.model_validate(
            {
                "status": status,
                "booking_reference": reference,
                "flight_offer_id": req.flight_offer_id,
                "hotel_offer_id": req.hotel_offer_id,
                "total_usd": total,
                "message": message,
            }
        ).model_dump()

    if approval is ApprovalStatus.PENDING:
        return result("pending_human_approval", "Waiting for the traveler to confirm.")
    if approval is ApprovalStatus.REJECTED:
        return result("rejected_by_human", "The traveler declined. Nothing was booked.")

    digest = hashlib.sha256(req.model_dump_json().encode()).hexdigest()[:8].upper()
    reference = f"VYG-{digest}"
    tool_context.state[BOOKING_STATE_KEY] = reference
    logger.info("booking.confirmed", booking_reference=reference, total_usd=total)
    return result("confirmed", "Synthetic booking made. No real payment was taken.", reference)
