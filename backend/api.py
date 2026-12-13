import hashlib
import logging
import secrets
import sqlite3
import uuid
from datetime import UTC, date, datetime, timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from . import provider
from .db import get_db, sample_offers
from .limits import rate_limit
from .models import (
    ADMIN_ROLES,
    STAFF_ROLES,
    AdminBooking,
    AdminUser,
    AdminUserUpdate,
    AgentInstructions,
    Airport,
    AuditEvent,
    AuthSession,
    Booking,
    BookingCreate,
    ContentBlock,
    FlightOffer,
    Health,
    LoginRequest,
    Overview,
    Passenger,
    User,
    UserCreate,
)
from .security import hash_password, verify_password

router = APIRouter()
log = logging.getLogger(__name__)

AGENT_INSTRUCTIONS = (
    "You are UnderCover, the FlightGO booking assistant. Help customers find airports, "
    "search flights and make or review bookings using only the tools provided. Never invent "
    "flights, prices or availability. Customers must sign in with their email and password "
    "before you create a booking or list bookings. Every booking is virtual and not valid for "
    "air travel; say so whenever you confirm one."
)

BOOKING_SELECT = "SELECT * FROM bookings"
SESSION_DAYS = 30
LOGIN_LIMIT = "5/minute"
REGISTER_LIMIT = "3/minute"
BOOKING_LIMIT = "20/minute"


BEARER = HTTPBearer(auto_error=False)


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def current_token(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(BEARER)],
) -> str:
    """Return the stored hash of a valid session's bearer token, or raise 401."""
    if credentials is None:
        raise HTTPException(401, "Not signed in")
    token = _hash_token(credentials.credentials)
    with get_db() as conn:
        row = conn.execute(
            "SELECT 1 FROM sessions WHERE token = ? AND expires_at > ?",
            (token, datetime.now(UTC).isoformat()),
        ).fetchone()
    if row is None:
        raise HTTPException(401, "Invalid or expired session")
    return token


def current_user(token: Annotated[str, Depends(current_token)]) -> User:
    """Return the signed-in user for a valid session token."""
    with get_db() as conn:
        row = conn.execute(
            "SELECT users.* FROM sessions JOIN users ON users.id = sessions.user_id "
            "WHERE sessions.token = ?",
            (token,),
        ).fetchone()
    user = to_user(row)
    if not user.is_active:
        raise HTTPException(403, "This account is disabled")
    return user


def require_staff(user: Annotated[User, Depends(current_user)]) -> User:
    """Allow support agents, administrators and super administrators."""
    if user.role not in STAFF_ROLES:
        raise HTTPException(403, "Staff access required")
    return user


def require_admin(user: Annotated[User, Depends(current_user)]) -> User:
    """Allow administrators and super administrators."""
    if user.role not in ADMIN_ROLES:
        raise HTTPException(403, "Administrator access required")
    return user


def to_airport(row: sqlite3.Row) -> Airport:
    return Airport(**{key: row[key] for key in Airport.model_fields})


def to_user(row: sqlite3.Row) -> User:
    return User(
        id=row["id"],
        email=row["email"],
        first_name=row["first_name"],
        last_name=row["last_name"],
        is_active=bool(row["is_active"]),
        role=row["role"],
        created_at=row["created_at"],
    )


def to_booking(conn: sqlite3.Connection, row: sqlite3.Row) -> Booking:
    rows = conn.execute(
        "SELECT first_name, last_name FROM passengers WHERE booking_id = ? ORDER BY id",
        (row["id"],),
    ).fetchall()
    passengers = [
        Passenger(first_name=item["first_name"], last_name=item["last_name"]) for item in rows
    ]
    return Booking(
        **{key: row[key] for key in Booking.model_fields if key in row.keys()},
        passengers=passengers,
    )


ADMIN_USER_SELECT = """
SELECT users.*, COUNT(bookings.id) AS booking_count,
       COALESCE(SUM(bookings.total_price), 0) AS total_spend
FROM users LEFT JOIN bookings ON bookings.user_id = users.id
"""

ADMIN_BOOKING_SELECT = """
SELECT bookings.*, users.email AS customer_email
FROM bookings JOIN users ON users.id = bookings.user_id
"""


def to_admin_user(row: sqlite3.Row) -> AdminUser:
    return AdminUser(
        **to_user(row).model_dump(),
        booking_count=row["booking_count"],
        total_spend=round(row["total_spend"], 2),
    )


def to_admin_booking(conn: sqlite3.Connection, row: sqlite3.Row) -> AdminBooking:
    return AdminBooking(**to_booking(conn, row).model_dump(), customer_email=row["customer_email"])


def record_audit(
    conn: sqlite3.Connection, actor: User, action: str, target: str, detail: str = ""
) -> None:
    conn.execute(
        "INSERT INTO audit_events (actor_email, action, target, detail) VALUES (?, ?, ?, ?)",
        (actor.email, action, target, detail),
    )


def _airport_for(code: str, name: str | None = None) -> Airport:
    with get_db() as conn:
        row = conn.execute("SELECT * FROM airports WHERE iata_code = ?", (code.upper(),)).fetchone()
    if row is not None:
        return to_airport(row)
    return Airport(id=0, iata_code=code.upper(), name=name or code.upper(), city="", country="")


def _offer_id(airline: str, departure: str, price: float, stops: int) -> str:
    raw = f"{airline}|{departure}|{price}|{stops}"
    return hashlib.sha1(raw.encode()).hexdigest()[:16]


def _flight_offer(raw: dict[str, Any], origin: str, destination: str) -> FlightOffer:
    departure = datetime.fromisoformat(str(raw["departure_datetime"]))
    arrival = datetime.fromisoformat(str(raw["arrival_datetime"]))
    price = float(raw["price_per_passenger"])
    return FlightOffer(
        id=_offer_id(raw["airline"], str(raw["departure_datetime"]), price, raw["stops"]),
        source=raw["source"],
        airline=raw["airline"],
        origin_airport=_airport_for(origin),
        destination_airport=_airport_for(destination),
        departure_datetime=departure,
        arrival_datetime=arrival,
        duration_minutes=int(raw["duration_minutes"]),
        price=price,
        currency=raw["currency"],
        cabin_class=raw["cabin_class"],
        stops=int(raw["stops"]),
    )


def _sample_flight_offers(origin: str, destination: str, day: date) -> list[FlightOffer]:
    offers: list[FlightOffer] = []
    for airline, time, minutes, price, stops in sample_offers(origin, destination):
        hour, minute = map(int, time.split(":"))
        departure = datetime(day.year, day.month, day.day, hour, minute)
        offers.append(
            FlightOffer(
                id=_offer_id(airline, departure.isoformat(), price, stops),
                source="sample",
                airline=airline,
                origin_airport=_airport_for(origin),
                destination_airport=_airport_for(destination),
                departure_datetime=departure,
                arrival_datetime=departure + timedelta(minutes=minutes),
                duration_minutes=minutes,
                price=price,
                currency="USD",
                cabin_class="economy",
                stops=stops,
            )
        )
    return offers


@router.get("/health", operation_id="health_check")
def health_check() -> Health:
    """Report whether the backend is running."""
    return Health(status="healthy")


@router.get("/agent/instructions", operation_id="get_agent_instructions")
def get_agent_instructions() -> AgentInstructions:
    """Return the system instructions for the UnderCover agent."""
    return AgentInstructions(instructions=AGENT_INSTRUCTIONS)


@router.post("/users", operation_id="create_user")
@rate_limit(REGISTER_LIMIT)
def create_user(request: Request, user: UserCreate) -> User:
    """Register a new customer account."""
    with get_db() as conn:
        try:
            cursor = conn.execute(
                "INSERT INTO users (email, password_hash, first_name, last_name) "
                "VALUES (?, ?, ?, ?)",
                (user.email.lower(), hash_password(user.password), user.first_name, user.last_name),
            )
        except sqlite3.IntegrityError:
            raise HTTPException(409, "A user with this email already exists") from None
        row = conn.execute("SELECT * FROM users WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return to_user(row)


@router.get("/users/{user_id}", operation_id="get_user")
def get_user(user_id: int, user: Annotated[User, Depends(current_user)]) -> User:
    """Get your own account, or any account when signed in as staff."""
    if user.id != user_id and user.role not in STAFF_ROLES:
        raise HTTPException(403, "You can only view your own account")
    with get_db() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "User not found")
    return to_user(row)


@router.post("/login", operation_id="login")
@rate_limit(LOGIN_LIMIT)
def login(request: Request, credentials: LoginRequest) -> AuthSession:
    """Sign in and return a session token."""
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE email = ?", (credentials.email.lower(),)
        ).fetchone()
        if row is None or not verify_password(credentials.password, row["password_hash"]):
            raise HTTPException(401, "Invalid email or password")
        if not row["is_active"]:
            raise HTTPException(403, "This account is disabled")
        token = secrets.token_urlsafe(32)
        expires = datetime.now(UTC) + timedelta(days=SESSION_DAYS)
        conn.execute(
            "INSERT INTO sessions (token, user_id, expires_at) VALUES (?, ?, ?)",
            (_hash_token(token), row["id"], expires.isoformat()),
        )
        user = to_user(row)
        if user.role in STAFF_ROLES:
            record_audit(conn, user, "staff.login", user.email)
    return AuthSession(token=token, user=user)


@router.post("/logout", status_code=204, operation_id="logout")
def logout(token: Annotated[str, Depends(current_token)]) -> None:
    """End the current session."""
    with get_db() as conn:
        conn.execute("DELETE FROM sessions WHERE token = ?", (token,))


@router.get("/me", operation_id="get_me")
def get_me(user: Annotated[User, Depends(current_user)]) -> User:
    """Return the signed-in user."""
    return user


@router.get("/airports", operation_id="list_airports")
def list_airports() -> list[Airport]:
    """List all airports."""
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM airports ORDER BY name").fetchall()
    return [to_airport(row) for row in rows]


@router.get("/airports/search", operation_id="search_airports")
def search_airports(query: str) -> list[Airport]:
    """Search airports by name, city or IATA code."""
    pattern = f"%{query}%"
    exact = query.upper()
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT * FROM airports
            WHERE name LIKE ? OR city LIKE ? OR iata_code LIKE ?
            ORDER BY (iata_code = ?) DESC, (city = ?) DESC, (city LIKE ?) DESC, name
            LIMIT 10
            """,
            (pattern, pattern, pattern, exact, query, f"{query}%"),
        ).fetchall()
    return [to_airport(row) for row in rows]


@router.get("/flights", operation_id="search_flights")
async def search_flights(origin: str, destination: str, departure_date: date) -> list[FlightOffer]:
    """Search flight offers for a route on a departure date. Prices are per passenger."""
    if departure_date < date.today():
        raise HTTPException(422, "Departure date cannot be in the past")
    if origin.upper() == destination.upper():
        raise HTTPException(422, "Origin and destination must differ")

    if provider.provider_configured():
        try:
            raw = await provider.search(origin, destination, departure_date, "USD", 1)
            return [_flight_offer(item, origin, destination) for item in raw]
        except provider.ProviderError as error:
            log.warning("Falling back to sample flights: %s", error)

    return _sample_flight_offers(origin, destination, departure_date)


@router.post("/bookings", operation_id="create_booking")
@rate_limit(BOOKING_LIMIT)
def create_booking(
    request: Request, booking: BookingCreate, user: Annotated[User, Depends(current_user)]
) -> Booking:
    """Create a virtual booking for the signed-in user from a selected flight offer."""
    if booking.travel_date < date.today():
        raise HTTPException(422, "Travel date cannot be in the past")
    if booking.origin.upper() == booking.destination.upper():
        raise HTTPException(422, "Origin and destination must differ")
    with get_db() as conn:
        cursor = conn.execute(
            """
            INSERT INTO bookings (user_id, booking_reference, provider, flight_offer_id, airline,
                origin, destination, departure_datetime, arrival_datetime, duration_minutes,
                stops, travel_date, passenger_count, total_price, currency, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'confirmed')
            """,
            (
                user.id,
                f"FG-{uuid.uuid4().hex[:8].upper()}",
                booking.source,
                booking.flight_offer_id,
                booking.airline,
                booking.origin.upper(),
                booking.destination.upper(),
                booking.departure_datetime.isoformat(),
                booking.arrival_datetime.isoformat(),
                booking.duration_minutes,
                booking.stops,
                booking.travel_date.isoformat(),
                len(booking.passengers),
                round(booking.price * len(booking.passengers), 2),
                booking.currency.upper(),
            ),
        )
        booking_id = cursor.lastrowid
        conn.executemany(
            "INSERT INTO passengers (booking_id, first_name, last_name) VALUES (?, ?, ?)",
            [(booking_id, p.first_name, p.last_name) for p in booking.passengers],
        )
        row = conn.execute(BOOKING_SELECT + " WHERE id = ?", (booking_id,)).fetchone()
        return to_booking(conn, row)


@router.get("/bookings", operation_id="list_bookings")
def list_bookings(user: Annotated[User, Depends(current_user)]) -> list[Booking]:
    """List the signed-in user's bookings, newest first."""
    with get_db() as conn:
        rows = conn.execute(
            BOOKING_SELECT + " WHERE user_id = ? ORDER BY id DESC", (user.id,)
        ).fetchall()
        return [to_booking(conn, row) for row in rows]


@router.get("/bookings/{booking_reference}", operation_id="get_booking")
def get_booking(booking_reference: str, user: Annotated[User, Depends(current_user)]) -> Booking:
    """Get one of the signed-in user's bookings by its reference."""
    with get_db() as conn:
        row = conn.execute(
            BOOKING_SELECT + " WHERE booking_reference = ? AND user_id = ?",
            (booking_reference.upper(), user.id),
        ).fetchone()
        if row is None:
            raise HTTPException(404, "Booking not found")
        return to_booking(conn, row)


@router.get("/content", operation_id="get_content")
def get_content() -> ContentBlock:
    """Return the site announcement shown to visitors."""
    with get_db() as conn:
        row = conn.execute("SELECT body FROM site_content WHERE key = 'announcement'").fetchone()
    return ContentBlock(body=row["body"] if row else "")


@router.get("/admin/overview", operation_id="get_admin_overview")
def get_admin_overview(staff: Annotated[User, Depends(require_staff)]) -> Overview:
    """Report user and booking totals for the admin overview."""
    with get_db() as conn:
        row = conn.execute(
            """
            SELECT (SELECT COUNT(*) FROM users) AS users,
                   (SELECT COUNT(*) FROM users WHERE is_active = 1) AS active_users,
                   (SELECT COUNT(*) FROM users WHERE role IN ('support', 'admin', 'super_admin'))
                       AS staff,
                   (SELECT COUNT(*) FROM bookings) AS bookings,
                   (SELECT COALESCE(SUM(total_price), 0) FROM bookings) AS revenue
            """
        ).fetchone()
        statuses = conn.execute(
            "SELECT status, COUNT(*) AS count FROM bookings GROUP BY status"
        ).fetchall()
    return Overview(
        users=row["users"],
        active_users=row["active_users"],
        staff=row["staff"],
        bookings=row["bookings"],
        revenue=round(row["revenue"], 2),
        currency="USD",
        bookings_by_status={status["status"]: status["count"] for status in statuses},
    )


@router.get("/admin/users", operation_id="list_admin_users")
def list_admin_users(query: str, staff: Annotated[User, Depends(require_staff)]) -> list[AdminUser]:
    """List accounts with their booking count and spend, filtered by a search term."""
    pattern = f"%{query}%"
    with get_db() as conn:
        rows = conn.execute(
            ADMIN_USER_SELECT
            + " WHERE users.email LIKE ? OR users.first_name LIKE ? OR users.last_name LIKE ?"
            + " GROUP BY users.id ORDER BY users.id LIMIT 100",
            (pattern, pattern, pattern),
        ).fetchall()
    return [to_admin_user(row) for row in rows]


@router.get("/admin/users/{user_id}", operation_id="get_admin_user")
def get_admin_user(user_id: int, staff: Annotated[User, Depends(require_staff)]) -> AdminUser:
    """Get one account with its booking count and spend."""
    with get_db() as conn:
        row = conn.execute(
            ADMIN_USER_SELECT + " WHERE users.id = ? GROUP BY users.id", (user_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(404, "User not found")
    return to_admin_user(row)


@router.patch("/admin/users/{user_id}", operation_id="update_admin_user")
def update_admin_user(
    user_id: int,
    update: AdminUserUpdate,
    actor: Annotated[User, Depends(require_admin)],
) -> AdminUser:
    """Change an account's role and active status."""
    with get_db() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if row is None:
            raise HTTPException(404, "User not found")
        target = to_user(row)
        if target.id == actor.id and (update.role != target.role or not update.is_active):
            raise HTTPException(422, "You cannot change your own access")
        if actor.role == "admin" and target.id != actor.id:
            if target.role in ADMIN_ROLES:
                raise HTTPException(
                    403, "Only a super administrator can change administrator access"
                )
            if update.role in ADMIN_ROLES:
                raise HTTPException(
                    403, "Only a super administrator can grant administrator access"
                )
        conn.execute(
            "UPDATE users SET role = ?, is_active = ? WHERE id = ?",
            (update.role, update.is_active, user_id),
        )
        if not update.is_active:
            conn.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))
        record_audit(
            conn,
            actor,
            "user.update",
            target.email,
            f"role={update.role} active={update.is_active}",
        )
        row = conn.execute(
            ADMIN_USER_SELECT + " WHERE users.id = ? GROUP BY users.id", (user_id,)
        ).fetchone()
    return to_admin_user(row)


@router.get("/admin/bookings", operation_id="list_admin_bookings")
def list_admin_bookings(
    query: str, staff: Annotated[User, Depends(require_staff)]
) -> list[AdminBooking]:
    """List every booking with its customer, filtered by a search term."""
    pattern = f"%{query}%"
    with get_db() as conn:
        rows = conn.execute(
            ADMIN_BOOKING_SELECT
            + " WHERE bookings.booking_reference LIKE ? OR users.email LIKE ?"
            + " OR bookings.airline LIKE ? OR bookings.origin LIKE ?"
            + " OR bookings.destination LIKE ?"
            + " ORDER BY bookings.id DESC LIMIT 100",
            (pattern, pattern, pattern, pattern, pattern),
        ).fetchall()
        return [to_admin_booking(conn, row) for row in rows]


@router.get("/admin/bookings/{booking_reference}", operation_id="get_admin_booking")
def get_admin_booking(
    booking_reference: str, staff: Annotated[User, Depends(require_staff)]
) -> AdminBooking:
    """Get any booking by its reference."""
    with get_db() as conn:
        row = conn.execute(
            ADMIN_BOOKING_SELECT + " WHERE bookings.booking_reference = ?",
            (booking_reference.upper(),),
        ).fetchone()
        if row is None:
            raise HTTPException(404, "Booking not found")
        return to_admin_booking(conn, row)


@router.get("/admin/audit", operation_id="list_audit_events")
def list_audit_events(admin: Annotated[User, Depends(require_admin)]) -> list[AuditEvent]:
    """List the most recent audit events, newest first."""
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM audit_events ORDER BY id DESC LIMIT 100").fetchall()
    return [AuditEvent(**{key: row[key] for key in AuditEvent.model_fields}) for row in rows]


@router.put("/admin/content", operation_id="update_content")
def update_content(
    block: ContentBlock, admin: Annotated[User, Depends(require_admin)]
) -> ContentBlock:
    """Replace the site announcement shown to visitors."""
    with get_db() as conn:
        conn.execute("UPDATE site_content SET body = ? WHERE key = 'announcement'", (block.body,))
        record_audit(conn, admin, "content.update", "announcement")
    return block
