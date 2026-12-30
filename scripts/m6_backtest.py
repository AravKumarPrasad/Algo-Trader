"""Module 6 backtest report (docs/strategy_m6_trend_day.md §8).

    uv run python scripts/m6_backtest.py [--from 2022-02-01] [--to 2026-11-20] [--quick]

Writes ``reports/backtest/m6_trend_day.md`` and a CSV of every base-run trade.
In-sample is everything before 1 Jan 2025, out-of-sample from that day. Rules were chosen
on the in-sample period; the out-of-sample columns are shown next to them, never optimised.
``--quick`` skips the sensitivity runs.
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import math
import statistics
import sys
from collections import Counter
from collections.abc import Callable, Sequence
from datetime import date, time
from decimal import Decimal
from pathlib import Path

from algo.backtest.m6 import M6_SPECS, Clock, M6Data, M6Trade, load_m6, random_direction, run_m6
from algo.core.settings import AppConfig, M6Params, load_settings
from algo.storage.db import make_engine

OOS_FROM = date(2025, 1, 1)
TIERS = ("starter", "top_up", "full")
Pick = Callable[[M6Trade], bool]


def is_a(t: M6Trade) -> bool:
    """The positions the strategy opens (starter, top-up or full)."""
    return t.traded


def in_sample(t: M6Trade) -> bool:
    return t.trade.signal_day < OOS_FROM


def stats(ts: Sequence[M6Trade]) -> dict[str, float]:
    r = [t.trade.r_net for t in ts]
    pct = [t.ret_pct for t in ts]
    if not r:
        return {"n": 0}
    wins = sum(x for x in r if x > 0)
    losses = -sum(x for x in r if x < 0)
    sd = statistics.stdev(r) if len(r) > 1 else 0.0
    return {
        "n": len(r),
        "win": 100 * sum(x > 0 for x in r) / len(r),
        "r": statistics.fmean(r),
        "pct": statistics.fmean(pct),
        "pf": wins / losses if losses > 0 else math.inf,
        "t": statistics.fmean(r) / (sd / math.sqrt(len(r))) if sd > 0 else 0.0,
        "hold": statistics.fmean(float(t.facts["minutes_in_trade"]) for t in ts),  # type: ignore[arg-type]
    }


def cell(ts: Sequence[M6Trade]) -> str:
    s = stats(ts)
    if not s["n"]:
        return "0 | - | - | - | - | -"
    return (
        f"{s['n']:.0f} | {s['win']:.0f}% | {s['r']:+.3f} | {s['pct']:+.1f}% | "
        f"{s['pf']:.2f} | {s['t']:+.1f}"
    )


HEAD = "Trades | Win | Mean R | Mean % of premium | PF | t"
SEP = "---|---|---|---|---|---"


def both(label: str, ts: Sequence[M6Trade]) -> str:
    a = [t for t in ts if in_sample(t)]
    b = [t for t in ts if not in_sample(t)]
    return f"| {label} | {cell(a)} | {cell(b)} |"


def table(title: str, rows: list[tuple[str, Sequence[M6Trade]]]) -> list[str]:
    return [
        f"### {title}",
        "",
        f"| | In-sample (to Dec 2024): {HEAD} | Out-of-sample (2025-26): {HEAD} |",
        f"|---|{SEP}|{SEP}|",
        *(both(label, ts) for label, ts in rows),
        "",
    ]


async def run_all(
    datas: dict[str, M6Data],
    config: AppConfig,
    start: date,
    end: date,
    params: M6Params | None = None,
    clock: Clock = "session",
) -> list[M6Trade]:
    results = await run_m6(datas, config, start, end, params, clock)
    return [t for r in results for t in r.trades]


def with_slippage(config: AppConfig, pct: str) -> AppConfig:
    slipcfg = config.costs.option_slippage.model_copy(update={"pct_of_premium": Decimal(pct)})
    return config.model_copy(
        update={"costs": config.costs.model_copy(update={"option_slippage": slipcfg})}
    )


def drawdown(pnls: Sequence[float]) -> float:
    peak = total = worst = 0.0
    for x in pnls:
        total += x
        peak = max(peak, total)
        worst = max(worst, peak - total)
    return worst


def day_pnl(ts: Sequence[M6Trade]) -> list[float]:
    by: dict[date, float] = {}
    for t in ts:
        by[t.trade.signal_day] = by.get(t.trade.signal_day, 0.0) + t.trade.net_pnl
    return [by[d] for d in sorted(by)]


def account_row(label: str, ts: Sequence[M6Trade]) -> str:
    cells = []
    for pick in (in_sample, lambda t: not in_sample(t)):
        sized = [t for t in ts if pick(t) and t.lots > 0]
        days = day_pnl(sized)
        wins = 100 * sum(t.trade.net_pnl > 0 for t in sized) / max(len(sized), 1)
        cells.append(
            f"{len(sized)} | {wins:.0f}% | {sum(days):+,.0f} | {drawdown(days):,.0f} | "
            f"{min(days, default=0):+,.0f}"
        )
    return f"| {label} | {cells[0]} | {cells[1]} |"


ACCOUNT_HEAD = [
    "| | In-sample: Positions | Win | Net ₹ | Max drawdown ₹ | Worst day ₹ | "
    "Out-of-sample: Positions | Win | Net ₹ | Max drawdown ₹ | Worst day ₹ |",
    "|---|---|---|---|---|---|---|---|---|---|---|",
]


def account(ts: Sequence[M6Trade], capital: float) -> list[str]:
    a = [t for t in ts if is_a(t)]
    sized = [t for t in a if t.lots > 0]
    lines = [
        f"### Account view: ₹{capital:,.0f}, sized by the M6 risk rules",
        "",
        f"{len(sized)} of {len(a)} positions could be sized; the rest were skipped by the "
        "one-lot or the daily risk limit. Drawdown and worst day are on daily totals.",
        "",
        *ACCOUNT_HEAD,
        account_row("**All**", a),
        *(
            account_row(n, [t for t in a if t.trade.symbol == n])
            for n in sorted({t.trade.symbol for t in a})
        ),
        *(account_row(f"Tier: {tier}", [t for t in a if t.tier == tier]) for tier in TIERS),
        "",
        "| Year | Positions | Win | Net ₹ | Losing months |",
        "|---|---|---|---|---|",
    ]
    for y in sorted({t.trade.signal_day.year for t in sized}):
        sub = [t for t in sized if t.trade.signal_day.year == y]
        months: dict[int, float] = {}
        for t in sub:
            months[t.trade.signal_day.month] = months.get(t.trade.signal_day.month, 0.0) + (
                t.trade.net_pnl
            )
        lines.append(
            f"| {y} | {len(sub)} | {100 * sum(t.trade.net_pnl > 0 for t in sub) / len(sub):.0f}% | "
            f"{sum(t.trade.net_pnl for t in sub):+,.0f} | "
            f"{sum(v < 0 for v in months.values())} of {len(months)} |"
        )
    return [*lines, ""]


async def main(args: argparse.Namespace) -> int:
    settings = load_settings()
    config = settings.config
    start, end = date.fromisoformat(args.from_), date.fromisoformat(args.to)
    engine = make_engine(settings.secrets.database_url.get_secret_value())
    datas = {name: await load_m6(engine, M6_SPECS[name], start, end) for name in config.m6.indices}
    await engine.dispose()
    p = config.m6
    base = await run_all(datas, config, start, end)
    a = [t for t in base if is_a(t)]
    capital = float(config.capital)
    lines = [
        f"# Module 6 (trend-day option buying): backtest {start} → {end}",
        "",
        f"Config `{config.config_hash}`, M6 v{config.modules['M6'].version}. Spot 1-minute data "
        "replayed through the live module; premiums are modelled (Black-Scholes on India VIX, "
        f"session clock with {p.session_share:.0%} of a day's decay inside market hours); "
        "all slippage and charges included. R = "
        f"{p.premium_stop_pct:.0f}% of the premium paid. Results are per trade on one lot unless "
        "the table says rupees. A grade A setup (both filters hold) opens a starter position at "
        f"{p.starter_risk_pct:g}% risk; when {p.min_confirming_indices} indices have fired a "
        f"grade A setup the same way, starters are topped up and new positions open at "
        f"{p.risk_pct:g}% risk. Each position is one row. Grade C setups are stored, not traded.",
        "",
        "## 1. Result",
        "",
        *table(
            "The positions",
            [
                ("**All four indices**", a),
                *((name, [t for t in a if t.trade.symbol == name]) for name in datas),
                *((f"Tier: {tier}", [t for t in a if t.tier == tier]) for tier in TIERS),
                (
                    "Starters on days never confirmed",
                    [t for t in a if t.tier == "starter" and not t.facts["day_confirmed"]],
                ),
                ("Calls (break up)", [t for t in a if t.trade.direction == "LONG"]),
                ("Puts (break down)", [t for t in a if t.trade.direction == "SHORT"]),
            ],
        ),
    ]
    bench = [
        (label, random_direction([t for t in a if pick(t)]), stats([t for t in a if pick(t)]))
        for label, pick in (("In-sample", in_sample), ("Out-of-sample", lambda t: not in_sample(t)))
    ]
    lines += [
        "### Against random direction",
        "",
        "Each signal is also traded the opposite way. 200 runs pick the signal or its opposite "
        "at random; the strategy should beat the 95th percentile of those runs.",
        "",
        "| Period | Strategy mean R | Random mean R | Random 95th percentile | Beats it |",
        "|---|---|---|---|---|",
    ]
    for label, rd, s in bench:
        if rd is not None and s["n"]:
            lines.append(
                f"| {label} | {s['r']:+.3f} | {rd[0]:+.3f} | {rd[1]:+.3f} | "
                f"{'yes' if s['r'] > rd[1] else 'no'} |"
            )
    lines += [
        "",
        *table(
            "What the filters do (grade C rows are one lot from the own signal, not traded)",
            [
                ("**The positions (grade A)**", a),
                (
                    "C: first break before 10:05",
                    [t for t in base if not t.facts["signal_time_ok"]],
                ),
                (
                    "C: previous day's range too wide",
                    [t for t in base if t.facts["signal_time_ok"] and not t.facts["prev_range_ok"]],
                ),
                ("Every break, no filter", base),
            ],
        ),
        *table(
            "By year (the positions, all indices)",
            [(str(y), [t for t in a if t.trade.signal_day.year == y]) for y in range(2022, 2027)],
        ),
        *table(
            "By exit (the positions)",
            [
                (reason, [t for t in a if t.trade.exit_reason == reason])
                for reason in sorted({str(t.trade.exit_reason) for t in a})
            ],
        ),
        *account(base, capital),
    ]
    if not args.quick:
        lines += ["## 2. Sensitivity (the positions, all indices)", ""]

        async def variant(**kw: object) -> list[M6Trade]:
            ts = await run_all(datas, config, start, end, p.model_copy(update=kw))
            return [t for t in ts if is_a(t)]

        rows: list[tuple[str, Sequence[M6Trade]]] = [("**Base**", a)]
        for label, kw in (
            ("Band 1.0x (first version)", {"band_mult": 1.0}),
            ("Band 1.25x", {"band_mult": 1.25}),
            ("Band 1.75x", {"band_mult": 1.75}),
            ("Band 2.0x", {"band_mult": 2.0}),
            ("Range filter 1.15", {"max_prev_range_ratio": 1.15}),
            ("Range filter 1.5", {"max_prev_range_ratio": 1.5}),
            ("Range filter off", {"max_prev_range_ratio": 99.0}),
            ("Earliest signal 09:45 (off)", {"earliest_signal": time(9, 45)}),
            ("Earliest signal 10:15", {"earliest_signal": time(10, 15)}),
            ("Last signal 13:30", {"last_signal": time(13, 30)}),
            ("Delta 0.45", {"delta_target": 0.45}),
            ("Delta 0.65", {"delta_target": 0.65}),
            ("Expiry day allowed", {"min_expiry_trading_days": 0}),
            ("At least 2 days to expiry", {"min_expiry_trading_days": 2}),
            ("Premium stop 50%", {"premium_stop_pct": 50.0}),
            ("Premium stop 25%", {"premium_stop_pct": 25.0}),
            ("Confirmation by 2 indices", {"min_confirming_indices": 2}),
            ("Confirmation by all 4 indices", {"min_confirming_indices": 4}),
        ):
            rows.append((label, await variant(**kw)))
        lines += table("Rules (R is always the variant's own stop distance)", rows)
        lines += ["### Sizing choices: account view (₹)", "", *ACCOUNT_HEAD]
        lines.append(account_row("**Base**", a))
        v11 = {"starter_risk_pct": 0.0, "risk_pct": 1.0, "one_lot_max_risk_pct": 1.0}
        for label, kw in (
            ("v1.1: 1% risk, no starter", {**v11, "max_day_risk_pct": 99.0}),
            ("2% risk, no starter", {"starter_risk_pct": 0.0}),
            ("3% risk, no starter", {"starter_risk_pct": 0.0, "risk_pct": 3.0,
                                     "one_lot_max_risk_pct": 3.0, "max_day_risk_pct": 9.0}),
            ("Starter 1% (top-up to 2%)", {"starter_risk_pct": 1.0}),
            ("Starter 0.5%, full 3%", {"risk_pct": 3.0, "one_lot_max_risk_pct": 3.0,
                                       "max_day_risk_pct": 9.0}),
            ("Day risk cap 4%", {"max_day_risk_pct": 4.0}),
            ("No day risk cap", {"max_day_risk_pct": 99.0}),
            ("Premium stop 25%", {"premium_stop_pct": 25.0}),
            ("Premium stop 50%", {"premium_stop_pct": 50.0}),
        ):  # fmt: skip
            lines.append(account_row(label, await variant(**kw)))
        lines.append("")
        rows = [("**Base: no target**", a)]
        for label, kw in (
            ("Book all at +0.5R (+25% premium)", {"target_r": 0.5, "target_fraction": 1.0}),
            ("Book all at +1R (+50% premium)", {"target_r": 1.0, "target_fraction": 1.0}),
            ("Book half at +1R, hold the rest", {"target_r": 1.0, "target_fraction": 0.5}),
            ("Book half at +2R, hold the rest", {"target_r": 2.0, "target_fraction": 0.5}),
        ):
            rows.append((label, await variant(**kw)))
        lines += table("Profit targets: win rate against expectancy", rows)
        rows = [("**Base: session clock 50%, slippage 0.5% + 1 tick**", a)]
        for label, kw2 in (
            ("Session share 60%", {"session_share": 0.6}),
            ("Session share 70%", {"session_share": 0.7}),
        ):
            rows.append((label, await variant(**kw2)))
        cal = await run_all(datas, config, start, end, clock="calendar")
        rows.append(("Calendar clock (the M3 report's model)", [t for t in cal if is_a(t)]))
        for pct in ("1.0", "1.5"):
            ts = await run_all(datas, with_slippage(config, pct), start, end)
            rows.append((f"Slippage {pct}% + 1 tick per side", [t for t in ts if is_a(t)]))
        lines += table("Premium model and costs", rows)
    lines += [
        "## Limits",
        "",
        "- Premiums are modelled, not traded prices: one volatility per day (India VIX "
        "previous close), no skew, no intraday change in implied volatility. The session "
        "clock is calibrated on real Nifty premiums of Oct-Nov 2026 only "
        "(`scripts/m6_real_premiums.py`).",
        "- Lot sizes and strike grids are today's for the whole period; BankNifty and FinNifty "
        "have had monthly expiries only since Nov 2024, so their premiums (and one-lot risk) "
        "are larger after that.",
        "- The filters, the exit, the band width, the confirmation rule and the stop were chosen "
        "after looking at 2022-2024; the 2025-26 columns were visible during the research, so "
        "they are a check, not a blind test. Each added rule makes the fit to the past tighter.",
        "- A tighter premium stop earns more rupees only because more lots fit the risk limit; "
        "it relies on stops filling near their level.",
        "- Higher risk per position scales profit and drawdown together. The positions of a "
        "confirmed day are one bet on several indices; the worst-day column is the honest "
        "measure of a bad day.",
        "- One trade per index per day; trades on different indices on the same day are highly "
        "correlated, so the t-values overstate the evidence.",
    ]
    out = Path(args.out)
    await asyncio.to_thread(write_outputs, out, lines, base)
    print("\n".join(lines))
    print("exit reasons:", Counter(t.trade.exit_reason for t in a))
    return 0


def write_outputs(out: Path, lines: list[str], trades: Sequence[M6Trade]) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", "utf-8")
    with out.with_suffix(".csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        keys = sorted({k for t in trades for k in t.facts})
        w.writerow(["setup_id", "symbol", "direction", "grade", "entry_ts", "exit_ts", "entry",
                    "r_net", "ret_pct", "lots", "net_pnl", "exit_reason", "r_flip",
                    *keys])  # fmt: skip
        for t in trades:
            tr = t.trade
            w.writerow([tr.setup_id, tr.symbol, tr.direction, tr.grade, tr.entry_ts, tr.exit_ts,
                        tr.entry, tr.r_net, t.ret_pct, t.lots, tr.net_pnl, tr.exit_reason,
                        t.r_flip, *(t.facts.get(k) for k in keys)])  # fmt: skip


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from", dest="from_", default="2022-02-01")
    parser.add_argument("--to", default="2026-11-20")
    parser.add_argument("--out", default="reports/backtest/m6_trend_day.md")
    parser.add_argument("--quick", action="store_true")
    sys.exit(asyncio.run(main(parser.parse_args())))
