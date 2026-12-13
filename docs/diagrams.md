# Backend structure

## Classes

```mermaid
classDiagram
  class AdminBooking {
    customer_email : str
  }
  class AdminUser {
    booking_count : int
    total_spend : float
  }
  class AdminUserUpdate {
    is_active : bool
    role : Literal
  }
  class AgentInstructions {
    instructions : str
  }
  class Airport {
    city : str
    country : str
    iata_code : str
    id : int
    name : str
  }
  class AuditEvent {
    action : str
    actor_email : str
    created_at : str
    detail : str
    id : int
    target : str
  }
  class AuthSession {
    token : str
    user
  }
  class Booking {
    airline : str
    arrival_datetime : datetime
    booking_reference : str
    created_at : str
    currency : str
    departure_datetime : datetime
    destination : str
    duration_minutes : int
    flight_offer_id : str
    id : int
    notice : str
    origin : str
    passenger_count : int
    passengers : list[Passenger]
    provider : str
    status : str
    stops : int
    total_price : float
    travel_date : date
    user_id : int
  }
  class BookingCreate {
    airline : str
    arrival_datetime : datetime
    currency : str
    departure_datetime : datetime
    destination : str
    duration_minutes : int
    flight_offer_id : str
    origin : str
    passengers : list[Passenger]
    price : float
    source : str
    stops : int
    travel_date : date
  }
  class ContentBlock {
    body : str
  }
  class FlightOffer {
    airline : str
    arrival_datetime : datetime
    cabin_class : str
    currency : str
    departure_datetime : datetime
    destination_airport
    duration_minutes : int
    id : str
    origin_airport
    price : float
    source : str
    stops : int
  }
  class Health {
    status : str
  }
  class LoginRequest {
    email : str
    password : str
  }
  class Overview {
    active_users : int
    bookings : int
    bookings_by_status : dict[str, int]
    currency : str
    revenue : float
    staff : int
    users : int
  }
  class Passenger {
    first_name : str
    last_name : str
  }
  class ProviderError {
  }
  class User {
    created_at : str
    email : str
    first_name : str
    id : int
    is_active : bool
    last_name : str
    role : Literal
  }
  class UserCreate {
    email : str
    first_name : str
    last_name : str
    password : str
  }
  AdminBooking --|> Booking
  AdminUser --|> User
  FlightOffer --> Airport : origin_airport
  FlightOffer --> Airport : destination_airport
  AuthSession --> User : user
```

## Modules

```mermaid
classDiagram
  class backend {
  }
  class api {
  }
  class db {
  }
  class main {
  }
  class models {
  }
  class provider {
  }
  class security {
  }
  api --> db
  api --> models
  api --> security
  db --> security
  main --> api
  main --> db
```
