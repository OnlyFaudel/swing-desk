"""Round 104 (2026-12-01, Night Shift), part 2: the Thanksgiving run-up rule as a direct event study on OFFICIAL prices.

Live rule (run.py holiday_trades): buy our 10 nuclear names at Tuesday's close before Thanksgiving (15% of the account,
split evenly), sell at Black Friday's close. Question: does it earn anything on its own, with and without the basket gate
(the 10-name equal-weight basket below its 10-day average at Tuesday's close blocks the buy)?

Data: officialdaily.load (data/daily, Alpaca SIP, adjusted `ret`), 2016-2026. Nothing before 2016 has an official source.
Per Thanksgiving: equal-weight return of the names listed that day, Tue close -> Fri close (2 sessions), minus 0.2% round
trip; compared with SPY, with SSO (where idle money is parked above the S&P 200-day) and with URA over the same window.
Base rate: every other Tue -> Thu (2-session) window of the same years, same names, same cost, split by the same gate.
Independent check: the related speculative names (OKLO SMR NNE LTBR ASPI) and the power peers (NRG, XLU).
One number per Thanksgiving (returns clustered by day). No look-ahead: the gate and the names are known at Tuesday's close.
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import officialdaily as od  # noqa: E402

NUC = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
REL = ["OKLO", "SMR", "NNE", "LTBR", "ASPI"]
PEERS = ["NRG", "XLU"]
BEN = ["SPY", "SSO", "URA"]
COST = 0.002

ret = od.load(NUC + REL + PEERS + BEN, "2016-01-01", "2026-12-31", "ret")
vol = od.load(NUC + REL + PEERS + BEN, "2016-01-01", "2026-12-31", "volume")
ret = ret.where(vol > 0)  # zero-volume filler rows (TLN 2016-24 etc., see the ops fact) are not trading days for that name
ret.index = pd.to_datetime(ret.index)
idx = ret.index

bask_r = ret[NUC].mean(axis=1, skipna=True).fillna(0)
bask = (1 + bask_r).cumprod()
gdown = bask < bask.rolling(10).mean()  # the live gate (70 hourly bars ~ 10-11 sessions)


def win(cols, i0, n=2):
    """Equal-weight return of the names trading at i0, close i0 -> close i0+n, minus cost."""
    r = ret[cols].iloc[i0 + 1:i0 + 1 + n]
    live = [c for c in cols if not np.isnan(ret[c].iloc[i0]) and r[c].notna().all()]
    if not live:
        return np.nan, 0
    g = (1 + r[live]).prod() - 1
    return g.mean() - COST, len(live)


def bench(t, i0, n=2):
    return (1 + ret[t].iloc[i0 + 1:i0 + 1 + n]).prod() - 1


def tg_tuesday(y):
    d = pd.Timestamp(y, 11, 1)
    thu = d + pd.Timedelta(days=(3 - d.dayofweek) % 7 + 21)
    return thu - pd.Timedelta(days=2)


rows = []
for y in range(2016, 2027):
    tue = tg_tuesday(y)
    if tue not in idx:
        continue
    i0 = idx.get_loc(tue)
    if i0 + 2 >= len(idx):
        continue
    assert idx[i0 + 2].day == tue.day + 3, (y, idx[i0 + 2])  # Wed, (Thu closed), Fri
    nuc, n = win(NUC, i0)
    rel, nr = win(REL, i0)
    rows.append(dict(year=y, tue=tue.date(), names=n, nuc=nuc, spy=bench("SPY", i0), sso=bench("SSO", i0),
                     ura=bench("URA", i0), rel=rel, nrel=nr, nrg=bench("NRG", i0) - COST, xlu=bench("XLU", i0) - COST,
                     gate_down=bool(gdown.iloc[i0])))
ev = pd.DataFrame(rows)
pd.set_option("display.width", 200)
show = ev.copy()
for c in ["nuc", "spy", "sso", "ura", "rel", "nrg", "xlu"]:
    show[c] = (show[c] * 100).round(2)
print("Every Thanksgiving, Tue close -> Black Friday close (%, nuc/rel/nrg/xlu after 0.2% cost):")
print(show.to_string(index=False))


def tstat(x):
    x = pd.Series(x).dropna()
    return x.mean() / (x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 2 and x.std() > 0 else np.nan


def line(lbl, x):
    x = pd.Series(x).dropna()
    return f"{lbl:34s} n {len(x):2d}  avg {x.mean() * 100:+.2f}%  t {tstat(x):+.2f}  up {(x > 0).mean() * 100:.0f}%"


hist = ev[ev.year <= 2025]
print("\nThanksgiving (2016-2025; 2026 shown separately):")
for era, g in [("2016-20", hist[hist.year <= 2020]), ("2021-25", hist[hist.year >= 2021]), ("all", hist)]:
    print(" ", line(f"{era} nuc", g.nuc))
    print(" ", line(f"{era} nuc - SPY", g.nuc - g.spy))
    print(" ", line(f"{era} nuc - SSO (parking)", g.nuc - g.sso))
    print(" ", line(f"{era} nuc - URA", g.nuc - g.ura))
    print(" ", line(f"{era} gate open (basket >= 10d avg)", g[~g.gate_down].nuc))
    print(" ", line(f"{era} gate shut (basket < 10d avg)", g[g.gate_down].nuc))
print(" ", line("indep: related OKLO/SMR/NNE/LTBR/ASPI", hist.rel))
print(" ", line("indep: NRG", hist.nrg))
print(" ", line("indep: XLU", hist.xlu))
print("  2026:", show[show.year == 2026].to_dict("records"))

# base rate: every other Tuesday -> 2 sessions later in the same years (holiday weeks excluded)
base = []
tgs = {tg_tuesday(y) for y in range(2016, 2027)}
for i0, d in enumerate(idx[:-2]):
    if d.dayofweek != 1 or d in tgs or d.year > 2025 or d < pd.Timestamp("2016-02-01"):
        continue
    if (idx[i0 + 2] - d).days != 2:  # skip holiday-shortened windows
        continue
    r, _ = win(NUC, i0)
    base.append(dict(d=d, nuc=r, spy=bench("SPY", i0), sso=bench("SSO", i0), gate_down=bool(gdown.iloc[i0])))
b = pd.DataFrame(base)
print("\nBase rate, every other Tue close -> Thu close, same names, same cost:")
for era, g in [("2016-20", b[b.d.dt.year <= 2020]), ("2021-25", b[b.d.dt.year >= 2021])]:
    print(" ", line(f"{era} nuc", g.nuc))
    print(" ", line(f"{era} nuc - SSO", g.nuc - g.sso))
    print(" ", line(f"{era} gate open", g[~g.gate_down].nuc))
    print(" ", line(f"{era} gate shut", g[g.gate_down].nuc))
# Thanksgiving vs base: difference in means with a two-sample t
for era, a, g in [("2016-20", hist[hist.year <= 2020], b[b.d.dt.year <= 2020]),
                  ("2021-25", hist[hist.year >= 2021], b[b.d.dt.year >= 2021]), ("all", hist, b)]:
    x, z = a.nuc.dropna(), g.nuc.dropna()
    se = np.sqrt(x.var(ddof=1) / len(x) + z.var(ddof=1) / len(z))
    print(f"  Thanksgiving minus ordinary week {era}: {(x.mean() - z.mean()) * 100:+.2f}%  t {(x.mean() - z.mean()) / se:+.2f}")
print("variants: 4 benchmarks x 2 gate states x 2 eras + 3 independent groups = 19 cells (family thanksgiving_trades)")
