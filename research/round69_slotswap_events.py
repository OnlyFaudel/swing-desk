"""Round 69 (Night Shift, 2026-11-29): independent check of the live sharp-drop SLOT SWAP.

Live rule (config.json sharp_drop.swap, research/round58): when all 3 sharp-drop slots are full and a fresh 15%-in-5-sessions
drop appears, sell the open sharp-drop lot that is up 6%+ and buy the new one (max 1 a day). The Darwin audit (round64) kept it
with "better as eras but only 2 of 4 sub-periods; watch it".

This script measures each swap the simulator made on its own merits (no account path): for every swap day,
  new lot  = buy the new drop at that close, live exit (first close >= +10% within 10 sessions, else the 10th close), minus the S&P
  old lot  = keep the sold lot instead, live exit from ITS entry (first close >= +10% of its entry, else its 10th session), minus the S&P
  swap edge = new - old - 0.2% (the extra round trip the swap costs).
Swap days come from research/round69_slotswap_check.py (a copy of round64_darwin_sweep.py that saves them: SCOUT=<file>).
Results are averaged per swap day (max 1 swap a day anyway) and split 2008-18 / 2019-26 and into four sub-periods.

Run:  python3 research/round69_slotswap_events.py /tmp/r69/sc_W1_C0.002_G0.06.pkl [more files]
"""
import sys, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
import json, os
N = pd.read_pickle('/tmp/sz/daily_max.pkl'); C = N['Close']
WW = pd.read_pickle('/tmp/wide/wide.pkl')
WIDE = [t for t in sorted(set(WW.columns.get_level_values(1))) if t not in C.columns]
C = pd.concat([C, WW['Close'][WIDE]], axis=1)
idx = C.loc["2007-06-01":].index
C = C.reindex(idx)
spy = C['SPY']
COST = 0.002


def live_exit(j, i0, start):
    """Exit index/price for a lot bought at close i0, evaluated from day `start` onward (start > i0)."""
    e = C.iat[i0, j]
    last = min(i0 + 10, len(idx) - 1)
    for k in range(start, last + 1):
        px = C.iat[k, j]
        if np.isnan(px):
            continue
        if px >= e * 1.10:
            return k, px
    k = last
    while np.isnan(C.iat[k, j]) and k > start:
        k -= 1
    return k, C.iat[k, j]


def edge_table(sc):
    rows = []
    for js, i, ie, jn in sc:
        if i + 1 >= len(idx):
            continue
        # new lot
        kn, pn = live_exit(jn, i, i + 1)
        new = pn / C.iat[i, jn] - 1 - (spy.iat[kn] / spy.iat[i] - 1)
        # old lot kept: remaining return from today's close
        ko, po = live_exit(js, ie, i + 1)
        old = po / C.iat[i, js] - 1 - (spy.iat[ko] / spy.iat[i] - 1)
        rows.append(dict(d=idx[i], new=new, old=old, edge=new - old - COST, held_old=ko - i, held_new=kn - i,
                         sold=C.columns[js], bought=C.columns[jn]))
    return pd.DataFrame(rows)


def summ(x, label):
    if len(x) < 2:
        return f"{label} n{len(x)}"
    m = x.mean() * 100; t = x.mean() / x.std() * np.sqrt(len(x))
    return f"{label} {m:+.2f}% (t {t:+.1f}, n {len(x)}, won {(x > 0).mean()*100:.0f}%)"


if __name__ == "__main__":
    for f in sys.argv[1:]:
        sc = pd.read_pickle(f)
        T = edge_table(sc)
        if T.empty:
            print(os.path.basename(f), "no swaps"); continue
        y = T.d.dt.year
        print(f"== {os.path.basename(f)}: {len(T)} swaps")
        print("  " + " | ".join([summ(T.edge[y <= 2018], "08-18"), summ(T.edge[y >= 2019], "19-26")]))
        print("  " + " | ".join(summ(T.edge[(y >= a) & (y <= b)], f"{a%100:02d}-{b%100:02d}") for a, b in ((2008, 2012), (2013, 2018), (2019, 2022), (2023, 2026))))
        print(f"  new lot {T.new.mean()*100:+.2f}% vs S&P (held {T.held_new.mean():.1f}) | kept old lot {T.old.mean()*100:+.2f}% (held {T.held_old.mean():.1f} more)"
              f" | median edge {T.edge.median()*100:+.2f}% | without the 2 best swaps {T.edge.drop(T.edge.nlargest(2).index).mean()*100:+.2f}%")
        if os.environ.get('SHOW'):
            print(T.sort_values('edge').to_string())
