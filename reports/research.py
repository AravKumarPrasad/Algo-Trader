"""Exploration (IS only unless --oos). Joins v1.1 trades with market/stock regime features."""
import asyncio, sys
import numpy as np, pandas as pd
from sqlalchemy import text
from algo.core.settings import load_settings
from algo.storage.db import make_engine

NIFTY="NSE_INDEX|Nifty 50"
async def load():
    s=load_settings(); e=make_engine(s.secrets.database_url.get_secret_value())
    async with e.connect() as c:
        d=pd.DataFrame((await c.execute(text("""select instrument_key k,(ts at time zone 'Asia/Kolkata')::date d,open o,high h,low l,close c
          from candles where timeframe='1d' and ts>='2008-01-01' and (instrument_key in (select distinct underlying_key from instruments where segment='NSE_FO' and underlying_key like 'NSE_EQ|%') or instrument_key=:n)"""),{"n":NIFTY})).all())
        f={}
        for m in ("M1","M2"):
            run=(await c.execute(text("select run_id from backtest_runs where module=:m and run_id like 'bt-%' order by created_at desc limit 1"),{"m":m})).scalar()
            rows=(await c.execute(text("select setup_id, underlying_key, facts_json from setups where run_id=:r"),{"r":run})).all()
            f[m]=pd.DataFrame([{"setup_id":r[0],"key":r[1],**{k:v for k,v in r[2].items() if k not in("symbol","signal_day")}} for r in rows])
    await e.dispose(); return d,f

def bucket(df,col,bins=None,label=""):
    x=df.copy()
    if bins is not None: x[col]=pd.cut(x[col],bins)
    g=x.groupby(col,observed=True).agg(n=("r_net","size"),win=("r_net",lambda r:(r>0).mean()*100),meanR=("r_net","mean"))
    print(f"\n-- {label} by {col}\n{g.round(3).to_string()}")

async def main():
    oos="--oos" in sys.argv
    d,f=await load()
    d["d"]=pd.to_datetime(d.d); d=d.drop_duplicates(["k","d"],keep="last")
    close=d.pivot(index="d",columns="k",values="c").sort_index()
    opn=d.pivot(index="d",columns="k",values="o").sort_index()
    sessions=close[NIFTY].dropna().index
    close=close.reindex(sessions); opn=opn.reindex(sessions)
    roll=lambda f,n: f.apply(lambda col: col.dropna().rolling(n).mean().reindex(f.index))
    sma20,sma50,sma200=roll(close,20),roll(close,50),roll(close,200)
    hi=d.pivot(index="d",columns="k",values="h").reindex(sessions); lo=d.pivot(index="d",columns="k",values="l").reindex(sessions)
    tr=np.maximum(hi-lo,np.maximum((hi-close.shift()).abs(),(lo-close.shift()).abs())); atr=roll(tr,14)
    stocks=[k for k in close.columns if k!=NIFTY]
    breadth=(close[stocks]>sma50[stocks]).sum(axis=1)/close[stocks].notna().sum(axis=1)*100
    n=close[NIFTY]; n50=n>sma50[NIFTY]; n200=n>sma200[NIFTY]
    def at(frame,k,day):
        try: return frame.at[day,k]
        except KeyError: return np.nan
    for m,split in (("M1","2020-01-01"),("M2","2025-01-01")):
        t=pd.read_csv(f"/work/reports/backtest/{m.lower()}_trades.csv").merge(f[m],on="setup_id")
        t=t[(t.status=="FILLED")&t.grade.isin(["A","B"])].copy()
        t["T"]=pd.to_datetime(t.signal_day)
        t=t[t["T"]>=split] if oos else t[t["T"]<split]
        sign=np.where(t.direction=="LONG",1,-1)
        if m=="M1":
            t["ref"]=t["T"]  # scan day close
        else:  # M2 uses prior session's close for regime
            idx=close.index
            t["ref"]=[idx[idx.get_loc(x)-1] if x in idx else pd.NaT for x in t["T"]]
        t["nifty_50"]=[n50.get(x,np.nan) for x in t.ref]; t["nifty_200"]=[n200.get(x,np.nan) for x in t.ref]
        t["breadth"]=[breadth.get(x,np.nan) for x in t.ref]
        t["stk_50"]=[at(close,k,x)>at(sma50,k,x) for k,x in zip(t.key,t.ref)]
        t["stk_200"]=[at(close,k,x)>at(sma200,k,x) for k,x in zip(t.key,t.ref)]
        t["ext20_atr"]=[(at(close,k,x)-at(sma20,k,x))/at(atr,k,x) for k,x in zip(t.key,t.ref)]
        t["dow"]=t["T"].dt.day_of_week
        print(f"\n################ {m} {'OOS' if oos else 'IS'} n={len(t)} win={(t.r_net>0).mean()*100:.1f} meanR={t.r_net.mean():.3f}")
        if m=="M1":
            for s in ("S1","S2"):
                x=t[t.setup==s]
                print(f"\n======= {s} n={len(x)} win={(x.r_net>0).mean()*100:.1f} meanR={x.r_net.mean():.3f}")
                for col,b in (("nifty_50",None),("nifty_200",None),("breadth",[0,30,50,70,100]),("stk_200",None),("ext20_atr",[-50,0,1,2,3,50]),("dow",None)):
                    bucket(x,col,b,s)
        else:
            t["nifty_gap_with"]=[sign_*(at(opn,NIFTY,x)-at(close,NIFTY,r))/at(close,NIFTY,r)*100 for sign_,x,r in zip(sign,t["T"],t.ref)]
            t["stk20_with"]=[(s_*(at(close,k,r)-at(sma20,k,r))>0) for s_,k,r in zip(sign,t.key,t.ref)]
            for side in ("LONG","SHORT"):
                x=t[t.direction==side]
                print(f"\n======= {side} n={len(x)} win={(x.r_net>0).mean()*100:.1f} meanR={x.r_net.mean():.3f}")
                for col,b in (("nifty_50",None),("breadth",[0,30,50,70,100]),("nifty_gap_with",[-10,-0.5,0,0.5,10]),("stk20_with",None),("stk_200",None),("dow",None)):
                    bucket(x,col,b,side)
asyncio.run(main())
