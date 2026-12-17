"""Explorer anomaly_hunter run 2 (2026-12-17): unusual PRE-MARKET VOLUME as a signal.
Signal on day D, known before 9:30: pre_vol >= K x its own median of the previous 20 sessions (min 20 obs, pre_vol>0).
Split by pre-market direction (pre_px vs previous close). Outcomes: 9:35 -> close same day (day trade, 0.2% cost),
and close D -> close D+5 vs SPY (swing). Day-clustered t (mean of daily means). 2016-20 vs 2021-26.
Data: data/intraday monthly CSVs (Alpaca minute summaries via the private repo). No look-ahead: pre_vol of D is pre-open."""
import glob, numpy as np, pandas as pd
I=pd.concat([pd.read_csv(f) for f in sorted(glob.glob('data/intraday/20*.csv'))],ignore_index=True)
I['date']=pd.to_datetime(I.date); I=I.sort_values(['t','date']).drop_duplicates(['t','date'])
g=I.groupby('t')
I['prev']=g.close.shift(1)
I['pv']=I.pre_vol.where(I.pre_vol>0)
I['pv_med']=g.pv.transform(lambda s:s.shift(1).rolling(20,min_periods=15).median())
I['rel']=I.pre_vol/I.pv_med
I['pm']=I.pre_px/I.prev-1
I['day']=I.close/I.px935-1-0.002
I['c5']=g.close.shift(-5)/I.close-1
spy=I[I.t=='SPY'].set_index('date')
I['spy5']=I.date.map(spy.close.shift(-5)/spy.close-1); I['spyday']=I.date.map(spy.close/spy.px935-1)
I['x5']=I.c5-I.spy5-0.002; I['xday']=I.day-I.spyday
U=I[I.t!='SPY']
print('tickers',U.t.nunique(),'rows',len(U))
def clus(s,d):
    m=pd.Series(s.values,index=d.values).groupby(level=0).mean()
    return len(s),m.size,m.mean()*100,(m.mean()/m.std()*np.sqrt(m.size) if m.size>2 else np.nan)
nv=0
for K in (5,10):
    for dl,dm in (('pm up 2%+',U.pm>=0.02),('pm flat +-2%',U.pm.abs()<0.02),('pm down 2%+',U.pm<=-0.02)):
        for oc in ('xday','x5'):
            nv+=1; row=[]
            for e,em in (('2016-20',U.date.dt.year<=2020),('2021-26',U.date.dt.year>=2021)):
                x=U[(U.rel>=K)&dm&em&U[oc].notna()]
                n,nd,mu,t=clus(x[oc],x.date); row.append(f'{e} n={n:4d} days={nd:4d} {mu:+.2f}% t {t:.1f}')
            print(f'rel>={K:2d} {dl:13s} {oc:4s} | '+' | '.join(row))
print('variants',nv)
