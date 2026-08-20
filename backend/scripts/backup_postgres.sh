#!/usr/bin/env bash
# Dump the ProDukan PostgreSQL database, verify it, prune old local copies, and
# optionally copy to off-host storage through rclone.
#
# Environment:
#   PRODUKAN_DB_CONTAINER  container name (default: produkan-postgres)
#   POSTGRES_DB            database (default: produkan)
#   POSTGRES_USER          role (default: produkan_user)
#   BACKUP_DIR             local directory (default: ./backups)
#   BACKUP_RETENTION_DAYS  local retention (default: 30)
#   BACKUP_REMOTE          rclone target, e.g. b2:produkan-backups (optional)
set -euo pipefail

CONTAINER="${PRODUKAN_DB_CONTAINER:-produkan-postgres}"
DB="${POSTGRES_DB:-produkan}"
DB_USER="${POSTGRES_USER:-produkan_user}"
BACKUP_DIR="${BACKUP_DIR:-./backups}"
RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-30}"
REMOTE="${BACKUP_REMOTE:-}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
NAME="produkan-${STAMP}.dump"
TARGET="${BACKUP_DIR}/${NAME}"
TEMP="${TARGET}.part"

mkdir -p "$BACKUP_DIR"

if ! docker inspect "$CONTAINER" >/dev/null 2>&1; then
  echo "backup failed: container $CONTAINER not found" >&2
  exit 1
fi

echo "dumping $DB from $CONTAINER"
docker exec "$CONTAINER" pg_dump \
  -U "$DB_USER" -d "$DB" \
  --format=custom --no-owner --no-privileges > "$TEMP"

if [ ! -s "$TEMP" ]; then
  rm -f "$TEMP"
  echo "backup failed: empty dump" >&2
  exit 1
fi

docker exec -i "$CONTAINER" pg_restore --list < "$TEMP" > /dev/null
mv "$TEMP" "$TARGET"
sha256sum "$TARGET" > "${TARGET}.sha256"

find "$BACKUP_DIR" -maxdepth 1 -type f -name 'produkan-*.dump' \
  -mtime "+${RETENTION_DAYS}" -print -delete
find "$BACKUP_DIR" -maxdepth 1 -type f -name 'produkan-*.dump.sha256' \
  -mtime "+${RETENTION_DAYS}" -print -delete

if [ -n "$REMOTE" ]; then
  if ! command -v rclone >/dev/null 2>&1; then
    echo "off-host copy failed: rclone is not installed" >&2
    exit 2
  fi
  rclone copy "$TARGET" "$REMOTE"
  rclone copy "${TARGET}.sha256" "$REMOTE"
fi

echo "backup ok: $TARGET"
