import uuid
from datetime import date, timedelta

from locust import HttpUser, between, task

DAY = (date.today() + timedelta(days=30)).isoformat()


class Customer(HttpUser):
    wait_time = between(1, 3)  # a human pauses 1-3 s between actions

    def on_start(self):
        email = f"u{uuid.uuid4().hex[:10]}@loadtest.dev"
        password = "LoadTest12345"
        self.client.post(
            "/api/users",
            json={"email": email, "password": password, "first_name": "Load", "last_name": "Test"},
            name="POST /api/users (register)",
        )
        r = self.client.post(
            "/api/login", json={"email": email, "password": password}, name="POST /api/login"
        )
        token = r.json().get("token", "") if r.ok else ""
        self.headers = {"Authorization": f"Bearer {token}"}

    @task(5)
    def search_airports(self):
        self.client.get(
            "/api/airports/search", params={"query": "lon"}, name="GET /api/airports/search"
        )

    @task(5)
    def search_flights(self):
        self.client.get(
            "/api/flights",
            params={"origin": "JFK", "destination": "LHR", "departure_date": DAY},
            name="GET /api/flights",
        )

    @task(2)
    def list_bookings(self):
        self.client.get("/api/bookings", headers=self.headers, name="GET /api/bookings")

    @task(1)
    def create_booking(self):
        body = {
            "flight_offer_id": "loadtest",
            "travel_date": DAY,
            "passengers": [{"first_name": "Load", "last_name": "Test"}],
            "source": "sample",
            "airline": "Test Air",
            "origin": "JFK",
            "destination": "LHR",
            "departure_datetime": f"{DAY}T10:00:00",
            "arrival_datetime": f"{DAY}T18:00:00",
            "duration_minutes": 480,
            "stops": 0,
            "price": 500,
            "currency": "USD",
        }
        self.client.post(
            "/api/bookings", json=body, headers=self.headers, name="POST /api/bookings"
        )
