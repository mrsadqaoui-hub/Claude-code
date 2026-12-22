"""Overnight-drift check. Usage: overnight_check.py DATA_DIR  (Yahoo chart JSON: qqq1d, spy1d daily; nq1h, es1h hourly, 730d)"""
import json,sys
import pandas as pd,numpy as np
D=sys.argv[1]
def load(n):
    r=json.load(open(f"{D}/{n}.json"))["chart"]["result"][0]; q=r["indicators"]["quote"][0]
    d=pd.DataFrame({k:q[k] for k in("open","high","low","close")},index=pd.to_datetime(r["timestamp"],unit="s",utc=True).tz_convert("America/New_York"))
    d=d.dropna(); return d[~d.index.duplicated()]
def st(x,ann=252,yrs=None):
    x=pd.Series(x).dropna(); eq=x.cumsum(); dd=(eq.cummax().clip(lower=0)-eq).max()
    w=x[x>0].sum(); l=-x[x<0].sum(); y=yrs or (x.index[-1]-x.index[0]).days/365.25
    return f"n={len(x):5d} win={100*(x>0).mean():.0f}% PF={w/l:.2f} avg={x.mean():.3f} t={x.mean()/x.std()*len(x)**.5:.2f} total={x.sum():.1f} maxDD={dd:.1f} ret/DD={x.sum()/dd:.2f} Sharpe~{x.mean()/x.std()*(len(x)/y)**.5:.2f}"
# DAILY ETF, percent units, fixed notional. cost bp round trip
for n in("qqq1d","spy1d"):
    d=load(n); on=(d.open.shift(-1)/d.close-1)*100; day=(d.close/d.open-1)*100; red=day<0
    print("\n==",n,d.index[0].date(),d.index[-1].date(),"units=% of fixed notional; net=2bp round trip")
    for a,b in(("1999","2009"),("2010","2020"),("2021","2026"),("2024","2026")):
        m=(d.index>=a)&(d.index<str(int(b)+1))
        print(a,b,"intraday   ",st(day[m])); print(a,b,"overnight  ",st(on[m]-.02))
        print(a,b,"ON aft red ",st(on[m&red]-.02)); print(a,b,"ON aft green",st(on[m&~red]-.02))
# FUTURES hourly: his exact v2/v3: long 18:00 ET -> 04:00 ET (17:00->03:00 CT)
for n,pv,cost in(("nq1h",20,15),("es1h",50,17)):
    d=load(n); d["day"]=d.index.date; d["h"]=d.index.hour
    print("\n==",n,d.index[0],d.index[-1],"USD per 1 contract, cost",cost,"rt; bars",len(d))
    etf=load({"nq1h":"qqq1d","es1h":"spy1d"}[n]); flag={x.date():c-o for x,o,c in zip(etf.index,etf.open,etf.close)}
    g={k:v for k,v in d.groupby("day")}; days=sorted(g); R=[]
    for i,t in enumerate(days):
        e=g[t]; e18=e[e.h==18]
        if e18.empty: continue
        nx=[x for x in days[i+1:i+4]]; ex=None
        for x in nx:
            z=g[x]; z=z[z.h==4]
            if len(z): ex=(x,z.open.iloc[0]);break
        if not ex or (ex[0]-t).days>1: continue
        # last cash session 09:30-16:00 from the ETF's daily open/close (hourly bars cannot start at 09:30)
        rd=next((flag[x] for x in ((pd.Timestamp(t)-pd.Timedelta(days=k)).date() for k in range(6)) if x in flag),None)
        path=pd.concat([e[e.h>=18],g[ex[0]][g[ex[0]].h<4]])
        R.append((pd.Timestamp(t),(ex[1]-e18.open.iloc[0])*pv-cost,rd,(path.low.min()-e18.open.iloc[0])*pv))
    r=pd.DataFrame(R,columns=["t","pnl","rd","mae"]).set_index("t"); red=r.rd<0
    print("every night",st(r.pnl)); print("after red  ",st(r.pnl[red])); print("after green",st(r.pnl[~red]))
    print("worst night",r.pnl.min().round(),"worst open loss",r.mae.min().round(),"after-red worst",r.pnl[red].min().round())
    print(r.pnl.groupby(r.index.year).agg(["count","sum"]).round().T.to_string()); print(r.pnl[red].groupby(r.index[red].year).agg(["count","sum"]).round().T.to_string())
    top=r.pnl[red].nlargest(5); print("after red total w/o best 5 nights",round(r.pnl[red].sum()-top.sum()))
    h=(d.close-d.open)*pv; print("hourly avg USD ET:",h.groupby(d.h).mean().round(1).to_dict())
