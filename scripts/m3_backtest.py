"""Phase 6: Module 3 backtest with modelled premiums, portfolio pass and benchmark.

    uv run python scripts/m3_backtest.py [--from 2022-01-01] [--to YYYY-MM-DD]
                                         [--alt-capital 2000000] [--out reports/backtest]

Writes ``m3_report.md`` and ``m3_trades.csv`` (every setup, sized by grade) and stores every
graded setup under a ``bt-M3-…`` run id.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from collections import Counter
from datetime import date
from decimal import Decimal
from pathlib import Path

from algo.backtest.m3 import load_m3, m3_benchmark, run_m3
from algo.backtest.metrics import Trade, compute
from algo.backtest.report import ALERTABLE, write_report
from algo.backtest.runner import RunResult, risk_amount
from algo.core.clock import SystemClock, today_ist
from algo.core.settings import AppConfig, load_settings
from algo.modules.m3_nifty_options import M3NiftyOptions
from algo.storage import repo
from algo.storage.db import make_engine


def section(res_portfolio: list[Trade], decisions: Counter[str], config: AppConfig) -> str:
    def risk(t: Trade) -> float:
        return float(risk_amount(config, "M3", t.grade))

    m = compute(res_portfolio, float(config.capital), risk)
    win = (m.win_rate or 0) * 100
    lines = [
        "",
        "## Portfolio pass (risk manager: daily cap 2, grade A only after a loss or on a "
        "neutral bias, cost gate, daily loss stop)",
        "",
        "| Decision | Setups |",
        "|---|---|",
        *(f"| {k} | {v} |" for k, v in decisions.most_common()),
        "",
        f"Trades {m.trades} · win {win:.1f}% · mean R {m.mean_r or 0:.3f} · PF "
        f"{m.profit_factor or 0:.2f} · max DD {m.max_dd_pct or 0:.1f}% of capital "
        f"({m.max_dd_r or 0:.1f}R) · net ₹{m.net_pnl:,.0f}",
        "",
        "## Module 3 notes",
        "",
        "- Premiums are **modelled** (Black-Scholes, vol = India VIX previous close, no "
        "intraday IV changes, no bid-ask spread data; slippage 1 tick + 0.5% per side). Real "
        "premium behaviour (IV crush, skew, spreads) is validated only in paper trading.",
        "- Chain-based score items (OI shift, PCR change, IV percentile, walls) are 0: no "
        "option-chain history exists yet, so results with and without them are identical.",
        "- Setup B needs futures VWAP, which exists only from late Aug 2026 (D-022).",
        "- Weekly expiry: Thursday until 2025-08-31, Tuesday from 2025-09-01 (D-043); lot "
        f"size {config.m3.backtest_lot_size} throughout.",
    ]
    return "\n".join(lines)


async def main(args: argparse.Namespace) -> int:
    settings = load_settings()
    config = settings.config
    url = settings.secrets.database_url
    if url is None:  # pragma: no cover
        return 2
    engine = make_engine(url.get_secret_value())
    start = date.fromisoformat(args.from_)
    end = date.fromisoformat(args.to) if args.to else today_ist(SystemClock())
    try:
        d = await load_m3(engine, start, end)
        res = await run_m3(d, config, start, end)
        module = M3NiftyOptions(config.m3, config.modules["M3"].version, config.config_hash)
        bench = m3_benchmark(res, d, config, module)
        run = RunResult("M3", start, end, res.graded, res.trades)
        stamp = SystemClock().now().strftime("%Y%m%dT%H%M%S")
        run_id = f"bt-M3-{stamp}"
        async with engine.begin() as conn:
            await repo.upsert_setups(conn, res.graded, run_id, "backtest")
        md, _ = write_report(run, config, Path(args.out), run_id, None, bench)
        extra = section(res.portfolio, Counter(res.decisions.values()), config)
        if args.alt_capital:
            alt_cfg = config.model_copy(update={"capital": Decimal(args.alt_capital)})
            alt = await run_m3(d, alt_cfg, start, end)
            cap = f"₹{args.alt_capital:,.0f}"
            extra += f"\n\n### Same rules at capital {cap} (one lot fits the risk %)\n"
            extra += (
                section(alt.portfolio, Counter(alt.decisions.values()), alt_cfg)
                .split("## Module 3 notes")[0]
                .replace("## Portfolio pass", "#### Portfolio pass")
            )
        md.write_text(md.read_text(encoding="utf-8") + extra + "\n", encoding="utf-8")
        ab = [t for t in res.trades if t.grade in ALERTABLE]
        print(
            f"M3 report: {md} · setups {len(res.graded)} · A+B trades {len(ab)} · "
            f"portfolio {len(res.portfolio)} · no contract {res.no_contract}"
        )
    finally:
        await engine.dispose()
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from", dest="from_", default="2022-01-01")
    parser.add_argument("--to")
    parser.add_argument("--alt-capital", type=int, default=2_000_000)
    parser.add_argument("--out", default="reports/backtest")
    sys.exit(asyncio.run(main(parser.parse_args())))
