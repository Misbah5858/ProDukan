# Performance and Load Test

Budget: **p95 < 200 ms** for standard reads (SRS NFR-01), measured against a
seeded database with concurrency, not a single warm request.

## Seeded environment

```bash
cd backend
../.venv/bin/python scripts/seed_perf_data.py \
  --shop-slug demo-store-25064 --orders 5000 --items 2000
# seed script runs ANALYZE; it refuses to run when APP_ENV=production
```

This adds 5,000 paid/pending orders with line items and 2,000 products for one
shop. Remove with `--clean`.

## Load test

```bash
../.venv/bin/python scripts/load_test.py \
  --shop-slug demo-store-25064 \
  --email demo.30006@example.com --password '...' \
  --concurrency 20 --iterations 25
```

Each endpoint gets 20 workers × 25 iterations = 500 requests after a warmup.
The script prints requests/second, p50/p95/p99, and exits non-zero when p95
exceeds the budget or any request errors.

## Result — 2026-12-06, local Mac, PostgreSQL 16, single uvicorn worker

| Endpoint | RPS | p50 | p95 | p99 |
|---|---:|---:|---:|---:|
| health/ready | 508.7 | 32.6 ms | 74.4 ms | 86.2 ms |
| inventory list | 268.4 | 71.5 ms | 98.2 ms | 115.5 ms |
| sales orders | 215.5 | 85.5 ms | 139.6 ms | 154.7 ms |
| reports overview | 198.7 | 97.6 ms | 138.7 ms | 158.8 ms |
| audit trail | 340.1 | 55.8 ms | 80.5 ms | 91.1 ms |
| notifications | 369.9 | 51.3 ms | 75.0 ms | 83.8 ms |
| shop profile | 427.8 | 43.4 ms | 63.1 ms | 109.8 ms |
| **overall** | — | **59.4 ms** | **116.3 ms** | **143.4 ms** |

All endpoints are inside the 200 ms budget; overall p95 is 116 ms.

## Regression found and fixed

The first run failed: reports overview p95 **550.8 ms**. `get_daily_performance`
selected every order/payroll row for the range and aggregated in Python; with
5,000 rows per request and 20 concurrent requests the worker was CPU-bound.
The query now groups by `date(created_at)` in PostgreSQL and returns at most one
row per day, dropping reports p95 to 139 ms. The before/after is reproducible by
reverting that repository change.

## Notes

- Results are for one uvicorn worker. Production runs the same single worker;
  adding workers multiplies capacity but also database connections.
- Warm cache and statistics matter: the seed script runs `ANALYZE`. A bulk import
  without statistics can temporarily plan worse (see `docs/reports.md`).
- CI can run the same commands against the service container once a seeded shop
  exists; the script needs credentials, so CI wiring is documented rather than
  enabled by default.
