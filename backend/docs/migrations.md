# Database migrations

The backend uses Alembic. The revisions are in `alembic/versions/`:

| Revision | Contents |
|---|---|
| `0001` | shops, users, inventory, sales, payroll, website tables |
| `0002` | pending_signups |
| `0003` | users.token_version, refresh_tokens |
| `0004` | users role check, refresh token hash length check, server defaults |
| `0005` | globally unique `lower(email)` on users (ADR-0001) |
| `0006` | stock_entries ledger |
| `0007` | inventory active filter index |
| `0008` | sales_order_items |
| `0009` | employees, payroll periods, backfill |
| `0010` | shop profile fields |
| `0011` | audit_events + append-only trigger |
| `0012` | notifications + delivery indexes |
| `0013` | drop unused shops.tenant_db_name |
| `0014` | add users.phone, users.bio, users.email_verified_at |

The old raw SQL files are kept in `docs/legacy-migrations/` for history only;
they are not applied by Alembic.

## Commands

```bash
cd backend
alembic current
alembic upgrade head
alembic downgrade -1
alembic downgrade base
alembic upgrade head
```

`alembic/env.py` reads `DATABASE_URL` (or `MAIN_DATABASE_URL`) from the same
settings as the app, so no URL is stored in `alembic.ini`.

## Existing databases

Databases created before Alembic already contain the `0001`–`0003` schema. Stamp
them once, then apply the remaining revisions:

```bash
alembic stamp 0003
alembic upgrade head
```

Production was stamped at `0003` and upgraded to `0004`; the `alembic_version`
table is now the source of truth.

## Deploy

The backend image runs `alembic upgrade head` in `entrypoint.sh` before starting
uvicorn. A failed migration stops the container instead of serving on a stale
schema. The deploy script does not need a separate migration step.

For local host development, run `alembic upgrade head` manually after pulling.

## Tests

`tests/conftest.py` uses a real PostgreSQL database:

- `TEST_DATABASE_URL` if set (CI service).
- Otherwise it derives `produkan_test` from `DATABASE_URL` in `backend/.env`
  (local compose database on port 5433).

The session fixture creates the database if needed and runs `alembic upgrade
head`. Each test truncates all application tables. SQLite is no longer used.

## Rollback

Every revision implements `downgrade()`; the full cycle
`upgrade head -> downgrade -1 -> upgrade head -> downgrade base -> upgrade head`
is verified against a scratch PostgreSQL database. A schema rollback should be
followed by a deploy of the matching application version.
