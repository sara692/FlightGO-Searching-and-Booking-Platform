import os
import subprocess
import sys
import time
from collections.abc import Generator
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parent.parent
BACKEND_PORT = 8100
DASHBOARD_PORT = 5273
BACKEND_URL = f"http://127.0.0.1:{BACKEND_PORT}"
DASHBOARD_URL = f"http://127.0.0.1:{DASHBOARD_PORT}"
ADMIN_EMAIL = "admin@flightgo.test"
ADMIN_PASSWORD = "admin-password"


def wait_for(url: str) -> None:
    for _ in range(60):
        try:
            if httpx.get(url).status_code == 200:
                return
        except httpx.TransportError:
            pass
        time.sleep(0.5)
    raise RuntimeError(f"{url} did not start")


@pytest.fixture(scope="session")
def servers(tmp_path_factory: pytest.TempPathFactory) -> Generator[None]:
    env = {
        **os.environ,
        "FLIGHTGO_DB": str(tmp_path_factory.mktemp("db") / "e2e.db"),
        "FLIGHTGO_ADMIN_EMAIL": ADMIN_EMAIL,
        "FLIGHTGO_ADMIN_PASSWORD": ADMIN_PASSWORD,
        "BACKEND_URL": BACKEND_URL,
        "SERPAPI_API_KEY": "",
        "RATE_LIMIT_ENABLED": "false",
    }
    backend = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "backend.main:app", "--port", str(BACKEND_PORT)],
        cwd=ROOT,
        env=env,
    )
    vite = subprocess.Popen(
        [
            "node",
            str(ROOT / "node_modules" / "vite" / "bin" / "vite.js"),
            "--port",
            str(DASHBOARD_PORT),
            "--strictPort",
            "--host",
            "127.0.0.1",
        ],
        cwd=ROOT / "dashboard",
        env=env,
    )
    try:
        wait_for(f"{BACKEND_URL}/api/health")
        wait_for(DASHBOARD_URL)
        yield
    finally:
        backend.terminate()
        vite.terminate()
        backend.wait()
        vite.wait()
