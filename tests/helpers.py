import asyncio
from datetime import date, timedelta
from typing import Any

import httpx

ADMIN_EMAIL = "admin@flightgo.test"
ADMIN_PASSWORD = "admin-password"

DAY = date.today() + timedelta(days=20)

ITINERARY: dict[str, Any] = {
    "flights": [
        {
            "departure_airport": {"id": "CDG", "name": "Paris", "time": "2026-12-11 08:30"},
            "arrival_airport": {"id": "FRA", "name": "Frankfurt", "time": "2026-12-11 10:00"},
            "duration": 90,
            "airline": "Lufthansa",
            "flight_number": "LH 1023",
            "travel_class": "Economy",
        },
        {
            "departure_airport": {"id": "FRA", "name": "Frankfurt", "time": "2026-12-11 11:30"},
            "arrival_airport": {"id": "AUS", "name": "Austin", "time": "2026-12-11 16:45"},
            "duration": 615,
            "airline": "Lufthansa",
            "flight_number": "LH 468",
            "travel_class": "Economy",
        },
    ],
    "total_duration": 915,
    "price": 1200,
}

RESPONSE: dict[str, Any] = {"best_flights": [ITINERARY], "other_flights": []}

LAST_PARAMS: dict[str, Any] = {}


def fake_client(payload: dict[str, Any], status: int = 200) -> type:
    """A stand-in for httpx.AsyncClient that records the query parameters."""

    class FakeResponse:
        def raise_for_status(self) -> None:
            if status >= 400:
                raise httpx.HTTPStatusError("boom", request=None, response=None)  # type: ignore[arg-type]

        def json(self) -> dict[str, Any]:
            return payload

    class FakeClient:
        def __init__(self, **kwargs: Any) -> None:
            pass

        async def __aenter__(self) -> "FakeClient":
            return self

        async def __aexit__(self, *args: Any) -> None:
            return None

        async def get(self, url: str, params: dict[str, Any] | None = None) -> FakeResponse:
            LAST_PARAMS.clear()
            LAST_PARAMS.update(params or {})
            return FakeResponse()

    return FakeClient


def run_search(
    search: Any, origin: str = "CDG", destination: str = "AUS", passengers: int = 1
) -> list[dict[str, Any]]:
    return asyncio.run(search(origin, destination, DAY, "USD", passengers))  # type: ignore[no-any-return]
