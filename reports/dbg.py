import asyncio, sys
from datetime import date, time, timedelta
sys.path.insert(0, "/work")
from sqlalchemy import text
from algo.core.settings import load_settings
from algo.core.clock import ist_to_utc
from algo.storage.db import make_engine
from algo.storage import repo
from algo.backtest import data
from algo.data.candles import clip_session
from algo.indicators.ranges import opening_range
DAY = date(2026, 10, 30)
async def main():
    st = load_settings(); cfg = st.config; db = make_engine(st.secrets.database_url.get_secret_value())
    async with db.connect() as c:
        rows = (await c.execute(text("SELECT instrument_key, symbol FROM fno_universe_daily WHERE date = '2026-11-02'"))).all()
        keys = [r.instrument_key for r in rows]
        days = await data.sessions(c, "NSE_INDEX|Nifty 50", DAY - timedelta(days=700))
        daily = await data.daily(c, keys, DAY - timedelta(days=600), days, 10)
        prior = await data.opening_stats(c, keys, DAY - timedelta(days=40))
        bars = await repo.load_candles(c, keys[0], "1m", ist_to_utc(DAY, time(9,0)), ist_to_utc(DAY, time(16,0)))
    print("keys", len(keys), "daily", len(daily), "prior opening keys", len(prior), "days of first", sorted(prior.get(keys[0], {}))[-3:])
    print("bars first key", len(bars), "orng", opening_range(clip_session(bars), DAY))
    print("first daily last date", daily[keys[0]][-1].ts if keys[0] in daily else None)
    await db.dispose()
asyncio.run(main())
