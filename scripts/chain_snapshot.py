"""Take one option chain snapshot now, outside the scheduler (smoke test / manual fill-in).

    uv run python scripts/chain_snapshot.py            # today's targets, current 5-min slot
    uv run python scripts/chain_snapshot.py --targets  # print the targets only

Outside market hours Upstox returns the last session's values; they are stored under the
current slot, so use this on a test database or during the session.
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys

from algo.core.clock import SystemClock, today_ist
from algo.data.runtime import data_runtime
from algo.options.chain_logger import ChainLogger, select_targets, slot_for
from algo.scheduler.session import MarketSessions

log = logging.getLogger("chain_snapshot")


async def main(args: argparse.Namespace) -> int:
    async with data_runtime(log_to_file=False) as rt:
        cfg = rt.settings.config.chain_logger
        clock = SystemClock()
        sessions = MarketSessions(rt.provider)
        await sessions.refresh_holidays()
        targets = await select_targets(rt.engine, today_ist(clock), cfg, sessions.calendar)
        for t in targets:
            log.info("target", extra={"underlying_key": t.underlying_key, "expiry": str(t.expiry)})
        if args.targets:
            return 0
        logger = ChainLogger(rt.engine, rt.provider, cfg, clock)
        result = await logger.run_cycle(slot_for(clock.now(), cfg.interval_minutes), targets)
        return 1 if result.failed or not result.ok else 0


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--targets", action="store_true", help="print today's targets and exit")
    sys.exit(asyncio.run(main(p.parse_args())))
