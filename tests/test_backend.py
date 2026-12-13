import hashlib
import os
import sqlite3
from datetime import date, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient

from .helpers import ADMIN_EMAIL, ADMIN_PASSWORD

FUTURE = (date.today() + timedelta(days=10)).isoformat()
PAST = (date.today() - timedelta(days=1)).isoformat()
USER = {
    "email": "Ada@Example.com",
    "password": "correct-horse",
    "first_name": "Ada",
    "last_name": "Lovelace",
}
PASSENGERS = [{"first_name": "Ada", "last_name": "Lovelace"}]


def make_user(client: TestClient, **overrides: str) -> dict[str, Any]:
    response = client.post("/api/users", json={**USER, **overrides})
    assert response.status_code == 200, response.text
    return response.json()


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def login(client: TestClient, **overrides: str) -> dict[str, Any]:
    credentials = {"email": USER["email"], "password": USER["password"], **overrides}
    response = client.post("/api/login", json=credentials)
    assert response.status_code == 200, response.text
    return response.json()


def first_offer(client: TestClient, passengers: int = 1) -> dict[str, Any]:
    response = client.get(
        "/api/flights",
        params={
            "origin": "JFK",
            "destination": "LHR",
            "departure_date": FUTURE,
            "passenger_count": passengers,
        },
    )
    assert response.status_code == 200, response.text
    return response.json()[0]


def booking_payload(
    offer: dict[str, Any], passengers: list[dict[str, str]] | None = None, **overrides: Any
) -> dict[str, Any]:
    return {
        "flight_offer_id": offer["id"],
        "travel_date": FUTURE,
        "passengers": passengers or PASSENGERS,
        "source": offer["source"],
        "airline": offer["airline"],
        "origin": offer["origin_airport"]["iata_code"],
        "destination": offer["destination_airport"]["iata_code"],
        "departure_datetime": offer["departure_datetime"],
        "arrival_datetime": offer["arrival_datetime"],
        "duration_minutes": offer["duration_minutes"],
        "stops": offer["stops"],
        "price": offer["price"],
        "currency": offer["currency"],
        **overrides,
    }


def test_health(client: TestClient) -> None:
    assert client.get("/api/health").json() == {"status": "healthy"}


def test_agent_instructions(client: TestClient) -> None:
    assert "UnderCover" in client.get("/api/agent/instructions").json()["instructions"]


def test_metrics_are_exposed_but_not_in_the_schema(client: TestClient) -> None:
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "http_request_duration" in response.text
    assert "/metrics" not in client.get("/openapi.json").json()["paths"]


def test_login_is_rate_limited(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from backend.limits import limiter

    make_user(client)
    monkeypatch.setattr(limiter, "enabled", True)
    limiter.reset()
    bad = {"email": USER["email"], "password": "wrong"}
    for _ in range(5):
        assert client.post("/api/login", json=bad).status_code == 401
    blocked = client.post("/api/login", json=bad)
    assert blocked.status_code == 429
    assert blocked.headers["Retry-After"] == "60"
    limiter.reset()


def test_create_user_hides_password_and_lowercases_email(client: TestClient) -> None:
    user = make_user(client)
    assert user["email"] == "ada@example.com"
    assert user["role"] == "customer"
    assert "password" not in user and "password_hash" not in user

    token = login(client)["token"]
    assert client.get(f"/api/users/{user['id']}", headers=auth(token)).json() == user


def test_user_by_id_is_limited_to_self_or_staff(client: TestClient) -> None:
    ada = make_user(client)
    make_user(client, email="grace@example.com")
    ada_token = login(client)["token"]
    grace_token = login(client, email="grace@example.com")["token"]
    assert client.get(f"/api/users/{ada['id']}").status_code == 401
    assert client.get(f"/api/users/{ada['id']}", headers=auth(grace_token)).status_code == 403
    assert client.get(f"/api/users/{ada['id']}", headers=auth(ada_token)).status_code == 200


def test_duplicate_email_is_rejected(client: TestClient) -> None:
    make_user(client)
    assert client.post("/api/users", json=USER).status_code == 409


def test_invalid_user_is_rejected(client: TestClient) -> None:
    assert client.post("/api/users", json={**USER, "email": "nope"}).status_code == 422
    assert client.post("/api/users", json={**USER, "password": "short"}).status_code == 422


def test_unknown_user_is_404(client: TestClient) -> None:
    admin = login(client, email=ADMIN_EMAIL, password=ADMIN_PASSWORD)["token"]
    assert client.get("/api/users/999", headers=auth(admin)).status_code == 404


def test_login_me_and_logout(client: TestClient) -> None:
    make_user(client)
    session = login(client)
    assert session["user"]["email"] == "ada@example.com"
    assert session["token"]
    assert client.get("/api/me", headers=auth(session["token"])).json() == session["user"]

    assert client.post("/api/logout", headers=auth(session["token"])).status_code == 204
    assert client.get("/api/me", headers=auth(session["token"])).status_code == 401


def test_session_token_is_stored_hashed(client: TestClient) -> None:
    make_user(client)
    token = login(client)["token"]
    with sqlite3.connect(os.environ["FLIGHTGO_DB"]) as conn:
        stored = conn.execute("SELECT token FROM sessions").fetchone()[0]
    assert stored != token
    assert stored == hashlib.sha256(token.encode()).hexdigest()
    assert len(stored) == 64
    assert all(character in "0123456789abcdef" for character in stored)

    assert client.get("/api/me", headers=auth(token)).json()["email"] == "ada@example.com"
    assert client.post("/api/logout", headers=auth(token)).status_code == 204
    assert client.get("/api/me", headers=auth(token)).status_code == 401


def test_login_rejects_bad_credentials(client: TestClient) -> None:
    make_user(client)
    assert (
        client.post("/api/login", json={"email": USER["email"], "password": "wrong"}).status_code
        == 401
    )
    assert (
        client.post(
            "/api/login", json={"email": "nobody@example.com", "password": "whatever"}
        ).status_code
        == 401
    )
    assert client.get("/api/me", headers=auth("nope")).status_code == 401


def test_login_rejects_disabled_account(client: TestClient) -> None:
    make_user(client)
    with sqlite3.connect(os.environ["FLIGHTGO_DB"]) as conn:
        conn.execute("UPDATE users SET is_active = 0")
    assert (
        client.post(
            "/api/login", json={"email": USER["email"], "password": USER["password"]}
        ).status_code
        == 403
    )


def test_airports(client: TestClient) -> None:
    assert len(client.get("/api/airports").json()) > 1000
    london = client.get("/api/airports/search", params={"query": "heath"}).json()
    assert "LHR" in [a["iata_code"] for a in london]
    paris = client.get("/api/airports/search", params={"query": "paris"}).json()
    assert paris[0]["iata_code"] == "CDG"
    assert client.get("/api/airports/search", params={"query": "zzzz"}).json() == []


def test_flight_search_falls_back_to_samples(client: TestClient) -> None:
    offers = client.get(
        "/api/flights", params={"origin": "jfk", "destination": "lhr", "departure_date": FUTURE}
    ).json()
    assert len(offers) == 2
    assert all(o["source"] == "sample" for o in offers)
    assert all(o["departure_datetime"].startswith(FUTURE) for o in offers)
    assert offers[0]["origin_airport"]["iata_code"] == "JFK"
    assert offers[0]["destination_airport"]["city"] == "London"


def test_flight_search_totals_price_per_passenger_count(client: TestClient) -> None:
    make_user(client)
    token = login(client)["token"]
    offer = first_offer(client)
    passengers = [
        {"first_name": "Ada", "last_name": "Lovelace"},
        {"first_name": "Grace", "last_name": "Hopper"},
        {"first_name": "Alan", "last_name": "Turing"},
    ]
    booking = client.post(
        "/api/bookings", json=booking_payload(offer, passengers), headers=auth(token)
    ).json()
    assert booking["passenger_count"] == 3
    assert booking["total_price"] == round(offer["price"] * 3, 2)


def test_flight_search_empty_route(client: TestClient) -> None:
    response = client.get(
        "/api/flights", params={"origin": "SYD", "destination": "JFK", "departure_date": FUTURE}
    )
    assert response.json() == []


def test_flight_search_validates_input(client: TestClient) -> None:
    params = {"origin": "JFK", "destination": "LHR"}
    assert client.get("/api/flights", params={**params, "departure_date": PAST}).status_code == 422
    assert client.get("/api/flights", params={**params, "departure_date": "x"}).status_code == 422
    same = {"origin": "JFK", "destination": "JFK", "departure_date": FUTURE}
    assert client.get("/api/flights", params=same).status_code == 422


def test_booking_requires_sign_in(client: TestClient) -> None:
    offer = first_offer(client)
    assert client.post("/api/bookings", json=booking_payload(offer)).status_code == 401
    assert client.get("/api/bookings").status_code == 401


def test_booking_lifecycle(client: TestClient) -> None:
    make_user(client)
    token = login(client)["token"]
    offer = first_offer(client)
    response = client.post("/api/bookings", json=booking_payload(offer), headers=auth(token))
    assert response.status_code == 200, response.text
    booking = response.json()
    assert booking["booking_reference"].startswith("FG-")
    assert booking["total_price"] == offer["price"]
    assert booking["status"] == "confirmed"
    assert booking["passengers"] == PASSENGERS
    assert (booking["origin"], booking["destination"]) == ("JFK", "LHR")
    assert "Not valid for air travel" in booking["notice"]

    listed = client.get("/api/bookings", headers=auth(token)).json()
    assert [b["booking_reference"] for b in listed] == [booking["booking_reference"]]
    fetched = client.get(
        f"/api/bookings/{booking['booking_reference'].lower()}", headers=auth(token)
    )
    assert fetched.json() == booking


def test_booking_is_stored_per_user(client: TestClient) -> None:
    ada = make_user(client)
    grace = make_user(client, email="grace@example.com")
    ada_token = login(client)["token"]
    grace_token = login(client, email=grace["email"])["token"]
    offer = first_offer(client)
    created = client.post(
        "/api/bookings", json=booking_payload(offer), headers=auth(ada_token)
    ).json()

    assert [
        b["booking_reference"] for b in client.get("/api/bookings", headers=auth(ada_token)).json()
    ] == [created["booking_reference"]]
    assert client.get("/api/bookings", headers=auth(grace_token)).json() == []
    assert (
        client.get(
            f"/api/bookings/{created['booking_reference']}", headers=auth(grace_token)
        ).status_code
        == 404
    )
    assert ada["id"] != grace["id"]


def test_booking_validation(client: TestClient) -> None:
    make_user(client)
    token = login(client)["token"]
    offer = first_offer(client)
    good = booking_payload(offer)
    assert (
        client.post(
            "/api/bookings", json={**good, "travel_date": PAST}, headers=auth(token)
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/bookings", json={**good, "passengers": []}, headers=auth(token)
        ).status_code
        == 422
    )
    too_many = [{"first_name": "A", "last_name": "B"} for _ in range(10)]
    assert (
        client.post(
            "/api/bookings", json={**good, "passengers": too_many}, headers=auth(token)
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/bookings", json={**good, "source": "other"}, headers=auth(token)
        ).status_code
        == 422
    )
    assert (
        client.post("/api/bookings", json={**good, "price": 0}, headers=auth(token)).status_code
        == 422
    )
    assert client.get("/api/bookings/FG-NOPE", headers=auth(token)).status_code == 404


def test_every_operation_has_an_id_and_docstring(client: TestClient) -> None:
    schema = client.get("/openapi.json").json()
    for path, methods in schema["paths"].items():
        for method in methods.values():
            assert method["operationId"] and method["description"], path
            assert all(p["required"] for p in method.get("parameters", [])), path
