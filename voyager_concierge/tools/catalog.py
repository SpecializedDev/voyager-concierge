"""Strictly synthetic travel catalog for deterministic local and eval execution.

Contains zero real-world customer, airline, or internal data.
"""

from __future__ import annotations

from typing import TypedDict


class FlightRow(TypedDict):
    """Synthetic roundtrip flight offer."""

    flight_offer_id: str
    carrier: str
    origin_iata: str
    destination_iata: str
    cabin_class: str
    stops: int
    duration_hours: float
    price_usd: float
    refundable: bool


class HotelRow(TypedDict):
    """Synthetic hotel offer."""

    hotel_offer_id: str
    name: str
    city: str
    neighborhood: str
    rating: float
    nightly_rate_usd: float
    free_cancellation: bool
    amenities: list[str]


class VisaRule(TypedDict):
    """Synthetic visa rule for a (passport, destination) country pair."""

    visa_required: bool
    max_visa_free_days: int
    advisory: str


SYNTHETIC_AIRPORTS: set[str] = {
    "SFO",
    "JFK",
    "LAX",
    "ZRH",
    "LHR",
    "CDG",
    "LIS",
    "NRT",
    "HND",
    "SIN",
}

SYNTHETIC_FLIGHTS: list[FlightRow] = [
    {
        "flight_offer_id": "FLT-SFO-NRT-101",
        "carrier": "Pacific Horizon Air (Synthetic)",
        "origin_iata": "SFO",
        "destination_iata": "NRT",
        "cabin_class": "economy",
        "stops": 0,
        "duration_hours": 11.2,
        "price_usd": 940.0,
        "refundable": True,
    },
    {
        "flight_offer_id": "FLT-SFO-NRT-102",
        "carrier": "Sakura Skyways (Synthetic)",
        "origin_iata": "SFO",
        "destination_iata": "NRT",
        "cabin_class": "premium_economy",
        "stops": 0,
        "duration_hours": 11.0,
        "price_usd": 1480.0,
        "refundable": True,
    },
    {
        "flight_offer_id": "FLT-SFO-NRT-103",
        "carrier": "CloudJet Express (Synthetic)",
        "origin_iata": "SFO",
        "destination_iata": "NRT",
        "cabin_class": "business",
        "stops": 0,
        "duration_hours": 10.8,
        "price_usd": 3650.0,
        "refundable": True,
    },
    {
        "flight_offer_id": "FLT-JFK-LIS-201",
        "carrier": "Atlantic Breeze (Synthetic)",
        "origin_iata": "JFK",
        "destination_iata": "LIS",
        "cabin_class": "economy",
        "stops": 0,
        "duration_hours": 7.1,
        "price_usd": 620.0,
        "refundable": False,
    },
    {
        "flight_offer_id": "FLT-JFK-LIS-202",
        "carrier": "Iberia Star (Synthetic)",
        "origin_iata": "JFK",
        "destination_iata": "LIS",
        "cabin_class": "business",
        "stops": 0,
        "duration_hours": 6.9,
        "price_usd": 2450.0,
        "refundable": True,
    },
    {
        "flight_offer_id": "FLT-ZRH-LIS-301",
        "carrier": "Alpine Wings (Synthetic)",
        "origin_iata": "ZRH",
        "destination_iata": "LIS",
        "cabin_class": "economy",
        "stops": 0,
        "duration_hours": 2.9,
        "price_usd": 240.0,
        "refundable": True,
    },
    {
        "flight_offer_id": "FLT-ZRH-NRT-302",
        "carrier": "Helvetia Air (Synthetic)",
        "origin_iata": "ZRH",
        "destination_iata": "NRT",
        "cabin_class": "economy",
        "stops": 0,
        "duration_hours": 12.6,
        "price_usd": 1120.0,
        "refundable": True,
    },
    {
        "flight_offer_id": "FLT-LHR-CDG-401",
        "carrier": "EuroHop (Synthetic)",
        "origin_iata": "LHR",
        "destination_iata": "CDG",
        "cabin_class": "economy",
        "stops": 0,
        "duration_hours": 1.3,
        "price_usd": 165.0,
        "refundable": True,
    },
]

SYNTHETIC_HOTELS: list[HotelRow] = [
    {
        "hotel_offer_id": "HTL-TYO-001",
        "name": "Aoyama Cedar House (Synthetic)",
        "city": "Tokyo",
        "neighborhood": "Aoyama",
        "rating": 4.8,
        "nightly_rate_usd": 260.0,
        "free_cancellation": True,
        "amenities": ["quiet_rooms", "high_speed_wifi", "japanese_breakfast", "metro_access"],
    },
    {
        "hotel_offer_id": "HTL-TYO-002",
        "name": "Shinjuku Lantern Boutique (Synthetic)",
        "city": "Tokyo",
        "neighborhood": "Shinjuku",
        "rating": 4.4,
        "nightly_rate_usd": 175.0,
        "free_cancellation": True,
        "amenities": ["high_speed_wifi", "24h_concierge", "rooftop_lounge"],
    },
    {
        "hotel_offer_id": "HTL-LIS-001",
        "name": "Chiado Tile Suites (Synthetic)",
        "city": "Lisbon",
        "neighborhood": "Chiado",
        "rating": 4.7,
        "nightly_rate_usd": 195.0,
        "free_cancellation": True,
        "amenities": ["river_view", "breakfast_included", "high_speed_wifi", "walkable"],
    },
    {
        "hotel_offer_id": "HTL-LIS-002",
        "name": "Alfama Courtyard Inn (Synthetic)",
        "city": "Lisbon",
        "neighborhood": "Alfama",
        "rating": 4.3,
        "nightly_rate_usd": 135.0,
        "free_cancellation": False,
        "amenities": ["historic_building", "high_speed_wifi", "terrace"],
    },
    {
        "hotel_offer_id": "HTL-PAR-001",
        "name": "Marais Atelier Hotel (Synthetic)",
        "city": "Paris",
        "neighborhood": "Le Marais",
        "rating": 4.6,
        "nightly_rate_usd": 240.0,
        "free_cancellation": True,
        "amenities": ["courtyard", "high_speed_wifi", "espresso_bar"],
    },
    {
        "hotel_offer_id": "HTL-ZRH-001",
        "name": "Limmat Riverside Loft (Synthetic)",
        "city": "Zurich",
        "neighborhood": "Altstadt",
        "rating": 4.7,
        "nightly_rate_usd": 290.0,
        "free_cancellation": True,
        "amenities": ["lake_access", "high_speed_wifi", "quiet_rooms"],
    },
]

SYNTHETIC_VISA_RULES: dict[tuple[str, str], VisaRule] = {
    ("US", "JP"): {
        "visa_required": False,
        "max_visa_free_days": 90,
        "advisory": "US passport holders may enter Japan visa-free for tourism up to 90 days.",
    },
    ("US", "PT"): {
        "visa_required": False,
        "max_visa_free_days": 90,
        "advisory": "Schengen visa-free entry for up to 90 days within any 180-day period.",
    },
    ("CH", "JP"): {
        "visa_required": False,
        "max_visa_free_days": 90,
        "advisory": "Swiss passport holders may enter Japan visa-free for up to 90 days.",
    },
    ("CH", "PT"): {
        "visa_required": False,
        "max_visa_free_days": 90,
        "advisory": "Free movement within Schengen; valid passport or national ID required.",
    },
    ("GB", "FR"): {
        "visa_required": False,
        "max_visa_free_days": 90,
        "advisory": "UK passport holders may visit France visa-free up to 90 days in 180 days.",
    },
}


def find_flight(flight_offer_id: str) -> FlightRow | None:
    """Return the flight offer with this ID, if it exists."""
    return next((f for f in SYNTHETIC_FLIGHTS if f["flight_offer_id"] == flight_offer_id), None)


def find_hotel(hotel_offer_id: str) -> HotelRow | None:
    """Return the hotel offer with this ID, if it exists."""
    return next((h for h in SYNTHETIC_HOTELS if h["hotel_offer_id"] == hotel_offer_id), None)
