"""Overnight-bias check on hourly bars. Usage: overnight_bias_check.py DATA_DIR
Needs Yahoo chart JSON: qqq1h nq1h qqq1d spy1h es1h spy1d. Proxy: 60-min opening range, no ADX; exact stop, target, exit."""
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
def datr(daily):   # mean true range of the previous 15 sessions, known before the session
    tr=pd.concat([daily.high-daily.low,(daily.high-daily.close.shift()).abs(),(daily.low-daily.close.shift()).abs()],axis=1).max(axis=1)
    a=tr.rolling(15).mean().shift(1); a.index=a.index.date; return a
T=lambda i:i.strftime("%H:%M")
def build(etf1h,fut1h,etf1d):
    q=load(etf1h); n=load(fut1h); a=datr(load(etf1d)); Q={k:v for k,v in q.groupby(q.index.date)}; N={k:v for k,v in n.groupby(n.index.date)}; prev=None; D=[]
    for t in sorted(set(Q)&set(N)):
        r=Q[t]; r=r[(T(r.index)>="09:30")&(T(r.index)<"16:00")]; on=N[t]; o9=on[(on.index.hour>=1)&(on.index.hour<9)]; z=on[on.index.hour==15]
        if len(r)<7 or T(r.index)[0]!="09:30" or len(o9)<8 or z.empty or t not in a.index: prev=None if z.empty or r.empty else z.close.iloc[-1]/r.close.iloc[-1]; continue
        if prev: 
            o=r.open.iloc[0]*prev; D.append((t,r,(o-o9.low.min())/(o9.high.max()-o9.low.min()),a[t]))
        prev=z.close.iloc[-1]/r.close.iloc[-1]
    return D
al=lambda f:1 if f>2/3 else -1 if f<1/3 else 0
def go(D,side,sm=.3,tm=.9,C=.02,opt=False):
    R=[]
    for t,r,f,a in D:
        s=side(f,t)
        if not s: continue
        oh,ol=r.high.iloc[0],r.low.iloc[0]
        for i in range(1,5):
            c=r.close.iloc[i]
            if (c>oh if s>0 else c<ol):
                e=r.open.iloc[i+1]; sl=e-s*sm*a; tp=e+s*tm*a; x=r.open.iloc[6]
                for j in range(i+1,6):
                    b=r.iloc[j]; hs=b.low<=sl if s>0 else b.high>=sl; ht=b.high>=tp if s>0 else b.low<=tp
                    if hs: x=min(b.open,sl) if s>0 else max(b.open,sl); break
                    if ht: x=tp; break
                p=(x-e)*s/e*100-C; R.append((pd.Timestamp(t),p,p/(sm*a/e*100))); break
    return pd.DataFrame(R,columns=["t","p","R"]).set_index("t")
def show(n,r):
    x=r.p;h=len(r)//2; print(f"{n:30s}",st(x),"avgR %.3f"%r.R.mean(),"halves R %.1f %.1f"%(r.R[:h].sum(),r.R[h:].sum()),r.R.groupby(r.index.year).sum().round(1).to_dict())
rng=np.random.default_rng(7); allr={}
for nm,args in(("NASDAQ",("qqq1h","nq1h","qqq1d")),("S&P500",("spy1h","es1h","spy1d"))):
    DD=build(*args); print("==",nm,len(DD),"days, 0.02% cost; stop .3 ATR, target .9 ATR, exit 15:30")
    r=go(DD,lambda f,t:al(f)); allr[nm]=r; show("with bias",r); show("  long",go(DD,lambda f,t:max(al(f),0))); show("  short",go(DD,lambda f,t:min(al(f),0)))
    show("against bias (control)",go(DD,lambda f,t:-al(f))); show("middle third: long",go(DD,lambda f,t:1 if al(f)==0 else 0)); show("middle third: short",go(DD,lambda f,t:-1 if al(f)==0 else 0))
    # does the open location matter? shuffle locations across days
    fs=np.array([d[2] for d in DD]); k=[]
    for _ in range(150):
        p=rng.permutation(fs); k.append(go([(d[0],d[1],z,d[3]) for d,z in zip(DD,p)],lambda f,t:al(f)).R.sum())
    print("shuffled-bias total R: median %.1f, 95th %.1f; real %.1f; share >= real %.3f"%(np.median(k),np.percentile(k,95),r.R.sum(),np.mean(np.array(k)>=r.R.sum())))
    for c in(.01,.04): show(f"cost {c}%",go(DD,lambda f,t:al(f),C=c))
    for sm in(.2,.4): show(f"stop {sm} ATR (3R)",go(DD,lambda f,t:al(f),sm=sm,tm=3*sm))
r=allr["NASDAQ"]; x=r.R.values; yr=(r.index[-1]-r.index[0]).days/365.25; m=round(len(x)/yr); s=rng.choice(x,(20000,m)); e=s.cumsum(1); dd=(np.maximum(np.maximum.accumulate(e,1),0)-e).max(1)
eq=r.R.cumsum(); print("NASDAQ trades/yr",m,"R/yr %.1f"%(r.R.sum()/yr),"hist maxDD R %.1f"%(eq.cummax().clip(lower=0)-eq).max(),"P(losing yr) %.2f"%(e[:,-1]<0).mean(),"DD R 50/95",np.percentile(dd,[50,95]).round(1))

