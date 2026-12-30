"""Seed the LOCAL dev database with a replayed paper day (30 Oct) through DbStore (preview only)."""
import asyncio, sys
from datetime import date, time, timedelta
sys.path.insert(0, "/work")
from algo.core.settings import load_settings
from algo.core.clock import ManualClock, ist_to_utc
from algo.core.calendar import StaticTradingCalendar
from algo.storage.db import make_engine
from algo.storage import repo
from algo.execution.paper_broker import PaperBroker
from algo.risk.risk_manager import RiskManager
from algo.live.engine import LiveEngine
from algo.live.service import DbStore, build_m2_inputs, build_m3_context, m1_end_of_day
DAY = date(2026, 10, 30)
class DbIntraday:
    def __init__(self, db, clock): self.db, self.clock = db, clock
    async def intraday_candles(self, key, tf):
        async with self.db.connect() as c:
            bars = await repo.load_candles(c, key, "1m", ist_to_utc(DAY, time(9, 0)), ist_to_utc(DAY, time(16, 0)))
        return [b for b in bars if b.ts <= self.clock.now()]
    async def ltp(self, keys): return {}
async def main():
    st = load_settings(); cfg = st.config
    cfg = cfg.model_copy(update={"m2": cfg.m2.model_copy(update={"directions": "both"})})
    db = make_engine(st.secrets.database_url.get_secret_value())
    clock = ManualClock(ist_to_utc(DAY, time(9, 30, 20)))
    prov = DbIntraday(db, clock)
    store = DbStore(db, cfg, StaticTradingCalendar())
    live = LiveEngine(prov, store, cfg, clock, RiskManager(cfg, DAY), PaperBroker(cfg.costs.equity_slippage_pct))
    live.start_day(DAY, None)
    live.select_m2(await build_m2_inputs(db, prov, cfg, DAY))
    t = ist_to_utc(DAY, time(9, 35, 20))
    while t <= ist_to_utc(DAY, time(15, 35, 20)):
        clock.set(t)
        if t >= ist_to_utc(DAY, time(9, 47)) and not live.m3_ready:
            live.setup_m3(*(await build_m3_context(db, prov, cfg, DAY)), {})
        await live.tick(); t += timedelta(minutes=5)
    clock.set(ist_to_utc(DAY, time(16, 20)))
    print(await m1_end_of_day(live, db, cfg, DAY, StaticTradingCalendar()))
    async with db.begin() as c:
        await repo.upsert_risk_state(c, "live", live.risk.state)
    await db.dispose()
asyncio.run(main())
