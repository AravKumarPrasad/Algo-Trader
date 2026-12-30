#!/bin/sh
# Apply migrations and the start-up bootstrap (reporting settings, Metabase database and
# read-only role, D-048), then start the service. Fails fast on any step.
set -eu
alembic upgrade head
python scripts/db_bootstrap.py
exec "$@"
