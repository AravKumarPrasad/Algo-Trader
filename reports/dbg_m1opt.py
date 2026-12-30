import asyncio, sys, math
from collections import Counter
from datetime import date, timedelta
sys.path.insert(0, "/work")
from sqlalchemy import text
from algo.core.settings import load_settings
from algo.storage.db import make_engine
from algo.storage import repo
from algo.backtest.runner import load_m1, run_m1, risk_amount
from algo.backtest.m3 import SPECS, load_m3, monthly_last, TUESDAY_FROM
from algo.backtest.stock_options import rv20, strike_step
from algo.options import black_scholes as bs
from algo.options.chain_logger import monthly_expiry
from algo.core.clock import to_ist
async def main():
    st = load_settings(); cfg = st.config; db = make_engine(st.secrets.database_url.get_secret_value())
    start, end = date(2024,11,1), date(2026,10,30)
    import csv; syms=[r["Symbol"] for r in csv.DictReader(open("/work/reports/dl/nifty100.csv"))]
    async with db.connect() as c:
        keys = await repo.equity_keys_for_symbols(c, syms)
        lots = {r.underlying_key:int(r.lot_size) for r in await c.execute(text("SELECT DISTINCT ON (underlying_key) underlying_key, lot_size FROM instruments WHERE segment='NSE_FO' AND instrument_type='FUT' AND lot_size IS NOT NULL ORDER BY underlying_key, last_seen DESC, expiry"))}
    d3 = await load_m3(db, start, end, SPECS["NIFTY"]); cal=d3.calendar
    exp = monthly_last(d3.sessions, end+timedelta(90), lambda d: 1 if d>=TUESDAY_FROM else 3)
    d1 = await load_m1(db, start, cfg); run = await run_m1(d1, cfg, start, end, scan_keys=set(keys.values()))
    why = Counter(); ex=[]
    for t in run.trades:
        if t.grade not in ("A","B"): continue
        if not t.filled: why["not filled: "+t.status]+=1; continue
        key=keys.get(t.symbol); r=run.replayed[t.setup_id].result
        if key not in lots: why["no lot"]+=1; continue
        day=to_ist(r.entry_ts).date(); rv=rv20(run.series[key], day)
        if rv is None: why["no rv"]+=1; continue
        e=monthly_expiry(exp, day, cal, cfg.chain_logger.monthly_min_trading_days)
        if e is None: why["no expiry"]+=1; continue
        kind="CE" if t.direction=="LONG" else "PE"; tau=bs.years_to_expiry(r.entry_ts, e); vol=rv*1.2
        step=strike_step(r.entry); base=round(r.entry/step)*step
        ds=[abs(bs.delta(kind,r.entry,base+i*step,tau,vol,0.065)) for i in range(-6,7)]
        if not any(0.6<=x<=0.7 for x in ds): why["no strike in band"]+=1; ex.append((t.symbol, r.entry, step, [round(x,2) for x in ds])); continue
        why["ok-before-size"]+=1
    print(why); print(ex[:3])
    await db.dispose()
asyncio.run(main())
