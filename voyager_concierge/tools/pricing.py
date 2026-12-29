"""Trip pricing shared by the budget and booking tools, so quotes and charges always agree."""

TAX_AND_FEE_RATE = 0.12


def taxes_and_fees(flight_cost_usd: float, hotel_total_usd: float) -> float:
    """Return taxes and fees on the flight and hotel subtotal."""
    return round((flight_cost_usd + hotel_total_usd) * TAX_AND_FEE_RATE, 2)


def booking_total(flight_cost_usd: float, hotel_total_usd: float) -> float:
    """Return the full bookable price including taxes and fees."""
    fees = taxes_and_fees(flight_cost_usd, hotel_total_usd)
    return round(flight_cost_usd + hotel_total_usd + fees, 2)
