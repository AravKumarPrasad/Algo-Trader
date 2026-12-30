"""Owner request (2 Nov 2026): option BUYING only, last 2 years, on the indices (M3: Nifty,
BankNifty, Sensex) and on the Nifty 100 stocks (M1 and M2 setups expressed as bought calls /
puts, D-047). Writes ``reports/backtest/nifty100_options_2y.md``.

    uv run python scripts/nifty100_options_backtest.py [--from 2024-11-01] [--to 2026-10-30]
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import sys
from collections.abc import Sequence
from datetime import date, timedelta
from pathlib import Path

import httpx
from sqlalchemy import text

from algo.backtest.m3 import SPECS, TUESDAY_FROM, load_m3, monthly_last, run_m3
from algo.backtest.metrics import Trade
from algo.backtest.portfolio import portfolio_m1, portfolio_m2
from algo.backtest.runner import load_m1, load_m2, risk_amount, run_m1, run_m2
from algo.backtest.stock_options import M1_STYLE, M2_STYLE, OptionStyle, as_option
from algo.core.settings import AppConfig, load_settings
from algo.modules.m1_swing import M1Swing
from algo.modules.m2_stocks_in_play import M2StocksInPlay
from algo.storage import repo
from algo.storage.db import make_engine

NIFTY100_CSV = "https://www.niftyindices.com/IndexConstituent/ind_nifty100list.csv"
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
    sign = "+" if net >= 0 else "−"  # noqa: RUF001 - real minus sign
    return (
        f"| {strategy} | {name} | {len(filled)} | {len(wins) / len(filled) * 100:.0f}% | "
        f"{sum(t.r_net for t in filled) / len(filled):+.2f} | {sign}₹{abs(net):,.0f} | {pf} | "
        f"₹{dd:,.0f} |"
    )


def nifty100() -> list[str]:
    r = httpx.get(NIFTY100_CSV, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
    r.raise_for_status()
    return [x["Symbol"].strip() for x in csv.DictReader(r.text.splitlines())]


def options(
    trades: Sequence[Trade],
    run: object,
    series: dict[str, object],
    keys: dict[str, str],
    lots: dict[str, int],
    expiries: list[date],
    cal: object,
    config: AppConfig,
    module: str,
    style: OptionStyle,
    force_one_lot: bool = False,
) -> tuple[list[Trade], int, int]:
    out, skipped, minimum = [], 0, 0
    for t in trades:
        key = keys.get(t.symbol)
        if key is None or key not in series or key not in lots or not t.filled:
            skipped += 1
            continue
        res = as_option(
            t,
            run.replayed[t.setup_id],
            series[key],
            lots[key],
            expiries,
            cal,  # type: ignore[attr-defined]
            config,
            risk_amount(config, module, t.grade),
            style,
            force_one_lot,
        )  # type: ignore[arg-type]
        if res is None:
            skipped += 1
            continue
        minimum += res.one_lot_minimum
        out.append(res.trade)
    return out, skipped, minimum


async def main(args: argparse.Namespace) -> int:
    settings = load_settings()
    config = settings.config
    url = settings.secrets.database_url
    if url is None:  # pragma: no cover
        return 2
    start, end = date.fromisoformat(args.from_), date.fromisoformat(args.to)
    engine = make_engine(url.get_secret_value())
    ab = ("A", "B")
    symbols = await asyncio.to_thread(nifty100)
    lines = [
        f"# Option buying only, {start} → {end}: indices (M3) and Nifty 100 stocks (M1, M2)",
        "",
        "After all costs and slippage; capital ₹5,00,000; configured risk per alert with the "
        "paper one-lot minimum (≤ 1% of capital). Premiums are modelled (Black-Scholes): indices "
        "with India VIX (BankNifty x 1.2), stocks with 20-day realised vol x 1.2. Stops, targets "
        "and trails follow the underlying (strategy §2).",
        "",
        HEAD,
    ]
    notes: list[str] = []
    try:
        async with engine.connect() as conn:
            keys = await repo.equity_keys_for_symbols(conn, symbols)
            lot_rows = await conn.execute(
                text(
                    "SELECT DISTINCT ON (underlying_key) underlying_key, lot_size FROM instruments "
                    "WHERE segment = 'NSE_FO' AND instrument_type = 'FUT' AND lot_size IS NOT NULL "
                    "ORDER BY underlying_key, last_seen DESC, expiry"
                )
            )
            lots = {r.underlying_key: int(r.lot_size) for r in lot_rows}
        universe = set(keys.values())
        notes.append(
            f"Nifty 100 symbols found: {len(keys)}/100; with F&O lot size: "
            f"{len(universe & set(lots))}."
        )

        for name in ("NIFTY", "BANKNIFTY", "SENSEX"):
            d3 = await load_m3(engine, start, end, SPECS[name])
            res = await run_m3(d3, config, start, end)
            lines.append(
                row("M3 all setups", f"{name} options", [t for t in res.trades if t.grade in ab])
            )
            lines.append(row("M3 with risk rules", f"{name} options", res.portfolio))
        cal = d3.calendar
        expiries = monthly_last(
            d3.sessions, end + timedelta(days=90), lambda d: 1 if d >= TUESDAY_FROM else 3
        )

        d1 = await load_m1(engine, start, config)
        run1 = await run_m1(d1, config, start, end, scan_keys=universe)
        pf1 = portfolio_m1(
            run1,
            run1.series,
            d1.sessions,
            M1Swing(config.m1, config.modules["M1"].version, config.config_hash),
            config,
            d1.sector_of,
        )
        m1_ab = [t for t in run1.trades if t.grade in ab]
        passed1 = {t.setup_id for t in pf1.trades if t.filled}
        o1, s1, n1 = options(
            m1_ab, run1, run1.series, keys, lots, expiries, cal, config, "M1", M1_STYLE
        )
        lines.append(row("**M1 call/put buying, all setups**", "**Nifty 100**", o1))
        lines.append(
            row(
                "**M1 call/put buying, with risk rules**",
                "**Nifty 100**",
                [t for t in o1 if t.setup_id in passed1],
            )
        )
        f1, _, _ = options(
            m1_ab,
            run1,
            run1.series,
            keys,
            lots,
            expiries,
            cal,
            config,
            "M1",
            M1_STYLE,
            force_one_lot=True,
        )
        lines.append(row("M1 call/put buying, 1 lot each (needs > ₹5L capital)", "Nifty 100", f1))
        lines.append(
            row(
                "M1 call/put buying, 1 lot each, risk-rule setups only",
                "Nifty 100",
                [t for t in f1 if t.setup_id in passed1],
            )
        )
        lines.append(row("M1 stock (for comparison), with risk rules", "Nifty 100", pf1.trades))
        notes.append(
            f"M1: {s1} A/B setups were skipped: some never triggered; for the rest one lot of the "
            f"option risked more than 1% of ₹5L (wide swing stop, large stock lots); "
            f"{n1} used the one-lot minimum. The '1 lot each' rows ignore that limit."
        )

        d2 = await load_m2(engine, start, config)
        run2 = await run_m2(engine, d2, config, start, end, universe=universe)
        pf2 = portfolio_m2(
            run2,
            d2,
            M2StocksInPlay(config.m2, config.modules["M2"].version, config.config_hash),
            config,
        )
        m2_ab = [t for t in run2.trades if t.grade in ab]
        passed2 = {t.setup_id for t in pf2.trades if t.filled}
        o2, s2, n2 = options(
            m2_ab, run2, d2.stocks, keys, lots, expiries, cal, config, "M2", M2_STYLE
        )
        lines.append(row("**M2 call+put buying, all setups**", "**Nifty 100**", o2))
        lines.append(
            row(
                "**M2 put buying (shorts, v1.2)**",
                "**Nifty 100**",
                [t for t in o2 if t.direction == "SHORT"],
            )
        )
        lines.append(
            row(
                "**M2 put buying, with risk rules**",
                "**Nifty 100**",
                [t for t in o2 if t.setup_id in passed2],
            )
        )
        lines.append(row("M2 stock (for comparison), with risk rules", "Nifty 100", pf2.trades))
        notes.append(f"M2: {s2} setups had no tradable option; {n2} used the one-lot minimum.")

        per_stock = []
        for mod, opts in (("M1 (1 lot)", f1), ("M2", o2)):
            by_sym: dict[str, list[Trade]] = {}
            for t in opts:
                by_sym.setdefault(t.symbol, []).append(t)
            ranked = sorted(by_sym.items(), key=lambda kv: -sum(t.net_pnl for t in kv[1]))
            per_stock += [row(f"{mod} options", sym, ts) for sym, ts in ranked]
    finally:
        await engine.dispose()
    lines += [
        "",
        "## Per stock (option buying, all grade A/B setups, best first)",
        "",
        HEAD,
        *per_stock,
        "",
        "## Notes",
        "",
        *(f"- {n}" for n in notes),
        "- Stock option spreads are wider than the modelled slippage for many Nifty 100 "
        "names; real results would be worse for illiquid strikes.",
        "- Lot sizes are today's (instrument master), not historical. The Nifty 100 list "
        "is today's, not point-in-time.",
    ]
    text_out = "\n".join(lines) + "\n"
    print(text_out)
    out = Path(args.out)
    await asyncio.to_thread(out.parent.mkdir, parents=True, exist_ok=True)
    await asyncio.to_thread(out.write_text, text_out, "utf-8")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from", dest="from_", default="2024-11-01")
    parser.add_argument("--to", default="2026-10-30")
    parser.add_argument("--out", default="reports/backtest/nifty100_options_2y.md")
    sys.exit(asyncio.run(main(parser.parse_args())))
