from typing import Any

import httpx
import pytest

from backend import provider

from .helpers import ITINERARY, LAST_PARAMS, RESPONSE, fake_client, run_search


@pytest.fixture(autouse=True)
def api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SERPAPI_API_KEY", "test-key")


def test_provider_configured(monkeypatch: pytest.MonkeyPatch) -> None:
    assert provider.provider_configured()
    monkeypatch.delenv("SERPAPI_API_KEY")
    assert not provider.provider_configured()


def test_missing_key_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SERPAPI_API_KEY")
    with pytest.raises(provider.ProviderError, match="SERPAPI_API_KEY"):
        run_search(provider.search)


def test_search_parses_itinerary(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(httpx, "AsyncClient", fake_client(RESPONSE))
    offers = run_search(provider.search, passengers=2)
    assert len(offers) == 1
    offer = offers[0]
    assert offer["airline"] == "Lufthansa"
    assert offer["stops"] == 1
    assert offer["duration_minutes"] == 915
    assert offer["price_per_passenger"] == 600.0
    assert offer["departure_datetime"] == "2026-12-11 08:30"
    assert offer["arrival_datetime"] == "2026-12-11 16:45"


def test_search_sends_expected_params(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(httpx, "AsyncClient", fake_client(RESPONSE))
    run_search(provider.search, passengers=3)
    assert LAST_PARAMS["engine"] == "google_flights"
    assert LAST_PARAMS["departure_id"] == "CDG"
    assert LAST_PARAMS["arrival_id"] == "AUS"
    assert LAST_PARAMS["outbound_date"].startswith("20")
    assert LAST_PARAMS["type"] == 2
    assert LAST_PARAMS["adults"] == 3


def test_search_accepts_string_duration(monkeypatch: pytest.MonkeyPatch) -> None:
    itinerary: dict[str, Any] = {**ITINERARY, "total_duration": "15 hr 15 min"}
    monkeypatch.setattr(
        httpx, "AsyncClient", fake_client({"best_flights": [itinerary], "other_flights": []})
    )
    assert run_search(provider.search)[0]["duration_minutes"] == 915


def test_search_sums_leg_durations_when_total_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    itinerary = {key: value for key, value in ITINERARY.items() if key != "total_duration"}
    monkeypatch.setattr(
        httpx, "AsyncClient", fake_client({"best_flights": [itinerary], "other_flights": []})
    )
    assert run_search(provider.search)[0]["duration_minutes"] == 90 + 615


def test_search_skips_itinerary_without_price(monkeypatch: pytest.MonkeyPatch) -> None:
    itinerary = {key: value for key, value in ITINERARY.items() if key != "price"}
    monkeypatch.setattr(
        httpx, "AsyncClient", fake_client({"best_flights": [itinerary], "other_flights": []})
    )
    with pytest.raises(provider.ProviderError, match="no flights"):
        run_search(provider.search)


def test_search_without_flights_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(httpx, "AsyncClient", fake_client({"best_flights": []}))
    with pytest.raises(provider.ProviderError, match="no flights"):
        run_search(provider.search)


def test_search_error_payload_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(httpx, "AsyncClient", fake_client({"error": "Invalid API key"}))
    with pytest.raises(provider.ProviderError, match="Invalid API key"):
        run_search(provider.search)


def test_search_http_error_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(httpx, "AsyncClient", fake_client({}, status=500))
    with pytest.raises(provider.ProviderError, match="request failed"):
        run_search(provider.search)
