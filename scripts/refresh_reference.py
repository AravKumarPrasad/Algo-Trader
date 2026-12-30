"""Refresh reference data: instrument master, ban list, sectors, results calendar and the
point-in-time F&O universe snapshot (scheduled at 08:30 IST from Phase 1b/7).

    uv run python scripts/refresh_reference.py [--date 2026-11-02] [--no-sectors]
"""

from __future__ import annotations

import argparse
import asyncio
import dataclasses
import logging
import sys
from datetime import date

from algo.core.clock import SystemClock, today_ist
from algo.data.runtime import data_runtime
from algo.reference.refresh import refresh_all

log = logging.getLogger("refresh_reference")


async def main(args: argparse.Namespace) -> int:
    async with data_runtime(log_to_file=True) as rt:
        summary = await refresh_all(
            rt.engine,
            today_ist(SystemClock()),
            rt.settings.config.universe,
            universe_day=args.date,
            with_sectors=not args.no_sectors,
        )
        log.info("reference refreshed", extra={"summary": dataclasses.asdict(summary)})
    return 0


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--date", type=date.fromisoformat, help="universe session date")
    p.add_argument("--no-sectors", action="store_true")
    sys.exit(asyncio.run(main(p.parse_args())))
