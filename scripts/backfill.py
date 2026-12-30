"""Resumable historical backfill (Phase 1a).

    uv run python scripts/backfill.py --from 2022-01-01
    uv run python scripts/backfill.py --plan            # count pending chunks only
    uv run python scripts/backfill.py --only "NSE_EQ|INE002A01018"
    uv run python scripts/backfill.py --only "NSE_INDEX|India VIX" --timeframes 1d --refetch
    uv run python scripts/backfill.py --extra "BSE_INDEX|SENSEX" --from 2023-10-01

Safe to interrupt and re-run: settled chunks are skipped, everything else is upserted.
The full first run takes about 3 hours because of Upstox's 2,000-per-30-minutes cap.
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys
from collections import Counter
from datetime import date

from sqlalchemy import text

from algo.core.clock import SystemClock, today_ist
from algo.data.backfill import Target, build_targets, plan_chunks, run_backfill
from algo.data.runtime import data_runtime
from algo.reference.refresh import refresh_instruments
from algo.storage import repo

log = logging.getLogger("backfill")


async def main(args: argparse.Namespace) -> int:
    async with data_runtime(log_to_file=True) as rt:
        cfg = rt.settings.config.data.backfill
        today = today_ist(SystemClock())
        master = await refresh_instruments(rt.engine, today)
        targets = build_targets(master, cfg, minute_from=args.minute_from)
        if args.extra:  # e.g. extra index spot series (D-051)
            start = args.minute_from or cfg.minute_from
            have = {(t.instrument_key, t.timeframe) for t in targets}
            targets += [
                t
                for k in args.extra
                for t in (Target(k, "1d", cfg.daily_from), Target(k, "1m", start))
                if (k, t.timeframe) not in have
            ]
        if args.only:
            targets = [t for t in targets if t.instrument_key in set(args.only)]
        if args.timeframes:
            targets = [t for t in targets if t.timeframe in args.timeframes]
        settled: set[tuple[str, str, date]] = set()
        if not args.refetch:
            async with rt.engine.connect() as conn:
                settled = await repo.settled_chunks(conn)
        chunks = plan_chunks(targets, today, settled)
        by_tf = Counter(c.timeframe for c in chunks)
        log.info(
            "backfill plan",
            extra={
                "targets": len(targets),
                "pending_chunks": len(chunks),
                "by_timeframe": dict(by_tf),
                "already_settled": len(settled),
            },
        )
        if args.plan:
            return 0

        result = await run_backfill(
            rt.engine,
            rt.provider,
            chunks,
            today,
            cfg.settle_days,
            args.workers or cfg.workers,
        )
        async with rt.engine.begin() as conn:
            await repo.record_system_event(
                conn,
                "ERROR" if result.failed else "INFO",
                "backfill",
                "backfill run finished",
                {
                    "planned": result.planned,
                    "fetched": result.fetched,
                    "rows": result.rows,
                    "failed": len(result.failed),
                    "seconds": round(result.seconds),
                    "requests": rt.provider.requests,
                },
            )
            if args.compress:
                compressed = await conn.scalar(
                    text(
                        "SELECT count(compress_chunk(c, if_not_compressed => true)) "
                        "FROM show_chunks('candles', older_than => INTERVAL '30 days') c"
                    )
                )
                log.info("compressed chunks", extra={"chunks": compressed})
        log.info(
            "backfill finished",
            extra={
                "fetched": result.fetched,
                "rows": result.rows,
                "rows_by_timeframe": result.rows_by_timeframe,
                "failed": len(result.failed),
                "seconds": round(result.seconds),
            },
        )
        for chunk, error in result.failed[:20]:
            log.error(
                "failed chunk",
                extra={
                    "instrument_key": chunk.instrument_key,
                    "timeframe": chunk.timeframe,
                    "chunk_start": chunk.span.start.isoformat(),
                    "error": error[:200],
                },
            )
        return 1 if result.failed else 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument(
        "--from",
        dest="minute_from",
        type=date.fromisoformat,
        help="first date for 1-minute candles (default: config data.backfill.minute_from)",
    )
    p.add_argument("--only", nargs="+", metavar="KEY", help="restrict to these instrument keys")
    p.add_argument("--extra", nargs="+", metavar="KEY", help="also fetch 1d and 1m for these keys")
    p.add_argument("--timeframes", nargs="+", choices=["1d", "1m"])
    p.add_argument("--workers", type=int)
    p.add_argument("--plan", action="store_true", help="print the plan and exit")
    p.add_argument(
        "--refetch", action="store_true", help="fetch settled chunks again (use with --only)"
    )
    p.add_argument(
        "--compress", action="store_true", help="compress candle chunks older than 30 days at end"
    )
    return p.parse_args(argv)


if __name__ == "__main__":
    sys.exit(asyncio.run(main(parse_args())))
