"""Compare structural strategy variants with an in-sample / out-of-sample split (D-038).

    uv run python scripts/compare_variants.py [--module M1|M2|all]

Variants are fixed in advance (below) and judged on the in-sample period first; the
out-of-sample period only confirms. Nothing is stored. Grades A + B, R after costs.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from datetime import date, time
from typing import Any

from algo.backtest.metrics import Trade, compute
from algo.backtest.report import ALERTABLE
from algo.backtest.runner import load_m1, load_m2, risk_amount, run_m1, run_m2
from algo.core.clock import SystemClock, today_ist
from algo.core.settings import AppConfig, load_settings
from algo.storage.db import make_engine

# Round 2 (D-041): candidates fixed before looking at out-of-sample; baseline = config (v1.1)
M1_VARIANTS: dict[str, dict[str, Any]] = {
    "v1.1 (config)": {},
    "M1-d S2 near SMA20 (<= 1.5 ATR)": {"s2_max_extension_atr": 1.5},
    "M1-e breakeven after target": {"breakeven_after_target": True},
    "M1-d+e": {"s2_max_extension_atr": 1.5, "breakeven_after_target": True},
}
M2_VARIANTS: dict[str, dict[str, Any]] = {
    "v1.1 (config)": {},
    "M2-e trail on 5m swings": {"trail_timeframe": "5m"},
}
# Zarattini/Barbon/Aziz-style 5-minute ORB (needs its own opening window)
M2_ORB5: dict[str, Any] = {
    "top_n": 20,
    "trigger_from": time(9, 25),
    "trigger_to": time(15, 0),
    "stop_cap_atr": 0.1,
    "breakeven_r": None,
    "target_r": None,
    "target_fraction": 0.0,
    "trail_timeframe": None,
}
M1_SPLIT, M2_SPLIT = date(2020, 1, 1), date(2025, 1, 1)
HEAD = (
    "| Variant | Period | Trades | Win % | Mean R | PF | Max DD R |\n|---|---|---|---|---|---|---|"
)


def rows(name: str, trades: list[Trade], config: AppConfig, module: str, split: date) -> list[str]:
    def risk(t: Trade) -> float:
        return float(risk_amount(config, module, t.grade))  # type: ignore[arg-type]

    ab = [t for t in trades if t.grade in ALERTABLE]
    out = []
    for label, part in (
        (f"IS < {split}", [t for t in ab if t.signal_day < split]),
        (f"OOS ≥ {split}", [t for t in ab if t.signal_day >= split]),
    ):
        m = compute(part, float(config.capital), risk)
        win = (m.win_rate or 0) * 100
        out.append(
            f"| {name} | {label} | {m.trades} | {win:.1f} | {m.mean_r or 0:.3f} "
            f"| {m.profit_factor or 0:.2f} | {m.max_dd_r or 0:.0f} |"
        )
    return out


async def main(args: argparse.Namespace) -> int:
    settings = load_settings()
    config = settings.config
    url = settings.secrets.database_url
    if url is None:  # pragma: no cover
        return 2
    engine = make_engine(url.get_secret_value())
    end = today_ist(SystemClock())
    lines: list[str] = []
    try:
        if args.module in ("M1", "all"):
            start = date(2010, 1, 1)
            d = await load_m1(engine, start, config)
            lines += ["## Module 1", "", HEAD]
            for name, change in M1_VARIANTS.items():
                run = await run_m1(d, config, start, end, config.m1.model_copy(update=change))
                lines += rows(name, run.trades, config, "M1", M1_SPLIT)
        if args.module in ("M2", "all"):
            start = date(2022, 1, 1)
            d2 = await load_m2(engine, start, config)
            lines += ["", "## Module 2", "", HEAD]
            for name, change in M2_VARIANTS.items():
                p2 = config.m2.model_copy(update=change)
                run2 = await run_m2(engine, d2, config, start, end, p2)
                lines += rows(name, run2.trades, config, "M2", M2_SPLIT)
            if args.skip_orb5:
                print("\n".join(lines))
                return 0
            ind5 = config.indicators.model_copy(update={"opening_range_end": time(9, 20)})
            cfg5 = config.model_copy(
                update={"indicators": ind5, "m2": config.m2.model_copy(update=M2_ORB5)}
            )
            d5 = await load_m2(engine, start, cfg5)
            run5 = await run_m2(engine, d5, cfg5, start, end)
            lines += rows("M2-d 5-min ORB (paper-style)", run5.trades, cfg5, "M2", M2_SPLIT)
    finally:
        await engine.dispose()
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--module", choices=["M1", "M2", "all"], default="all")
    parser.add_argument("--skip-orb5", action="store_true")
    sys.exit(asyncio.run(main(parser.parse_args())))
