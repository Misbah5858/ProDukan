# ProDukan Deployment

Production stack runs on the Lenovo server under `~/apps/produkan` using
Docker Compose (`docker-compose.prod.yml`).

## CI gate

Pull requests must pass `.github/workflows/ci.yml` (tests, migrations, pip-audit,
bandit, gitleaks) before they can merge. `main` is protected, so the 60-second
deploy timer only ever sees commits whose gates passed. See `docs/ci-cd.md` for
the full gate list and the rollback procedure.

## Services

- `produkan-proxy` — nginx, published on host port `3100`
- `produkan-frontend` — Next.js, internal port 3000
- `produkan-backend` — FastAPI, internal port 8000
- `produkan-db` — PostgreSQL 16, internal only (no host port)

All services share the isolated `produkan_internal` network and the
`produkan_pg_data` volume. No other stack on the server is touched.

## Auto-deploy

`produkan-deploy.timer` runs `deploy.sh` every 60 seconds. The script:

1. Fetches `origin/main` for `backend/` and `frontend/`.
2. If either HEAD moved, resets to `origin/main`.
3. Rebuilds the affected images and runs `docker compose up -d`.

Logs: `~/apps/produkan/deploy.log`.

## Manual operations

```bash
cd ~/apps/produkan
docker compose -f docker-compose.prod.yml ps
docker compose -f docker-compose.prod.yml logs -f backend
docker compose -f docker-compose.prod.yml up -d --build
```

## Rollback

```bash
cd ~/apps/produkan/backend   # or frontend
git checkout <previous-sha>
cd ..
docker compose -f docker-compose.prod.yml up -d --build
```

Then revert the checkout on the next auto-deploy cycle (the timer resets to
`origin/main`).
