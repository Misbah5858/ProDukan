# ProDukan Backend (FastAPI)

## Overview

This service provides ProDukan APIs using FastAPI and PostgreSQL.

- API prefix: /api/v1
- Health checks: /api/v1/health/live and /api/v1/health/ready
- Tenant safety: all tenant-owned data access must include shop_id
- Authorization: see [docs/rbac.md](docs/rbac.md) for the owner/manager/staff matrix
- Audit trail: see [docs/audit.md](docs/audit.md) for events, immutability, and retention
- Notifications: see [docs/notifications.md](docs/notifications.md) for delivery and retry
- Observability: see [docs/observability.md](docs/observability.md) for health, request IDs, logs, and metrics
- Backup/restore: see [docs/backups.md](docs/backups.md) and [docs/privacy.md](docs/privacy.md)
- Performance: see [docs/performance.md](docs/performance.md) for the load test and p95 budget
- Requirements baseline + traceability: see [docs/requirements/README.md](docs/requirements/README.md) and [docs/adr/](docs/adr/)

## Prerequisites

- Python 3.12+
- PostgreSQL running locally (or use Docker Compose from repository root)

## Setup

1. Create a virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Copy environment variables:

```bash
cp .env.example .env
```

4. Update secrets and database connection in .env.

Website module domain settings:

- WEBSITE_PUBLIC_ROOT_DOMAIN (use local for local subdomains like shop.local)
- WEBSITE_PUBLIC_SCHEME (http for local, https for production)

## Run

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open docs at http://localhost:8000/docs.

## Google OAuth Login/Signup

Google auth is implemented with backend code exchange and cookie session creation.

Required backend env keys:

- GOOGLE_CLIENT_ID
- GOOGLE_CLIENT_SECRET
- GOOGLE_REDIRECT_URI

For local development with this repository, use:

- GOOGLE_REDIRECT_URI=http://localhost:3000/auth/google/callback

Auth endpoints:

- GET /api/v1/auth/google/login/url
- GET /api/v1/auth/google/signup/url
- POST /api/v1/auth/google/login
- POST /api/v1/auth/google/signup

Session endpoints (shared with password auth):

- GET /api/v1/auth/me
- POST /api/v1/auth/logout

## Implemented Modules

- Auth (password + Google OAuth), sessions, tenant scoping
- Inventory, sales orders, payroll, reports, website/storefront
- SQLAlchemy models and repository layer
- Alembic SQL migrations under `alembic/versions/`
- Pytest coverage for auth, inventory, sales, payroll, reports, and website APIs

## Known Gaps

- Sales orders store a total amount only; no line items or stock deduction yet.
- No persisted audit table (events go to the `produkan.audit` logger).
- No staff/role-management endpoints.
- List endpoints expose `limit` but not cursor/offset pagination.
