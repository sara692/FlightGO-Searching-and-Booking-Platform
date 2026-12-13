# PLAN_HARNESS: Token hashing, rate limiting, Prometheus and Grafana

## Step 1: Hash session tokens

The `sessions` table must never hold a usable token.

- In `backend/api.py` add `_hash_token(token) -> str` returning `hashlib.sha256(token.encode()).hexdigest()`.
- `login` stores the hash in `sessions.token` and still returns the raw token to the client.
- `current_token` looks up the hash of the incoming bearer token and returns the hash. `current_user` and `logout` already use that returned value only as the database key, so they keep working.
- Existing sessions stop working, so users sign in again. Note this in `docs/STATUS.md`.

Done when:

- A test shows the value stored in `sessions.token` differs from the returned token and is 64 hex characters.
- The returned token still works for `GET /api/me`, and logout makes it fail with 401.
- Tests that read `sessions.token` directly are updated.

## Step 2: Rate limiting

- Add the `slowapi` dependency with `uv add slowapi`.
- Create `backend/limits.py` with one `Limiter` (key: client IP, `enabled` read from the environment variable `RATE_LIMIT_ENABLED`, default on, off only when it equals `false`).
- In `backend/main.py` set `app.state.limiter` and register the `RateLimitExceeded` handler. The 429 response includes `Retry-After`.
- Decorate these routes in `backend/api.py` and add a `request: Request` argument to each one. Keep their `operation_id` and docstring unchanged. Put the limit strings in named constants.
  - `login`: `5/minute`
  - `create_user`: `3/minute`
  - `create_booking`: `20/minute`
- Set `RATE_LIMIT_ENABLED=false` in `tests/conftest.py` so existing tests are unaffected.

Done when:

- A test with limiting enabled shows the sixth login within a minute returns 429.
- All other tests pass with limiting disabled.
- `docs/STATUS.md` says counters are in memory per process, so several workers would need Redis, and that Locust runs set `RATE_LIMIT_ENABLED=false`.

## Step 3: Prometheus metrics endpoint

- Add the dependency with `uv add prometheus-fastapi-instrumentator`.
- In `backend/main.py`, after the app is created, call `Instrumentator().instrument(app).expose(app, endpoint="/metrics", include_in_schema=False)`.
- `include_in_schema=False` is required, because `test_every_operation_has_an_id_and_docstring` checks every operation in the OpenAPI schema.
- `/metrics` is for local monitoring. Note in `docs/STATUS.md` that it must not be public in production.

Done when:

- A test shows `GET /metrics` returns 200 and the text contains `http_request_duration`.
- A test shows `/metrics` is not listed in `/openapi.json`.
- The operation-id test still passes.

## Step 4: Prometheus and Grafana containers

Create `docker-compose.monitoring.yml` at the repo root with two services, with image versions pinned:

- `prometheus` on port 9090, mounting `./monitoring/prometheus.yml` at `/etc/prometheus/prometheus.yml`.
- `grafana` on port 3000.

Create `monitoring/prometheus.yml`:

```yaml
scrape_configs:
  - job_name: flightgo
    scrape_interval: 5s
    static_configs:
      - targets: ["host.docker.internal:8000"]
```

Add npm scripts `monitoring:up` and `monitoring:down` that run `docker compose -f docker-compose.monitoring.yml up -d` and `... down`. The monitoring stack is optional and must not be part of `npm run check`.

Done when:

- With the backend running, `http://localhost:9090/targets` shows the `flightgo` target as UP.
- Document in `docs/STATUS.md` how to open Grafana (`http://localhost:3000`, default login `admin` / `admin`, change the password), how to add the Prometheus data source (`http://prometheus:9090`), and these starter panel queries:
  - Requests per second: `sum(rate(http_requests_total[1m])) by (handler)`
  - 95th percentile latency: `histogram_quantile(0.95, sum(rate(http_request_duration_seconds_bucket[1m])) by (le, handler))`
  - Server errors: `sum(rate(http_requests_total{status=~"5.."}[1m]))`

## Out of scope

Logging to Loki, the `localStorage` token, server-side price validation, passwords in the agent chat, Redis, TLS and security headers.
