"""Round 96 (Creator, 2026-11-30, thread 4 idea lab): does the CAUSE of a sharp drop decide the rebound?
Source (thread 3, 2026-11-30): our names now fall with NVIDIA/the chip stocks more than ever (round94: 2026 correlation with
SMH ~0.6, down on ~9 of 10 big chip down days; the Huang exit/return moved them -5..-12% and +5..+10%). So many sharp drops
are now 'the AI/sector trade selling off' rather than news about the company. Old market research (Chan 2003; Da-Liu-
Schaumburg 2014) says no-news / market-driven drops reverse while company-news drops keep drifting. Testable rule:
  the live sharp-drop rule (5-session fall <= -15%, buy at the close, sell +10% or after 10 sessions) earns more when the
  drop was shared (chips, the nuclear group, the market) than when it was the stock's own.
Classifiers, all known at the signal close (no look-ahead):
  A 'chip'   : SMH 5-session return <= -5%           (AI-led drop)  vs  > -5%
  B 'group'  : peer group 5-session return (equal weight of the other names in the same list, U or tier-2) <= -7.5%  vs  > -7.5%
  C 'resid'  : own part = stock r5 - beta*SPY r5 (beta: 250-day daily regression up to the signal day) ; 'own' if the own part
               is <= 2/3 of r5 (i.e. most of the fall is the stock's own) vs 'shared'
  D 'shock'  : the worst single day in the 5 is >= 2/3 of the 5-day fall (one-day news-like gap) vs a slide
Trades: every eligible signal (not only those the account could afford), live exit, 0.2% cost, vs SPY over the same days.
Clustering: average per signal day (and per day per class), t on day averages. Eras 2008-18 / 2019-26.
Independent check: same split with a different yardstick (vs the stock's own peer group instead of SPY) and with entry at the
next day's open (Open from daily_max for U names only).
Whole-account: switch DROPCAUSE=<skip_own|skip_shared|rank_shared> is applied by round96_drop_cause_sim.py (a copy of
round64 with one added filter) only if a split holds in both eras here.
Run: python3 research/round64_data.py ; python3 research/round96_drop_cause.py
"""
import pandas as pd, numpy as np, json, os, warnings; warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
N = pd.read_pickle('/tmp/sz/daily_max.pkl'); X = pd.read_pickle('/tmp/sz/cross.pkl')['Close']
WW = pd.read_pickle('/tmp/wide/wide.pkl')
NUC = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
REL = [t for t in json.load(open(os.path.join(HERE, '..', 'config.json')))['panic_rebound']['related_universe'] if t in N['Close'] and t not in NUC]
U = NUC + REL
WIDE = [t for t in sorted(set(WW.columns.get_level_values(1))) if t not in N['Close'].columns]
C = pd.concat([N['Close'], WW['Close'][WIDE]], axis=1); V = pd.concat([N['Volume'], WW['Volume'][WIDE]], axis=1)
O = N['Open']
idx = C.loc["2007-06-01":].index; C = C.reindex(idx); V = V.reindex(idx); O = O.reindex(idx)
spy = C['SPY']; smh = X['SMH'].reindex(idx).ffill()
R = C.pct_change(); r5 = C.pct_change(5); dv = (C * V).rolling(20).mean(); ok = (C > 3) & (dv > 5e6)
smh5 = smh.pct_change(5); spy5 = spy.pct_change(5); spyR = spy.pct_change()
cov = R.rolling(250, min_periods=120).cov(spyR); var = spyR.rolling(250, min_periods=120).var()
beta = cov.div(var, axis=0)
Ucols = [t for t in U if t in C.columns]; Tcols = [t for t in WIDE if t in C.columns]
def group5(cols):
    g = r5[cols].where(ok[cols])
    s = g.sum(axis=1); n = g.notna().sum(axis=1)
    return s, n
sU, nU = group5(Ucols); sT, nT = group5(Tcols)
worst1 = R.rolling(5).min()
COST = 0.002
rows = []
A = C.values; Ov = O.reindex(columns=C.columns).values; S = spy.values
cols = list(C.columns)
for jj, t in enumerate(cols):
    if t not in Ucols and t not in Tcols: continue
    sig = (r5[t] <= -0.15) & ok[t]
    for d in sig[sig].index:
        i = idx.get_loc(d)
        if i + 1 >= len(idx) or d < pd.Timestamp("2008-01-01"): continue
        e = A[i, jj]; x = None
        for k in range(1, 11):
            if i + k >= len(idx): break
            px = A[i + k, jj]
            if np.isnan(px): continue
            if px >= e * 1.10 or k == 10: x = i + k; break
        if x is None: continue
        ret = A[x, jj] / e - 1 - COST; sret = S[x] / S[i] - 1
        inU = t in Ucols
        gs, gn = (sU, nU) if inU else (sT, nT)
        own5 = r5.iat[i, jj]
        peer = (gs.iloc[i] - own5) / max(gn.iloc[i] - 1, 1) if gn.iloc[i] > 1 else np.nan
        # peer path for the yardstick-check: peer return over the same holding days (equal weight, other names in the list)
        pl = Ucols if inU else Tcols
        pr = (C[pl].iloc[x] / C[pl].iloc[i] - 1).drop(t, errors='ignore')
        pr = pr[ok[pl].iloc[i].drop(t, errors='ignore')].mean()
        b = beta.iat[i, jj]
        own_part = own5 - (b if np.isfinite(b) else 1.0) * spy5.iloc[i]
        oret = np.nan
        if inU and i + 1 < len(idx) and not np.isnan(Ov[i + 1, jj]):
            oe = Ov[i + 1, jj]; ox = None
            for k in range(1, 11):
                if i + k >= len(idx): break
                px = A[i + k, jj]
                if np.isnan(px): continue
                if px >= oe * 1.10 or k == 10: ox = i + k; break
            if ox is not None: oret = A[ox, jj] / oe - 1 - COST - (S[ox] / Ov[i + 1, cols.index('SPY')] - 1 if not np.isnan(Ov[i + 1, cols.index('SPY')]) else S[ox] / S[i] - 1)
        rows.append(dict(date=d, t=t, lst='U' if inU else 'T', ex=ret - sret, exg=ret - pr, exo=oret, r5=own5,
                         chip=smh5.iloc[i] <= -0.05, group=peer <= -0.075 if np.isfinite(peer) else np.nan,
                         own=own_part <= own5 * (2 / 3) if own5 < 0 else np.nan,  # own part is at least 2/3 of the fall
                         shock=worst1.iat[i, jj] <= own5 * (2 / 3)))
df = pd.DataFrame(rows); df['era'] = np.where(df.date.dt.year <= 2018, '2008-18', '2019-26')
df.to_csv('/tmp/r96_trades.csv', index=False)
def stat(sub, col='ex'):
    s = sub.dropna(subset=[col])
    if len(s) == 0: return dict(n=0, days=0, avg=np.nan, t=np.nan, win=np.nan)
    dm = s.groupby('date')[col].mean()
    t = dm.mean() / (dm.std(ddof=1) / np.sqrt(len(dm))) if len(dm) > 2 else np.nan
    return dict(n=len(s), days=len(dm), avg=round(dm.mean() * 100, 2), t=round(t, 2), win=round((s[col] > 0).mean() * 100))
out = {}
print(f"signals {len(df)} (U {int((df.lst=='U').sum())}, tier-2 {int((df.lst=='T').sum())})")
for lst in ['U', 'T', 'all']:
    base = df if lst == 'all' else df[df.lst == lst]
    for era in ['2008-18', '2019-26']:
        b = base[base.era == era]
        out[f'{lst}|{era}|all'] = stat(b)
        for cl in ['chip', 'group', 'own', 'shock']:
            for val in [True, False]:
                sub = b[b[cl] == val]
                key = f'{lst}|{era}|{cl}={val}'
                out[key] = dict(stat(sub), g=stat(sub, 'exg')['avg'], o=stat(sub, 'exo')['avg'])
for k, v in out.items(): print(k, v)
# difference tests (class True minus False), clustered: day-level means per class, Welch t
def diff(sub, cl, col='ex'):
    a = sub[sub[cl] == True].dropna(subset=[col]).groupby('date')[col].mean(); b = sub[sub[cl] == False].dropna(subset=[col]).groupby('date')[col].mean()
    if len(a) < 3 or len(b) < 3: return None
    d = a.mean() - b.mean(); se = np.sqrt(a.var() / len(a) + b.var() / len(b))
    return round(d * 100, 2), round(d / se, 2)
DIF = {}
print("\nTrue minus False, per-day clustered (vs SPY | vs peers | next-open entry, U only):")
for lst in ['U', 'T']:
    for cl in ['chip', 'group', 'own', 'shock']:
        line = []
        for era in ['2008-18', '2019-26']:
            s = df[(df.lst == lst) & (df.era == era)]
            line.append((era, diff(s, cl), diff(s, cl, 'exg'), diff(s, cl, 'exo') if lst == 'U' else None))
        DIF[f'{lst}|{cl}'] = line; print(lst, cl, line)
json.dump(dict(cells=out, diffs={k: [[str(x) for x in z] for z in v] for k, v in DIF.items()}, n=len(df)),
          open(os.path.join(HERE, 'round96_drop_cause.json'), 'w'), indent=1, default=str)
