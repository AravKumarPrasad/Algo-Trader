#!/usr/bin/env bash
# Daily database backup (Blueprint §10, 16:30 IST): pg_dump (custom format) from the db
# container -> local file -> OCI Object Storage. Run from the repo directory on the server:
#   scripts/backup.sh            # dump + upload
#   scripts/backup.sh --local    # dump only (no upload)
# Uploads use the instance principal (no API keys on the server); the bucket keeps the
# newest KEEP_REMOTE (14) dumps, the server the newest KEEP_LOCAL (3). Reads only
# OCI_BACKUP_BUCKET and HEALTHCHECKS_BACKUP_PING_URL from .env; never prints secrets.
set -euo pipefail

cd "$(dirname "$0")/.."
COMPOSE="${COMPOSE:-docker compose -f docker-compose.yml -f docker-compose.oracle.yml}"
BACKUP_DIR="${BACKUP_DIR:-$HOME/backups}"
KEEP_LOCAL="${KEEP_LOCAL:-3}"
KEEP_REMOTE="${KEEP_REMOTE:-14}"
env_value() { grep -E "^$1=" .env 2>/dev/null | tail -1 | cut -d= -f2- || true; }
BUCKET="$(env_value OCI_BACKUP_BUCKET)"
PING="$(env_value HEALTHCHECKS_BACKUP_PING_URL)"

ping_hc() { [ -n "$PING" ] && curl -fsS -m 10 --retry 3 -o /dev/null "$PING$1" || true; }
trap 'ping_hc /fail' ERR

ping_hc /start
mkdir -p "$BACKUP_DIR"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"

# dump_db <database or $POSTGRES_DB> <file prefix>: dump, upload, prune (dashboards: D-048)
dump_db() {
  local db="$1" prefix="$2" name file
  name="$prefix-$STAMP.dump"
  file="$BACKUP_DIR/$name"
  $COMPOSE exec -T db sh -c "pg_dump -U \"\$POSTGRES_USER\" -d \"$db\" -Fc" > "$file.partial"
  mv "$file.partial" "$file"
  echo "dump: $file ($(du -h "$file" | cut -f1))"
  if [ "${MODE:-}" != "--local" ]; then
    oci os object put --auth instance_principal --bucket-name "$BUCKET" \
      --file "$file" --name "$name" --force >/dev/null
    echo "uploaded: $BUCKET/$name"
    # keep the newest $KEEP_REMOTE dumps per prefix in the bucket (names sort by UTC timestamp)
    oci os object list --auth instance_principal --bucket-name "$BUCKET" --prefix "$prefix-" \
      --all --query 'data[].name' --raw-output 2>/dev/null \
      | python3 -c 'import json,sys; print("\n".join(sorted(json.load(sys.stdin) or [])))' \
      | head -n -"$KEEP_REMOTE" \
      | while read -r old; do
          oci os object delete --auth instance_principal --bucket-name "$BUCKET" \
            --object-name "$old" --force >/dev/null && echo "pruned: $old"
        done
  fi
  ls -1t "$BACKUP_DIR"/"$prefix"-*.dump | tail -n +"$((KEEP_LOCAL + 1))" | xargs -r rm -f
}

MODE="${1:-}"
if [ "$MODE" != "--local" ] && [ -z "$BUCKET" ]; then
  echo "OCI_BACKUP_BUCKET is not set in .env" >&2
  exit 1
fi
dump_db '$POSTGRES_DB' algo-trader
if $COMPOSE exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tAc "SELECT 1 FROM pg_database WHERE datname = '"'"'metabase'"'"'"' | grep -q 1; then
  dump_db metabase metabase   # Metabase settings: logins, dashboards
fi
ping_hc ""
