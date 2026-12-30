"""Owner request (2 Nov 2026): M3 on Nifty / BankNifty / Sensex and M1 + M2 on the top 20 Nifty
stocks over the last 2 years, as one table of results after costs.

    uv run python scripts/universe_backtest.py [--from 2024-11-01] [--to 2026-10-30]

- "All setups" rows: every grade A/B setup traded at the configured risk (no caps).
- "With risk rules" rows: through the risk manager and paper broker (daily caps, duplicates,
  loss stops, swing/sector caps, M2 shorts-only, M3 paper one-lot minimum).
- ₹ figures use capital ₹5,00,000 and the configured risk per alert. Index option premiums are
  modelled (Black-Scholes, India VIX; BankNifty VIX * 1.2), see D-043 / D-046.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from algo.backtest.m3 import SPECS, load_m3, run_m3
from algo.backtest.metrics import Trade
from algo.backtest.portfolio import portfolio_m1, portfolio_m2
from algo.backtest.runner import load_m1, load_m2, run_m1, run_m2
from algo.core.settings import load_settings
from algo.modules.m1_swing import M1Swing
from algo.modules.m2_stocks_in_play import M2StocksInPlay
from algo.storage import repo
from algo.storage.db import make_engine

TOP20 = [
    "HDFCBANK", "ICICIBANK", "RELIANCE", "INFY", "BHARTIARTL", "LT", "ITC", "TCS", "AXISBANK",
    "SBIN", "KOTAKBANK", "M&M", "BAJFINANCE", "HINDUNILVR", "SUNPHARMA", "HCLTECH", "NTPC",
    "MARUTI", "ULTRACEMCO", "TITAN",
]  # fmt: skip
HEAD = (
    "| Strategy | Instrument | Trades | Win % | Avg R | Net P&L ₹ | Profit factor "
    "| Max drawdown ₹ |\n|---|---|---|---|---|---|---|---|"
)


def row(strategy: str, name: str, trades: Sequence[Trade]) -> str:
    filled = sorted(
        (t for t in trades if t.filled), key=lambda t: (t.exit_ts or t.entry_ts, t.setup_id)
    )
    if not filled:
        return f"| {strategy} | {name} | 0 | - | - | 0 | - | 0 |"
    wins = [t.net_pnl for t in filled if t.net_pnl > 0]
    losses = [-t.net_pnl for t in filled if t.net_pnl < 0]
    pf = f"{sum(wins) / sum(losses):.2f}" if losses else "∞"
    equity = peak = dd = 0.0
    for t in filled:
        equity += t.net_pnl
        peak = max(peak, equity)
        dd = max(dd, peak - equity)
    net = sum(t.net_pnl for t in filled)
    avg_r = sum(t.r_net for t in filled) / len(filled)
    win = len(wins) / len(filled) * 100
    sign = "+" if net >= 0 else "\u2212"  # minus sign
    return (
        f"| {strategy} | {name} | {len(filled)} | {win:.0f}% | {avg_r:+.2f} | "
        f"{sign}₹{abs(net):,.0f} | {pf} | ₹{dd:,.0f} |"
    )


async def main(args: argparse.Namespace) -> int:
    settings = load_settings()
    config = settings.config
    url = settings.secrets.database_url
    if url is None:  # pragma: no cover
        return 2
    start, end = date.fromisoformat(args.from_), date.fromisoformat(args.to)
    engine = make_engine(url.get_secret_value())
    ab = ("A", "B")
    lines = [
        f"# Backtest {start} → {end}: M3 on index options, M1 + M2 on the top 20 Nifty stocks",
        "",
        "After all costs and slippage, capital ₹5,00,000, configured risk per alert "
        "(M1 A 1% / B 0.5%; M2 and M3 A 0.5% / B 0.25%; M3 paper one-lot minimum).",
        "",
        HEAD,
    ]
    try:
        async with engine.connect() as conn:
            keys = await repo.equity_keys_for_symbols(conn, TOP20)
        top = set(keys.values())
        missing = sorted(set(TOP20) - set(keys))

        # M3 on the three indices
        for name in ("NIFTY", "BANKNIFTY", "SENSEX"):
            d3 = await load_m3(engine, start, end, SPECS[name])
            res = await run_m3(d3, config, start, end)
            lines.append(
                row("M3 all setups", f"{name} options", [t for t in res.trades if t.grade in ab])
            )
            lines.append(row("M3 with risk rules", f"{name} options", res.portfolio))

        # M1 on the top 20
        d1 = await load_m1(engine, start, config)
        run1 = await run_m1(d1, config, start, end, scan_keys=top)
        m1 = M1Swing(config.m1, config.modules["M1"].version, config.config_hash)
        pf1 = portfolio_m1(run1, run1.series, d1.sessions, m1, config, d1.sector_of)
        m1_ab = [t for t in run1.trades if t.grade in ab]
        stock_rows = []
        for sym in sorted(keys):
            ts = [t for t in m1_ab if t.symbol == sym]
            stock_rows.append(row("M1 all setups", sym, ts))
        lines.append(row("**M1 all setups**", "**Top 20 total**", m1_ab))
        lines.append(row("**M1 with risk rules**", "**Top 20 total**", pf1.trades))

        # M2 on the top 20
        d2 = await load_m2(engine, start, config)
        run2 = await run_m2(engine, d2, config, start, end, universe=top)
        m2 = M2StocksInPlay(config.m2, config.modules["M2"].version, config.config_hash)
        pf2 = portfolio_m2(run2, d2, m2, config)
        m2_ab = [t for t in run2.trades if t.grade in ab]
        m2_short = [t for t in m2_ab if t.direction == "SHORT"]
        lines.append(row("**M2 all setups (long + short)**", "**Top 20 total**", m2_ab))
        lines.append(row("**M2 all setups (shorts, v1.2)**", "**Top 20 total**", m2_short))
        lines.append(row("**M2 with risk rules**", "**Top 20 total**", pf2.trades))
        for sym in sorted(keys):
            stock_rows.append(row("M2 all setups", sym, [t for t in m2_ab if t.symbol == sym]))
    finally:
        await engine.dispose()
    lines += ["", "## Per stock (grade A/B setups, no caps)", "", HEAD, *stock_rows]
    if missing:
        lines += ["", f"Symbols not found in the instrument master: {', '.join(missing)}"]
    text = "\n".join(lines) + "\n"
    print(text)
    out = Path(args.out)
    await asyncio.to_thread(out.parent.mkdir, parents=True, exist_ok=True)
    await asyncio.to_thread(out.write_text, text, "utf-8")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from", dest="from_", default="2024-11-01")
    parser.add_argument("--to", default="2026-10-30")
    parser.add_argument("--out", default="reports/backtest/universe_2y.md")
    sys.exit(asyncio.run(main(parser.parse_args())))
