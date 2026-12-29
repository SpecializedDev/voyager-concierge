"""Strict Pydantic v2 JSON schemas constraining tool inputs, outputs, and errors.

All schemas inherit ``StrictModel`` to reject hallucinated fields and include
human-readable ``Field`` descriptions so exported JSON Schemas cleanly guide LLM
tool calling.
"""

from __future__ import annotations

from datetime import date
from enum import StrEnum
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

MAX_DIGITS_IN_NAME = 6


class StrictModel(BaseModel):
    """Base model that rejects unknown (for example, hallucinated) fields."""

    model_config = ConfigDict(extra="forbid")


class CabinClass(StrEnum):
    """Supported airline cabin classes."""

    ECONOMY = "economy"
    PREMIUM_ECONOMY = "premium_economy"
    BUSINESS = "business"


class ToolErrorResponse(StrictModel):
    """Structured error payload providing actionable recovery guidance to the LLM."""

    status: Literal["error"] = "error"
    error_code: str = Field(
        ...,
        description="Machine-readable error identifier (e.g., INVALID_IATA_CODE).",
    )
    message: str = Field(
        ...,
        description="Clear explanation of why the tool invocation failed.",
    )
    recovery_instructions: str = Field(
        ...,
        description="Concrete step-by-step instructions for the LLM to recover.",
    )
    suggested_next_step: str = Field(
        ...,
        description="Recommended next tool call or clarification question for the user.",
    )


class FlightSearchInput(StrictModel):
    """Validated input schema for searching roundtrip flights."""

    origin_iata: str = Field(
        ...,
        min_length=3,
        max_length=3,
        pattern=r"^[A-Z]{3}$",
        description="3-letter uppercase IATA departure airport code (e.g., SFO, JFK, ZRH).",
    )
    destination_iata: str = Field(
        ...,
        min_length=3,
        max_length=3,
        pattern=r"^[A-Z]{3}$",
        description="3-letter uppercase IATA arrival airport code (e.g., NRT, LIS, CDG).",
    )
    departure_date: date = Field(
        ...,
        description="Outbound departure date in ISO 8601 format (YYYY-MM-DD).",
    )
    return_date: date = Field(
        ...,
        description="Inbound return date in ISO 8601 format (YYYY-MM-DD).",
    )
    cabin_class: CabinClass = Field(
        default=CabinClass.ECONOMY,
        description="Desired cabin class: economy, premium_economy, or business.",
    )
    max_price_usd: float | None = Field(
        default=None,
        gt=0.0,
        le=25000.0,
        description="Optional maximum roundtrip price per traveler in USD.",
    )

    @model_validator(mode="after")
    def validate_dates_and_airports(self) -> Self:
        if self.origin_iata == self.destination_iata:
            raise ValueError("origin_iata and destination_iata must be different airports.")
        if self.return_date <= self.departure_date:
            raise ValueError("return_date must be strictly after departure_date.")
        return self


class FlightOption(StrictModel):
    """Single roundtrip flight itinerary option."""

    flight_offer_id: str = Field(..., description="Unique synthetic flight offer identifier.")
    carrier: str = Field(..., description="Airline carrier name.")
    origin_iata: str = Field(..., description="Departure airport IATA code.")
    destination_iata: str = Field(..., description="Arrival airport IATA code.")
    departure_date: str = Field(..., description="Departure date (YYYY-MM-DD).")
    return_date: str = Field(..., description="Return date (YYYY-MM-DD).")
    cabin_class: CabinClass = Field(..., description="Cabin class for the fare.")
    stops: int = Field(..., ge=0, description="Number of layovers per direction.")
    duration_hours: float = Field(..., gt=0.0, description="Outbound duration in hours.")
    price_usd: float = Field(..., gt=0.0, description="Total roundtrip fare in USD.")
    refundable: bool = Field(..., description="Whether the ticket supports free cancellation.")


class FlightSearchOutput(StrictModel):
    """Structured response returned by ``search_roundtrip_flights``."""

    status: Literal["success"] = "success"
    origin_iata: str
    destination_iata: str
    options: list[FlightOption] = Field(
        default_factory=list,
        description="Ranked list of matching synthetic roundtrip flight offers.",
    )


class StayDates(StrictModel):
    """Check-in and check-out dates shared by hotel search and booking."""

    check_in_date: date = Field(..., description="Check-in date (YYYY-MM-DD).")
    check_out_date: date = Field(..., description="Check-out date (YYYY-MM-DD).")

    @model_validator(mode="after")
    def validate_stay_dates(self) -> Self:
        if self.check_out_date <= self.check_in_date:
            raise ValueError("check_out_date must be strictly after check_in_date.")
        return self

    @property
    def nights(self) -> int:
        """Number of nights between check-in and check-out."""
        return (self.check_out_date - self.check_in_date).days


class HotelSearchInput(StayDates):
    """Validated input schema for searching boutique hotels."""

    city: str = Field(
        ...,
        min_length=2,
        max_length=80,
        description="Destination city name (e.g., Tokyo, Lisbon, Zurich, Paris).",
    )
    max_nightly_rate_usd: float | None = Field(
        default=None,
        gt=0.0,
        le=5000.0,
        description="Optional maximum nightly rate in USD.",
    )
    min_rating: float = Field(
        default=4.0,
        ge=1.0,
        le=5.0,
        description="Minimum guest rating on a 1.0 to 5.0 scale.",
    )


class HotelOption(StrictModel):
    """Single boutique hotel option."""

    hotel_offer_id: str = Field(..., description="Unique synthetic hotel offer identifier.")
    name: str = Field(..., description="Hotel property name.")
    city: str = Field(..., description="City where the hotel is located.")
    neighborhood: str = Field(..., description="Neighborhood or district.")
    rating: float = Field(..., ge=1.0, le=5.0, description="Guest rating out of 5.0.")
    nightly_rate_usd: float = Field(..., gt=0.0, description="Nightly room rate in USD.")
    total_stay_usd: float = Field(..., gt=0.0, description="Total room cost for all nights in USD.")
    free_cancellation: bool = Field(..., description="Whether free cancellation is included.")
    amenities: list[str] = Field(default_factory=list, description="Key property amenities.")


class HotelSearchOutput(StrictModel):
    """Structured response returned by ``search_boutique_hotels``."""

    status: Literal["success"] = "success"
    city: str
    nights: int = Field(..., ge=1)
    options: list[HotelOption] = Field(default_factory=list)


class VisaCheckInput(StrictModel):
    """Validated input schema for destination visa requirement checks."""

    passport_country_iso2: str = Field(
        ...,
        min_length=2,
        max_length=2,
        pattern=r"^[A-Z]{2}$",
        description="2-letter ISO 3166-1 alpha-2 country code of the traveler's passport.",
    )
    destination_country_iso2: str = Field(
        ...,
        min_length=2,
        max_length=2,
        pattern=r"^[A-Z]{2}$",
        description="2-letter ISO 3166-1 alpha-2 country code of the destination.",
    )
    stay_days: int = Field(
        ...,
        ge=1,
        le=365,
        description="Planned duration of stay in calendar days.",
    )


class VisaCheckOutput(StrictModel):
    """Structured response returned by ``check_destination_visa_requirements``."""

    status: Literal["success"] = "success"
    passport_country_iso2: str
    destination_country_iso2: str
    visa_required: bool
    max_visa_free_days: int = Field(..., ge=0)
    advisory: str = Field(..., description="Concise entry and passport-validity guidance.")


class BudgetBreakdownInput(StrictModel):
    """Validated input schema for computing total trip budget breakdown."""

    flight_cost_usd: float = Field(..., ge=0.0, description="Roundtrip flight cost in USD.")
    hotel_total_usd: float = Field(..., ge=0.0, description="Total hotel stay cost in USD.")
    nights: int = Field(..., ge=1, le=90, description="Number of nights at the destination.")
    daily_allowance_usd: float = Field(
        default=120.0,
        ge=20.0,
        le=2000.0,
        description="Estimated daily food, transit, and activities allowance in USD.",
    )
    target_budget_usd: float | None = Field(
        default=None,
        gt=0.0,
        description="Optional user target budget to evaluate over/under variance.",
    )


class BudgetBreakdownOutput(StrictModel):
    """Structured response returned by ``calculate_trip_budget_breakdown``."""

    status: Literal["success"] = "success"
    flight_cost_usd: float
    hotel_total_usd: float
    estimated_daily_expenses_usd: float
    taxes_and_fees_usd: float
    grand_total_usd: float
    within_budget: bool | None = None
    budget_variance_usd: float | None = None


class BookingRequestInput(StayDates):
    """Validated input schema for an itinerary booking.

    Price is deliberately absent: it is computed from the catalog, never taken from the model.
    """

    flight_offer_id: str = Field(..., description="Offer ID from ``search_roundtrip_flights``.")
    hotel_offer_id: str = Field(..., description="Offer ID from ``search_boutique_hotels``.")
    traveler_display_name: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Traveler display name (never passport or card numbers).",
    )

    @field_validator("traveler_display_name")
    @classmethod
    def reject_numeric_pii_in_name(cls, value: str) -> str:
        if sum(ch.isdigit() for ch in value) >= MAX_DIGITS_IN_NAME:
            raise ValueError("must not contain passport, phone, or credit card numbers.")
        return value.strip()


class BookingOutput(StrictModel):
    """Structured response for a pending, rejected, or confirmed booking."""

    status: Literal["confirmed", "pending_human_approval", "rejected_by_human"]
    booking_reference: str | None = None
    flight_offer_id: str
    hotel_offer_id: str
    total_usd: float
    message: str


class TravelerPreferenceInput(StrictModel):
    """Validated input schema for remembering a traveler preference."""

    category: Literal["seating", "hotel", "dietary", "airline", "budget", "general"]
    preference_text: str = Field(..., min_length=3, max_length=500)


class TravelerPreferenceRecord(StrictModel):
    """Stored traveler preference with its similarity to the current query."""

    preference_id: str
    user_id: str
    category: str
    preference_text: str
    similarity_score: float = Field(default=1.0, ge=0.0, le=1.0)
