"""Phase 1a data report: row counts per timeframe, duplicate check, missing-data summary.

uv run python scripts/data_report.py [--out reports/data_coverage.md]
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

from sqlalchemy import text

from algo.core.settings import load_settings
from algo.data.gaps import coverage_report
from algo.storage.db import make_engine


async def main(out: Path) -> int:
    settings = load_settings()
    url = settings.secrets.database_url
    if url is None:  # pragma: no cover - load_settings already required it
        return 2
    engine = make_engine(url.get_secret_value())
    lines = ["# Data coverage", ""]
    try:
        async with engine.connect() as conn:
            counts = await conn.execute(
                text(
                    "SELECT timeframe, count(*) AS n, count(DISTINCT instrument_key) AS k, "
                    "(min(ts) AT TIME ZONE 'Asia/Kolkata')::date AS first, "
                    "(max(ts) AT TIME ZONE 'Asia/Kolkata')::date AS last "
                    "FROM candles GROUP BY 1 ORDER BY 1"
                )
            )
            lines += ["| Timeframe | Rows | Instruments | First | Last |", "|---|---|---|---|---|"]
            lines += [
                f"| {r.timeframe} | {r.n:,} | {r.k} | {r.first:%Y-%m-%d} | {r.last:%Y-%m-%d} |"
                for r in counts
            ]
            dupes = await conn.scalar(
                text(
                    "SELECT count(*) FROM (SELECT 1 FROM candles GROUP BY instrument_key, "
                    "timeframe, ts HAVING count(*) > 1) d"
                )
            )
            lines += ["", f"Duplicate (instrument_key, timeframe, ts) keys: **{dupes}**", ""]
            coverage = await coverage_report(conn)
            names = dict(
                (r.instrument_key, r.symbol)
                for r in await conn.execute(text("SELECT instrument_key, symbol FROM instruments"))
            )
        lines += [
            "## Missing data",
            "",
            "Sessions are the Nifty 50 daily candle dates between each series' first and last "
            "bar. Short = 1m session with < 90% of 375 bars.",
            "",
            "| Instrument | TF | First | Last | Rows | Sessions | Missing | Short |",
            "|---|---|---|---|---|---|---|---|",
        ]
        flagged = [c for c in coverage if c.missing or c.short]
        for c in sorted(flagged, key=lambda c: -(len(c.missing) + len(c.short))):
            lines.append(
                f"| {names.get(c.instrument_key, c.instrument_key)} | {c.timeframe} | "
                f"{c.first_day} | {c.last_day} | {c.rows:,} | {c.sessions_expected} | "
                f"{len(c.missing)} | {len(c.short)} |"
            )
        lines += [
            "",
            f"Series checked: {len(coverage)}; with any missing or short session: {len(flagged)}.",
        ]
    finally:
        await engine.dispose()
    await asyncio.to_thread(_write, out, "\n".join(lines) + "\n")
    print("\n".join(lines[:12]))
    print(f"... full report: {out}")
    return 0


def _write(out: Path, content: str) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=Path("reports/data_coverage.md"))
    sys.exit(asyncio.run(main(p.parse_args().out)))
