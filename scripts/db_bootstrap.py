"""Start-up step after migrations (scripts/entrypoint.sh): settings for the reporting views,
Metabase's own database and the read-only ``metabase_ro`` role (D-048). Idempotent.

The role can only read the ``reporting`` schema, has a 30-second statement timeout and no
login unless ``METABASE_DB_PASSWORD`` is set. Nothing secret is printed.
"""

from __future__ import annotations

import asyncio
import os
import sys

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from algo.core.settings import load_settings
from algo.storage import repo
from algo.storage.db import make_engine

ROLE = "metabase_ro"
METABASE_DB = "metabase"


def _quote_literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


async def main() -> int:
    settings = load_settings()
    url = settings.secrets.database_url
    if url is None:  # pragma: no cover
        return 2
    cfg = settings.config
    engine = make_engine(url.get_secret_value())
    async with engine.begin() as conn:
        await repo.upsert_settings(
            conn,
            {
                "capital": str(cfg.capital),
                "golive_min_alerts": "40",
                "golive_min_mean_r": "0.2",
                "golive_min_pf": "1.3",
                "golive_max_dd_pct": "8",
            },
        )
        password = os.environ.get("METABASE_DB_PASSWORD", "")
        exists = await conn.scalar(text("SELECT 1 FROM pg_roles WHERE rolname = :r"), {"r": ROLE})
        login = f"LOGIN PASSWORD {_quote_literal(password)}" if password else "NOLOGIN"
        verb = "ALTER" if exists else "CREATE"
        await conn.execute(text(f"{verb} ROLE {ROLE} {login}"))
        db_name = await conn.scalar(text("SELECT current_database()"))
        await conn.execute(text(f'GRANT CONNECT ON DATABASE "{db_name}" TO {ROLE}'))
        await conn.execute(text(f"REVOKE ALL ON SCHEMA public FROM {ROLE}"))
        await conn.execute(text(f"GRANT USAGE ON SCHEMA reporting TO {ROLE}"))
        await conn.execute(text(f"GRANT SELECT ON ALL TABLES IN SCHEMA reporting TO {ROLE}"))
        await conn.execute(text(f"ALTER ROLE {ROLE} SET statement_timeout = '30s'"))
    await engine.dispose()

    # CREATE DATABASE can't run inside a transaction: use an autocommit connection
    admin = create_async_engine(url.get_secret_value(), isolation_level="AUTOCOMMIT")
    async with admin.connect() as conn:
        found = await conn.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :d"), {"d": METABASE_DB}
        )
        if not found:
            await conn.execute(text(f'CREATE DATABASE "{METABASE_DB}"'))
    await admin.dispose()
    print(f"bootstrap ok: settings, role {ROLE} ({'login' if password else 'no login'}), "
          f"database {METABASE_DB}")  # fmt: skip
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
