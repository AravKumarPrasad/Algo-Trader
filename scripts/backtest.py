"""Phase 3 backtests for Module 1 and Module 2.

    uv run python scripts/backtest.py [--module M1|M2|all] [--from 2010-01-01] [--to YYYY-MM-DD]
                                      [--no-sensitivity] [--out reports/backtest]

M1 runs on daily candles (default from 2010), M2 on 1-minute data aggregated to 5m/15m
(default from 2022). Every evaluated setup is stored in ``setups`` with this run's id, the
run in ``backtest_runs``, and a markdown report plus a trades CSV are written per module.
Parameters are never tuned here; the ±20% runs only show sensitivity.
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys
import time as clock
from datetime import date
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncEngine

from algo.backtest.metrics import Metrics, compute
from algo.backtest.portfolio import PortfolioResult, portfolio_m1, portfolio_m2
from algo.backtest.random_benchmark import random_direction
from algo.backtest.report import ALERTABLE, summary_metrics, write_portfolio_report, write_report
from algo.backtest.runner import RunResult, load_m1, load_m2, risk_amount, run_m1, run_m2
from algo.core.clock import SystemClock, today_ist
from algo.core.logging import configure_logging
from algo.core.settings import AppConfig, load_settings
from algo.modules.m1_swing import M1Swing
from algo.modules.m2_stocks_in_play import M2StocksInPlay
from algo.storage import repo
from algo.storage.db import make_engine

log = logging.getLogger("backtest")
M1_SENSITIVITY = ("volume_mult", "base_max_ratio", "stop_cap_atr")
M2_SENSITIVITY = ("min_rvol", "stop_cap_atr", "breakeven_r")


def ab_metrics(run: RunResult, config: AppConfig) -> Metrics:
    ab = [t for t in run.trades if t.grade in ALERTABLE]
    return compute(
        ab, float(config.capital), lambda t: float(risk_amount(config, run.module, t.grade))
    )


async def store(engine: AsyncEngine, run: RunResult, config: AppConfig, run_id: str) -> None:
    async with engine.begin() as conn:
        await repo.upsert_setups(conn, run.graded, run_id, "backtest")
        params = (config.m1 if run.module == "M1" else config.m2).model_dump(mode="json")
        await repo.record_backtest_run(
            conn,
            {
                "run_id": run_id,
                "module": run.module,
                "config_hash": config.config_hash,
                "date_from": run.start,
                "date_to": run.end,
                "params_json": params,
                "metrics_json": summary_metrics(run, config),
            },
        )


async def store_portfolio(
    engine: AsyncEngine, pf: PortfolioResult, run: RunResult, config: AppConfig, run_id: str
) -> None:
    """Setups with their risk decisions, and the daily risk state, under ``run_id``."""
    async with engine.begin() as conn:
        await repo.upsert_setups(conn, run.graded, run_id, "backtest")
        await repo.record_risk_decisions(conn, run_id, pf.decisions)
        for st in pf.states:
            await repo.upsert_risk_state(conn, run_id, st)


async def main(args: argparse.Namespace) -> int:
    settings = load_settings()
    configure_logging(settings.config.logging.level, settings.secrets.secret_values())
    config = settings.config
    url = settings.secrets.database_url
    if url is None:  # pragma: no cover
        return 2
    engine = make_engine(url.get_secret_value())
    stamp = SystemClock().now().strftime("%Y%m%dT%H%M%S")
    out = Path(args.out)
    end = date.fromisoformat(args.to) if args.to else today_ist(SystemClock())
    try:
        if args.module in ("M1", "all"):
            start = date.fromisoformat(args.from_ or "2010-01-01")
            t0 = clock.monotonic()
            d = await load_m1(engine, start, config)
            log.info(
                "m1 data loaded",
                extra={"stocks": len(d.stocks), "s": round(clock.monotonic() - t0)},
            )
            run = await run_m1(d, config, start, end)
            log.info(
                "m1 run", extra={"setups": len(run.graded), "s": round(clock.monotonic() - t0)}
            )
            sens: dict[str, Metrics] = {"base": ab_metrics(run, config)}
            if not args.no_sensitivity:
                for name in M1_SENSITIVITY:
                    for mult in (0.8, 1.2):
                        p = config.m1.model_copy(update={name: getattr(config.m1, name) * mult})
                        alt = await run_m1(d, config, start, end, p)
                        sens[f"{name} x {mult}"] = ab_metrics(alt, config)
            run_id = f"bt-M1-{stamp}"
            await store(engine, run, config, run_id)
            md, _ = write_report(run, config, out, run_id, sens)
            print(f"M1 report: {md}")
            m1 = M1Swing(config.m1, config.modules["M1"].version, config.config_hash)
            pf = portfolio_m1(run, run.series, d.sessions, m1, config, d.sector_of)
            await store_portfolio(engine, pf, run, config, f"pf-M1-{stamp}")
            print(f"M1 portfolio: {write_portfolio_report(pf, run, config, out, f'pf-M1-{stamp}')}")
        if args.module in ("M2", "all"):
            default_m2 = "2022-01-01"
            start = date.fromisoformat(
                args.from_ if args.module == "M2" and args.from_ else default_m2
            )
            t0 = clock.monotonic()
            d2 = await load_m2(engine, start, config)
            log.info(
                "m2 data loaded",
                extra={"stocks": len(d2.stocks), "s": round(clock.monotonic() - t0)},
            )
            run2 = await run_m2(engine, d2, config, start, end)
            log.info(
                "m2 run", extra={"setups": len(run2.graded), "s": round(clock.monotonic() - t0)}
            )
            sens2: dict[str, Metrics] = {"base": ab_metrics(run2, config)}
            if not args.no_sensitivity:
                for name in M2_SENSITIVITY:
                    for mult in (0.8, 1.2):
                        p2 = config.m2.model_copy(update={name: getattr(config.m2, name) * mult})
                        alt2 = await run_m2(engine, d2, config, start, end, p2)
                        sens2[f"{name} x {mult}"] = ab_metrics(alt2, config)
            bench = random_direction(run2, config, ALERTABLE)
            run_id2 = f"bt-M2-{stamp}"
            await store(engine, run2, config, run_id2)
            md2, _ = write_report(run2, config, out, run_id2, sens2, bench)
            print(f"M2 report: {md2}")
            m2 = M2StocksInPlay(config.m2, config.modules["M2"].version, config.config_hash)
            pf2 = portfolio_m2(run2, d2, m2, config)
            await store_portfolio(engine, pf2, run2, config, f"pf-M2-{stamp}")
            md3 = write_portfolio_report(pf2, run2, config, out, f"pf-M2-{stamp}")
            print(f"M2 portfolio: {md3}")
    finally:
        await engine.dispose()
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--module", choices=["M1", "M2", "all"], default="all")
    parser.add_argument("--from", dest="from_")
    parser.add_argument("--to")
    parser.add_argument("--no-sensitivity", action="store_true")
    parser.add_argument("--out", default="reports/backtest")
    sys.exit(asyncio.run(main(parser.parse_args())))
