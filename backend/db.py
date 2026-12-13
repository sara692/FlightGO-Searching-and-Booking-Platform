import json
import os
import sqlite3
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

from .security import hash_password

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "flightgo.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1,
    role TEXT NOT NULL DEFAULT 'customer',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    expires_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS airports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    iata_code TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    city TEXT NOT NULL,
    country TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users (id),
    booking_reference TEXT UNIQUE NOT NULL,
    provider TEXT NOT NULL,
    flight_offer_id TEXT NOT NULL,
    airline TEXT NOT NULL,
    origin TEXT NOT NULL,
    destination TEXT NOT NULL,
    departure_datetime TEXT NOT NULL,
    arrival_datetime TEXT NOT NULL,
    duration_minutes INTEGER NOT NULL,
    stops INTEGER NOT NULL,
    travel_date TEXT NOT NULL,
    passenger_count INTEGER NOT NULL,
    total_price REAL NOT NULL,
    currency TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS passengers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id INTEGER NOT NULL REFERENCES bookings (id) ON DELETE CASCADE,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    actor_email TEXT NOT NULL,
    action TEXT NOT NULL,
    target TEXT NOT NULL,
    detail TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS site_content (
    key TEXT PRIMARY KEY,
    body TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""

# Every airport with an IATA code, from the OpenFlights database (ODbL 1.0).
AIRPORTS: list[dict[str, str]] = json.loads(
    (Path(__file__).parent / "data" / "airports.json").read_text(encoding="utf-8")
)

# Fallback offers used only when no provider key is configured or the provider fails.
# Times are local wall-clock and are applied to the requested travel date.
SAMPLE_FLIGHTS = [
    ("SkyBridge", "JFK", "LHR", "19:00", 420, 540.0, 0),
    ("Meridian Air", "JFK", "LHR", "08:30", 435, 610.0, 0),
    ("SkyBridge", "LHR", "JFK", "11:15", 495, 560.0, 0),
    ("Meridian Air", "LHR", "CDG", "09:00", 80, 120.0, 0),
    ("Aurora Airways", "CDG", "LHR", "14:20", 85, 130.0, 0),
    ("Aurora Airways", "LHR", "DXB", "21:45", 405, 480.0, 0),
    ("SkyBridge", "DXB", "CAI", "10:10", 230, 210.0, 0),
    ("Meridian Air", "CAI", "DXB", "16:40", 240, 225.0, 0),
    ("Aurora Airways", "DXB", "SYD", "02:30", 840, 890.0, 1),
    ("SkyBridge", "JFK", "CDG", "22:10", 440, 575.0, 0),
]


def db_path() -> str:
    return os.environ.get("FLIGHTGO_DB", str(DEFAULT_DB_PATH))


@contextmanager
def get_db() -> Generator[sqlite3.Connection]:
    conn = sqlite3.connect(db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with get_db() as conn:
        conn.executescript(SCHEMA)
        _add_role_column(conn)
        conn.executemany(
            "INSERT OR IGNORE INTO airports (iata_code, name, city, country) VALUES (?, ?, ?, ?)",
            [(a["iata_code"], a["name"], a["city"], a["country"]) for a in AIRPORTS],
        )
        conn.execute("INSERT OR IGNORE INTO site_content (key, body) VALUES ('announcement', '')")
        seed_admin(conn)


def _add_role_column(conn: sqlite3.Connection) -> None:
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(users)")}
    if "role" not in columns:
        conn.execute("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'customer'")


def seed_admin(conn: sqlite3.Connection) -> None:
    """Create or promote the super administrator named in the environment."""
    email = os.environ.get("FLIGHTGO_ADMIN_EMAIL", "").strip().lower()
    password = os.environ.get("FLIGHTGO_ADMIN_PASSWORD", "")
    if not email or not password:
        return
    row = conn.execute("SELECT id, role FROM users WHERE email = ?", (email,)).fetchone()
    if row is None:
        conn.execute(
            "INSERT INTO users (email, password_hash, first_name, last_name, role) "
            "VALUES (?, ?, 'FlightGO', 'Admin', 'super_admin')",
            (email, hash_password(password)),
        )
    elif row["role"] != "super_admin":
        conn.execute("UPDATE users SET role = 'super_admin' WHERE id = ?", (row["id"],))


def sample_offers(origin: str, destination: str) -> list[tuple[str, str, int, float, int]]:
    """Return the fallback sample flights for a route.

    Each offer is (airline, departure time, duration minutes, price, stops).
    """
    rows: list[tuple[str, str, int, float, int]] = []
    for airline, from_code, to_code, time, minutes, price, stops in SAMPLE_FLIGHTS:
        if from_code == origin.upper() and to_code == destination.upper():
            rows.append((airline, time, minutes, price, stops))
    return rows
