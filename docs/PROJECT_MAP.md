# Project map

## What the API can do

```mermaid
flowchart LR
  Client([Dashboard / Agent])
  Client --> G0["api (22 operations)"]
```

### api

| Method | Path | operation_id | Summary | Auth? |
|---|---|---|---|---|
| GET | `/api/admin/audit` | `list_audit_events` | List Audit Events | Yes |
| GET | `/api/admin/bookings` | `list_admin_bookings` | List Admin Bookings | Yes |
| GET | `/api/admin/bookings/{booking_reference}` | `get_admin_booking` | Get Admin Booking | Yes |
| PUT | `/api/admin/content` | `update_content` | Update Content | Yes |
| GET | `/api/admin/overview` | `get_admin_overview` | Get Admin Overview | Yes |
| GET | `/api/admin/users` | `list_admin_users` | List Admin Users | Yes |
| GET | `/api/admin/users/{user_id}` | `get_admin_user` | Get Admin User | Yes |
| PATCH | `/api/admin/users/{user_id}` | `update_admin_user` | Update Admin User | Yes |
| GET | `/api/agent/instructions` | `get_agent_instructions` | Get Agent Instructions | no |
| GET | `/api/airports` | `list_airports` | List Airports | no |
| GET | `/api/airports/search` | `search_airports` | Search Airports | no |
| GET | `/api/bookings` | `list_bookings` | List Bookings | Yes |
| POST | `/api/bookings` | `create_booking` | Create Booking | Yes |
| GET | `/api/bookings/{booking_reference}` | `get_booking` | Get Booking | Yes |
| GET | `/api/content` | `get_content` | Get Content | no |
| GET | `/api/flights` | `search_flights` | Search Flights | no |
| GET | `/api/health` | `health_check` | Health Check | no |
| POST | `/api/login` | `login` | Login | no |
| POST | `/api/logout` | `logout` | Logout | Yes |
| GET | `/api/me` | `get_me` | Get Me | Yes |
| POST | `/api/users` | `create_user` | Create User | no |
| GET | `/api/users/{user_id}` | `get_user` | Get User | Yes |

## Database

No .db file found in backend/data.