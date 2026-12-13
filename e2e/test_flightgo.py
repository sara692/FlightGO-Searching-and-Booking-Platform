import re
import time
from datetime import date, timedelta
from typing import Any

import pytest
from playwright.sync_api import APIRequestContext, Page, Playwright, expect

from .conftest import ADMIN_EMAIL, ADMIN_PASSWORD, BACKEND_URL, DASHBOARD_URL

TRAVEL_DATE = (date.today() + timedelta(days=14)).isoformat()


def status(response: Any) -> int:
    return int(response.status)


@pytest.fixture
def api(playwright: Playwright, servers: None) -> APIRequestContext:
    return playwright.request.new_context(base_url=BACKEND_URL)


def search(page: Page, origin: str, destination: str) -> None:
    page.get_by_label("From", exact=True).fill(origin)
    page.get_by_role("option", name=re.compile(rf"\({origin}\)")).click()
    page.get_by_label("To", exact=True).fill(destination)
    page.get_by_role("option", name=re.compile(rf"\({destination}\)")).click()
    page.get_by_label("Departure date").fill(TRAVEL_DATE)
    page.get_by_role("button", name="Search flights").click()


def test_dashboard_searches_flights(page: Page, servers: None) -> None:
    page.goto(DASHBOARD_URL)
    expect(page.get_by_role("heading", level=1)).to_have_text("Explore flights around the world.")

    search(page, "JFK", "LHR")

    cards = page.locator(".cards > li")
    expect(cards).to_have_count(2)
    expect(cards.first).to_contain_text("SkyBridge")


def test_dashboard_switches_to_arabic_rtl(page: Page, servers: None) -> None:
    page.goto(DASHBOARD_URL)
    page.get_by_label("Language").select_option("ar")
    expect(page.locator("html")).to_have_attribute("dir", "rtl")
    expect(page.get_by_role("heading", level=1)).to_have_text("اكتشف الرحلات حول العالم.")


def test_guest_is_asked_to_sign_in_before_booking(page: Page, servers: None) -> None:
    page.goto(DASHBOARD_URL)
    search(page, "JFK", "LHR")
    page.get_by_role("button", name="Select").first.click()
    expect(page.get_by_role("heading", name="Sign in to book")).to_be_visible()


def test_customer_signs_in_and_books_a_virtual_flight(page: Page, api: APIRequestContext) -> None:
    email = f"ui-{int(time.time() * 1000)}@example.com"
    password = "password123"
    assert (
        status(
            api.post(
                "/api/users",
                data={
                    "email": email,
                    "password": password,
                    "first_name": "UI",
                    "last_name": "Tester",
                },
            )
        )
        == 200
    )

    page.goto(DASHBOARD_URL)
    page.get_by_role("button", name="Sign in").click()
    page.get_by_label("Email").fill(email)
    page.get_by_label("Password").fill(password)
    page.get_by_label("Password").press("Enter")
    expect(page.get_by_role("button", name="Sign out")).to_be_visible()

    search(page, "JFK", "LHR")
    page.get_by_role("button", name="Select").first.click()
    expect(page.get_by_role("heading", name="Passenger details")).to_be_visible()
    page.get_by_label("Passenger 1 First name").fill("Ada")
    page.get_by_label("Passenger 1 Last name").fill("Lovelace")
    page.get_by_role("button", name="Confirm booking").click()

    expect(page.get_by_role("heading", name="Booking confirmed")).to_be_visible()
    expect(page.get_by_text(re.compile(r"FG-[A-Z0-9]{8}")).first).to_be_visible()
    expect(page.get_by_text(re.compile("This is a virtual booking")).first).to_be_visible()

    page.get_by_role("button", name="View my bookings").click()
    expect(page.get_by_role("heading", name="My bookings")).to_be_visible()
    expect(page.get_by_text(re.compile(r"FG-[A-Z0-9]{8}")).first).to_be_visible()


def test_api_journey_requires_sign_in(api: APIRequestContext) -> None:
    assert api.get("/api/health").json() == {"status": "healthy"}

    airports = api.get("/api/airports/search", params={"query": "paris"}).json()
    assert "CDG" in [a["iata_code"] for a in airports]

    offers = api.get(
        "/api/flights",
        params={"origin": "JFK", "destination": "LHR", "departure_date": TRAVEL_DATE},
    ).json()
    assert offers
    offer = offers[0]
    payload = {
        "flight_offer_id": offer["id"],
        "travel_date": TRAVEL_DATE,
        "passengers": [{"first_name": "E2E", "last_name": "Tester"}],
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
    }

    assert status(api.post("/api/bookings", data=payload)) == 401
    assert status(api.get("/api/bookings")) == 401

    email = f"api-{int(time.time() * 1000)}@example.com"
    user = api.post(
        "/api/users",
        data={
            "email": email,
            "password": "password123",
            "first_name": "API",
            "last_name": "Tester",
        },
    ).json()
    session = api.post("/api/login", data={"email": email, "password": "password123"}).json()
    headers = {"Authorization": f"Bearer {session['token']}"}
    assert api.get("/api/me", headers=headers).json() == user

    booking = api.post("/api/bookings", data=payload, headers=headers).json()
    assert booking["status"] == "confirmed"
    assert booking["total_price"] == offer["price"]
    assert booking["passengers"] == [{"first_name": "E2E", "last_name": "Tester"}]

    history = api.get("/api/bookings", headers=headers).json()
    assert [b["booking_reference"] for b in history] == [booking["booking_reference"]]

    other = api.post(
        "/api/users",
        data={
            "email": f"other-{int(time.time() * 1000)}@example.com",
            "password": "password123",
            "first_name": "Other",
            "last_name": "Tester",
        },
    ).json()
    other_session = api.post(
        "/api/login",
        data={"email": other["email"], "password": "password123"},
    ).json()
    other_headers = {"Authorization": f"Bearer {other_session['token']}"}
    assert (
        status(api.get(f"/api/bookings/{booking['booking_reference']}", headers=other_headers))
        == 404
    )

    assert status(api.post("/api/logout", headers=headers)) == 204
    assert status(api.get("/api/me", headers=headers)) == 401


def test_admin_api_journey(api: APIRequestContext) -> None:
    assert status(api.get("/api/admin/overview")) == 401

    session = api.post("/api/login", data={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}).json()
    assert session["user"]["role"] == "super_admin"
    headers = {"Authorization": f"Bearer {session['token']}"}
    assert api.get("/api/admin/overview", headers=headers).json()["staff"] >= 1

    email = f"customer-{int(time.time() * 1000)}@example.com"
    user = api.post(
        "/api/users",
        data={
            "email": email,
            "password": "password123",
            "first_name": "Admin",
            "last_name": "Customer",
        },
    ).json()
    customer = api.post("/api/login", data={"email": email, "password": "password123"}).json()
    customer_headers = {"Authorization": f"Bearer {customer['token']}"}
    offer = api.get(
        "/api/flights",
        params={"origin": "JFK", "destination": "LHR", "departure_date": TRAVEL_DATE},
    ).json()[0]
    booking = api.post(
        "/api/bookings",
        headers=customer_headers,
        data={
            "flight_offer_id": offer["id"],
            "travel_date": TRAVEL_DATE,
            "passengers": [{"first_name": "Admin", "last_name": "Customer"}],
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
        },
    ).json()
    assert booking["status"] == "confirmed"

    listed = api.get("/api/admin/users", params={"query": email}, headers=headers).json()
    assert len(listed) == 1
    assert listed[0]["booking_count"] == 1
    assert listed[0]["total_spend"] == booking["total_price"]

    bookings = api.get(
        "/api/admin/bookings",
        params={"query": booking["booking_reference"]},
        headers=headers,
    ).json()
    assert bookings[0]["customer_email"] == email

    assert (
        status(
            api.patch(
                f"/api/admin/users/{user['id']}",
                data={"role": "support", "is_active": True},
                headers=headers,
            )
        )
        == 200
    )
    assert api.get("/api/me", headers=customer_headers).json()["role"] == "support"
    assert status(api.get("/api/admin/audit", headers=customer_headers)) == 403

    events = api.get("/api/admin/audit", headers=headers).json()
    assert any(event["action"] == "user.update" for event in events)

    assert (
        status(
            api.put(
                "/api/admin/content",
                data={"body": "Winter schedule now live."},
                headers=headers,
            )
        )
        == 200
    )
    assert api.get("/api/content").json() == {"body": "Winter schedule now live."}

    assert (
        status(
            api.patch(
                f"/api/admin/users/{user['id']}",
                data={"role": "customer", "is_active": False},
                headers=headers,
            )
        )
        == 200
    )
    assert status(api.get("/api/me", headers=customer_headers)) == 401
    assert status(api.post("/api/login", data={"email": email, "password": "password123"})) == 403


def test_admin_signs_in_and_searches_users(page: Page, api: APIRequestContext) -> None:
    email = f"ui-user-{int(time.time() * 1000)}@example.com"
    assert (
        status(
            api.post(
                "/api/users",
                data={
                    "email": email,
                    "password": "password123",
                    "first_name": "UI",
                    "last_name": "Customer",
                },
            )
        )
        == 200
    )

    page.goto(f"{DASHBOARD_URL}/admin")
    expect(page.get_by_role("heading", name="Administration")).to_be_visible()
    page.get_by_label("Email").fill(ADMIN_EMAIL)
    page.get_by_label("Password").fill(ADMIN_PASSWORD)
    page.get_by_role("button", name="Staff sign in").click()

    page.get_by_role("button", name="Users").click()
    page.get_by_label("Search users").fill(email)
    page.get_by_role("button", name="Search users").click()
    expect(page.get_by_role("cell", name=email)).to_be_visible()
    expect(page.get_by_role("cell", name="$0.00")).to_be_visible()
