from collections.abc import Iterator, Sequence
from datetime import date, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from langchain_openai import ChatOpenAI

from agent import undercover

from .test_backend import booking_payload

FUTURE = (date.today() + timedelta(days=10)).isoformat()


class StubModel(GenericFakeChatModel):
    def bind_tools(self, tools: Sequence[Any], **kwargs: Any) -> "StubModel":
        return self


def call(name: str, args: dict[str, Any]) -> AIMessage:
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": f"call-{name}"}])


def stub(*messages: AIMessage) -> StubModel:
    return StubModel(messages=iter(messages))


@pytest.fixture(autouse=True)
def backend(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setattr(undercover, "http", client)
    yield client


def test_run_returns_reply() -> None:
    assert undercover.run("Hello", "t-hello", stub(AIMessage(content="Hi there"))) == "Hi there"


def test_agent_searches_flights_through_backend() -> None:
    model = stub(
        call("search_flights", {"origin": "JFK", "destination": "LHR", "departure_date": FUTURE}),
        AIMessage(content="Found flights"),
    )
    assert undercover.run("JFK to LHR", "t-search", model) == "Found flights"


def test_agent_signs_in(backend: TestClient) -> None:
    backend.post(
        "/api/users",
        json={"email": "a@b.co", "password": "password1", "first_name": "A", "last_name": "B"},
    )
    session = undercover.login.invoke({"email": "a@b.co", "password": "password1"})
    assert session["user"]["email"] == "a@b.co"
    assert session["token"]


def test_agent_books_flight_and_lists_bookings(backend: TestClient) -> None:
    user = backend.post(
        "/api/users",
        json={"email": "a@b.co", "password": "password1", "first_name": "A", "last_name": "B"},
    ).json()
    token = backend.post(
        "/api/login", json={"email": user["email"], "password": "password1"}
    ).json()["token"]
    offer = backend.get(
        "/api/flights", params={"origin": "JFK", "destination": "LHR", "departure_date": FUTURE}
    ).json()[0]
    args = booking_payload(offer)
    args["travel_date"] = FUTURE
    args["token"] = token
    model = stub(
        call("create_booking", args),
        call("list_user_bookings", {"token": token}),
        AIMessage(content="Booked"),
    )
    assert undercover.run("Book that flight", "t-book", model) == "Booked"
    history = backend.get("/api/bookings", headers={"Authorization": f"Bearer {token}"})
    assert len(history.json()) == 1


def test_agent_airport_tool_and_thread_memory(backend: TestClient) -> None:
    model = stub(
        call("search_airports", {"query": "Paris"}),
        AIMessage(content="CDG"),
        AIMessage(content="Still here"),
    )
    assert undercover.run("Airport in Paris?", "t-mem", model) == "CDG"
    assert undercover.run("And again?", "t-mem", model) == "Still here"
    state = undercover.build_agent(model).get_state({"configurable": {"thread_id": "t-mem"}})
    assert len(state.values["messages"]) == 6


def test_tools_are_registered() -> None:
    names = {t.name for t in undercover.TOOLS}
    assert names == {
        "login",
        "search_airports",
        "search_flights",
        "list_user_bookings",
        "create_booking",
    }


def test_default_model_uses_openrouter(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    model = undercover.default_model()
    assert isinstance(model, ChatOpenAI)
    assert model.openai_api_base == "https://openrouter.ai/api/v1"
