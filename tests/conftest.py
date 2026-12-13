import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from .helpers import ADMIN_EMAIL, ADMIN_PASSWORD


def pytest_configure(config: pytest.Config) -> None:
    """Turn off rate limiting before the app and its limiter are imported."""
    os.environ["RATE_LIMIT_ENABLED"] = "false"


@pytest.fixture(autouse=True)
def no_real_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep unit tests off the network; provider tests set the key themselves."""
    monkeypatch.delenv("SERPAPI_API_KEY", raising=False)


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    from backend.main import app

    monkeypatch.setenv("FLIGHTGO_DB", str(tmp_path / "test.db"))
    monkeypatch.setenv("FLIGHTGO_ADMIN_EMAIL", ADMIN_EMAIL)
    monkeypatch.setenv("FLIGHTGO_ADMIN_PASSWORD", ADMIN_PASSWORD)
    with TestClient(app) as test_client:
        yield test_client
