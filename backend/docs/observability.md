# Observability

## Health checks

| Path | Behavior |
|---|---|
| `/health/live` and `/api/v1/health/live` | Process liveness only. Always `200` while the app runs. |
| `/health/ready` and `/api/v1/health/ready` | Runs `SELECT 1` against PostgreSQL. `200 {"status":"ready","database":"ok"}` or `503 {"status":"not_ready","database":"unavailable"}`. |

The API-prefixed routes are kept for existing checks. Readiness does not accept
traffic until the database answers, which matches the container health check.

## Request IDs

Every response carries `X-Request-ID`. A client-supplied value is reused only
when it matches `[A-Za-z0-9._-]{8,64}`; otherwise the middleware generates a
UUID4 hex id. CORS exposes the header to browser clients.

## Structured logs

`app/core/logging.py` configures the `produkan` logger with one JSON object per
record outside tests. Request logs include `event`, `method`, `path`, `status`,
`duration_ms`, and `request_id`; the path is the route template, never the raw
URL or query string. No client IP, email, or body is logged. Exceptions include
the traceback and the same request id.

Alembic's `env.py` now calls `fileConfig(..., disable_existing_loggers=False)`;
previously running migrations in-process disabled the application logger.

## Metrics

`GET /metrics` returns Prometheus text format:

- `produkan_http_requests_total{method,path,status}`
- `produkan_http_errors_total{method,path,status}` for status >= 400
- `produkan_http_request_duration_seconds_{bucket,sum,count}` with buckets from
  5 ms to 5 s

Metrics are in-process and reset on restart (single worker). The route uses the
route template, so cardinality is bounded. Protect the endpoint with
`METRICS_TOKEN` and scrape with `Authorization: Bearer <token>`. With no token,
`/metrics` returns 404 in production; in development/test it is open for local
inspection.

## Error tracking

Unhandled exceptions are logged at ERROR with the traceback and request id, and
counted in `produkan_http_errors_total`. There is no external SaaS tracker in
this deployment; ship the JSON logs to the log collector of your choice and
alert on `level="ERROR"` or a rising 5xx rate. A Sentry-style integration can be
added later behind the same middleware.
