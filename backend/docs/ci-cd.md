# CI, deploy gate, and rollback

## What runs on every pull request

Backend (`.github/workflows/ci.yml`):

| Gate | Command | Fails when |
|---|---|---|
| Single migration head | `alembic heads` | more than one head |
| Migrations apply | `alembic upgrade head` | a revision is broken |
| Models match migrations | `alembic check` | a model change has no revision |
| Tests | `pytest -q` on PostgreSQL 16 | any test fails |
| Dependency audit | `pip-audit -r requirements.txt` | any known vulnerability |
| SAST | `bandit -r app -ll -ii` | medium+ severity at medium+ confidence |
| Secret scan | `gitleaks-action` | a secret in the diff or history |

Frontend (`.github/workflows/ci.yml`):

| Gate | Command | Fails when |
|---|---|---|
| Typecheck | `pnpm typecheck` | any TypeScript error |
| Lint | `pnpm lint` | any ESLint error (warnings allowed) |
| Build | `pnpm build` | the production build fails |
| Dependency audit | `pnpm audit --audit-level=high` | high or critical advisory |
| Secret scan | `gitleaks-action` | a secret in the diff or history |

Dependabot (`.github/dependabot.yml` in both repos) opens grouped weekly
updates for pip/npm and GitHub Actions. Its PRs run the same gates.

## Deploy gate

`main` is protected: pull requests are required, force pushes and deletions are
blocked, and the CI jobs above are required status checks. A red PR cannot be
merged, so `main` only receives commits whose gates passed.

The server timer polls `origin/main` every 60 seconds and rebuilds. It does not
re-run CI, because nothing reaches `main` without a green PR. Do not push to
`main` directly (protection blocks it).

## Rollback

Application rollback:

```bash
ssh -p 2222 tabish@100.101.118.123
cd ~/apps/produkan
git revert <bad-commit>        # on a branch + PR, then merge
```

The timer deploys the revert. For a fast hotfix without waiting for a PR, only
branch protection prevents it; prefer the revert path.

Schema rollback:

```bash
# inside the backend container, with a matching application version
alembic downgrade -1
```

Every revision has a `downgrade()`. Downgrade the schema only together with the
application version that used it; see `docs/migrations.md`.

If a deploy leaves the container unhealthy, `deploy.sh` keeps the previous
image until the new one builds. Reverting on `main` is the supported recovery.

## Local reproduction

```bash
cd backend && pytest -q
cd backend && pip-audit -r requirements.txt && bandit -r app -ll -ii
cd frontend && pnpm typecheck && pnpm lint && pnpm build
cd frontend && pnpm audit --audit-level=high
```
