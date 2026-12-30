#!/usr/bin/env bash
# Deploy the committed HEAD to the Oracle server and (re)start the stack. Run on the Mac:
#   scripts/deploy.sh ubuntu@<server-ip>
# Ships `git archive HEAD` over SSH (no Git hosting needed); .env stays on the server and is
# never copied by this script. Files deleted from the repo are not deleted on the server.
set -euo pipefail

HOST="${1:?usage: scripts/deploy.sh user@host}"
DIR="${REMOTE_DIR:-algo-trader}"
COMPOSE="docker compose -f docker-compose.yml -f docker-compose.oracle.yml"

cd "$(git rev-parse --show-toplevel)"
if ! git diff --quiet HEAD; then
  echo "Uncommitted changes: commit first (only HEAD is deployed)." >&2
  exit 1
fi

echo "Deploying $(git rev-parse --short HEAD) to $HOST:$DIR"
git archive --format=tar HEAD | ssh "$HOST" "mkdir -p '$DIR' && tar -x -C '$DIR'"
ssh "$HOST" "cd '$DIR' && test -f .env || { echo 'Missing .env on server (see docs/server-setup.md)' >&2; exit 1; }
  $COMPOSE up -d --build && $COMPOSE ps"
