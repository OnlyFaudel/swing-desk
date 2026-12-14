"""Explorer run 40 (beat ai_financing): after a big ORCL down day (AI-financing stress proxy),
do our power/nuclear names keep falling (short-side/avoid signal) or rebound, vs SPY?
Official daily data (officialdaily.load). Signal day D = ORCL close-to-close ret <= THR.
Outcome: basket mean of next-H-session return (enter D close, so no look-ahead) minus SPY's.
Costs: 0.2% round trip deducted. One observation per signal day (clustered by day).
Halves 2016-20 and 2021-26. Variants: THR in (-0.04,-0.06) x H in (1,5) = 4 variants."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pandas as pd, officialdaily as od
BASKET=['VST','CEG','TLN','OKLO','SMR','CCJ','BWXT','LEU']
r=od.load(BASKET+['ORCL','SPY'],'2016-01-01','2026-12-12','ret')
if isinstance(r,dict): r=pd.DataFrame(r)
r=r.sort_index(); r.index=pd.to_datetime(r.index)
out=[]
for thr in (-0.04,-0.06):
  for H in (1,5):
    fwd=r.rolling(H).sum().shift(-H)           # sum of log-ish returns D+1..D+H
    ex=fwd[BASKET].sub(fwd['SPY'],axis=0)
    sig=r['ORCL']<=thr
    for lo,hi in (('2016','2020'),('2021','2026')):
      s=sig[lo:hi]; d=s[s].index
      v=ex.loc[d].mean(axis=1).dropna()-0.002
      base=ex[lo:hi].mean(axis=1).dropna()-0.002
      t=v.mean()/(v.std(ddof=1)/np.sqrt(len(v))) if len(v)>2 else float('nan')
      out.append(dict(thr=thr,H=H,half=f'{lo}-{hi}',n=len(v),mean=round(v.mean()*100,2),
                      base=round(base.mean()*100,2),hit=round((v>0).mean(),2),t=round(t,2)))
print(pd.DataFrame(out).to_string(index=False))
