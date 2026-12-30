"""Weekly corporate-action drift check (D-016), then re-backfill any drifted symbol.

uv run python scripts/drift_check.py [--no-rebackfill]
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys

from algo.core.clock import SystemClock, today_ist
from algo.data.backfill import build_targets, plan_chunks, run_backfill
from algo.data.corporate_actions import check_drift
from algo.data.runtime import data_runtime
from algo.reference.refresh import refresh_instruments
from algo.storage import repo

log = logging.getLogger("drift_check")


async def main(args: argparse.Namespace) -> int:
    async with data_runtime(log_to_file=True) as rt:
        cfg = rt.settings.config.data
        today = today_ist(SystemClock())
        master = await refresh_instruments(rt.engine, today)
        stocks = master.fno_stock_keys()
        results = await check_drift(rt.engine, rt.provider, stocks, today, cfg.drift)
        drifted = [r.instrument_key for r in results if r.drifted]
        log.info(
            "drift check finished",
            extra={
                "checked": len(results),
                "drifted": drifted,
                "no_overlap": sum(1 for r in results if r.overlap == 0),
            },
        )
        if not drifted or args.no_rebackfill:
            return 0
        targets = [t for t in build_targets(master, cfg.backfill) if t.instrument_key in drifted]
        async with rt.engine.connect() as conn:
            settled = await repo.settled_chunks(conn)
        result = await run_backfill(
            rt.engine,
            rt.provider,
            plan_chunks(targets, today, settled),
            today,
            cfg.backfill.settle_days,
            cfg.backfill.workers,
        )
        return 1 if result.failed else 0


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--no-rebackfill", action="store_true")
    sys.exit(asyncio.run(main(p.parse_args())))
