"""Layer 0 context for the last N trading days (Phase 2 acceptance), stored to
``market_context_daily``.

    uv run python scripts/context_report.py [--days 20] [--dry-run] [--out reports/context.md]

Each day uses only daily candles from before it; the 09:45 bias uses stored Nifty
1-minute candles of that day. Trading days are the stored Nifty daily sessions.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

from sqlalchemy import text

from algo.context.layer0 import Layer0
from algo.context.service import load_layer0, store_layer0
from algo.core.clock import SystemClock
from algo.core.settings import load_settings
from algo.reference.instruments import NIFTY_INDEX_KEY
from algo.storage.db import make_engine


def fmt(value: float | None, digits: int = 1) -> str:
    return "-" if value is None else f"{value:,.{digits}f}"


def row(ctx: Layer0, threshold_mult: float) -> str:
    highs = " → ".join(fmt(s.price) for s in ctx.trend.swing_highs) or "-"
    lows = " → ".join(fmt(s.price) for s in ctx.trend.swing_lows) or "-"
    threshold = None if ctx.expected_move is None else threshold_mult * ctx.expected_move
    return (
        f"| {ctx.day} | {ctx.data_through or '-'} | {ctx.trend_state} | {highs} | {lows} "
        f"| {fmt(ctx.nifty_prev_close)} | {fmt(ctx.vix, 2)} | {fmt(ctx.vix_pct)} "
        f"| {ctx.vix_state or '-'} | {fmt(ctx.expected_move)} | {fmt(ctx.spot_0945)} "
        f"| {fmt(ctx.move_0945)} | ±{fmt(threshold)} | {ctx.day_bias or '-'} |"
    )


HEADER = (
    "| Day | Data through | Trend | Swing highs | Swing lows | Nifty prev close | VIX "
    "| VIX pct | VIX state | Exp. move | Spot 09:45 | Move | Threshold | Bias |\n"
    "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"
)


async def main(args: argparse.Namespace) -> int:
    settings = load_settings()
    url = settings.secrets.database_url
    if url is None:  # pragma: no cover - load_settings already required it
        return 2
    engine = make_engine(url.get_secret_value())
    clock = SystemClock()
    try:
        async with engine.connect() as conn:
            days = [
                r.d
                for r in await conn.execute(
                    text(
                        "SELECT (ts AT TIME ZONE 'Asia/Kolkata')::date AS d FROM candles "
                        "WHERE instrument_key = :k AND timeframe = '1d' "
                        "ORDER BY ts DESC LIMIT :n"
                    ),
                    {"k": NIFTY_INDEX_KEY, "n": args.days},
                )
            ][::-1]
        lines = [HEADER]
        for day in days:
            ctx = await load_layer0(engine, day, settings.config, use_stored_intraday=True)
            if not args.dry_run:
                await store_layer0(engine, ctx, clock.now())
            lines.append(row(ctx, float(settings.config.context.day_bias_threshold)))
    finally:
        await engine.dispose()
    report = "\n".join(lines)
    print(report)
    if args.out:
        out = Path(args.out)
        content = f"# Layer 0 context, last {len(days)} sessions\n\n{report}\n"
        await asyncio.to_thread(out.parent.mkdir, parents=True, exist_ok=True)
        await asyncio.to_thread(out.write_text, content, "utf-8")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=20)
    parser.add_argument("--dry-run", action="store_true", help="print only; do not store")
    parser.add_argument("--out", help="also write the table to this markdown file")
    sys.exit(asyncio.run(main(parser.parse_args())))
