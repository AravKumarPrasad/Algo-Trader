import asyncio, sys
from datetime import date, time
sys.path.insert(0, "/work")
from algo.core.settings import load_settings
from algo.core.clock import ist_to_utc
from algo.storage.db import make_engine
from algo.storage import repo
import algo.live.service as svc
DAY = date(2026, 10, 30)
class P:
    def __init__(s, db): s.db = db
    async def intraday_candles(s, key, tf):
        async with s.db.connect() as c:
            return await repo.load_candles(c, key, "1m", ist_to_utc(DAY, time(9, 0)), ist_to_utc(DAY, time(16, 0)))
async def main():
    st = load_settings(); db = make_engine(st.secrets.database_url.get_secret_value())
    orig = svc.m2_inputs
    def spy(d, day, config):
        print("stocks", len(d.stocks), "opening today", sum(1 for v in d.opening.values() if day in v), "rvol today", sum(1 for v in d.rvol.values() if v.get(day) is not None))
        out = orig(d, day, config); print("m2_inputs ->", len(out)); return out
    svc.m2_inputs = spy
    res = await svc.build_m2_inputs(db, P(db), st.config, DAY)
    print("final", len(res))
    await db.dispose()
asyncio.run(main())
