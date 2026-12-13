"""UnderCover, the FlightGO booking assistant."""

import os
from datetime import date
from typing import Any

import httpx
from dotenv import load_dotenv
from langchain.agents import create_agent  # pyright: ignore[reportUnknownVariableType]
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import InMemorySaver

load_dotenv()

http = httpx.Client(base_url=os.getenv("BACKEND_BASE_URL", "http://localhost:8000"), timeout=30)
checkpointer = InMemorySaver()


def _get(path: str, **params: str | int) -> Any:
    response = http.get(path, params=params)
    response.raise_for_status()
    return response.json()


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@tool
def login(email: str, password: str) -> Any:
    """Sign in with the customer's email and password. Returns a session token and user."""
    response = http.post("/api/login", json={"email": email, "password": password})
    response.raise_for_status()
    return response.json()


@tool
def search_airports(query: str) -> Any:
    """Search airports by name, city or IATA code."""
    return _get("/api/airports/search", query=query)


@tool
def search_flights(origin: str, destination: str, departure_date: str) -> Any:
    """Search flights between two IATA codes on a departure date (YYYY-MM-DD)."""
    return _get(
        "/api/flights", origin=origin, destination=destination, departure_date=departure_date
    )


@tool
def list_user_bookings(token: str) -> Any:
    """List the signed-in customer's bookings."""
    response = http.get("/api/bookings", headers=_auth(token))
    response.raise_for_status()
    return response.json()


@tool
def create_booking(
    token: str,
    flight_offer_id: str,
    travel_date: str,
    passengers: list[dict[str, str]],
    source: str,
    airline: str,
    origin: str,
    destination: str,
    departure_datetime: str,
    arrival_datetime: str,
    duration_minutes: int,
    stops: int,
    price: float,
    currency: str,
) -> Any:
    """Create a virtual booking for the signed-in customer. Prices are per passenger."""
    response = http.post(
        "/api/bookings",
        headers=_auth(token),
        json={
            "flight_offer_id": flight_offer_id,
            "travel_date": travel_date,
            "passengers": passengers,
            "source": source,
            "airline": airline,
            "origin": origin,
            "destination": destination,
            "departure_datetime": departure_datetime,
            "arrival_datetime": arrival_datetime,
            "duration_minutes": duration_minutes,
            "stops": stops,
            "price": price,
            "currency": currency,
        },
    )
    response.raise_for_status()
    return response.json()


TOOLS = [login, search_airports, search_flights, list_user_bookings, create_booking]


def default_model() -> BaseChatModel:
    return ChatOpenAI(
        model="openrouter/free",
        base_url="https://openrouter.ai/api/v1",
        api_key=os.environ["OPENROUTER_API_KEY"],  # pyright: ignore[reportArgumentType]
    )


def build_agent(model: BaseChatModel | None = None) -> Any:
    instructions = _get("/api/agent/instructions")["instructions"]
    return create_agent(  # pyright: ignore[reportUnknownVariableType]
        model or default_model(),
        tools=TOOLS,
        system_prompt=f"{instructions} Today is {date.today().isoformat()}.",
        checkpointer=checkpointer,
    )


def run(message: str, thread_id: str, model: BaseChatModel | None = None) -> str:
    """Send a message to the agent in a conversation thread and return its reply."""
    agent = build_agent(model)
    result = agent.invoke(
        {"messages": [{"role": "user", "content": message}]},
        config={"configurable": {"thread_id": thread_id}},
    )
    return str(result["messages"][-1].content)
