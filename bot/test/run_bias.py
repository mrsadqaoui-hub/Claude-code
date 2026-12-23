#!/usr/bin/env python3
"""Runs the real OvernightBias.mq5 against a simulated broker and compares every trade with an independent
Python version. Usage: run_bias.py NQ_HOURLY.json QQQ_DAILY.json  (Yahoo chart JSON). Checks CODE, not profit."""
import json,re,subprocess,sys,tempfile
from pathlib import Path
import numpy as np, pandas as pd
H=Path(__file__).parent; W=Path(tempfile.mkdtemp())
s=(H.parent/"OvernightBias.mq5").read_text()
s=re.sub(r"^#(property|include).*$","",s,flags=re.M); s=re.sub(r"^input ","",s,flags=re.M).replace("MqlRates r[];","std::vector<MqlRates> r;")
(W/"bot.inc").write_text(s)
subprocess.run(["g++","-std=c++17","-O2","-Wall","-Wno-format-security","-I",str(W),"-I",str(H),str(H/"bias.cpp"),"-o",str(W/"t")],check=True)
def load(p):
    r=json.load(open(p))["chart"]["result"][0]; q=r["indicators"]["quote"][0]
    d=pd.DataFrame({k:q[k] for k in("open","high","low","close")},index=pd.to_datetime(r["timestamp"],unit="s",utc=True).tz_convert("America/New_York")).dropna(); return d[~d.index.duplicated()]
d=load(sys.argv[1]); d=d[d.index.minute==0]; srv=d.index.tz_localize(None)+pd.Timedelta("7h"); d=d[~srv.duplicated()]; srv=srv[~srv.duplicated()]
rows=[]
for t,(o,h,l,c) in zip(srv,d[["open","high","low","close"]].values):
    p=np.interp(np.arange(13),[0,4,8,12],[o,l,h,c]).round(2); b=int(t.timestamp()); rows+=[(b+300*i,p[i],max(p[i],p[i+1]),min(p[i],p[i+1]),p[i+1]) for i in range(12)]
m=pd.DataFrame(rows,columns=["t","o","h","l","c"]); m.to_csv(W/"b",sep=" ",index=False,header=False,float_format="%.10g")
q=load(sys.argv[2]); have={x.date() for x in q.index}; days=pd.bdate_range("2022-01-01",q.index[-1].date())
half={x.date() for x in days if (x.month,x.day) in((7,3),(12,24)) or (x.month==11 and x.day_of_week==4 and 23<=x.day<=29)}
with open(W/"h","w") as f:
    for x in days: f.write(f"{int(x.timestamp())} {int(x.date() in have and x.date() not in half)}\n")
rc=subprocess.run([str(W/"t"),str(W/"b"),str(W/"o"),str(W/"h")]).returncode
got=pd.read_csv(W/"o",sep=" ",header=None,names=["i","x","pi","po","lots","why"])
# --- independent version
def bars(n): return m.groupby(m.t//n*n).agg(o=("o","first"),h=("h","max"),l=("l","min"),c=("c","last"))
f=bars(900); D=bars(86400); pc=f.c.shift(); U=f.h.diff(); V=-f.l.diff(); e=lambda x:x.ewm(alpha=1/14,adjust=False).mean()
tr=pd.concat([f.h-f.l,(f.h-pc).abs(),(f.l-pc).abs()],axis=1).max(axis=1); a=e(U.where((U>V)&(U>0),0)); b=e(V.where((V>U)&(V>0),0)); adx=e((100*(a-b).abs()/(a+b)).fillna(0))
dp=D.c.shift(); atr=pd.concat([D.h-D.l,(D.h-dp).abs(),(D.l-dp).abs()],axis=1).max(axis=1).rolling(15).mean().shift()
exp=[]
for k,g in m.groupby(m.t//86400*86400):
    dt=pd.Timestamp(k,unit="s"); s=g.t-k; on=g[(s>=28800)&(s<59400)]; op=g[s==59400]
    if dt.date() not in have or dt.date() in half or len(on)<95 or op.empty or not atr[k]>0 or (f.index<k).sum()<240: continue
    z=(op.o.iloc[0]-on.l.min())/(on.h.max()-on.l.min()); sd=1 if z>2/3 else -1 if z<1/3 else 0
    if not sd: continue
    r=f[(f.index>=k+59400)&(f.index<k+81000)]
    for t,x in r.iloc[1:].iterrows():
        if (x.c>r.h.iloc[0] if sd>0 else x.c<r.l.iloc[0]) and adx[t]>20:
            n=g[(g.t>=t+900)&(g.t<t+1200)]
            if n.empty or t+900>=k+81000: break
            en=n.o.iloc[0]+(2 if sd>0 else 0); R=.3*atr[k]; sl,tp=round(en-sd*R,2),round(en+sd*3*R,2); out=None; adj=0 if sd>0 else 2
            for q_ in m[m.t>=t+900].head(400).itertuples():
                for j,px in enumerate((q_.o,q_.l,q_.h,q_.c)):
                    px+=adj
                    if q_.t==t+900 and j==0: continue
                    if (px-sl)*sd<=0: out=(q_.t,px,"stop")
                    elif (px-tp)*sd>=0: out=(q_.t,tp,"target")
                    elif q_.t>=k+81000: out=(q_.t,px,"bot")
                    if out: break
                if out: break
            if out: exp.append((t+900,en)+out)
            break
G={x.i//300*300:x for x in got.itertuples()}; E={x[0]:x for x in exp}
diff=[x for x in set(G)|set(E) if x not in G or x not in E or abs(G[x].pi-E[x][1])>.02 or abs(G[x].x-E[x][2])>=300 or abs(G[x].po-E[x][3])>.02 or G[x].why!=E[x][4]]
print("PASS" if not diff else "FAIL",f" every trade matches the independent version (bot {len(G)}, expected {len(E)}, different {len(diff)})")
for x in sorted(diff)[:6]: print(pd.Timestamp(x,unit="s"),G.get(x),E.get(x))
sys.exit(bool(rc or diff))
