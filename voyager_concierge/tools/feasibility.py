"""Visa and budget tools that check whether a trip is feasible."""

from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from voyager_concierge.schemas.travel import (
    BudgetBreakdownInput,
    BudgetBreakdownOutput,
    VisaCheckInput,
    VisaCheckOutput,
)
from voyager_concierge.tools.catalog import SYNTHETIC_VISA_RULES, VisaRule
from voyager_concierge.tools.errors import validation_error
from voyager_concierge.tools.pricing import booking_total, taxes_and_fees

_UNKNOWN_PAIR_RULE: VisaRule = {
    "visa_required": True,
    "max_visa_free_days": 0,
    "advisory": (
        "No visa-free waiver on file for this passport and destination; "
        "verify official embassy guidance before booking."
    ),
}


def check_destination_visa_requirements(
    passport_country_iso2: str,
    destination_country_iso2: str,
    stay_days: int,
) -> dict[str, Any]:
    """Check synthetic tourist visa rules for a passport and destination country.

    Args:
        passport_country_iso2: 2-letter ISO code of the passport country (e.g., ``US``).
        destination_country_iso2: 2-letter ISO code of the destination (e.g., ``JP``).
        stay_days: Planned stay in calendar days (1 to 365).

    Returns:
        ``status="success"`` with ``visa_required`` and an ``advisory``, or
        ``status="error"`` with ``recovery_instructions``.
    """
    try:
        req = VisaCheckInput(
            passport_country_iso2=passport_country_iso2.strip().upper(),
            destination_country_iso2=destination_country_iso2.strip().upper(),
            stay_days=stay_days,
        )
    except ValidationError as exc:
        return validation_error(exc, "check_destination_visa_requirements")

    pair = (req.passport_country_iso2, req.destination_country_iso2)
    rule = SYNTHETIC_VISA_RULES.get(pair, _UNKNOWN_PAIR_RULE)
    max_days = rule["max_visa_free_days"]
    advisory = rule["advisory"]
    if 0 < max_days < req.stay_days:
        advisory += f" A {req.stay_days}-day stay exceeds the {max_days}-day visa-free limit."

    return VisaCheckOutput(
        passport_country_iso2=req.passport_country_iso2,
        destination_country_iso2=req.destination_country_iso2,
        visa_required=rule["visa_required"] or req.stay_days > max_days,
        max_visa_free_days=max_days,
        advisory=advisory,
    ).model_dump()


def calculate_trip_budget_breakdown(
    flight_cost_usd: float,
    hotel_total_usd: float,
    nights: int,
    daily_allowance_usd: float = 120.0,
    target_budget_usd: float | None = None,
) -> dict[str, Any]:
    """Calculate an itemized trip budget including taxes, fees, and daily spending.

    Args:
        flight_cost_usd: Roundtrip airfare in USD.
        hotel_total_usd: Hotel cost for all nights in USD.
        nights: Number of nights at the destination (1 to 90).
        daily_allowance_usd: Estimated daily meals and transit budget in USD.
        target_budget_usd: Optional target budget to compare the total against.

    Returns:
        ``status="success"`` with the itemized costs and any budget variance, or
        ``status="error"`` with ``recovery_instructions``.
    """
    try:
        req = BudgetBreakdownInput(
            flight_cost_usd=flight_cost_usd,
            hotel_total_usd=hotel_total_usd,
            nights=nights,
            daily_allowance_usd=daily_allowance_usd,
            target_budget_usd=target_budget_usd,
        )
    except ValidationError as exc:
        return validation_error(exc, "calculate_trip_budget_breakdown")

    daily_total = round(req.nights * req.daily_allowance_usd, 2)
    grand_total = round(booking_total(req.flight_cost_usd, req.hotel_total_usd) + daily_total, 2)
    variance = (
        None if req.target_budget_usd is None else round(req.target_budget_usd - grand_total, 2)
    )
    return BudgetBreakdownOutput(
        flight_cost_usd=req.flight_cost_usd,
        hotel_total_usd=req.hotel_total_usd,
        estimated_daily_expenses_usd=daily_total,
        taxes_and_fees_usd=taxes_and_fees(req.flight_cost_usd, req.hotel_total_usd),
        grand_total_usd=grand_total,
        within_budget=None if variance is None else variance >= 0,
        budget_variance_usd=variance,
    ).model_dump()
