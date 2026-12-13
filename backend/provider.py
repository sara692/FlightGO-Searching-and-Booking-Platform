"""SerpAPI Google Flights client."""

import logging
import os
import re
from datetime import date
from typing import Any

import httpx
from dotenv import load_dotenv

load_dotenv()

log = logging.getLogger(__name__)

SERPAPI_URL = "https://serpapi.com/search.json"
SEARCH_TIMEOUT = 20.0


class ProviderError(RuntimeError):
    """The flight provider could not answer the search."""


def provider_configured() -> bool:
    return bool(os.getenv("SERPAPI_API_KEY"))


def _minutes(duration: object) -> int:
    """Normalise a duration into minutes.

    Google Flights returns ``total_duration`` as an integer number of minutes,
    while individual legs may use strings such as ``"7 hr 45 min"``.
    """
    if isinstance(duration, int):
        return duration
    text = str(duration or "")
    hours = re.search(r"(\d+)\s*hr", text)
    minutes = re.search(r"(\d+)\s*min", text)
    if hours or minutes:
        return (int(hours.group(1)) if hours else 0) * 60 + (
            int(minutes.group(1)) if minutes else 0
        )
    digits = re.fullmatch(r"\s*(\d+)\s*", text)
    return int(digits.group(1)) if digits else 0


def _offer(itinerary: dict[str, Any], currency: str, passengers: int) -> dict[str, Any]:
    legs: list[dict[str, Any]] = (
        itinerary.get("flights") or itinerary.get("connecting_flights") or []
    )
    if not legs:
        raise ProviderError("itinerary has no flights")
    first: dict[str, Any] = legs[0]
    last: dict[str, Any] = legs[-1]
    total_price = float(itinerary.get("price") or 0)
    if total_price <= 0:
        raise ProviderError("itinerary has no price")
    duration = itinerary.get("total_duration")
    if duration is None:
        duration = sum(_minutes(leg.get("duration")) for leg in legs)
    return {
        "source": "serpapi",
        "airline": str(first.get("airline") or "Unknown airline"),
        "flight_number": str(first.get("flight_number") or ""),
        "departure_datetime": str(first["departure_airport"]["time"]),
        "arrival_datetime": str(last["arrival_airport"]["time"]),
        "duration_minutes": _minutes(duration),
        "price_per_passenger": round(total_price / passengers, 2),
        "currency": currency,
        "cabin_class": str(first.get("travel_class") or "Economy").lower(),
        "stops": max(len(legs) - 1, 0),
        "legs": legs,
    }


async def search(
    origin: str, destination: str, departure_date: date, currency: str, passengers: int
) -> list[dict[str, Any]]:
    """Search Google Flights through SerpAPI. Raises ProviderError on failure."""
    api_key = os.getenv("SERPAPI_API_KEY")
    if not api_key:
        raise ProviderError("SERPAPI_API_KEY is not set")

    params = {
        "engine": "google_flights",
        "departure_id": origin.upper(),
        "arrival_id": destination.upper(),
        "outbound_date": departure_date.isoformat(),
        "currency": currency,
        "type": 2,
        "adults": passengers,
        "hl": "en",
        "api_key": api_key,
    }

    try:
        async with httpx.AsyncClient(timeout=SEARCH_TIMEOUT) as client:
            response = await client.get(SERPAPI_URL, params=params)
            response.raise_for_status()
            data: dict[str, Any] = response.json()
    except httpx.HTTPError as error:
        raise ProviderError(f"provider request failed: {error}") from error
    except ValueError as error:
        raise ProviderError("provider returned invalid JSON") from error

    if data.get("error"):
        raise ProviderError(f"provider error: {data['error']}")

    itineraries: list[dict[str, Any]] = list(data.get("best_flights") or []) + list(
        data.get("other_flights") or []
    )
    offers: list[dict[str, Any]] = []
    for itinerary in itineraries:
        try:
            offers.append(_offer(itinerary, currency, passengers))
        except (KeyError, TypeError, ValueError, ProviderError) as error:
            log.warning("Skipping unusable provider itinerary: %s", error)

    if not offers:
        raise ProviderError("provider returned no flights for this route and date")
    return offers
