# Backup and Restore

## Schedule

`scripts/backup_postgres.sh` dumps the database with `pg_dump --format=custom`,
verifies the archive with `pg_restore --list`, writes a SHA-256 checksum, prunes
local copies older than `BACKUP_RETENTION_DAYS` (default 30), and optionally
copies both files off-host with `rclone`.

Install the companion units (they are prefixed `produkan-` to respect the shared
server policy):

```bash
sudo cp deploy/produkan-backup.service deploy/produkan-backup.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now produkan-backup.timer
```

The timer runs daily at 02:30 UTC and catches up after downtime. Configure
`/home/tabish/apps/produkan/backend/.backup.env`:

```ini
BACKUP_DIR=/home/tabish/produkan-backups
BACKUP_RETENTION_DAYS=30
BACKUP_REMOTE=b2:produkan-backups
```

`BACKUP_REMOTE` is any rclone target. Use an rclone `crypt` remote or a
provider-side encrypted bucket so backups are encrypted at rest. Never put
provider credentials in the repository; rclone keeps them in its own config.

Targets: **RPO 24 hours** (daily dump), **RTO 2 hours** (restore + verify).
Off-host retention is 90 days via the provider lifecycle policy; local retention
is 30 days. Keep at least one monthly archive for 12 months if the business
requires it.

## Restore drill

Run monthly and after any schema migration:

```bash
cd backend
DUMP=$(ls -1t /path/to/backups/produkan-*.dump | head -1)
./scripts/restore_drill.sh "$DUMP" produkan
```

The script verifies the checksum, creates `produkan_restore_drill`, restores into
it, compares row counts for shops, users, inventory, sales, payroll, and audit,
then drops the scratch database. The source database is never touched. Last
local drill: all tables matched (see `docs/progress/ISSUE-LEDGER.md`).

## Production restore runbook

1. Announce maintenance; stop the frontend and backend containers only
   (`docker compose stop produkan-frontend` / `produkan-backend` or the compose
   service names). Keep PostgreSQL running.
2. Take a safety dump of the current database with `backup_postgres.sh`.
3. Recreate the database:
   `docker exec produkan-postgres dropdb -U produkan_user produkan` then
   `createdb -U produkan_user produkan`.
4. Restore: `docker exec -i produkan-postgres pg_restore -U produkan_user -d produkan --no-owner --no-privileges < dump`.
5. Verify: `alembic current` matches `head`, row counts match the drill script,
   `/health/ready` returns 200, sign in, and load one sale and one payroll row.
6. Start the containers; watch `deploy.log` and the JSON request logs for 5xx.

Rollback: if the restore is wrong, restore the safety dump from step 2 with the
same procedure. The previous volume is not deleted, so the volume-level rollback
is also available until the next successful backup.

## Failure handling

- `backup_postgres.sh` exits non-zero on missing container, empty dump, invalid
  archive, or a missing `rclone` when `BACKUP_REMOTE` is set. Alert on the
  systemd unit's failed state.
- A failed off-host copy still leaves the verified local dump; fix the remote
  and re-run the script (it creates a new timestamped dump).
- If no recent backup exists, do not run destructive migrations; take a fresh
  dump first.

## PII

Backups contain all tenant data, including emails, customer names, and payroll.
They are encrypted at rest, access is limited to the operator account, and they
age out with the retention policy. Do not copy dumps into chat, tickets, or the
repository. See `docs/privacy.md`.
