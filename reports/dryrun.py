import asyncio, sys
from datetime import date, time, timedelta
sys.path.insert(0, "/work")
from algo.core.settings import load_settings
from algo.core.clock import ManualClock, ist_to_utc
from algo.core.calendar import StaticTradingCalendar
from algo.storage.db import make_engine
from algo.storage import repo
from algo.data.ratelimit import RateLimiter
from algo.data.upstox_provider import UpstoxProvider
from algo.execution.paper_broker import PaperBroker
from algo.risk.risk_manager import RiskManager
from algo.live.engine import LiveEngine
from algo.live.service import DbStore, build_m2_inputs, build_m3_context, m1_end_of_day
from algo.live.preflight import run_preflight
from tests.unit.test_live_engine import MemoryStore

DAY = date(2026, 10, 30)

class DbIntraday:
    def __init__(self, db): self.db = db
    async def intraday_candles(self, key, tf):
        async with self.db.connect() as c:
            return await repo.load_candles(c, key, "1m", ist_to_utc(DAY, time(9, 0)), ist_to_utc(DAY, time(16, 0)))
    async def ltp(self, keys): return {}

async def main():
    st = load_settings(); cfg = st.config
    db = make_engine(st.secrets.database_url.get_secret_value())
    clock = ManualClock(ist_to_utc(DAY, time(9, 30, 20)))
    prov = DbIntraday(db)
    inputs = await build_m2_inputs(db, prov, cfg, DAY)
    elig = [i for i in inputs if i.eligible]
    print(f"M2 inputs {len(inputs)} eligible {len(elig)} rvol>=2 {sum(1 for i in elig if (i.rvol or 0) >= 2)}")
    store = MemoryStore()
    live = LiveEngine(prov, store, cfg, clock, RiskManager(cfg, DAY), PaperBroker(cfg.costs.equity_slippage_pct))
    live.start_day(DAY, None)
    chosen = live.select_m2(inputs)
    print("M2 chosen:", [(c.inp.symbol, c.direction, round(c.inp.rvol or 0, 1)) for c in chosen])
    ctx = await build_m3_context(db, prov, cfg, DAY)
    print("M3 ctx: prev", ctx[0], "OR", (ctx[1].low, ctx[1].high) if ctx[1] else None, "bias", ctx[2].bias if ctx[2] else None, "trend", ctx[4])
    ds = DbStore(db, cfg, StaticTradingCalendar())
    print("M3 contract (no chains logged yet):", await ds.m3_contract(DAY, "LONG", 22960.0, ist_to_utc(DAY, time(10, 0))))
    print("M3 chain:", await ds.m3_chain(DAY, ist_to_utc(DAY, time(10, 0))))
    # replay the day's ticks for M2 + M3 against stored bars
    live.setup_m3(*ctx, {})
    t = ist_to_utc(DAY, time(9, 35, 20))
    while t <= ist_to_utc(DAY, time(15, 35, 20)):
        clock.set(t); rep = await live.tick(); t += timedelta(minutes=5)
    print("processed bars:", dict(live.processed))
    print("alerts:", [(a["alert_id"], a["symbol"], a["direction"]) for a in store.alerts])
    print("trades:", [(x["setup_id"], x["exit_reason"], str(x["net_pnl"])) for x in store.trades])
    print("setups (incl. rejected):", [(g.setup.setup_id, g.grade, d.reason if d else None) for g, d in store.setups][:12])
    s = await m1_end_of_day(live, db, cfg, DAY, StaticTradingCalendar())
    print("M1 eod:", s, "M1 alerts:", [(a["alert_id"], a["symbol"]) for a in store.alerts if a["module"] == "M1"])
    real = UpstoxProvider(st.secrets.upstox_analytics_token.get_secret_value(), RateLimiter.upstox(40, 450, 1900), cfg.data.retries)
    from algo.core.clock import SystemClock
    pf, alert = await run_preflight(db, real, st.secrets.upstox_analytics_token.get_secret_value(), SystemClock())
    print(pf.message(date.today())); print("expiry alert:", alert)
    await real.aclose(); await db.dispose()
asyncio.run(main())
