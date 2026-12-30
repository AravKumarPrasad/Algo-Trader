import asyncio, json, sys
import pandas as pd
from sqlalchemy import text
from algo.core.settings import load_settings
from algo.storage.db import make_engine

async def facts(run):
    s=load_settings(); e=make_engine(s.secrets.database_url.get_secret_value())
    async with e.connect() as c:
        rows=(await c.execute(text("select setup_id, facts_json from setups where run_id=:r"),{"r":run})).all()
    await e.dispose()
    return pd.DataFrame([{"setup_id":r[0], **r[1]} for r in rows])

def table(df, col, bins=None):
    d=df.copy()
    if bins is not None: d[col]=pd.cut(d[col], bins)
    g=d.groupby(col, observed=True).agg(n=("r_net","size"), win=("r_net", lambda x:(x>0).mean()*100), meanR=("r_net","mean"))
    print(f"\n-- by {col}\n", g.round(3).to_string())

async def main():
    m=sys.argv[1]; run=sys.argv[2]
    t=pd.read_csv(f"/work/reports/backtest/{m.lower()}_trades.csv")
    f=await facts(run)
    df=t.merge(f.drop(columns=[c for c in ("symbol","signal_day") if c in f]), on="setup_id")
    df=df[(df.status=="FILLED")&(df.grade.isin(["A","B"]))]
    df["year"]=pd.to_datetime(df.signal_day).dt.year
    stops=df[df.exit_reason=="stop"]
    print(m, "filled A+B", len(df), "stops", len(stops))
    print("stopped trades with MFE>=0.5R: %.1f%%, >=1R: %.1f%%" % ((stops.mfe_r>=0.5).mean()*100,(stops.mfe_r>=1).mean()*100))
    print("all trades MFE>=1R: %.1f%%  MFE>=2R: %.1f%%" % ((df.mfe_r>=1).mean()*100,(df.mfe_r>=2).mean()*100))
    if m=="M1":
        for s in ("S1","S2","S3"):
            x=df[df.setup==s]; print(f"\n===== {s}")
            table(x,"trend_alignment"); table(x,"rs_pct",[0,30,60,70,85,95,100]); table(x,"volume_ratio",[0,1.5,2,3,5,100])
            table(x,"vix_state"); table(x,"sector_strong"); table(x,"high_ratio",[0,.8,.9,.95,1.01])
            table(x,"exit_reason")
        s2=df[df.setup=="S2"].sort_values(["symbol","signal_day"]).copy()
        s2["d"]=pd.to_datetime(s2.signal_day); s2["gap"]=s2.groupby("symbol").d.diff().dt.days
        s2["repeat"]=s2.gap.le(14)
        table(s2,"repeat")
    else:
        df["tclose"]=df.setup_id.str[-4:]
        for side in ("LONG","SHORT"):
            x=df[df.direction==side]; print(f"\n===== {side}")
            table(x,"bias_alignment"); table(x,"stock_trend_alignment"); table(x,"tclose")
            table(x,"rvol",[2,3,4,6,100]); table(x,"gap_pct_with",[-50,-1,0,0.5,1.5,50]); table(x,"or_width_atr",[0,.25,.5,.75,1,10])
            table(x,"exit_reason")
asyncio.run(main())
