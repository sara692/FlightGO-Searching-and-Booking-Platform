# Tech stack

- `backend/`: FastAPI and SQLite. Every API operation has an `operation_id`, a one-line docstring and no optional inputs. Bookings require a bearer session token.
- `agent/`: LangChain's `create_agent` on OpenRouter, with one entry point that takes a message and a thread id. It reaches airports, flights, bookings and its instructions only through the backend's API. It uses `openrouter/free`.
- `dashboard/`: React, Vite and TypeScript.
- `e2e/`: Playwright tests.

Python 3.12 with uv, all in the root `pyproject.toml`. Node 26. The OpenRouter key is `OPENROUTER_API_KEY` in `.env`. Set `SERPAPI_API_KEY` to search real Google Flights data through SerpAPI; without it search falls back to sample flights. Airport reference data comes from OpenFlights (ODbL 1.0).
