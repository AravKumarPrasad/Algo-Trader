import asyncio, sys
from datetime import date
sys.path.insert(0, "/work")
from algo.core.settings import load_settings
from algo.data.provider import DateRange, chunk_ranges
from algo.data.ratelimit import RateLimiter
from algo.data.upstox_provider import UpstoxProvider
from algo.storage.db import make_engine
from algo.storage import repo

JOBS = [("NSE_INDEX|Nifty Bank", "1m", date(2024, 9, 1)), ("BSE_INDEX|SENSEX", "1m", date(2024, 9, 1)),
        ("BSE_INDEX|SENSEX", "1d", date(2022, 1, 1))]
async def main():
    st = load_settings(); cfg = st.config
    db = make_engine(st.secrets.database_url.get_secret_value())
    p = UpstoxProvider(st.secrets.upstox_analytics_token.get_secret_value(), RateLimiter.upstox(40, 450, 1900), cfg.data.retries)
    for key, tf, start in JOBS:
        n = 0
        for span in chunk_ranges(DateRange(start, date(2026, 10, 31)), tf):
            candles = await p.historical_candles(key, tf, span)
            async with db.begin() as c:
                n += await repo.upsert_candles(c, candles, "upstox_hist")
        print(key, tf, "rows", n)
    await p.aclose(); await db.dispose()
asyncio.run(main())
