#!/usr/bin/env python3
"""Runs the real GoldTrend.mq5 against a simulated broker and compares every trade with an independent
Python version. Usage: run_gold.py GOLD_HOURLY.json (Yahoo chart JSON). Checks CODE; results are on Yahoo futures data."""
import json,re,subprocess,sys,tempfile
from pathlib import Path
import numpy as np, pandas as pd
H=Path(__file__).parent; W=Path(tempfile.mkdtemp())
s=(H.parent/"GoldTrend.mq5").read_text()
s=re.sub(r"^#(property|include).*$","",s,flags=re.M); s=re.sub(r"^input ","",s,flags=re.M).replace("MqlRates r[];","std::vector<MqlRates> r;")
(W/"bot.inc").write_text(s)
subprocess.run(["g++","-std=c++17","-O2","-Wall","-Wno-format-security","-I",str(W),"-I",str(H),str(H/"gold.cpp"),"-o",str(W/"t")],check=True)
r=json.load(open(sys.argv[1]))["chart"]["result"][0]; q=r["indicators"]["quote"][0]
d=pd.DataFrame({k:q[k] for k in("open","high","low","close")},index=pd.to_datetime(r["timestamp"],unit="s",utc=True).tz_convert("America/New_York")).dropna()
d=d[(~d.index.duplicated())&(d.index.minute==0)]; srv=d.index.tz_localize(None)+pd.Timedelta("7h"); d=d[~srv.duplicated()]; srv=srv[~srv.duplicated()]
rows=[]
for t,(o,h,l,c) in zip(srv,d[["open","high","low","close"]].values):
    p=np.interp(np.arange(13),[0,4,8,12],[o,l,h,c]).round(2); b=int(t.timestamp()); rows+=[(b+300*i,p[i],max(p[i],p[i+1]),min(p[i],p[i+1]),p[i+1]) for i in range(12)]
m=pd.DataFrame(rows,columns=["t","o","h","l","c"]); m.to_csv(W/"b",sep=" ",index=False,header=False,float_format="%.10g")
rc=subprocess.run([str(W/"t"),str(W/"b"),str(W/"o")]).returncode
got=pd.read_csv(W/"o",sep=" ",header=None,names=["i","x","pi","po","lots","why"])
f=m.groupby(m.t//3600*3600).agg(o=("o","first"),h=("h","max"),l=("l","min"),c=("c","last")); pc=f.c.shift()
atr=pd.concat([f.h-f.l,(f.h-pc).abs(),(f.l-pc).abs()],axis=1).max(axis=1).rolling(14).mean()
L=pd.DataFrame({"c":f.c,"ma":f.c.rolling(200).mean(),"top":f.h.rolling(40).max(),"atr":atr}).shift(1); prevbar=pd.Series(f.index,f.index).shift(1)
exp=[]; pos=None; lastin=-1; SP=.3; busy=-9   # busy: the bot waits 5 s between orders
hrs=m.t.values//3600*3600; keep=L.loc[hrs]; O,C,TT=m.o.values,m.c.values,m.t.values
cL,mL,tL,aL=(keep[k].values for k in("c","ma","top","atr")); pv=prevbar.loc[hrs].values
for i in range(len(m)):
    hr,c,ma,top,A=hrs[i],cL[i],mL[i],tL[i],aL[i]
    if np.isnan(ma) or hr-pv[i]>5*86400: continue
    if not pos and (c<=ma or max(O[i],C[i])+SP<top or lastin==hr): continue
    n=max(1,min(240,int(np.ceil(abs(C[i]-O[i])/.25-1e-9))))
    for k in range(n+1):
        px=np.floor((O[i]+(C[i]-O[i])*k/n)*100+.5)/100; now=int(TT[i])+240*k//n
        if pos:
            if px<=pos[2]: exp.append((pos[0],now,pos[1],px)); pos=None
            elif pv[i]>=pos[0]//3600*3600:
                w=round(c-2*A,2)
                if w>pos[2]+.004 and now-busy>=5:
                    busy=now
                    if px<=w: exp.append((pos[0],now,pos[1],px)); pos=None; continue
                    pos=(pos[0],pos[1],w)
        if not pos and c>ma and px+SP>=top-1e-9 and now-busy>=5:
            busy=now
            if lastin!=hr and px+SP-top<=A: pos=(now,px+SP,round(px+SP-2*A,2)); lastin=hr
G={x.i:x for x in got.itertuples()}; E={x[0]:x for x in exp}
diff=[x for x in set(G)|set(E) if x not in G or x not in E or abs(G[x].pi-E[x][2])>.011 or G[x].x!=E[x][1] or abs(G[x].po-E[x][3])>.011]
print("PASS" if not diff else "FAIL",f" every trade matches the independent version (bot {len(G)}, expected {len(E)}, different {len(diff)})")
for x in sorted(diff)[:6]: print(pd.Timestamp(x,unit="s"),G.get(x),E.get(x))
u=got.po-got.pi; yr=pd.to_datetime(got.i,unit="s").dt.year
print(f"all trades, per ounce, $0.30 spread, no swap: {len(u)} trades, win {(u>0).mean():.0%}, PF {u[u>0].sum()/-u[u<0].sum():.2f}, net ${u.sum():.0f}, by year {u.groupby(yr).sum().round().to_dict()}")
nights=((got.x//86400)-(got.i//86400)).clip(lower=0)
for f in(.25,.5,.75): v=u-f*nights; print(f"  if swap costs ${f:.2f} a night per ounce: net ${v.sum():.0f}, PF {v[v>0].sum()/-v[v<0].sum():.2f} ({nights.sum()} nights)")
sys.exit(bool(rc or diff))
