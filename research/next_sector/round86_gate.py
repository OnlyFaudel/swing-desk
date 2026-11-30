"""Round 86c: the 'opposite' that the round-86 screen points to is being out of uranium during its down-trends. Quick
basket-level check (not the whole account): hold the nuclear core basket only while it closed above its N-day average
the day before (no look-ahead), otherwise T-bills (BIL); 0.2% cost per switch. Both eras."""
import os, pickle
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
D = pickle.load(open(os.path.join(HERE, "round86_px.pkl"), "rb")); px = D["px"]
CORE = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
R = px.pct_change(fill_method=None); R = R.where(R.abs() < 0.8)
b = R[CORE].mean(axis=1, skipna=True); b = b[b.index >= "2007-01-03"]
idx = (1 + b.fillna(0)).cumprod()
bil = R["BIL"].reindex(b.index).fillna(0)

def stats(r):
    eq = np.cumprod(1 + r.dropna()); n = len(r.dropna())
    return round((eq.iloc[-1] ** (252 / n) - 1) * 100, 1), round(float((eq / np.maximum.accumulate(eq) - 1).min() * 100), 1)

for n in (50, 100, 150, 200):
    on = (idx > idx.rolling(n).mean()).shift(1).fillna(False)
    sw = on.astype(int).diff().abs().fillna(0)
    r = np.where(on, b, bil) - 0.002 * sw
    r = pd.Series(r, index=b.index)
    out = []
    for era, (x, y) in {"2008-18": ("2008-01-01", "2018-12-31"), "2019-26": ("2019-01-01", "2026-12-31")}.items():
        m = (r.index >= x) & (r.index <= y)
        out.append(f"{era}: gated {stats(r[m])} vs always in {stats(b[m])}, in uranium {on[m].mean():.0%} of days, {int(sw[m].sum())} switches")
    print(f"{n}-day average | " + " | ".join(out))
    if n == 200:
        y26 = (r.index >= "2026-01-28")
        print(f"  2026 (from Jan 28): gated {np.prod(1 + r[y26]) - 1:+.0%} vs basket {np.prod(1 + b[y26].fillna(0)) - 1:+.0%}")
