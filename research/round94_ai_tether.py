"""Round 94 (Creator, thread 3 people -> thread-4 style check), 2026-11-30.

Trigger: Jensen Huang's exit from Nvidia (Nov 12 2026) and reinstatement (Nov 23 2026) moved our
nuclear names hard (CCJ +7.4%, UUUU +11%, URNM +6.3% intraday on Nov 23 per Northern Miner) and
Red Cloud's David Talbot claimed: "Uranium stocks used to trade on uranium. Now they trade with AI"
(URNM fell on 88% of the days an AI fund fell >1.5%, Jul 2025 - Nov 2026).

Questions:
 A. What did our names do around each Huang date (Nov 9, 12, 17/18, 23 2026)?
 B. How tightly do our groups move with the chip/AI leaders, year by year 2008-2026?
    (correlation, beta to SMH, share of SMH <= -1.5% days on which the group fell)
 C. Is there a trade? An AI down day (SMH <= -1.5% / -3%, known at the close) -> buy the group at
    that close, hold 1/5/10/20 sessions vs SPY, 0.2% round-trip cost. Split by whether the group
    fell WITH the AI day (sympathy drop) or held up. Eras 2008-18 / 2019-26, one observation per
    signal day (group average), non-overlapping t for 10/20 sessions.
No look-ahead: the signal uses only closes up to day t; entry is day t's close (the live desk buys
~3:30-3:40 PM, which an earlier fact found makes no material difference).
Data: Yahoo daily adjusted closes (cached in SCR). Run: python3 research/round94_ai_tether.py
"""
import os, json, warnings
import numpy as np, pandas as pd
warnings.filterwarnings('ignore')
import yfinance as yf

SCR = os.environ.get('SCR', '/tmp/r94')
os.makedirs(SCR, exist_ok=True)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'round94_ai_tether.json')

GROUPS = {
    'miners': ['CCJ', 'UEC', 'DNN', 'UUUU', 'NXE', 'URG'],
    'fuel_reactor': ['LEU', 'BWXT', 'OKLO', 'SMR', 'NNE'],
    'power': ['CEG', 'VST', 'TLN'],
}
LEAD = ['SMH', 'NVDA']
EXTRA = ['SPY', 'URNM', 'URA']
ALL = sorted(set(sum(GROUPS.values(), [])) | set(LEAD) | set(EXTRA))
COST = 0.002


def load():
    f = os.path.join(SCR, 'px.pkl')
    if os.path.exists(f):
        return pd.read_pickle(f)
    px = yf.download(ALL, start='2007-01-01', end='2026-11-28', progress=False, auto_adjust=True)['Close']
    px.to_pickle(f)
    return px


def eras(s):
    return {'2008-18': s[(s.index >= '2008-01-01') & (s.index < '2019-01-01')],
            '2019-26': s[s.index >= '2019-01-01']}


def tstat(v):
    v = v.dropna()
    return float(v.mean() / (v.std() / np.sqrt(len(v)))) if len(v) > 2 and v.std() > 0 else float('nan')


def nonoverlap(idx, H, tr):
    pick, last = [], None
    for d in idx:
        i = tr.get_loc(d)
        if last is None or i - last >= H:
            pick.append(d); last = i
    return pick


def main():
    px = load().ffill(limit=3)
    px = px[px['SPY'].notna()]
    r = px.pct_change()
    tr = px.index
    res = {'A_huang_window': {}, 'B_tether_by_year': {}, 'C_trade': {}}

    # A. window
    win = r.loc['2026-11-02':'2026-11-27', ['NVDA', 'SMH', 'SPY', 'URNM', 'CCJ', 'UUUU', 'UEC', 'NXE', 'DNN', 'LEU',
                                               'OKLO', 'SMR', 'NNE', 'BWXT', 'CEG', 'VST', 'TLN']]
    print('A. daily % moves Nov 2026')
    print((win * 100).round(1).to_string())
    res['A_huang_window'] = {d.strftime('%Y-%m-%d'): {k: round(float(v) * 100, 2) for k, v in row.items() if pd.notna(v)}
                             for d, row in win.iterrows()}
    cum = px.loc['2026-11-11':'2026-11-27'].iloc[[0, -1]]
    print('Nov 11 close -> Nov 27 close %:', ((cum.iloc[1] / cum.iloc[0] - 1) * 100).round(1)[win.columns].to_dict())

    grp = {g: r[t].mean(axis=1, skipna=True) for g, t in GROUPS.items()}
    gcount = {g: r[t].notna().sum(axis=1) for g, t in GROUPS.items()}
    for g in grp:  # need at least 2 names (power: CEG 2022+, VST 2016+, so require 1 for power)
        need = 1 if g == 'power' else 2
        grp[g] = grp[g].where(gcount[g] >= need)

    # B. tether by year
    smh = r['SMH']
    print('\nB. by year: corr with SMH / beta / % of SMH<=-1.5% days the group fell (n)')
    for g, s in grp.items():
        rows = {}
        for y in range(2008, 2027):
            m = (s.index.year == y) & s.notna() & smh.notna()
            if m.sum() < 60:
                continue
            a, b = s[m], smh[m]
            beta = float(np.cov(a, b)[0, 1] / b.var())
            dd = b <= -0.015
            frac = float((a[dd] < 0).mean()) if dd.sum() else float('nan')
            rows[y] = {'corr': round(float(a.corr(b)), 2), 'beta': round(beta, 2),
                       'fell_on_ai_down': round(frac, 2), 'n_ai_down': int(dd.sum())}
        res['B_tether_by_year'][g] = rows
        print(g, ' '.join(f"{y}:{v['corr']:+.2f}/{v['beta']:.1f}/{v['fell_on_ai_down']*100:.0f}%({v['n_ai_down']})" for y, v in rows.items()))
    # Talbot's window
    m = (r.index >= '2025-07-01') & (smh <= -0.015)
    u = r['URNM'][m].dropna()
    print(f"Talbot check: URNM fell on {(u<0).mean()*100:.0f}% of {len(u)} SMH<=-1.5% days since Jul 2025")
    res['talbot_check'] = {'urnm_fell_share': round(float((u < 0).mean()), 3), 'n': int(len(u))}
    # base rate of URNM falling on any day in the same window
    ub = r['URNM'][r.index >= '2025-07-01'].dropna()
    res['talbot_check']['urnm_fell_any_day'] = round(float((ub < 0).mean()), 3)

    # C. trade test
    spy = px['SPY']
    print('\nC. AI down day -> buy group at close; forward vs SPY minus 0.2% (mean %, t, n days); base = any day')
    nvar = 0
    for lead in LEAD:
        lr = r[lead]
        for th in (-0.015, -0.03):
            for g, s in grp.items():
                gp = (1 + s.fillna(0)).cumprod().where(s.notna())  # group index (equal weight daily rebalance)
                for split in ('all', 'fell_with', 'held_up'):
                    sig = (lr <= th) & s.notna()
                    if split == 'fell_with':
                        sig &= s <= lr / 2  # group fell at least half as much as the leader
                    elif split == 'held_up':
                        sig &= s >= 0
                    nvar += 1
                    key = f'{lead}<={th:.3f}|{g}|{split}'
                    out = {}
                    for H in (1, 5, 10, 20):
                        fwd = (gp.shift(-H) / gp - 1) - (spy.shift(-H) / spy - 1) - COST
                        base = fwd[s.notna()].dropna()
                        v = fwd[sig].dropna()
                        for en, ve in eras(v).items():
                            be = eras(base)[en]
                            if len(ve) < 8:
                                continue
                            pk = nonoverlap(ve.index, H, tr) if H >= 5 else list(ve.index)
                            vn = ve.reindex(pk)
                            out[f'{H}|{en}'] = {'mean': round(float(ve.mean()) * 100, 2), 'base': round(float(be.mean()) * 100, 2),
                                                'edge': round(float(ve.mean() - be.mean()) * 100, 2),
                                                't_edge_nonoverlap': round(tstat(vn - be.mean()), 2),
                                                'win': round(float((ve > 0).mean()), 2), 'n': int(len(ve)), 'n_nonoverlap': len(pk)}
                    res['C_trade'][key] = out
                    line = ' | '.join(f"{k}: {o['edge']:+.2f} (t {o['t_edge_nonoverlap']:+.1f}, n {o['n']})" for k, o in out.items())
                    print(key, '->', line)
    res['variants'] = nvar
    json.dump(res, open(OUT, 'w'), indent=1)
    print('variants', nvar, 'written', OUT)


if __name__ == '__main__':
    main()
