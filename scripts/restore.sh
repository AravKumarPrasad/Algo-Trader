#!/usr/bin/env bash
# Restore a backup made by scripts/backup.sh into the running db container. DESTRUCTIVE:
# the current database is dropped. Run from the repo directory on the server:
#   scripts/restore.sh ~/backups/algo-trader-20261102T110000Z.dump
#   scripts/restore.sh --from-bucket algo-trader-20261102T110000Z.dump
# The dump must come from the same TimescaleDB version (image pinned in docker-compose.yml).
set -euo pipefail

cd "$(dirname "$0")/.."
COMPOSE="${COMPOSE:-docker compose -f docker-compose.yml -f docker-compose.oracle.yml}"
if [ "${1:-}" = "--from-bucket" ]; then
  NAME="${2:?usage: scripts/restore.sh --from-bucket <object-name>}"
  BUCKET="$(grep -E '^OCI_BACKUP_BUCKET=' .env | tail -1 | cut -d= -f2-)"
  FILE="${BACKUP_DIR:-$HOME/backups}/$NAME"
  mkdir -p "$(dirname "$FILE")"
  oci os object get --auth instance_principal --bucket-name "$BUCKET" --name "$NAME" --file "$FILE"
else
  FILE="${1:?usage: scripts/restore.sh <dump-file> | --from-bucket <object-name>}"
fi
[ -s "$FILE" ] || { echo "no such dump: $FILE" >&2; exit 1; }

if [ "${CONFIRM:-}" != "yes" ]; then
  read -r -p "This DROPS the current database and restores $FILE. Type 'restore' to continue: " ok
  [ "$ok" = "restore" ] || { echo "aborted"; exit 1; }
fi

$COMPOSE stop app
psql_db() { $COMPOSE exec -T db sh -c 'psql -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"'; }
$COMPOSE exec -T db sh -c 'dropdb -U "$POSTGRES_USER" --force --if-exists "$POSTGRES_DB" && createdb -U "$POSTGRES_USER" "$POSTGRES_DB"'
printf 'CREATE EXTENSION IF NOT EXISTS timescaledb;\nSELECT timescaledb_pre_restore();\n' | psql_db
$COMPOSE exec -T db sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --no-owner' < "$FILE"
echo 'SELECT timescaledb_post_restore();' | psql_db
$COMPOSE start app
echo "restored $FILE"
