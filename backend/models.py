from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

Role = Literal["customer", "support", "admin", "super_admin"]
STAFF_ROLES = ("support", "admin", "super_admin")
ADMIN_ROLES = ("admin", "super_admin")


class UserCreate(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=8)
    first_name: str = Field(min_length=1)
    last_name: str = Field(min_length=1)


class LoginRequest(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=1)


class User(BaseModel):
    id: int
    email: str
    first_name: str
    last_name: str
    is_active: bool
    role: Role
    created_at: str


class AdminUser(User):
    booking_count: int
    total_spend: float


class AdminUserUpdate(BaseModel):
    role: Role
    is_active: bool


class AuthSession(BaseModel):
    token: str
    user: User


class Airport(BaseModel):
    id: int
    iata_code: str
    name: str
    city: str
    country: str


class FlightOffer(BaseModel):
    id: str
    source: str
    airline: str
    origin_airport: Airport
    destination_airport: Airport
    departure_datetime: datetime
    arrival_datetime: datetime
    duration_minutes: int
    price: float
    currency: str
    cabin_class: str
    stops: int


class Passenger(BaseModel):
    first_name: str = Field(min_length=1)
    last_name: str = Field(min_length=1)


class BookingCreate(BaseModel):
    flight_offer_id: str
    travel_date: date
    passengers: list[Passenger] = Field(min_length=1, max_length=9)
    source: str = Field(pattern=r"^(serpapi|sample)$")
    airline: str = Field(min_length=1)
    origin: str = Field(min_length=3, max_length=3)
    destination: str = Field(min_length=3, max_length=3)
    departure_datetime: datetime
    arrival_datetime: datetime
    duration_minutes: int = Field(ge=0)
    stops: int = Field(ge=0)
    price: float = Field(gt=0, description="Price per passenger")
    currency: str = Field(min_length=3, max_length=3)


class Booking(BaseModel):
    id: int
    user_id: int
    booking_reference: str
    provider: str
    flight_offer_id: str
    airline: str
    origin: str
    destination: str
    departure_datetime: datetime
    arrival_datetime: datetime
    duration_minutes: int
    stops: int
    travel_date: date
    passenger_count: int
    total_price: float
    currency: str
    status: str
    created_at: str
    passengers: list[Passenger] = []
    notice: str = "Virtual booking for demonstration. Not valid for air travel."


class AdminBooking(Booking):
    customer_email: str


class Overview(BaseModel):
    users: int
    active_users: int
    staff: int
    bookings: int
    revenue: float
    currency: str
    bookings_by_status: dict[str, int]


class AuditEvent(BaseModel):
    id: int
    actor_email: str
    action: str
    target: str
    detail: str
    created_at: str


class ContentBlock(BaseModel):
    body: str


class Health(BaseModel):
    status: str


class AgentInstructions(BaseModel):
    instructions: str
