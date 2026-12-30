"""Real Nifty option premiums against the M6 backtest's premium model (D-057).

    uv run python scripts/m6_real_premiums.py [--from 2026-10-01] [--to 2026-11-20]

Upstox serves 1-minute candles of contracts that are still listed (expired ones need the
Plus plan), so this covers the recent weeks only. Three checks, written to
``reports/backtest/m6_real_premiums.md``:

1. **Which clock do real premiums follow?** For each day and listed expiry, the implied
   volatility of the ATM straddle at 09:20 and 15:20 under several clocks. On the right
   clock implied volatility has no saw-tooth: it neither falls through every session nor
   jumps back every night.
2. **Model against real on M6 signals.** Every M6 signal in the window (all grades) is
   priced on each listed expiry: the model's premium change between the trade's entry and
   exit times against the real contract's change over the same minutes.
3. **The recent positions on real prices.** Every position the strategy opens in the window
   whose contract is still listed, replayed on that contract's real 1-minute prices with
   the same rules (35% premium stop, exit on the day's open, 15:15).

Read-only market data; nothing is stored in the database.
"""

from __future__ import annotations

import argparse
import asyncio
import itertools
import math
import statistics
import sys
from collections import defaultdict
from datetime import date, datetime, time, timedelta
from pathlib import Path

from sqlalchemy import text

from algo.backtest.m6 import (
    M6_SPECS,
    M6Data,
    Pricer,
    load_m6,
    pick_contract,
    run_m6,
    setups_with_bars,
    simulate,
)
from algo.core.clock import ist_to_utc, to_ist
from algo.core.models import Candle
from algo.core.settings import load_settings
from algo.data.provider import DateRange, chunk_ranges
from algo.data.ratelimit import RateLimiter
from algo.data.upstox_provider import UpstoxApiError, UpstoxProvider
from algo.execution.costs import leg_costs
from algo.execution.option_fills import slip
from algo.modules.m3_nifty_options import NIFTY
from algo.options import black_scholes as bs
from algo.options import session_clock
from algo.storage.db import make_engine

SHARES: tuple[float | None, ...] = (None, 0.3, 0.4, 0.5, 0.6, 0.7)  # None = calendar clock
Contract = tuple[date, float, str]  # expiry, strike, CE/PE


def straddle_iv(
    price: float, spot: float, strike: float, tau: float, r: float, q: float
) -> float | None:
    """Volatility at which call + put equals ``price`` (bisection). The carry (r - q) matters:
    the strike is fixed at the morning's spot, and the forward sits above spot."""

    def value(vol: float) -> float:
        return bs.price("CE", spot, strike, tau, vol, r, q) + bs.price(
            "PE", spot, strike, tau, vol, r, q
        )

    lo, hi = 0.01, 3.0
    if not value(lo) < price < value(hi):
        return None
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if value(mid) < price else (lo, mid)
    return (lo + hi) / 2


def mean_se(xs: list[float]) -> tuple[float, float]:
    if len(xs) < 2:
        return (xs[0] if xs else 0.0), 0.0
    return statistics.fmean(xs), statistics.stdev(xs) / math.sqrt(len(xs))


async def main(args: argparse.Namespace) -> int:
    settings = load_settings(required_secrets=("database_url", "upstox_analytics_token"))
    config, p = settings.config, settings.config.m6
    start, end = date.fromisoformat(args.from_), date.fromisoformat(args.to)
    engine = make_engine(settings.secrets.database_url.get_secret_value())
    d: M6Data = await load_m6(engine, M6_SPECS["NIFTY"], start, end)
    async with engine.connect() as conn:
        rows = await conn.execute(
            text(
                "SELECT instrument_key, option_type, strike, "
                "(expiry AT TIME ZONE 'Asia/Kolkata')::date AS e FROM instruments "
                "WHERE underlying_key = :u AND instrument_type IN ('CE', 'PE') AND last_seen = "
                "(SELECT max(last_seen) FROM instruments WHERE underlying_key = :u "
                "AND instrument_type = 'CE')"
            ),
            {"u": NIFTY},
        )
        listed: dict[Contract, str] = {
            (r.e, float(r.strike), r.option_type): r.instrument_key for r in rows
        }
        every = await conn.execute(
            text(
                "SELECT instrument_key, underlying_key, option_type, strike, "
                "(expiry AT TIME ZONE 'Asia/Kolkata')::date AS e FROM instruments "
                "WHERE underlying_key = ANY(:u) AND instrument_type IN ('CE', 'PE') "
                "AND last_seen = (SELECT max(last_seen) FROM instruments)"
            ),
            {"u": [M6_SPECS[n].key for n in p.indices]},
        )
        listed_all = {
            (r.underlying_key, r.e, float(r.strike), r.option_type): r.instrument_key for r in every
        }
    datas = {n: await load_m6(engine, M6_SPECS[n], start, end) for n in p.indices}
    await engine.dispose()
    positions = [
        t for res in await run_m6(datas, config, start, end) for t in res.trades if t.traded
    ]
    expiries = sorted({e for e, _, _ in listed if e > end})[: args.expiries]
    days = [x for x in d.sessions if start <= x <= end and len(d.five[x]) >= 73]
    step = d.spec.strike_step

    # --- what to fetch ---------------------------------------------------------------------
    need: set[Contract] = set()
    atm: dict[date, float] = {}
    for day in days:
        atm[day] = round(d.five[day][0].close / step) * step
        need |= {(e, atm[day], k) for e in expiries for k in ("CE", "PE")}
    d.expiries = expiries  # M6 picks among the listed expiries only
    module, _, found = await setups_with_bars(d, config, start, end, p)
    trades: list[tuple[str, str, date, Pricer, datetime, datetime, float, float]] = []
    for g, after in found:
        s = g.setup
        if not after:
            continue
        for e in expiries:
            if e <= to_ist(s.ts).date():
                continue
            d.expiries = [e]
            pricer = pick_contract(p, d, s.direction, s.trigger_price, s.ts, "session")
            if pricer is None:
                continue
            pos = simulate(module, g, pricer, after)
            if not pos.exits or pos.entry_ts is None:
                continue
            need.add((e, pricer.strike, pricer.kind))
            trades.append(
                (
                    s.setup_id,
                    g.grade,
                    e,
                    pricer,
                    pos.entry_ts,
                    pos.exits[-1].ts,
                    pos.entry,
                    pos.exits[-1].price,
                )
            )

    # --- fetch -----------------------------------------------------------------------------
    token = settings.secrets.upstox_analytics_token
    if token is None:
        raise SystemExit("UPSTOX_ANALYTICS_TOKEN is not set in .env")
    limits = config.data.rate_limits
    limiter = RateLimiter.upstox(8, min(300, limits.per_minute), limits.per_30_minutes)
    real: dict[Contract, dict[datetime, Candle]] = defaultdict(dict)
    failed = 0
    async with UpstoxProvider(token.get_secret_value(), limiter, config.data.retries) as api:
        gate = asyncio.Semaphore(6)

        async def fetch(c: Contract) -> None:
            nonlocal failed
            key = listed.get(c)
            if key is None:
                return
            async with gate:
                for span in chunk_ranges(DateRange(start, end), "1m"):
                    try:
                        for cd in await api.historical_candles(key, "1m", span):
                            real[c][cd.ts] = cd
                    except UpstoxApiError:
                        failed += 1

        await asyncio.gather(*(fetch(c) for c in sorted(need)))

        minute_bars: dict[str, dict[datetime, Candle]] = {}

        async def fetch_day(key: str, day: date) -> None:
            nonlocal failed
            async with gate:
                try:
                    got = await api.historical_candles(key, "1m", DateRange(day, day))
                    minute_bars[f"{key}|{day}"] = {cd.ts: cd for cd in got}
                except UpstoxApiError:
                    failed += 1

        wanted = {}
        for t in positions:
            pos = t.position
            if pos is None:
                continue
            spec = M6_SPECS[t.trade.symbol]
            kind = "CE" if t.trade.direction == "LONG" else "PE"
            expiry = date.fromisoformat(str(t.facts["expiry"]))
            key = listed_all.get((spec.key, expiry, float(t.facts["strike"]), kind))  # type: ignore[arg-type]
            if key is not None:
                wanted[t.trade.setup_id + t.tier] = (key, t)
        days_needed = {(k, t.trade.signal_day) for k, t in wanted.values()}
        await asyncio.gather(*(fetch_day(k, day) for k, day in days_needed))
        requests = api.requests

    def real_price(c: Contract, at: datetime, field: str = "open") -> float | None:
        """Price of the minute starting at ``at`` (else the last trade in the 5 minutes before)."""
        book = real.get(c, {})
        for back in range(6):
            cd = book.get(at - timedelta(minutes=back))
            if cd is not None:
                return float(cd.open if back == 0 and field == "open" else cd.close)
        return None

    # --- 1. the clock ----------------------------------------------------------------------
    def tau(day: date, at: time, expiry: date, share: float | None) -> float:
        now = ist_to_utc(day, at)
        if share is None:
            return bs.years_to_expiry(now, expiry)
        return session_clock.years_to_expiry(now, expiry, d.calendar, share)

    carry = (p.risk_free_rate, p.dividend_yield)
    ivs: dict[tuple[float | None, date, date], tuple[float, float]] = {}
    for day in days:
        five = d.five[day]
        s_open, s_close = five[0].close, five[72].close  # spot at 09:20 and 15:20
        for e in expiries:
            legs = [(e, atm[day], "CE"), (e, atm[day], "PE")]
            am = [real_price(c, ist_to_utc(day, time(9, 19)), "close") for c in legs]
            pm = [real_price(c, ist_to_utc(day, time(15, 19)), "close") for c in legs]
            if None in am or None in pm:
                continue
            for share in SHARES:
                a = straddle_iv(sum(am), s_open, atm[day], tau(day, time(9, 20), e, share), *carry)  # type: ignore[arg-type]
                b = straddle_iv(
                    sum(pm), s_close, atm[day], tau(day, time(15, 20), e, share), *carry
                )  # type: ignore[arg-type]
                if a and b:
                    ivs[(share, e, day)] = (a, b)
    lines = [
        f"# Real Nifty option premiums against the M6 premium model: {start} → {end}",
        "",
        f"Listed expiries used: {', '.join(str(e) for e in expiries)}. "
        f"{len(real)} contracts fetched ({requests} requests, {failed} failed).",
        "",
        "## 1. Which clock do real premiums follow?",
        "",
        "Mean change in the ATM straddle's implied volatility during the session "
        "(09:20 → 15:20) and overnight (15:20 → next 09:20), under each clock. The clock that "
        "fits has no saw-tooth (last column near zero). A negative saw-tooth means premiums "
        "decay faster during the session than that clock assumes.",
        "",
        "| Clock | Days | Session change | Overnight change | Saw-tooth |",
        "|---|---|---|---|---|",
    ]
    for share in SHARES:
        intra, over = [], []
        for e in expiries:
            seq = [(day, ivs[(share, e, day)]) for day in days if (share, e, day) in ivs]
            intra += [math.log(b / a) for _, (a, b) in seq]
            over += [math.log(nxt[1][0] / cur[1][1]) for cur, nxt in itertools.pairwise(seq)]
        mi, si = mean_se(intra)
        mo, so = mean_se(over)
        name = "Calendar (24h)" if share is None else f"Session share {share:.0%}"
        lines.append(
            f"| {name} | {len(intra)} | {100 * mi:+.2f}% (± {100 * si:.2f}) | "
            f"{100 * mo:+.2f}% (± {100 * so:.2f}) | {100 * (mi - mo):+.2f}% |"
        )

    # --- 2. model against real on M6 signals -----------------------------------------------
    rows2 = []
    for sid, grade, e, pricer, t_in, t_out, m_in, m_out in trades:
        c = (e, pricer.strike, pricer.kind)
        r_in, r_out = real_price(c, t_in), real_price(c, t_out)
        if r_in is None or r_out is None or r_in <= 0:
            continue
        rows2.append((sid, grade, e, pricer, m_in, m_out, r_in, r_out))
    diffs = [100 * ((ro / ri) - (mo / mi)) for *_, mi, mo, ri, ro in rows2]
    level = [100 * (mi / ri - 1) for *_, mi, _mo, ri, _ro in rows2]
    lines += [
        "",
        "## 2. Model against real on M6 signals",
        "",
        "Each M6 signal in the window (grade C included), priced on each listed expiry with "
        "the model's strike. Change = exit premium / entry premium - 1 between the same "
        "minutes, before slippage and charges.",
        "",
        "| Signal | Grade | Contract | Model entry | Real entry | Model change | Real change |",
        "|---|---|---|---|---|---|---|",
    ]
    for sid, grade, e, pricer, m_in, m_out, r_in, r_out in rows2:
        lines.append(
            f"| {sid} | {grade} | {e:%d %b} {pricer.strike:.0f} {pricer.kind} | {m_in:.1f} | "
            f"{r_in:.1f} | {100 * (m_out / m_in - 1):+.1f}% | {100 * (r_out / r_in - 1):+.1f}% |"
        )
    if diffs:
        md, sd = mean_se(diffs)
        real_mean = statistics.fmean(100 * (ro / ri - 1) for *_, ri, ro in rows2)
        model_mean = statistics.fmean(100 * (mo / mi - 1) for *_, mi, mo, _, _ in rows2)
        lines += [
            "",
            f"- Pairs: {len(diffs)}. Real change minus model change: mean {md:+.2f} points of "
            f"premium % (± {sd:.2f}); median {statistics.median(diffs):+.2f}.",
            f"- Model entry premium against real: mean {statistics.fmean(level):+.1f}%.",
            f"- Mean real change {real_mean:+.2f}% against model {model_mean:+.2f}%.",
        ]
    # --- 3. the positions of the window on real prices ---------------------------------------
    lines += [
        "",
        "## 3. The recent positions on real prices",
        "",
        f"{len(wanted)} of the {len(positions)} positions opened in the window are on contracts "
        "still listed. Same entry minute as the backtest; the real premium decides the 35% "
        "stop (checked on every 1-minute low); otherwise the exit is the index closing back "
        "through the day's open, or 15:15. Rupees use the backtest's lots, slippage and charges; "
        "a position with 0 lots was skipped by a risk limit and is shown per lot in % only.",
        "",
        "| Day | Index | Tier | Contract | Lots | Model: entry → exit | Model net ₹ | "
        "Real: entry → exit | Real exit | Real net ₹ |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    model_total = real_total = 0.0
    real_pcts, model_pcts = [], []
    for key, t in sorted(wanted.values(), key=lambda v: (v[1].trade.entry_ts, v[1].trade.symbol)):
        pos, tr = t.position, t.trade
        book = minute_bars.get(f"{key}|{tr.signal_day}", {})
        if pos is None or tr.entry_ts is None or tr.entry_ts not in book:
            continue
        spec = M6_SPECS[tr.symbol]
        sign = 1 if tr.direction == "LONG" else -1
        day_open = float(t.facts["day_open"])  # type: ignore[arg-type]
        five = [c for c in datas[tr.symbol].five[tr.signal_day] if c.ts >= tr.entry_ts]
        planned = ist_to_utc(tr.signal_day, p.hard_exit)  # 15:15 unless the thesis exit comes first
        why = "15:15"
        for c in five:
            if c.ts >= planned:
                break
            if sign * (c.close - day_open) < 0:
                planned, why = c.ts + timedelta(minutes=5), "day's open"
                break
        r_in = float(book[tr.entry_ts].open)
        stop = r_in * (1 - p.premium_stop_pct / 100)
        r_out: float | None = None
        at = tr.entry_ts
        while at < planned:
            cd = book.get(at)
            if cd is not None and cd.low <= stop:
                r_out, why = min(stop, float(cd.open)) if at > tr.entry_ts else stop, "premium stop"
                break
            at += timedelta(minutes=1)
        if r_out is None:
            last = [book[x] for x in sorted(book) if x <= planned]
            r_out = float(book[planned].open) if planned in book else float(last[-1].close)
        m_out = sum(e.price * e.fraction for e in pos.exits)
        qty = t.lots * spec.lot_size
        real_net = 0.0
        if qty:
            buy, sell = slip(config, r_in, buy=True), slip(config, r_out, buy=False)
            costs = leg_costs("OPTION", "BUY", buy, qty) + leg_costs("OPTION", "SELL", sell, qty)
            real_net = float((sell - buy) * qty - costs.total)
            model_total += tr.net_pnl
            real_total += real_net
        real_pcts.append(100 * (r_out / r_in - 1))
        model_pcts.append(100 * (m_out / pos.entry - 1))
        kind = "CE" if sign > 0 else "PE"
        lines.append(
            f"| {tr.signal_day:%d %b} | {tr.symbol} | {t.tier} | {t.facts['expiry']} "
            f"{float(t.facts['strike']):.0f} {kind} | {t.lots} | "  # type: ignore[arg-type]
            f"{pos.entry:.1f} → {m_out:.1f} ({model_pcts[-1]:+.0f}%) | {tr.net_pnl:+,.0f} | "
            f"{r_in:.1f} → {r_out:.1f} ({real_pcts[-1]:+.0f}%) | {why} | {real_net:+,.0f} |"
        )
    if real_pcts:
        lines += [
            "",
            f"- Positions replayed: {len(real_pcts)}. Mean premium change: real "
            f"{statistics.fmean(real_pcts):+.1f}%, model {statistics.fmean(model_pcts):+.1f}%.",
            f"- Sized positions, net of slippage and charges: real ₹{real_total:+,.0f}, "
            f"model ₹{model_total:+,.0f}.",
        ]
    lines += [
        "",
        "## Limits",
        "",
        "- One instrument (Nifty), one seven-week window, and only contracts still listed: "
        "the weekly contracts that expired inside the window cannot be fetched, so most pairs "
        "are on contracts with more days to expiry than M6 would trade.",
        "- 1-minute prices are last trades, not bid/ask.",
    ]
    await asyncio.to_thread(write_report, Path(args.out), lines)
    print("\n".join(lines))
    return 0


def write_report(out: Path, lines: list[str]) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", "utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from", dest="from_", default="2026-10-01")
    parser.add_argument("--to", default="2026-11-20")
    parser.add_argument("--expiries", type=int, default=3)
    parser.add_argument("--out", default="reports/backtest/m6_real_premiums.md")
    sys.exit(asyncio.run(main(parser.parse_args())))
