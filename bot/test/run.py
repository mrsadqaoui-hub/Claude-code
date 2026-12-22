#!/usr/bin/env python3
"""Runs the real OvernightDrift.mq5 against a simulated broker and compares every trade with an
independent Python version of the rules. Usage: run.py NQ_HOURLY.json   (Yahoo chart JSON, NQ=F 1h 730d)
Hourly bars are expanded to 5-minute bars (open-low-high-close path), so this checks CODE, not profit."""
import json, re, subprocess, sys, tempfile
from pathlib import Path
import numpy as np, pandas as pd
H=Path(__file__).parent; W=Path(tempfile.mkdtemp())
s=(H.parent/"OvernightDrift.mq5").read_text()
s=re.sub(r"^#(property|include).*$","",s,flags=re.M); s=re.sub(r"^input ","",s,flags=re.M); s=s.replace("MqlRates r[];","std::vector<MqlRates> r;")
(W/"bot.inc").write_text(s)
subprocess.run(["g++","-std=c++17","-O2","-Wall","-Wno-format-security","-I",str(W),"-I",str(H),str(H/"main.cpp"),"-o",str(W/"t")],check=True)
r=json.load(open(sys.argv[1]))["chart"]["result"][0]; q=r["indicators"]["quote"][0]
d=pd.DataFrame({k:q[k] for k in("open","high","low","close")},index=pd.to_datetime(r["timestamp"],unit="s",utc=True).tz_convert("America/New_York")).dropna()
d=d[(~d.index.duplicated())&(d.index.minute==0)]
srv=(d.index.tz_localize(None)+pd.Timedelta("7h")); d=d[~srv.duplicated()]; srv=srv[~srv.duplicated()]
rows=[]
for t,(o,h,l,c) in zip(srv,d[["open","high","low","close"]].values):
    p=np.interp(np.arange(13),[0,4,8,12],[o,l,h,c]).round(2); b=int(t.timestamp())
    rows+=[(b+300*i,p[i],max(p[i],p[i+1]),min(p[i],p[i+1]),p[i+1]) for i in range(12)]
m=pd.DataFrame(rows,columns=["t","o","h","l","c"]); m.to_csv(W/"b",sep=" ",index=False,header=False,float_format="%.10g")
rc=subprocess.run([str(W/"t"),str(W/"b"),str(W/"o")]).returncode
got=pd.read_csv(W/"o",sep=" ",header=None,names=["i","x","pi","po","lots","why"])
# independent version of the rules
m["day"]=m.t//86400; m["s"]=m.t%86400; g={k:v for k,v in m.groupby("day")}; ses={}
for k,v in g.items():
    z=v[(v.s>=59400)&(v.s<82800)]
    if len(z)>=60 and z.s.iloc[0]<=60000 and z.s.iloc[-1]>=81900: ses[k]=z.c.iloc[-1]<z.o.iloc[0]
exp=[]
for k,v in g.items():
    prev=[j for j in range(k-5,k) if j in ses]
    if not prev or not ses[prev[-1]]: continue
    wk=k-1
    while (wk+3)%7>=5: wk-=1        # day 0 = Thursday; Monday=0
    late=prev[-1]<wk
    e=v[(v.s>=3600+(600 if late else 0))&(v.s<5400)]
    if e.empty: continue
    e=e.iloc[0]; pin=e.o+2; sl=round(pin*.97,2); out=None
    for _,b in m[m.t>=e.t].head(3000).iterrows():
        if b.t>=k*86400+39600: out=(b.t,b.o,"bot");break
        if b.l<=sl: out=(b.t,b.l,"stop");break
    exp.append((e.t,)+out+(pin,))
n=len(exp); same=n==len(got) and all(abs(a[0]-b.i)<5 and abs(a[1]-b.x)<300 and abs(a[2]-b.po)<.02 and a[3]==b.why and abs(a[4]-b.pi)<.02 for a,b in zip(exp,got.itertuples()))
print(("PASS" if same else "FAIL"),f" every trade matches the independent version (bot {len(got)}, expected {n})")
if not same:
    E={a[0]:a for a in exp}; G={b.i:b for b in got.itertuples()}; print([x for x in E if x not in G][:5],[x for x in G if x not in E][:5]); print([(E[x],tuple(G[x])) for x in E if x in G and (abs(E[x][2]-G[x].po)>.02 or abs(E[x][4]-G[x].pi)>.02)][:4])
sys.exit(rc or not same)
