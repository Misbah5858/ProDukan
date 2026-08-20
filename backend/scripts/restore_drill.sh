#!/usr/bin/env bash
# Restore a dump into a scratch database and compare row counts with the source.
# The scratch database is dropped afterwards; the source is never modified.
#
# Usage: restore_drill.sh <dump-file> [source-db]
#   PRODUKAN_DB_CONTAINER (default: produkan-postgres)
#   POSTGRES_USER         (default: produkan_user)
#   DRILL_DB              (default: produkan_restore_drill)
set -euo pipefail

DUMP_FILE="${1:?usage: restore_drill.sh <dump-file> [source-db]}"
SOURCE_DB="${2:-produkan}"
CONTAINER="${PRODUKAN_DB_CONTAINER:-produkan-postgres}"
DB_USER="${POSTGRES_USER:-produkan_user}"
DRILL_DB="${DRILL_DB:-produkan_restore_drill}"
TABLES=(shops users inventory_items sales_orders sales_order_items payroll_entries audit_events)

if [ ! -s "$DUMP_FILE" ]; then
  echo "restore drill failed: dump not found or empty: $DUMP_FILE" >&2
  exit 1
fi

if [ -f "${DUMP_FILE}.sha256" ]; then
  echo "verifying checksum"
  (cd "$(dirname "$DUMP_FILE")" && sha256sum -c "$(basename "${DUMP_FILE}").sha256")
fi

echo "recreating $DRILL_DB"
docker exec "$CONTAINER" dropdb -U "$DB_USER" --if-exists "$DRILL_DB"
docker exec "$CONTAINER" createdb -U "$DB_USER" "$DRILL_DB"

echo "restoring $DUMP_FILE"
docker exec -i "$CONTAINER" pg_restore \
  -U "$DB_USER" -d "$DRILL_DB" --no-owner --no-privileges < "$DUMP_FILE"

status=0
for table in "${TABLES[@]}"; do
  source_count="$(docker exec "$CONTAINER" psql -U "$DB_USER" -d "$SOURCE_DB" -tA -c "select count(*) from ${table}")"
  restored_count="$(docker exec "$CONTAINER" psql -U "$DB_USER" -d "$DRILL_DB" -tA -c "select count(*) from ${table}")"
  if [ "$source_count" != "$restored_count" ]; then
    echo "MISMATCH ${table}: source=${source_count} restored=${restored_count}" >&2
    status=1
  else
    echo "ok ${table}: ${source_count}"
  fi
done

docker exec "$CONTAINER" dropdb -U "$DB_USER" --if-exists "$DRILL_DB"

if [ "$status" -ne 0 ]; then
  echo "restore drill failed" >&2
  exit 1
fi
echo "restore drill passed"
