"""Chain logger completeness report (Phase 1b acceptance: < 1% missing snapshots).

    uv run python scripts/chain_report.py [--days 10] [--out reports/chain_coverage.md]

Per trading day: targets seen, slots expected (76 per target for a 09:15-15:30 session),
slots stored, missing %, and failures recorded in ``system_events``. Weekdays with no
snapshots at all are listed (holiday or outage: check the holiday list).
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from datetime import timedelta
from pathlib import Path

from sqlalchemy import text

from algo.core.clock import SystemClock, today_ist
from algo.core.settings import load_settings
from algo.storage.db import make_engine

SLOTS_PER_SESSION = 76  # 09:15, 09:20, …, 15:30


async def main(args: argparse.Namespace) -> int:
    settings = load_settings()
    url = settings.secrets.database_url
    if url is None:  # pragma: no cover - load_settings already required it
        return 2
    since = today_ist(SystemClock()) - timedelta(days=args.days)
    engine = make_engine(url.get_secret_value())
    try:
        async with engine.connect() as conn:
            rows = (
                await conn.execute(
                    text(
                        "SELECT (ts AT TIME ZONE 'Asia/Kolkata')::date AS d, "
                        "count(DISTINCT (underlying_key, expiry)) AS targets, count(*) AS slots "
                        "FROM chain_metrics WHERE ts >= :since GROUP BY 1 ORDER BY 1"
                    ),
                    {"since": since},
                )
            ).all()
            failures = dict(
                (
                    await conn.execute(
                        text(
                            "SELECT (ts AT TIME ZONE 'Asia/Kolkata')::date AS d, count(*) "
                            "FROM system_events WHERE component = 'chain_logger' "
                            "AND ts >= :since GROUP BY 1"
                        ),
                        {"since": since},
                    )
                ).all()
            )
    finally:
        await engine.dispose()

    lines = [
        "# Chain logger coverage",
        "",
        "| Day | Targets | Expected | Stored | Missing % | Failed cycles |",
        "|---|---|---|---|---|---|",
    ]
    expected_total = stored_total = 0
    for r in rows:
        expected = r.targets * SLOTS_PER_SESSION
        missing = max(0, expected - r.slots)
        expected_total += expected
        stored_total += min(r.slots, expected)
        lines.append(
            f"| {r.d} | {r.targets} | {expected} | {r.slots} | "
            f"{missing / expected * 100:.2f} | {failures.get(r.d, 0)} |"
        )
    logged = {r.d for r in rows}
    if rows:
        day, gaps = rows[0].d, []
        while day <= rows[-1].d:
            if day.weekday() < 5 and day not in logged:
                gaps.append(day.isoformat())
            day += timedelta(days=1)
        if gaps:
            lines += ["", f"Weekdays with no snapshots (holiday or outage): {', '.join(gaps)}"]
    if expected_total:
        pct = (expected_total - stored_total) / expected_total * 100
        lines += ["", f"**Overall missing: {pct:.2f}%** (acceptance: < 1%)"]
    report = "\n".join(lines) + "\n"
    print(report)
    if args.out:
        await asyncio.to_thread(Path(args.out).write_text, report, "utf-8")
    return 0


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--days", type=int, default=10)
    p.add_argument("--out", help="also write the report to this file")
    sys.exit(asyncio.run(main(p.parse_args())))
