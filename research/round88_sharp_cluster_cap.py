"""Round 88 (2026-11-30, Night Shift): the red team's protection idea on the whole-account simulator.
Question (red team, 2026-11-29): cap combined AMD+SMR+NNE (the three open sharp-drop lots) at ~25% of the account and never add
to NNE on earnings days; does the worst drop fall much while rebound returns stay about the same?
Simulator = research/round64_darwin_sweep.py unchanged (live settings: WIDE=1 RES=0.1 SLOTSWAP=sharp GMIN=0.06 MUT=psize=0.75),
plus these switches (all off by default, so the default run reproduces round64):
  SCAPALL=x        total money in open sharp-drop lots (marked at today's close) may not exceed x of the account; a new sharp
                   buy (incl. slot-swap buys) is shrunk to fit; FIT=skip skips it instead of shrinking.
  SPECCAP=x        the same cap, but only across the speculative/AI cluster (OKLO SMR NNE LTBR ASPI + chips NVDA AMD AVGO TSM MU)
  EARN=skiphold    skip a sharp buy when the stock's earnings reaction session falls inside the 10-session hold
  EARN=exitbefore  sell an open sharp lot at the close before its earnings reaction session
  EARN=skipcause   skip a sharp buy when an earnings reaction session is inside the 5-session drop (earnings-made drop)
  EARNSET=spec     apply EARN only to the speculative/AI cluster (default all)
Earnings dates: Yahoo (yfinance get_earnings_dates, limit 100) saved to /tmp/earn_dates.json; time >= 12:00 New York = reaction the
next session, else the same session. Yahoo dates can be a few days off (round87: Vistra 3 days late), noted in the fact.
Per-trade split: every closed trade carries its ticker; sharp trades are tagged by earnings-in-hold / earnings-in-drop and
averaged per entry day (clustered) by era.
"""
import pandas as pd, numpy as np, json, warnings; warnings.filterwarnings("ignore")
N=pd.read_pickle('/tmp/sz/daily_max.pkl'); C,L,V=N['Close'],N['Low'],N['Volume']
Z=pd.read_pickle('/tmp/wide/sso.pkl'); X=pd.read_pickle('/tmp/sz/cross.pkl')['Close']
NUC=["CCJ","NXE","UEC","DNN","UUUU","LEU","BWXT","CEG","VST","TLN"]
REL=[t for t in json.load(open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'..','config.json')))['panic_rebound']['related_universe'] if t in C and t not in NUC]
U=NUC+REL
WW=pd.read_pickle('/tmp/wide/wide.pkl')
WIDE=[t for t in sorted(set(WW.columns.get_level_values(1))) if t not in C.columns]
C=pd.concat([C,WW['Close'][WIDE]],axis=1); L=pd.concat([L,WW['Low'][WIDE]],axis=1); V=pd.concat([V,WW['Volume'][WIDE]],axis=1)
import os
TIER2=[t for t in WIDE if t not in os.environ.get('DROP','').split(',')] if os.environ.get('WIDE')=='1' else []
SLOTSWAP=os.environ.get('SLOTSWAP','none'); SWAPSEL=os.environ.get('SWAPSEL','winner')
SWAP=os.environ.get('SWAP','none'); SWAPFOR=os.environ.get('SWAPFOR','all'); GMIN=float(os.environ.get('GMIN','0.03'))
RES=float(os.environ.get('RES','0'))
P=dict(ptp=0.10,phold=6,pmkt=-0.02,pstk=-0.03,phigh=-0.15,psize=1.0,stp=0.10,shold=10,sdrop=-0.15,ssize=1.0,cstop=0.85,chold=20,clow=-0.06,csize=0.10,fvix=30,fhold=20,fsize=0.20,ajump=0.06,ahold=5,asize=0.15,tgsize=0.15,yesize=0.10,pcap=100)
for kv in [x for x in os.environ.get('MUT','').split(',') if x]:
    k,v=kv.split('='); assert k in P, k; P[k]=float(v)
SLOTS=int(os.environ.get('SLOTS','3')); PW=os.environ.get('PANICWIDE')=='1'; CW=os.environ.get('CBWIDE')=='1'; VS=float(os.environ.get('VIXSHARP','1')); F3=os.environ.get('FAST3')=='1'; RANK=os.environ.get('RANK','today'); PARK=os.environ.get('PARK','SSO'); PADD=os.environ.get('PANICADD')=='1'; FEARU=os.environ.get('FEARU','nuc')
idx=C.loc["2007-06-01":].index
C=C.reindex(idx); L=L.reindex(idx); V=V.reindex(idx)
spy=C['SPY']; sma=spy.rolling(200).mean(); above=(spy>sma)
sso=Z['SSO'].reindex(idx).ffill()
if os.environ.get('PARK','SSO')=='QLD':
    QQ=pd.read_pickle('/tmp/wide/qld.pkl').reindex(idx).ffill(); sso=QQ['QLD']; pabove=(QQ['QQQ']>QQ['QQQ'].rolling(200).mean())
else:
    pabove=above
tb=(Z['^IRX'].reindex(idx).ffill()/100/252).fillna(0)
vix=X['^VIX'].reindex(idx).ffill(); nvda=X['NVDA'].reindex(idx).ffill()
R=C.pct_change(); r5=C.pct_change(5); dv=(C*V).rolling(20).mean(); ok=(C>3)&(dv>5e6)
HI20=C.rolling(20).max()
SCAPALL=float(os.environ.get('SCAPALL','0')); SPECCAP=float(os.environ.get('SPECCAP','0')); FIT=os.environ.get('FIT','shrink')
EARN=os.environ.get('EARN','none'); EARNSET=os.environ.get('EARNSET','all')
SPEC={'OKLO','SMR','NNE','LTBR','ASPI','NVDA','AMD','AVGO','TSM','MU'}
ERX={}  # column index -> sorted array of earnings reaction session indices
if os.path.exists('/tmp/earn_dates.json'):
    _ed=json.load(open('/tmp/earn_dates.json'))
    for _t,_ds in _ed.items():
        if _t not in C.columns: continue
        rs=set()
        for _s in _ds:
            ts=pd.Timestamp(_s)
            if ts.tzinfo is not None: ts=ts.tz_convert('America/New_York')
            dd=pd.Timestamp(ts.date()); k=idx.searchsorted(dd)
            if k>=len(idx): continue
            if idx[k]==dd and ts.hour>=12: k+=1
            if k<len(idx): rs.add(k)
        ERX[list(C.columns).index(_t)]=np.array(sorted(rs))
def earn_in(j,a,b):
    e=ERX.get(j)
    if e is None or len(e)==0: return False
    k=e.searchsorted(a); return k<len(e) and e[k]<=b
def earn_applies(j): return EARNSET=='all' or C.columns[j] in SPEC
def run(start, end=None, parking=True, rules=("panic","sharp","comeback"), cost=0.002, brake=None, brake_mult=0.5):
    days=idx[(idx>=start)&((idx<=end) if end else True)]
    I={d:i for i,d in enumerate(idx)}
    cash=1000.0; pos=[]; curve=[]; ntr={k:0 for k in rules}; state={}
    for d in days:
        i=I[d]
        # parked cash earns SSO (above 200d) or T-bills (below), decided at yesterday's close
        if parking and i>0:
            pr=(sso.iloc[i]/sso.iloc[i-1]-1) if pabove.iloc[i-1] else tb.iloc[i]
            if np.isnan(pr): pr=0
            cash*=1+pr
        keep=[]
        val0=cash+sum(p['q']*(C.iat[i,p['j']] if not np.isnan(C.iat[i,p['j']]) else p['e']) for p in pos)
        for p in pos:
            px=C.iat[i,p['j']]
            if np.isnan(px): keep.append(p); continue
            done=False
            if p['k']=="panic" and PADD and not p.get('added') and px<=p['e0']*0.90 and i-p['i']<6:
                amt=min(p['q']*p['e0'],cash)
                if amt>=5:
                    q2=amt/(px*(1+cost/2)); p['e']=(p['q']*p['e']+q2*px)/(p['q']+q2); p['q']+=q2; cash-=amt; p['added']=True
            if p['k']=="sharp" and os.environ.get('SADD')=='1' and not p.get('added') and px<=p['e0']*0.90 and i-p['i']<P['shold'] and (os.environ.get('SADDUP')!='1' or above.iloc[i-1]):
                amt=min(p['q']*p['e0'],cash-RES*val0,float(os.environ.get('SCAP','0.45'))*val0-sum(z['q']*(C.iat[i,z['j']] if not np.isnan(C.iat[i,z['j']]) else z['e']) for z in pos if z['k']=='sharp'))
                if amt>=5:
                    q2=amt/(px*(1+cost/2)); p['e']=(p['q']*p['e']+q2*px)/(p['q']+q2); p['q']+=q2; cash-=amt; p['added']=True
            if p['k']=="panic": done = px>=p['e']*(1+P['ptp']) or i-p['i']>=P['phold']
            if p['k']=="sharp": done = px>=p['e']*(1+P['stp']) or i-p['i']>=P['shold'] or (EARN=='exitbefore' and earn_applies(p['j']) and i>p['i'] and earn_in(p['j'],i+1,i+1))
            if p['k'] in ("fear","ai","yearend","tg"): done = i>=p['x']
            if p['k']=="comeback":
                if L.iat[i,p['j']]<=p['e']*P['cstop']: px=p['e']*P['cstop']; done=True
                done = done or i-p['i']>=P['chold']
            if done:
                cash+=p['q']*px*(1-cost/2); TR.append((p['k'], idx[i].year, px*(1-cost/2)/(p['e']*(1+cost/2))-1, i-p['i'], idx[p['i']], C.columns[p['j']]))
            else: keep.append(p)
        pos=keep
        val=cash+sum(p['q']*(C.iat[i,p['j']] if not np.isnan(C.iat[i,p['j']]) else p['e']) for p in pos)
        curve.append(val); state['peak']=max(state.get('peak',val),val)
        held={p['j'] for p in pos}
        def buy(j,frac,k,x=None):
            nonlocal cash
            want=val*frac*(brake_mult if (brake and val<state['peak']*(1-brake)) else 1)
            avail=cash if k=="panic" else cash-RES*val
            if want>avail+5 and SWAP!='none' and (SWAPFOR=='all' or k in SWAPFOR.split(',')):
                PRI={'panic':0,'sharp':1,'comeback':2,'fear':3,'ai':4,'yearend':5,'tg':6}
                cand=[]
                for p in pos:
                    if p['i']>=i or p['j']==j: continue
                    px_=C.iat[i,p['j']]
                    if np.isnan(px_): continue
                    g=px_/p['e']-1
                    hold={'panic':6,'sharp':10,'comeback':20}.get(p['k'],max(1,(p['x'] or i)-p['i']))
                    left=(p['i']+hold-i) if p['k'] in ('panic','sharp','comeback') else ((p['x'] or i)-i)
                    if SWAP=='winner' and g<GMIN: continue
                    if SWAP=='lowerrule' and PRI.get(p['k'],9)<=PRI.get(k,9): continue
                    key={'winner':-g,'loser':g,'mature':left,'lowerrule':-PRI.get(p['k'],9)}[SWAP]
                    cand.append((key,id(p),p,px_))
                for _,_,p,px_ in sorted(cand,key=lambda z:z[:2]):
                    if want<=avail+5: break
                    TR.append((p['k'], idx[i].year, px_*(1-cost/2)/(p['e']*(1+cost/2))-1, i-p['i'], idx[p['i']], C.columns[p['j']])); cash+=p['q']*px_*(1-cost/2); avail+=p['q']*px_*(1-cost/2); pos.remove(p); state['swaps']=state.get('swaps',0)+1
                    state['swapg']=state.get('swapg',[])+[px_/p['e']-1]
            amt=min(want,avail)
            if k=="sharp":
                if EARN=='skiphold' and earn_applies(j) and earn_in(j,i+1,i+int(P['shold'])): state['eskip']=state.get('eskip',0)+1; return
                if EARN=='skipcause' and earn_applies(j) and earn_in(j,i-4,i): state['eskip']=state.get('eskip',0)+1; return
                for cap,members in ((SCAPALL,None),(SPECCAP,SPEC)):
                    if cap<=0 or (members is not None and C.columns[j] not in members): continue
                    openv=sum(z['q']*(C.iat[i,z['j']] if not np.isnan(C.iat[i,z['j']]) else z['e']) for z in pos if z['k']=='sharp' and (members is None or C.columns[z['j']] in members))
                    room=cap*val-openv
                    if amt>room+0.01:
                        state['capped']=state.get('capped',0)+1
                        if FIT=='skip': return
                        amt=room
            if k=="panic": state['pw']=state.get('pw',0)+want; state['pg']=state.get('pg',0)+max(amt,0)
            if amt<5: return
            px=C.iat[i,j]*(1+cost/2); pos.append(dict(j=j,q=amt/px,e=C.iat[i,j],e0=C.iat[i,j],i=i,k=k,x=x)); cash-=amt; held.add(j); ntr[k]+=1
        cols=list(C.columns)
        if "fear" in rules and i>2 and vix.iloc[i]>P['fvix'] and vix.iloc[i]<vix.iloc[i-1]<vix.iloc[i-2] and i-state.get('lastfear',-99)>=20:
            fu={'nuc':NUC,'rel':REL,'wide':TIER2,'nucrel':NUC+REL}[FEARU]
            state['lastfear']=i; js=[cols.index(t) for t in fu if t in cols and ok.iat[i,cols.index(t)] and cols.index(t) not in held]
            for j in js: buy(j,P['fsize']/len(js),"fear",i+int(P['fhold']))
        if "ai" in rules and i>0 and nvda.iloc[i]/nvda.iloc[i-1]-1>=P['ajump']:
            js=[cols.index(t) for t in ("CEG","VST","TLN") if t in cols and ok.iat[i,cols.index(t)] and cols.index(t) not in held]
            for j in js: buy(j,P['asize']/len(js),"ai",i+int(P['ahold']))
        if "yearend" in rules and d.month==12 and d.day>=18 and state.get('ye')!=d.year:
            state['ye']=d.year; y0=idx[(idx.year==d.year)][0]; i0=I[y0]
            ytd=[(C.iat[i,cols.index(t)]/C.iat[i0,cols.index(t)]-1,cols.index(t)) for t in NUC if ok.iat[i,cols.index(t)] and not np.isnan(C.iat[i0,cols.index(t)])]
            ex_i=I[idx[idx>=pd.Timestamp(d.year+1,1,13)][0]] if (idx>=pd.Timestamp(d.year+1,1,13)).any() else len(idx)-1
            for _,j in sorted(ytd)[:3]:
                if j not in held: buy(j,P['yesize'],"yearend",ex_i)
        if "tg" in rules and d.month==11:
            tgd=pd.Timestamp(d.year,11,1); tgd=tgd+pd.Timedelta(days=(3-tgd.dayofweek)%7+21)
            if d==tgd-pd.Timedelta(days=2):
                js=[cols.index(t) for t in NUC if ok.iat[i,cols.index(t)] and cols.index(t) not in held]
                for j in js: buy(j,P['tgsize']/len(js),"tg",i+2)
        if "panic" in rules and spy.iloc[i]/spy.iloc[i-1]-1<=P['pmkt']:
            hits=[(R.iat[i,j],j) for j,t in enumerate(C.columns) if t in NUC and ok.iat[i,j] and R.iat[i,j]<=P['pstk'] and C.iat[i,j]/HI20.iat[i,j]-1<=P['phigh']]
            fill=[(C.iat[i,j]/HI20.iat[i,j]-1,j) for j,t in enumerate(C.columns) if t in REL and ok.iat[i,j] and R.iat[i,j]<=P['pstk'] and C.iat[i,j]/HI20.iat[i,j]-1<=P['phigh']]
            fill2=[(C.iat[i,j]/HI20.iat[i,j]-1,j) for j,t in enumerate(C.columns) if PW and t in TIER2 and ok.iat[i,j] and R.iat[i,j]<=P['pstk'] and C.iat[i,j]/HI20.iat[i,j]-1<=P['phigh']]
            picks=[j for _,j in sorted(hits)]+[j for _,j in sorted(fill)]+[j for _,j in sorted(fill2)]
            npan=sum(1 for p in pos if p['k']=="panic")
            if SLOTSWAP in ('panic','both'):
                extra=[j for j in picks[max(0,3-npan):] if j not in held]
                for j in extra:
                    op=[(C.iat[i,p['j']]/p['e']-1,p) for p in pos if p['k']=='panic' and p['i']<i and not np.isnan(C.iat[i,p['j']])]
                    op=[z for z in op if z[0]>=GMIN] if SWAPSEL!='stuck' else [z for z in op if z[0]<0 and i-z[1]['i']>=3]
                    if not op: break
                    g,p=max(op,key=lambda z:z[0]) if SWAPSEL!='stuck' else min(op,key=lambda z:z[0])
                    TR.append((p['k'], idx[i].year, C.iat[i,p['j']]*(1-cost/2)/(p['e']*(1+cost/2))-1, i-p['i'], idx[p['i']], C.columns[p['j']])); cash+=p['q']*C.iat[i,p['j']]*(1-cost/2); pos.remove(p); npan-=1; state['swaps']=state.get('swaps',0)+1; state['swapg']=state.get('swapg',[])+[g]
                    state.setdefault('swapcheck',[]).append((p['j'],i,p['i'],j))
            for j in picks[:max(0,3-npan)]:
                if j in held: continue
                vx=vix.iloc[i]; s=1 if (vx<25 or vx>=40) else -1; s+=1 if R.iat[i,j]<=-0.08 else (-1 if R.iat[i,j]>-0.05 else 0)
                step=[10,15,25,40,50][max(0,min(4,2+s))] if above.iloc[i] else 10
                buy(j,min(step,P['pcap'])/100*P['psize'],"panic")
        if "sharp" in rules:
            ns=sum(1 for p in pos if p['k']=="sharp")
            kf=(lambda j:R.iat[i,j]) if RANK=='today' else (lambda j:r5.iat[i,j])
            c1=sorted([j for j,t in enumerate(C.columns) if t in U and ok.iat[i,j] and r5.iat[i,j]<=P['sdrop'] and j not in held], key=kf)
            if F3: c1=c1+sorted([j for j,t in enumerate(C.columns) if t in U and ok.iat[i,j] and not r5.iat[i,j]<=P['sdrop'] and C.iat[i,j]/C.iat[i-3,j]-1<=-0.12 and j not in held and j not in c1], key=lambda j:R.iat[i,j])
            c2=sorted([j for j,t in enumerate(C.columns) if t in TIER2 and ok.iat[i,j] and r5.iat[i,j]<=P['sdrop'] and j not in held], key=lambda j:R.iat[i,j])
            cl_=c1+c2
            for j in cl_[:max(0,SLOTS-ns)]:
                buy(j,(0.15 if r5.iat[i,j]<=-0.20 else 0.10)*P['ssize']*(VS if vix.iloc[i]>30 else 1),"sharp")
            if SLOTSWAP in ('sharp','both'):
                for j in cl_[max(0,SLOTS-ns):]:
                    if j in held: continue
                    op=[(C.iat[i,p['j']]/p['e']-1,p) for p in pos if p['k']=='sharp' and p['i']<i and not np.isnan(C.iat[i,p['j']])]
                    op=[z for z in op if (z[0]>=GMIN if SWAPSEL=='winner' else (i-z[1]['i']>=3 and z[0]<0) if SWAPSEL=='stuck' else (r5.iat[i,j]<=-0.20 and z[0]>=GMIN))]
                    if not op: break
                    g,p=max(op,key=lambda z:z[0]) if SWAPSEL!='stuck' else min(op,key=lambda z:z[0])
                    TR.append((p['k'], idx[i].year, C.iat[i,p['j']]*(1-cost/2)/(p['e']*(1+cost/2))-1, i-p['i'], idx[p['i']], C.columns[p['j']])); cash+=p['q']*C.iat[i,p['j']]*(1-cost/2); pos.remove(p); state['swaps']=state.get('swaps',0)+1; state['swapg']=state.get('swapg',[])+[g]
                    state.setdefault('swapcheck',[]).append((p['j'],i,p['i'],j))
                    buy(j,(0.15 if r5.iat[i,j]<=-0.20 else 0.10)*P['ssize']*(VS if vix.iloc[i]>30 else 1),"sharp")
        if "comeback" in rules and not above.iloc[i] and i>0:
            nc=sum(1 for p in pos if p['k']=="comeback")
            cands=[j for j,t in enumerate(C.columns) if (t in U or (CW and t in TIER2)) and ok.iat[i,j] and j not in held and L.iat[i,j]/C.iat[i-1,j]-1<=P['clow'] and C.iat[i,j]>C.iat[i-1,j]]
            cands=sorted(cands,key=lambda j:0 if C.columns[j] in U else 1)
            for j in cands[:max(0,3-nc)]: buy(j,P['csize'],"comeback")
    e=pd.Series(curve,index=days); y=(days[-1]-days[0]).days/365.25
    yr=e.resample("YE").last(); yr=pd.concat([pd.Series([1000.0],index=[days[0]]),yr]).pct_change().dropna()*100
    sc=state.get('swapcheck',[])
    if sc:
        a=[C.iat[min(i+5,len(idx)-1),js]/C.iat[i,js]-1 for js,i,_,jn in sc if not np.isnan(C.iat[min(i+5,len(idx)-1),js])]
        b=[C.iat[min(i+5,len(idx)-1),jn]/C.iat[i,jn]-1 for js,i,_,jn in sc if not np.isnan(C.iat[min(i+5,len(idx)-1),jn])]
        d=np.array(b)-np.array(a); ers=np.array([idx[i].year<=2018 for js,i,_,jn in sc if not np.isnan(C.iat[min(i+5,len(idx)-1),js]) and not np.isnan(C.iat[min(i+5,len(idx)-1),jn])])
        if len(d)==len(ers): print(f"  new minus sold, next 5d: 08-18 {d[ers].mean()*100 if ers.any() else 0:+.2f}% (n {ers.sum()}), 19-26 {d[~ers].mean()*100 if (~ers).any() else 0:+.2f}% (n {(~ers).sum()})", end=' ')
    print(f"  capped {state.get('capped',0)} eskip {state.get('eskip',0)} earn-tickers {len(ERX)}", end=' '); sg=state.get('swapg',[]); print(f"  swaps {state.get('swaps',0)}, avg gain of the sold lot {np.mean(sg)*100 if sg else 0:+.1f}%", end=' ')
    return e,(e.iloc[-1]/1000)**(1/y)-1,(e/e.cummax()-1).min(),ntr,yr


allr=tuple(r for r in ("panic","sharp","comeback","fear","ai","yearend","tg") if r!=os.environ.get("DROPRULE",""))
STATE={}
TR=[]
e,cg,dd,n,yr=run("2008-01-01",rules=allr,brake=0.25)
e1=e.loc[:"2018-12-31"]; e2=e.loc["2019-01-01":]
f=lambda x:((x.iloc[-1]/x.iloc[0])**(365.25/(x.index[-1]-x.index[0]).days)-1)*100
_q=[('08-12','2008-01-01','2012-12-31'),('13-18','2013-01-01','2018-12-31'),('19-22','2019-01-01','2022-12-31'),('23-26','2023-01-01','2026-12-31')]
print('QUAD '+' '.join(f"{n} {f(e.loc[a:b]):5.1f}" for n,a,b in _q), flush=True)
print(f"WITHOUT {os.environ.get('DROPRULE','(nothing)'):9s}: {cg*100:5.1f}%/yr (08-18 {f(e1):5.1f}%, 19-26 {f(e2):5.1f}%) worst {dd*100:6.1f}% (08-18 {((e1/e1.cummax()-1).min())*100:.1f}, 19-26 {((e2/e2.cummax()-1).min())*100:.1f}) ${e.iloc[-1]:,.0f} trades {n}",flush=True)

import collections
tr=pd.DataFrame(TR,columns=['rule','yr','ret','held','entry','tic'])
tr['era']=np.where(tr.yr<=2018,'2008-18','2019-26')
g=tr.groupby(['rule','era']).agg(n=('ret','size'),avg=('ret','mean'),med=('ret','median'),win=('ret',lambda x:(x>0).mean()),held=('held','mean'))
g['avg']=(g.avg*100).round(2); g['med']=(g.med*100).round(2); g['win']=(g.win*100).round(0); g['held']=g.held.round(1)
print(g.to_string())
print(f"WORST10 {((e/e.shift(10)-1).min())*100:.1f}% worst 1-day {(e.pct_change().min())*100:.1f}%")
if os.environ.get('SPLIT')=='1':
    I={d:k for k,d in enumerate(idx)}; cols=list(C.columns)
    s=tr[tr.rule=='sharp'].copy(); s['j']=s.tic.map(cols.index); s['i']=s.entry.map(I)
    s['hasE']=s.j.map(lambda j:j in ERX)
    s['ehold']=[earn_in(j,i+1,i+int(P['shold'])) for j,i in zip(s.j,s.i)]  # planned window, not actual hold (no look-ahead)
    s['edrop']=[earn_in(j,i-4,i) for j,i in zip(s.j,s.i)]
    s['spec']=s.tic.isin(SPEC)
    print('sharp trades with earnings dates:',s.hasE.sum(),'of',len(s))
    for lab,m in [('earnings inside hold',s.ehold),('no earnings in hold',~s.ehold),('drop made by earnings',s.edrop),('drop not earnings',~s.edrop),
                  ('SPEC & earnings in hold',s.spec&s.ehold),('SPEC no earnings in hold',s.spec&~s.ehold)]:
        out=[]
        for era,em in [('08-18',s.yr<=2018),('19-26',s.yr>=2019)]:
            x=s[m&em&s.hasE]; dm=x.groupby('entry').ret.mean()
            t=dm.mean()/(dm.std()/np.sqrt(len(dm))) if len(dm)>2 else np.nan
            out.append(f"{era} n {len(x):3d} days {len(dm):3d} avg {x.ret.mean()*100 if len(x) else 0:+.2f}% t {t:+.1f}")
        print(f"  {lab:28s} "+' | '.join(out))
tr.to_pickle(os.environ.get('TROUT','/tmp/wide/stack_trades2.pkl'))


if os.environ.get("EXPECT") == "1":  # per-buy-day expectations (the Darwin scoreboard's yardstick)
    t2 = tr[tr.entry >= "2019-01-01"]
    for r, g in t2.groupby("rule"):
        ep = g.groupby("entry").ret.mean() * 100
        print(f"{r:9s} buy days {len(ep):3d}  avg {ep.mean():+.2f}%  sd {ep.std():.2f}  won {(ep > 0).mean() * 100:.0f}%  trades {len(g)}")
