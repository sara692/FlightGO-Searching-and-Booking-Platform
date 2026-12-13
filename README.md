# FlightGO: How It Was Built

FlightGO is a bilingual (English and Arabic) flight search and **virtual** booking website. A visitor fills a short form (origin, destination, date, passengers), sees flight offers from SerpAPI (Google Flights), signs in, and books. The booking is saved in the project's own SQLite database and is clearly marked as a demonstration, never sent to an airline.

The project has three parts that share one backend:

| Part                  | What it is                                                              |
| --------------------- | ----------------------------------------------------------------------- |
| Public site           | Search, results, sign-in and registration, booking, booking history     |
| Admin site (`/admin`) | Metrics, users and roles, bookings, site announcement, audit log        |
| UnderCover agent      | A LangChain tool-calling assistant over the same API (OpenRouter model) |

This README tells the story of **how it was built with AI coding models**, what went wrong, how it was reviewed, and what was done to harden it.

## Screenshots

Put the images in `docs/screenshots/` using the file names shown below. A broken image link here means the file is missing or misnamed.

### 1. Search results in English

<img width="1862" height="910" alt="c1" src="https://github.com/user-attachments/assets/110fe911-bc58-44ef-afcc-dbc49238b672" />

The visitor enters origin, destination, date and passengers. Offers appear as cards showing the airline, departure and arrival times, duration, number of stops and the price per passenger, with sorting by price, duration or departure time. The `source` of each offer is `serpapi` for live Google Flights data or `sample` for the built-in demo data.

### 2. Search results in Arabic

<img width="1879" height="915" alt="c2" src="https://github.com/user-attachments/assets/631ab2c8-61fe-4d9d-a7c0-6665437b22ce" />

The same search after switching the language to Arabic. The whole page flips to right-to-left, labels are translated, and dates, times and prices are formatted for Arabic with `Intl`. It shows that the interface is bilingual and not only a translated header.

### 3. Booking

<img width="1867" height="891" alt="c3" src="https://github.com/user-attachments/assets/a154de64-42c3-41db-a7e3-23769b80f88e" />

After choosing an offer, a signed-out visitor is asked to sign in or register. The signed-in user enters the passenger names and confirms. The confirmation shows the booking reference (`FG-XXXXXXXX`), the itinerary, the total price, and the notice that this is a **virtual booking, not valid for air travel**. The booking then appears in the user's booking history.

### 4. Admin site

<img width="1898" height="884" alt="c4" src="https://github.com/user-attachments/assets/285d3017-2dd7-4745-830d-c17e657d311f" />

The staff area at `/admin`, available to support, admin and super admin roles only. It shows the overview metrics (users, active users, bookings, revenue, bookings by status), with tabs for user search and role changes, booking search, the site announcement, and the audit log. Support staff can read, and only administrators can change roles, edit the announcement or see the audit log.

## 1. The architecture in one picture

```mermaid
flowchart LR
  Browser["React dashboard<br/>(public + admin)"] -->|"/api via Vite proxy"| API["FastAPI backend"]
  Agent["UnderCover agent<br/>(LangChain)"] -->|"HTTP + bearer token"| API
  API --> DB[("SQLite")]
  API -->|"httpx"| Serp["SerpAPI<br/>Google Flights"]
  Agent -->|"chat completions"| OR["OpenRouter"]
```

Rule: **one source of truth.** The dashboard and the agent reach data only through the backend API. Only the backend talks to SQLite.

| Folder       | Content                                                                                                                                       |
| ------------ | --------------------------------------------------------------------------------------------------------------------------------------------- |
| `backend/`   | FastAPI and SQLite. Every operation has an `operation_id`, a one-line docstring and no optional inputs. Bookings need a bearer session token. |
| `agent/`     | LangChain `create_agent` on OpenRouter. One entry point takes a message and a thread id.                                                      |
| `dashboard/` | React, Vite and TypeScript                                                                                                                    |
| `e2e/`       | Playwright tests                                                                                                                              |
| `tests/`     | Python unit tests                                                                                                                             |
| `docs/`      | The requirements and standards the AI model reads                                                                                             |

## 2. The build process

### Step 1: Write `AGENTS.md`

`AGENTS.md` sits at the repo root. Coding agents such as opencode read it automatically at the start of every session, so it is the place for rules that must never be forgotten. Ours says:

- who the model is working with and what the project is,
- that the Engineer is on Windows with bash in VS Code, so commands must work there,
- the folder layout (`backend/`, `agent/`, `dashboard/`, `e2e/`),
- **before planning or building anything, read each file in `docs/` in full**, in a fixed order,
- that the documents in `docs/` are the customer's requirements, and the model must plan, build and check as `docs/PROCESS.md` describes.

Keeping `AGENTS.md` short and pointing to `docs/` means the rules stay in one place and can be updated without rewriting the prompt each time.

### Step 2: Write the `docs/` files

| File                          | Purpose                                                                 |
| ----------------------------- | ----------------------------------------------------------------------- |
| `docs/SPEC.md`                | What the business needs                                                 |
| `docs/TECH_STACK.md`          | The technology choices                                                  |
| `docs/CODE_STANDARDS.md`      | How to write the code (simple and concise, `uv run`, strict TypeScript) |
| `docs/PROCESS.md`             | How to plan, build and check the work                                   |
| `docs/BRAND.md`               | The look (black and gold, bilingual rules)                              |
| `docs/STATUS.md`              | What is built so far and how to run it                                  |
| `docs/PLAN.md`                | The phase plan for the pilot, with checkboxes                           |
| `docs/SERPAPI_INTEGRATION.md` | Notes on the flight provider                                            |
| `docs/PLAN_HARNESS.md`        | The hardening and monitoring plan (see step 7)                          |

Why this works: a coding model without written requirements guesses. With requirements, a process and standards, a cheaper model can be checked against something concrete.

### Step 3: Install opencode and connect OpenRouter

opencode is an open-source terminal coding agent that can use many model providers. OpenRouter gives one API key for many models, so models can be swapped without changing tools.

```bash
# Install (check opencode's current docs if the command has changed)
npm install -g opencode-ai

# Connect OpenRouter: run the login command and choose OpenRouter,
# then paste your OpenRouter API key
opencode auth login
```

Then, from the project folder:

```bash
cd "/d/visual studio/Flight"
opencode
```

Inside opencode, choose the model with the models command (`/models`). Keep keys in `.env` or opencode's own credential store, never in committed files.

### Step 4: Build with a cheap model: Qwen3 Coder

The first build used **Qwen3 Coder**, because it is inexpensive. It produced code quickly, but the result had many errors and **missing phases** from the plan. Cheap models often skip steps or declare work finished that is not.

### Step 5: Review with a strong model: Sonnet 5.5

Claude **Sonnet 5.5** was asked to review the code. The review was good but **too expensive** to repeat on a whole project, because the model had to read a lot of code.

### Step 6: Switch to DeepSeek V4.1 Flash

The build was continued with **DeepSeek V4.1 Flash**. With the same `AGENTS.md`, docs and process, it completed the project, and the quality gates passed.

| Model               | Role                   | Result                                             |
| ------------------- | ---------------------- | -------------------------------------------------- |
| Qwen3 Coder         | First build            | Fast and cheap, but many errors and missing phases |
| Sonnet 5.5          | Review                 | High quality, too costly for a full-project review |
| DeepSeek V4.1 Flash | Rebuild and completion | Worked well at low cost                            |

**Lesson:** the documents and automated checks mattered more than the model. A strong harness around a cheap model beat an expensive review of a weak result.

### Step 7: Review the result and fix the weak points

The finished project worked, but a review found weak points (see section 4). A hardening plan, `docs/PLAN_HARNESS.md`, was written as a customer brief and given to the model to implement, one step at a time, with `npm run check` between steps:

1. Hash session tokens, so the database never holds a usable token
2. Rate limiting on login, sign-up and booking
3. A Prometheus `/metrics` endpoint
4. Prometheus and Grafana containers for dashboards

The model implemented these steps. _(Confirm each one against the checks in section 6 and record the result in `docs/STATUS.md`.)_

## 3. Quality gates

`npm run check` runs nine steps in order and stops at the first failure:

1. `ruff check`
2. `ruff format --check`
3. `pyright` (strict)
4. `pytest` (80% coverage floor)
5. dashboard lint
6. dashboard format check
7. dashboard type check
8. dashboard unit tests (Vitest, 80% thresholds)
9. Playwright end-to-end tests

`docs/STATUS.md` recorded all checks passing, with about 95% backend and agent coverage and 93% dashboard coverage, before the hardening work.

## 4. Weak points found in review

| Priority     | Weak point                                                                                                                                                                   | Status                                |
| ------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------- |
| High         | Session tokens stored in plaintext in `sessions`                                                                                                                             | Addressed by `PLAN_HARNESS.md` step 1 |
| High         | No rate limiting on `/api/login` and `/api/users`                                                                                                                            | Addressed by step 2                   |
| Medium       | No metrics or dashboards                                                                                                                                                     | Addressed by steps 3 and 4            |
| High         | Token kept in browser `localStorage`                                                                                                                                         | Open                                  |
| High         | No HTTPS or security headers                                                                                                                                                 | Open (deployment task)                |
| Medium       | Booking price and details trusted from the client                                                                                                                            | Open                                  |
| Medium       | Agent takes the user's email and password through a third-party model                                                                                                        | Open                                  |
| Medium       | Partial audit coverage (no booking create, logout, failed login)                                                                                                             | Open                                  |
| Medium       | No schema migrations                                                                                                                                                         | Open                                  |
| Low          | `GET /api/airports` returns all 6,033 rows                                                                                                                                   | Open                                  |
| Code quality | Some duplicated validation and offer-building code in `api.py`; `_airport_for` has an unused `name` parameter; `current_user` can return a 500 if the session row disappears | Open                                  |

Until the open items are done, the project is suitable as a **demonstration**, not for public production traffic or real customer data.

## 5. How the code was reviewed

The review used layers, not line-by-line reading:

1. **Run it and try to break it.** Swagger at `/docs`, sign-up, login, booking with and without a token, another user's booking reference.
2. **Automatic checks:** ruff, pyright, pytest, ESLint, `npm audit`, and `vulture` for unused code (framework-called code such as routes and Pydantic fields is a false positive).
3. **Read the structure,** then read closely the risky parts: security, bookings, database access, the provider call and the agent tools.
4. **Maps generated from the code:** `tools/project_map.py` builds an API table from `/openapi.json`, and `pyreverse` draws class and module diagrams.
5. **Load test with Locust** (section 6).

## 6. Load testing summary

Locust ran against a separate test server (own database, SerpAPI disabled so only sample flights were used), one worker, with users that register, log in, search and book.

|                                           | 10 users    | 50 users      | 100 users       |
| ----------------------------------------- | ----------- | ------------- | --------------- |
| Failures                                  | 0           | 0             | 8 (0.2%)        |
| Requests per second                       | 5           | 21            | 34              |
| Median, all requests                      | 9 ms        | 11 ms         | 16 ms           |
| 95th percentile, search and booking reads | 21 to 41 ms | 160 to 540 ms | 810 to 5,800 ms |
| Login median                              | 0.8 s       | 4.4 s         | 7.1 s           |
| Register median                           | 3 s         | 8.2 s         | 18 s            |

Reading: ordinary requests stay fast, but sign-up and login (scrypt password hashing is CPU-heavy by design) become slow when many users arrive at once, and they delay other requests. Steady-state capacity with already signed-in users still needs its own test (`-r 2 --reset-stats`). Run load tests only against the isolated test server, never the real database or real SerpAPI key.

## 7. Run it locally

```bash
uv sync
npm install
uv run playwright install chromium
npm run dev        # backend on :8000, dashboard on :5173
npm run check      # all quality gates
```

Create a `.env` (it is gitignored) with:

```
OPENROUTER_API_KEY=
SERPAPI_API_KEY=
FLIGHTGO_ADMIN_EMAIL=
FLIGHTGO_ADMIN_PASSWORD=
```

Without `SERPAPI_API_KEY`, the backend serves sample offers (the `source` field in the response is `sample`; real results show `serpapi`).

Monitoring (optional, needs Docker):

```bash
npm run monitoring:up    # Prometheus on :9090, Grafana on :3000
```

## 8. Lessons learned

1. **Write the requirements first.** `AGENTS.md` plus `docs/` made the model's work checkable.
2. **Automate the checks.** Models skip phases and claim success. Tests, type checks and linters do not.
3. **Use a strong model for review only, and give it small, scoped input** (a findings list, one folder at a time), because review cost grows with the amount of code it reads.
4. **Isolate load tests.** A separate port, a separate database and no real API keys.
5. **Environment variables beat `.env`.** Leftover `export` values in a terminal silently overrode the real settings more than once.
6. **Restart the server after deleting its database,** because tables are created only at startup.
7. **Be honest about the agent.** In this project it is a tool-calling layer over a four-field form, a learning deliverable that adds no capability beyond the form.
