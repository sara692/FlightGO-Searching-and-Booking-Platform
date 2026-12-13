# Status

`npm run check` passes: ruff, pyright, pytest (95% coverage), ESLint, Prettier, tsc, vitest (93% coverage), Playwright e2e.

Run with `npm run dev` (backend :8000, dashboard :5173). See `README.md`.

## Built

- `backend/`: FastAPI and SQLite (`flightgo.db`, created and seeded on startup). Every operation has an `operation_id`, a docstring and no optional inputs.
  - Users: register (password hashed with scrypt, email unique) and get by id for the owner or staff. Accounts have a role: `customer`, `support`, `admin` or `super_admin`.
  - Sessions: login returns an opaque 30-day bearer token; only its SHA-256 hash is stored, and logout ends it; `/api/me` returns the signed-in user. Disabled accounts cannot sign in and their sessions end.
  - Rate limits: sign-in 5/minute, registration 3/minute and booking 20/minute per client IP, off when `RATE_LIMIT_ENABLED=false`.
  - Metrics: Prometheus text at `/metrics`.
  - Roles: a super administrator is seeded from `FLIGHTGO_ADMIN_EMAIL` and `FLIGHTGO_ADMIN_PASSWORD`; registration always creates a customer.
  - Airports: 6,033 airports with IATA codes from the OpenFlights database (ODbL 1.0), seeded on startup. Search by name, city or code, with exact city matches ranked first.
  - Flights: search by origin, destination and departure date through SerpAPI Google Flights when `SERPAPI_API_KEY` is set, otherwise sample flights. Results are per-passenger prices and are not cached. Past dates and identical airports are rejected.
  - Bookings: sign-in required. Create from a full offer snapshot with passenger names (1 to 9); total and reference (`FG-XXXXXXXX`) are computed server-side, status `confirmed`, virtual notice. List the signed-in user's bookings and fetch one by reference; another user's booking is not visible.
  - Agent instructions served at `/api/agent/instructions`.
  - Admin: overview totals, user search with booking count and spend, role and active-status changes with guards, booking search and detail, audit events, and the editable site announcement. Support agents see data read-only; administrators manage users and content; only super administrators manage other administrators.
- `agent/`: `run(message, thread_id)` using `create_agent` on OpenRouter (`openrouter/free`), with tools for sign-in, airports, flights, bookings and booking history. Conversation memory per thread. Reaches data only through the backend API.
- `dashboard/`: black-and-gold public page per `BRAND.md`: header with wordmark, account actions and language selector, hero with an airport autocomplete backed by the API, date and passengers, result cards with price, duration, departure sorting and booking buttons, loading, empty and error states, footer with the virtual-booking notice. English and Arabic with RTL switching and localized time, number and currency formatting. Sign-in and registration panels, passenger-details form, booking confirmation with reference and virtual notice, and a booking history page. A published announcement appears as a banner.
  - Admin at `/admin`: staff sign-in, overview metrics, users table with search, role and active-status controls, bookings table with search, announcement editor and audit log. Support agents get the read-only tabs; administrators also get content and audit. Same English and Arabic experience.
- `e2e/`: Playwright browser tests (search, Arabic RTL, guest prompted to sign in, sign in and book, admin signs in and searches users) and API journeys (airport search, register, login, auth-required booking, history, ownership, logout, admin overview/users/bookings/audit/content).

## Not built yet

- Booking cancel and delete
- Password reset and email verification
- Hero photography and a logo mark (no licensed imagery yet)
- Git repository and pre-commit hook (the folder is not a git repo yet)

## Monitoring

Optional and not part of `npm run check`. Start the backend first, then:

```bash
npm run monitoring:up
```

Prometheus runs on http://localhost:9090 and scrapes the backend `/metrics` every 5 seconds (`/targets` shows the `flightgo` target). Grafana runs on http://localhost:3000: sign in with `admin` / `admin` and change the password, add a Prometheus data source at `http://prometheus:9090`, then build panels from:

- Requests per second: `sum(rate(http_requests_total[1m])) by (handler)`
- 95th percentile latency: `histogram_quantile(0.95, sum(rate(http_request_duration_seconds_bucket[1m])) by (le, handler))`
- Server errors: `sum(rate(http_requests_total{status=~"5.."}[1m]))`

`npm run monitoring:down` stops both containers.

## Notes

- Session tokens are stored as SHA-256 hashes, so sessions created before this change no longer work: sign in again.
- Rate limit counters live in memory per process, so several workers would need Redis. Locust runs set `RATE_LIMIT_ENABLED=false`.
- `/metrics` is for local monitoring and must not be public in production.
- Node 24 is installed; `TECH_STACK.md` says Node 26.
- The schema has no versioned migrations. New tables (`sessions`, `passengers`, `audit_events`, `site_content`) are created on startup and the `users.role` column is added to older databases in place; to reset data delete `flightgo.db`.
- Admin sign-in uses the seeded super administrator. Set `FLIGHTGO_ADMIN_EMAIL` and `FLIGHTGO_ADMIN_PASSWORD` in `.env`; the account is created or promoted on startup. Changing those variables does not change an existing password.
- Real-flight search uses SerpAPI Google Flights when `SERPAPI_API_KEY` is set; bookings stay virtual in our database and are never sent to a provider.
- Airport data is generated from OpenFlights `airports.dat` into `backend/data/airports.json`.
