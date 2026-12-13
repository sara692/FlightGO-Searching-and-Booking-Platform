# FlightGO — Technology, Security and Project Map

This report describes what the project is built with, how it is secured, what every folder and file does, and how the parts connect. It is written against the code in this repository (not the target in `docs/SPEC.md`), and it separates **implemented** controls from **gaps**.

Contents

1. [Product overview](#1-product-overview)
2. [System architecture](#2-system-architecture)
3. [Technology used](#3-technology-used)
4. [Security](#4-security)
5. [Folder and file reference](#5-folder-and-file-reference)
6. [How the parts connect](#6-how-the-parts-connect)
7. [API map](#7-api-map)
8. [Verification and quality gates](#8-verification-and-quality-gates)
9. [Known limitations and next steps](#9-known-limitations-and-next-steps)

---

## 1. Product overview

**FlightGO** is a bilingual (English/Arabic) flight search and *virtual* booking website. A visitor searches flights, signs in, and books; the booking is stored in the project's own SQLite database and is explicitly marked as a demonstration, never sent to an airline.

Three deliverables share one backend:

| Part | What it is | Users |
|---|---|---|
| Public site | Search, results, sign-in/registration, booking, history | Customers and guests |
| Admin site (`/admin`) | Metrics, users, roles, bookings, announcement, audit log | Support, admin, super admin |
| **UnderCover** agent | Conversational assistant with tools over the same API | Customers (through a chat client / Python) |

The rule that shapes the design: **one source of truth**. Both front ends and the agent reach data only through the FastAPI backend; nothing talks to SQLite directly except the backend.

---

## 2. System architecture

```mermaid
flowchart LR
  subgraph Browser["Browser (untrusted)"]
    Public["Public site<br/>App.tsx"]
    Admin["Admin site<br/>AdminApp.tsx"]
  end

  subgraph Vite["Vite dev server :5173"]
    Proxy["/api proxy<br/>vite.config.ts"]
  end

  subgraph Backend["FastAPI backend :8000"]
    Router["api.py<br/>22 operations"]
    Auth["Auth dependencies<br/>current_token / current_user"]
    Data["db.py<br/>get_db / init_db"]
    Sec["security.py<br/>scrypt hashing"]
  end

  DB[("SQLite<br/>flightgo.db")]
  Agent["UnderCover agent<br/>agent/undercover.py"]
  Serp["SerpAPI<br/>Google Flights"]
  OR["OpenRouter<br/>openrouter/free"]

  Public -->|"fetch /api/*"| Proxy
  Admin -->|"fetch /api/*"| Proxy
  Proxy --> Router
  Router --> Auth
  Router --> Data
  Data --> DB
  Router --> Sec
  Router -->|"httpx, SERPAPI_API_KEY"| Serp
  Agent -->|"httpx + bearer token"| Router
  Agent -->|"chat completions"| OR
```

In development the dashboard is served by Vite on `:5173` and proxies `/api` to `:8000` (see `dashboard/vite.config.ts`). In a production build the same origin should serve the built dashboard and the API, so the proxy and the CORS exception disappear.

### Trust boundaries

```mermaid
flowchart TB
  subgraph U["Untrusted: browser"]
    UI["React UI<br/>holds bearer token in localStorage"]
  end

  subgraph T["Trust boundary: HTTP + authorization"]
    JWT["Bearer token check<br/>sessions table + expiry"]
  end

  subgraph S["Trusted: server process"]
    API["FastAPI handlers<br/>validation + role checks"]
    LIB["provider.py<br/>server-side API key"]
  end

  subgraph D["Trusted: data at rest"]
    SQL[("SQLite<br/>users, sessions, bookings, audit")]
  end

  subgraph X["Third parties"]
    G["SerpAPI"]
    L["OpenRouter"]
  end

  UI -->|"HTTPS (to add)"| JWT
  JWT --> API
  API --> SQL
  API --> LIB
  LIB -->|"HTTPS"| G
  U -->|"agent chat"| L
```

---

## 3. Technology used

### 3.1 Backend

| Item | Choice | Used for |
|---|---|---|
| Language | Python 3.12 (`requires-python = ">=3.12,<3.13"`) | All server code |
| Framework | FastAPI | Routing, dependencies, OpenAPI docs at `/docs` |
| Server | Uvicorn | ASGI runner (`npm run dev`, e2e) |
| Models / validation | Pydantic v2 (`BaseModel`, `Field`, `Literal`) | Request and response contracts |
| Database | SQLite via the stdlib `sqlite3` module | One file, `flightgo.db`, created on startup |
| HTTP client | httpx | Calls SerpAPI asynchronously |
| Config | python-dotenv | Reads `.env` at import time |
| Password hashing | `hashlib.scrypt` | Salted, memory-hard hashes |
| Tokens | `secrets.token_urlsafe(32)` | Opaque 256-bit session tokens |

All API operations carry an `operation_id`, a one-line docstring and no optional inputs — a project standard enforced by a test (`tests/test_backend.py::test_every_operation_has_an_id_and_docstring`).

### 3.2 Agent

| Item | Choice | Used for |
|---|---|---|
| Orchestration | LangChain `create_agent` (v1) | Tool-calling agent loop |
| Memory | LangGraph `InMemorySaver` | Per-`thread_id` conversation history |
| Model access | `langchain_openai.ChatOpenAI` pointed at OpenRouter | `model="openrouter/free"` |
| Tools | `langchain_core.tools.tool` | 5 functions over the backend API |
| HTTP | httpx `Client` | Calls `http://localhost:8000` |

The agent has **no database access**. It can only do what the API allows, using the customer's own bearer token.

### 3.3 Dashboard

| Item | Choice | Used for |
|---|---|---|
| UI | React 19 | Component tree, state |
| Build/dev | Vite 7 | Dev server, `/api` proxy, production bundle |
| Language | TypeScript 5.8, `strict` | All `src/*.ts(x)`; no `any` |
| Styling | Plain CSS (`index.css`, `App.css`) | Black-and-gold theme per `BRAND.md` |
| i18n | Hand-written dictionaries (`i18n.ts`) | English + Arabic, `Intl` formatting, `dir` switching |
| Test | Vitest + Testing Library + jsdom | Unit/component tests with coverage |

### 3.4 Data and integrations

| Source | What it provides | Licence / note |
|---|---|---|
| OpenFlights `airports.dat` | 6,033 airports with IATA codes → `backend/data/airports.json` | ODbL 1.0 |
| SerpAPI Google Flights | Live offers (optional) | Key `SERPAPI_API_KEY`; falls back to samples |
| Local samples | 10 hard-coded offers for a few routes | Demo only |
| OpenRouter | The agent's model | Key `OPENROUTER_API_KEY` |

### 3.5 Quality tooling

- **Python**: `uv` for env/deps, `ruff` (lint + format, line length 100), `pyright` in `strict`, `pytest` with branch coverage and an 80% floor.
- **TypeScript**: ESLint 9 + typescript-eslint, Prettier, `tsc --noEmit`, Vitest with 80% thresholds.
- **End to end**: Playwright (Python bindings) with real backend and Vite processes.
- **Runner**: `npm run check` executes all nine steps in sequence.

---

## 4. Security

### 4.1 Authentication

- **Registration** (`POST /api/users`): email is lowercased and unique; password must be at least 8 characters; the role is never accepted from the client, so every public registration becomes a `customer`.
- **Password storage** (`backend/security.py`): a fresh 16-byte salt per password, `scrypt(n=2**14, r=8, p=1)`, stored as `salt$digest`, compared with `hmac.compare_digest` (constant time). No plaintext or reversible storage.
- **Login** (`POST /api/login`): a single generic `401 Invalid email or password` avoids confirming which emails exist. Disabled accounts are refused with `403`.
- **Sessions**: `secrets.token_urlsafe(32)` (256 bits) stored in the `sessions` table with a 30-day `expires_at`. Every protected request checks `expires_at > now`. Logout deletes the row; disabling an account deletes all of its sessions.
- **Bearer transport**: FastAPI `HTTPBearer(auto_error=False)` → `current_token` → `current_user`.

```mermaid
flowchart TD
  R["Request with Authorization: Bearer ..."] --> B{"Header present?"}
  B -- no --> E401["401 Not signed in"]
  B -- yes --> S{"Session row exists<br/>and not expired?"}
  S -- no --> E401b["401 Invalid or expired session"]
  S -- yes --> U{"Account active?"}
  U -- no --> E403["403 Account disabled"]
  U -- yes --> Role{"Route guard"}
  Role -- customer --> OK1["Customer routes"]
  Role -- support --> OK2["Staff read-only routes"]
  Role -- admin / super_admin --> OK3["Admin routes"]
  Role -- insufficient --> E403b["403 Staff/Administrator access required"]
```

### 4.2 Authorization

Four roles: `customer`, `support`, `admin`, `super_admin` (`backend/models.py`).

| Guard | Allowed roles | Protects |
|---|---|---|
| `current_user` | any signed-in, active user | `/api/me`, bookings, own account |
| `require_staff` | support, admin, super_admin | admin overview, user/booking search, admin booking detail |
| `require_admin` | admin, super_admin | role/status changes, audit log, announcement |

Additional rules in `update_admin_user`:

- You cannot change your own role or deactivate yourself (`422`).
- An `admin` cannot modify another administrator or grant administrator access — only `super_admin` can.
- The `super_admin` is only created/promoted from `FLIGHTGO_ADMIN_EMAIL` / `FLIGHTGO_ADMIN_PASSWORD` on startup. There is no public path to staff roles.

**Object-level authorization** is enforced in SQL, not just in the UI: bookings are filtered by `user_id` (`WHERE booking_reference = ? AND user_id = ?`), and `GET /api/users/{id}` allows self or staff only.

The admin UI mirrors these rules (`isStaff`, `isAdmin`, `canEdit` in `AdminUsers.tsx`) but the server is the authority.

### 4.3 Data handling

- **Injection**: every SQL statement uses `?` parameters, including search patterns. No user text is concatenated into SQL. (Minor: `LIKE` wildcards in the search term are not escaped, which only widens matches.)
- **XSS**: React escapes all rendered values; the admin announcement is rendered as text, never `dangerouslySetInnerHTML`. No inline HTML injection point exists.
- **Secrets**: `.env` holds the four secrets and is gitignored; the SerpAPI key is read only in `provider.py` on the server and is never sent to the browser. The agent's OpenRouter key stays in the Python process.
- **Data minimisation**: no card data (payments are out of scope), no provider booking call, no passport data. Stored PII is name, email, and passenger names.
- **Honesty control**: every booking carries `notice = "Virtual booking for demonstration. Not valid for air travel."`, and the UI footer/confirmation repeats it. This satisfies the specification's "do not fabricate" requirement at the product level.
- **Audit trail**: `audit_events` records `staff.login`, `user.update` (with role/active detail) and `content.update`, including actor email; the log is readable only by admins.
- **CORS**: restricted to `http://localhost:5173` and `http://127.0.0.1:5173` for development.

### 4.4 Security gaps (not yet implemented)

These are real gaps against `docs/SPEC.md` §7 ("rate limiting, secure headers, secret management") and should be treated as the hardening backlog.

| Priority | Gap | Impact | Suggested fix |
|---|---|---|---|
| High | No rate limiting or lockout on `/api/login` / `/api/users` | Credential stuffing, brute force, spam accounts | Per-IP + per-email limiter, backoff, CAPTCHA |
| High | No HTTPS/TLS or security headers (CSP, HSTS, `X-Content-Type-Options`, `X-Frame-Options`/`frame-ancestors`) | Downgrade, clickjacking, MIME sniffing | Terminate TLS; add a headers middleware; CSP for the built bundle |
| High | Tokens live in `localStorage` and are stored **plaintext** in `sessions` | Any XSS or DB read yields a 30-day session | httpOnly/Secure cookie or BFF; store only a token hash |
| Medium | Booking snapshot is trusted from the client (price, airline, times, stops) | A caller can set an arbitrary total; data integrity, not authz | Recompute from the offer or store offers server-side and validate the id |
| Medium | Agent handles the customer's email and password in tool calls sent to a third-party LLM | Credential exposure in prompts/logs; prompt injection can steer tools | Dedicated login handoff, redaction, scoped short-lived tokens |
| Medium | No password reset, email verification, password change, or MFA | Locked-out users; no account recovery | Add reset flow with single-use tokens; optional TOTP |
| Medium | Partial audit coverage (no booking create, logout, failed login) | Weaker forensics | Broaden `record_audit` |
| Medium | No schema migrations; ad-hoc `ALTER TABLE` for `role` | Risky upgrades, no rollback | Add Alembic or versioned SQL migrations |
| Low | `GET /api/airports` returns all 6,033 rows | Payload size | Paginate or require a query |
| Low | No request-size limits, structured logs, or error tracking | Abuse and weak observability | Body limits, JSON logs, Sentry-style tracker |
| Low | No PII masking in admin views | Over-exposure to support staff | Mask email/name per role |
| Low | `.env` in the working copy contains live keys | Accidental leakage if shared | Rotate keys; keep secrets out of sync tools |
| Low | `flightgo.db` sits at the repo root | Local data loss / accidental sharing (gitignored) | Move to a data dir, back up, encrypt at rest |

---

## 5. Folder and file reference

### 5.1 Repository tree

```
Flight/
├── .env                     # local secrets (gitignored)
├── .gitignore
├── AGENTS.md                # instructions for the coding agent
├── README.md
├── package.json             # npm workspaces + dev/check scripts
├── pyproject.toml           # Python deps + ruff/pyright/pytest config
├── flightgo.db              # dev database created at runtime
├── agent/                   # UnderCover assistant
├── backend/                 # FastAPI + SQLite
├── dashboard/               # React + Vite + TypeScript
├── e2e/                     # Playwright tests
├── tests/                   # Python unit tests
├── scripts/                 # dev and check runners
├── tools/                   # project map generator
├── docs/                    # spec, standards, plan, status, this report
├── classes_flightgo.mmd     # stray diagram export (not used by the build)
├── packages_flightgo.mmd    # stray diagram export (not used by the build)
└── math.html                # unrelated note (not part of the product)
```

### 5.2 Root files

| File | Purpose |
|---|---|
| `README.md` | Setup, run, booking/admin/agent usage, API auth examples, data provenance. |
| `package.json` | Declares the `dashboard` workspace and the two scripts: `dev` and `check`. |
| `package-lock.json` | npm lockfile for the dashboard toolchain. |
| `pyproject.toml` | Project metadata, runtime/dev dependencies, ruff rules, pyright `strict` over `backend`, `agent`, `tests`, `e2e`, pytest coverage settings. |
| `uv.lock` | Locked Python dependency graph. |
| `.env` | `OPENROUTER_API_KEY`, `SERPAPI_API_KEY`, `FLIGHTGO_ADMIN_EMAIL`, `FLIGHTGO_ADMIN_PASSWORD`. Gitignored. |
| `.gitignore` | Excludes `.venv/`, `node_modules/`, `__pycache__/`, `.env`, `*.db`, `dist/`, coverage and test results. |
| `AGENTS.md` | Working agreement: read `docs/` first, plan/implement per `PROCESS.md`, Windows/bash. |
| `flightgo.db` | Live SQLite file produced when the backend starts. Delete it to reset. |
| `classes_flightgo.mmd`, `packages_flightgo.mmd`, `math.html` | Leftovers outside the build; safe to remove if not wanted. |

### 5.3 `backend/` — FastAPI and SQLite

| File | Contents |
|---|---|
| `__init__.py` | Marks the Python package. |
| `main.py` | `lifespan` runs `init_db()` on startup; creates `app` (`title`, `version`); adds `CORSMiddleware` for the two dev origins; mounts `router` at `/api`. |
| `api.py` | The whole HTTP surface. Router, auth dependencies, row→model mappers, audit helper, offer builders, and 22 endpoints. |
| `models.py` | `Role` literal and role tuples, plus every Pydantic request/response model. |
| `db.py` | Database path, schema DDL, airport JSON loader, sample offers, connection manager, startup seeding. |
| `security.py` | `hash_password`, `verify_password` (scrypt + constant-time compare). |
| `provider.py` | Async SerpAPI client: configuration check, duration normalising, itinerary→offer mapping, search with error handling. |
| `data/airports.json` | 6,033 `{iata_code, name, city, country}` records used for autocomplete. |
| `data/README.md` | Provenance and ODbL 1.0 attribution for the airport data. |

#### `backend/api.py` — functions and route handlers

| Function | Role |
|---|---|
| `current_token(credentials)` | Validates the bearer header against `sessions` + expiry; raises `401`. |
| `current_user(token)` | Loads the session's user; rejects disabled accounts with `403`. |
| `require_staff(user)` | Dependency allowing `support`, `admin`, `super_admin`. |
| `require_admin(user)` | Dependency allowing `admin`, `super_admin`. |
| `to_airport(row)` | Row → `Airport`. |
| `to_user(row)` | Row → `User` (casts `is_active` to bool). |
| `to_booking(conn, row)` | Row → `Booking`, attaching passengers. |
| `to_admin_user(row)` | `User` + `booking_count` + rounded `total_spend`. |
| `to_admin_booking(conn, row)` | `Booking` + `customer_email`. |
| `record_audit(conn, actor, action, target, detail)` | Inserts an audit row. |
| `_airport_for(code, name)` | Looks up an airport, returning a placeholder if unknown. |
| `_offer_id(airline, departure, price, stops)` | Stable 16-hex id (SHA-1 prefix) for an offer. |
| `_flight_offer(raw, origin, destination)` | Maps a provider dict to `FlightOffer`. |
| `_sample_flight_offers(origin, destination, day)` | Builds fallback offers with datetimes on the chosen day. |
| `health_check()` | `GET /health` → `{status: "healthy"}`. |
| `get_agent_instructions()` | Serves the agent system prompt. |
| `create_user(user)` | Registers a customer; `409` on duplicate email. |
| `get_user(user_id, user)` | Self or staff only. |
| `login(credentials)` | Verifies password, creates a session, audits staff logins. |
| `logout(token)` | Deletes the session row. |
| `get_me(user)` | Returns the signed-in user. |
| `list_airports()` | All airports, ordered by name. |
| `search_airports(query)` | Name/city/code search, 10 results, exact code/city ranked first. |
| `search_flights(origin, destination, departure_date)` | Rejects past dates and same airports; uses SerpAPI or samples. |
| `create_booking(booking, user)` | Validates, inserts booking + passengers, computes total and `FG-XXXXXXXX`, status `confirmed`. |
| `list_bookings(user)` | The caller's bookings, newest first. |
| `get_booking(booking_reference, user)` | The caller's booking only (`404` otherwise). |
| `get_content()` | Announcement text. |
| `get_admin_overview(staff)` | Counts users, active users, staff, bookings, revenue, statuses. |
| `list_admin_users(query, staff)` | Search up to 100 accounts with booking count/spend. |
| `get_admin_user(user_id, staff)` | One account with activity. |
| `update_admin_user(user_id, update, actor)` | Role/active change with self- and admin-guard rules; ends sessions on disable; audits. |
| `list_admin_bookings(query, staff)` | Search all bookings with customer email. |
| `get_admin_booking(booking_reference, staff)` | Any booking by reference. |
| `list_audit_events(admin)` | Latest 100 audit rows. |
| `update_content(block, admin)` | Replaces the announcement and audits it. |

#### `backend/db.py` — functions

| Function | Role |
|---|---|
| `db_path()` | Returns `FLIGHTGO_DB` if set, else the repo-root `flightgo.db`. |
| `get_db()` | Context manager: opens SQLite, `Row` factory, enables foreign keys, commits, closes. |
| `init_db()` | Executes schema, adds the `role` column to old DBs, seeds airports and announcement, seeds the admin. |
| `_add_role_column(conn)` | In-place migration for pre-role databases. |
| `seed_admin(conn)` | Creates or promotes the super admin from environment variables. |
| `sample_offers(origin, destination)` | Filters `SAMPLE_FLIGHTS` into `(airline, time, duration, price, stops)` tuples. |

`SCHEMA` defines 7 tables: `users`, `sessions`, `airports`, `bookings`, `passengers`, `audit_events`, `site_content`. Foreign keys: `sessions.user_id → users.id` (cascade), `bookings.user_id → users.id`, `passengers.booking_id → bookings.id` (cascade).

#### `backend/provider.py` — functions

| Function | Role |
|---|---|
| `provider_configured()` | True when `SERPAPI_API_KEY` is set. |
| `_minutes(duration)` | Normalises ints and strings like `"7 hr 45 min"` to minutes. |
| `_offer(itinerary, currency, passengers)` | Converts a Google Flights itinerary into the internal offer dict; raises on missing legs/price. |
| `search(origin, destination, departure_date, currency, passengers)` | Calls SerpAPI, raises `ProviderError` on any failure, skips unusable itineraries. |

### 5.4 `agent/` — UnderCover

| File | Contents |
|---|---|
| `__init__.py` | Re-exports `run` as the single entry point. |
| `undercover.py` | HTTP client, memory, five tools, model factory, agent builder, `run`. |

| Symbol | Role |
|---|---|
| `_get(path, **params)` | GET + `raise_for_status` + JSON. |
| `_auth(token)` | Bearer header helper. |
| `login(email, password)` | Tool: signs in, returns token + user. |
| `search_airports(query)` | Tool: airport lookup. |
| `search_flights(origin, destination, departure_date)` | Tool: flight search. |
| `list_user_bookings(token)` | Tool: the customer's bookings. |
| `create_booking(...)` | Tool: creates a virtual booking with the full offer snapshot. |
| `TOOLS` | The five tools passed to the agent. |
| `default_model()` | `ChatOpenAI(model="openrouter/free", base_url=...openrouter.ai/api/v1)`. |
| `build_agent(model)` | Fetches instructions from `/api/agent/instructions`, appends today's date, calls `create_agent` with `InMemorySaver`. |
| `run(message, thread_id, model)` | Invokes the agent in a thread and returns the last message's text. |

### 5.5 `dashboard/` — React app

| File | Contents |
|---|---|
| `index.html` | Root document with `#root` and the module entry. |
| `vite.config.ts` | React plugin, `/api` proxy (`BACKEND_URL` or `:8000`), Vitest jsdom + coverage thresholds. |
| `tsconfig.json` | Strict TypeScript. |
| `eslint.config.js` | ESLint 9 flat config with React hooks rules. |
| `package.json` | Vite/TS/Vitest scripts and dev dependencies. |
| `src/main.tsx` | Chooses `AdminApp` when the path is `/admin`, otherwise `App`, inside `StrictMode`. |
| `src/main.test.tsx` | Verifies the route switch. |
| `src/api.ts` | Types and every fetch wrapper. |
| `src/i18n.ts` | `en` and `ar` dictionaries, `Lang`, `Messages`, `messages`. |
| `src/App.tsx` | Public app state machine and layout. |
| `src/App.test.tsx` | Search, auth, booking, history, error states. |
| `src/App.css`, `src/index.css` | Black-and-gold styling, layout, RTL-friendly rules. |
| `src/AirportPicker.tsx` | Debounced, keyboard-accessible combobox. |
| `src/AuthPanel.tsx` | Combined sign-in/register panel. |
| `src/FlightCard.tsx` | One result card with localised time, price, stops. |
| `src/BookingForm.tsx` | Passenger form and booking submit. |
| `src/Confirmation.tsx` | Reference, itinerary, virtual notice. |
| `src/BookingsList.tsx` | Booking history with loading/empty/error. |
| `src/AdminApp.tsx` | Staff shell: token restore, sign-in, tabs, header. |
| `src/AdminSignIn.tsx` | Staff login; rejects non-staff roles. |
| `src/AdminOverview.tsx` | Metrics and bookings-by-status. |
| `src/AdminUsers.tsx` | User search, role/status changes with guards. |
| `src/AdminBookings.tsx` | Booking search table. |
| `src/AdminContent.tsx` | Announcement editor. |
| `src/AdminAudit.tsx` | Audit log table. |
| `src/AdminApp.test.tsx` | Admin flows and permission cases. |
| `src/setupTests.ts` | Testing Library / jest-dom setup. |

#### Front-end functions

- `api.ts`: `isStaff`, `isAdmin`; private `request`, `json`, `authorized`, `queryParam`; `searchAirports`, `searchFlights`, `register`, `login`, `fetchMe`, `logout`, `fetchBookings`, `createBooking`, `fetchContent`, `fetchOverview`, `fetchAdminUsers`, `updateAdminUser`, `fetchAdminBookings`, `fetchAuditEvents`, `saveContent`; `ApiError`.
- `App.tsx`: `goToSearch`, `openAuth`, `onAuthenticated` (persists `flightgo.token`), `signOut`, `openBookings`, `startBooking`, `onBooked`, `onSubmit`; sorters for price/duration/departure; effects for language direction, session restore, announcement.
- `AirportPicker.tsx`: debounced `searchAirports` effect, `choose`, `onKeyDown` (arrows/enter/escape).
- `BookingForm.tsx`: `update`, `onSubmit` (trims names, sends the offer snapshot, shows errors).
- `AuthPanel.tsx`: `onSubmit` — register then log in, maps `409`/`401` to messages.
- `AdminApp.tsx`: `tabLabel`, `AdminHeader`; staff token in `flightgo.admin.token`; tabs gated by `isAdmin`.
- `AdminUsers.tsx`: `load`, `search`, `change`; `canEdit` from role.
- `AdminBookings.tsx`: `load`, `search`.
- `AdminContent.tsx`: `onSubmit`.
- `AdminSignIn.tsx`: `onSubmit` with staff check then `logout` on failure.

### 5.6 `tests/` — Python unit tests

| File | Covers |
|---|---|
| `conftest.py` | `no_real_provider` (removes the SerpAPI key) and `client` (temp DB + seeded admin via `TestClient`). |
| `helpers.py` | `ADMIN_*`, `DAY`, an itinerary/response fixture, `fake_client` (records query params), `run_search`. |
| `test_backend.py` | Health, instructions, registration/privacy, ownership, duplicates, validation, login/me/logout, disabled login, airports, search fallback/per-passenger pricing/empty/validation, booking auth/lifecycle/ownership/validation, operation-id and docstring standard (20 tests). |
| `test_admin.py` | Seeded super admin, customer denial, overview counts, user listing, staff grants + audit, self-change block, admin-vs-admin rules, disable ends sessions, booking search/detail, announcement (10 tests). |
| `test_provider.py` | Configuration, missing key, itinerary parsing, request params, string durations, summed legs, skip without price, empty/error/HTTP failures (10 tests). |
| `test_agent.py` | Stub model, reply, flight search through the backend, sign-in, book + list, airport tool + thread memory, tool registration, OpenRouter default (7 tests). |

### 5.7 `e2e/` — Playwright browser and API journeys

| File | Contents |
|---|---|
| `conftest.py` | `wait_for`; `servers` fixture starts Uvicorn on `:8100` and Vite on `:5273` with a temp DB, a test admin and no SerpAPI key, then terminates both. |
| `test_flightgo.py` | `search` helper and `api` fixture; 7 tests: dashboard search, Arabic RTL, guest prompted to sign in, sign-in + book, API auth journey, admin API journey, admin UI user search. |

### 5.8 `scripts/`, `tools/`, `docs/`

| Path | Purpose |
|---|---|
| `scripts/dev.mjs` | Spawns `uvicorn --reload` and the dashboard dev server; kills both on exit (Windows `taskkill`). |
| `scripts/check.mjs` | Runs ruff check/format, pyright, pytest, dashboard lint/format/type/test, then Playwright e2e; stops on the first failure. |
| `tools/project_map.py` | Generates `docs/PROJECT_MAP.md` from the OpenAPI schema and, when found in `backend/data`, an SQLite ER diagram. Note: the live DB is at the repo root, so the ER section currently reports "No .db file found". |
| `docs/SPEC.md` | Customer requirements. |
| `docs/TECH_STACK.md` | Chosen technologies (short form). |
| `docs/CODE_STANDARDS.md` | Style rules (simple, concise, `uv run`, strict TS). |
| `docs/PROCESS.md` | Planning/implementation workflow and check gates. |
| `docs/BRAND.md` | Visual identity and bilingual rules. |
| `docs/STATUS.md` | What is built, how to run it, known notes. |
| `docs/PLAN.md` | Phase plan with checkboxes. |
| `docs/PROJECT_MAP.md` | Generated API table and ER diagram. |
| `docs/SERPAPI_INTEGRATION.md` | Provider integration notes. |
| `docs/diagrams.md` | Generated class/module diagrams. |

---

## 6. How the parts connect

### 6.1 Module dependency graph

```mermaid
flowchart TB
  subgraph Root["Repository root"]
    Pkg["package.json<br/>dev + check"]
  end

  subgraph BE["backend/"]
    Main["main.py"]
    Api["api.py"]
    Mod["models.py"]
    Db["db.py"]
    Secu["security.py"]
    Prov["provider.py"]
    Air["data/airports.json"]
  end

  subgraph AG["agent/"]
    Init["__init__.py"]
    UC["undercover.py"]
  end

  subgraph DB["dashboard/"]
    Entry["main.tsx"]
    App["App.tsx"]
    Adm["AdminApp.tsx"]
    Wrap["api.ts"]
    I18["i18n.ts"]
    Comp["Feature components<br/>AirportPicker, AuthPanel,<br/>FlightCard, BookingForm,<br/>Confirmation, BookingsList"]
    AComp["Admin components<br/>Overview, Users, Bookings,<br/>Content, Audit, SignIn"]
  end

  subgraph QA["tests/ + e2e/"]
    UT["pytest unit tests"]
    PW["Playwright tests"]
  end

  Main --> Api
  Api --> Mod
  Api --> Db
  Api --> Secu
  Api --> Prov
  Db --> Air
  Db --> Secu
  Init --> UC
  UC -->|"HTTP /api"| Api
  Entry --> App
  Entry --> Adm
  App --> Comp
  App --> Wrap
  App --> I18
  Adm --> AComp
  Adm --> Wrap
  AComp --> Wrap
  Comp --> Wrap
  Wrap -->|"/api via proxy"| Api
  UT --> Api
  UT --> UC
  UT --> Prov
  PW --> App
  PW --> Adm
  PW --> Api
```

### 6.2 Search and booking sequence

```mermaid
sequenceDiagram
  autonumber
  actor C as Customer
  participant UI as React App
  participant API as FastAPI
  participant DB as SQLite
  participant P as SerpAPI (optional)

  C->>UI: Enter route, date, passengers
  UI->>API: GET /api/airports/search?query=...
  API->>DB: SELECT airports LIKE ...
  DB-->>API: matching airports
  API-->>UI: Airport[]
  C->>UI: Submit search
  UI->>API: GET /api/flights?origin=JFK&destination=LHR&departure_date=...
  alt SERPAPI_API_KEY set
    API->>P: google_flights search
    P-->>API: itineraries
  else no key or provider failure
    API->>DB: sample offers for the route
  end
  API-->>UI: FlightOffer[] (price per passenger)
  C->>UI: Select a flight
  alt not signed in
    UI->>API: POST /api/login
    API->>DB: read user, verify scrypt hash
    API->>DB: INSERT session (30 days)
    API-->>UI: token + user
    UI->>UI: store token in localStorage
  end
  C->>UI: Enter passenger names
  UI->>API: POST /api/bookings (Bearer token, offer snapshot)
  API->>API: validate dates, route, 1-9 passengers
  API->>DB: INSERT booking (FG-XXXXXXXX, confirmed)
  API->>DB: INSERT passengers
  API-->>UI: Booking (with virtual notice)
  UI-->>C: Confirmation with reference
```

### 6.3 Agent request flow

```mermaid
sequenceDiagram
  autonumber
  actor C as Customer
  participant A as run(message, thread_id)
  participant L as LangChain agent
  participant T as Tools
  participant API as FastAPI

  C->>A: question
  A->>API: GET /api/agent/instructions
  A->>L: create_agent(model, TOOLS, instructions)
  L->>T: choose tool
  T->>API: GET/POST with bearer token
  API-->>T: JSON
  T-->>L: tool result
  L-->>A: final message
  A-->>C: reply
```

### 6.4 Data model

```mermaid
erDiagram
  users ||--o{ sessions : "user_id"
  users ||--o{ bookings : "user_id"
  bookings ||--o{ passengers : "booking_id"

  users {
    int id PK
    string email UK
    string password_hash
    string first_name
    string last_name
    int is_active
    string role
    string created_at
  }
  sessions {
    string token PK
    int user_id FK
    string expires_at
  }
  airports {
    int id PK
    string iata_code UK
    string name
    string city
    string country
  }
  bookings {
    int id PK
    int user_id FK
    string booking_reference UK
    string provider
    string flight_offer_id
    string airline
    string origin
    string destination
    string departure_datetime
    string arrival_datetime
    int duration_minutes
    int stops
    string travel_date
    int passenger_count
    float total_price
    string currency
    string status
    string created_at
  }
  passengers {
    int id PK
    int booking_id FK
    string first_name
    string last_name
  }
  audit_events {
    int id PK
    string actor_email
    string action
    string target
    string detail
    string created_at
  }
  site_content {
    string key PK
    string body
    string updated_at
  }
```

`airports`, `audit_events` and `site_content` are intentionally independent: airports are reference data, audit rows are immutable history without a user FK (so deleted users keep their trail), and `site_content` is a key/value store for the announcement.

### 6.5 Who calls whom

| Caller | Callee | Mechanism | Auth |
|---|---|---|---|
| Public dashboard | Backend | `fetch` `/api/*` via Vite proxy | Public routes; bearer for account/booking |
| Admin dashboard | Backend | `fetch` `/api/admin/*` | Bearer + staff/admin guard |
| UnderCover agent | Backend | httpx | Bearer token obtained by the `login` tool |
| Backend | SerpAPI | httpx GET, 20 s timeout | `SERPAPI_API_KEY` (server only) |
| Backend | SQLite | `sqlite3` | Local file |
| Agent | OpenRouter | LangChain `ChatOpenAI` | `OPENROUTER_API_KEY` |
| Tests | Backend | `TestClient` / Playwright | Seeded admin or registered customer |
| `check.mjs` | All tools | `spawnSync` | n/a |

---

## 7. API map

All routes are under `/api`. "Auth" means a valid bearer session is required; "Role" is the minimum guard.

| Method | Path | `operation_id` | Auth | Role |
|---|---|---|---|---|
| GET | `/health` | `health_check` | no | – |
| GET | `/agent/instructions` | `get_agent_instructions` | no | – |
| POST | `/users` | `create_user` | no | – |
| GET | `/users/{user_id}` | `get_user` | yes | self or staff |
| POST | `/login` | `login` | no | – |
| POST | `/logout` | `logout` | yes | any |
| GET | `/me` | `get_me` | yes | any |
| GET | `/airports` | `list_airports` | no | – |
| GET | `/airports/search` | `search_airports` | no | – |
| GET | `/flights` | `search_flights` | no | – |
| POST | `/bookings` | `create_booking` | yes | any |
| GET | `/bookings` | `list_bookings` | yes | any |
| GET | `/bookings/{booking_reference}` | `get_booking` | yes | owner |
| GET | `/content` | `get_content` | no | – |
| GET | `/admin/overview` | `get_admin_overview` | yes | staff |
| GET | `/admin/users` | `list_admin_users` | yes | staff |
| GET | `/admin/users/{user_id}` | `get_admin_user` | yes | staff |
| PATCH | `/admin/users/{user_id}` | `update_admin_user` | yes | admin |
| GET | `/admin/bookings` | `list_admin_bookings` | yes | staff |
| GET | `/admin/bookings/{booking_reference}` | `get_admin_booking` | yes | staff |
| GET | `/admin/audit` | `list_audit_events` | yes | admin |
| PUT | `/admin/content` | `update_content` | yes | admin |

FastAPI serves the machine-readable contract at `/openapi.json` and interactive docs at `/docs`.

---

## 8. Verification and quality gates

`npm run check` runs, in order:

1. `uv run ruff check .`
2. `uv run ruff format --check .`
3. `uv run pyright` (strict)
4. `uv run pytest` (unit, branch coverage, ≥ 80%)
5. `npm run lint -w dashboard`
6. `npm run format:check -w dashboard`
7. `npm run typecheck -w dashboard` (`tsc --noEmit`)
8. `npm run test -w dashboard` (Vitest, ≥ 80% lines/functions/branches/statements)
9. `uv run pytest e2e -o addopts=""` (Playwright)

`docs/STATUS.md` records the current state: all checks pass, with 95% backend/agent coverage and 93% dashboard coverage.

To run locally:

```bash
uv sync
npm install
uv run playwright install chromium
npm run dev        # backend :8000, dashboard :5173
```

Tests never call a model (the agent suite uses a stub), and unit tests force the sample-flight path by removing `SERPAPI_API_KEY`.

---

## 9. Known limitations and next steps

**Not built yet** (from `docs/STATUS.md`): booking cancel/delete, password reset and email verification, hero photography, a logo mark, and a git repository with a pre-commit hook.

**Operational notes**

- No versioned migrations; new tables are created on startup and `users.role` is added in place. Delete `flightgo.db` to reset.
- Changing `FLIGHTGO_ADMIN_EMAIL`/`FLIGHTGO_ADMIN_PASSWORD` promotes/creates the account but does not change an existing password.
- `SERPAPI_API_KEY` toggles live search; without it the demo serves the 10 sample offers.
- `tools/project_map.py` looks for the database in `backend/data/`, while the app writes `flightgo.db` at the repo root; align the two if the generated ER diagram matters.

**Recommended hardening order**

1. Rate limiting and lockout on auth routes, plus body-size limits.
2. TLS and a security-headers middleware with a CSP for the built bundle.
3. Move session tokens out of `localStorage` (httpOnly cookie or BFF) and store only hashes in `sessions`.
4. Validate booking offers server-side instead of trusting the client snapshot.
5. Password reset/change and optional MFA.
6. Broaden auditing (booking create, logout, failed login) and add PII masking for support.
7. Introduce migrations, backups, and encrypted storage for SQLite.
8. Reduce agent exposure: avoid passing raw passwords to the LLM, redact logs, scope tokens.

Until those are done, the project is suitable as a demonstration environment, not for public production traffic or real customer data.
