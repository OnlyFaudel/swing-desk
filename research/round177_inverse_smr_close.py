"""Round 177 (Explorer, beat leveraged_products run 2, 2026-12-20): does the inverse NuScale fund push SMR into the close?

Tradr 2X Short SMR (SMZ) began trading Feb 11 2026 (Benzinga/Finviz, Feb 11 2026). A -2x fund trades L*(L-1) = 6 times
its assets times the stock's move, with the move (a 2x long fund 2 times), so if it mattered SMR's last half hour should
continue big moves more after Feb 11 2026 than before. Reuses round151's build(): x = prior close -> 3:30 PM, y = 3:30 PM
-> close minus SPY, continuation = sign(x) * y, days with |x| >= THR. Compares SMR before/after SMZ, and the control names
(no fund on them) over the same windows. One stock, one year: an era read, not a rule test (two-era bar can't apply).
Run: python3 research/round177_inverse_smr_close.py  (price files linked first)
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from round151_leveraged_etf_close import build, stat, WITHOUT

a = build()
a["c"] = np.sign(a.x) * a.y
WIN = (("2023-01..2025-06 (no SMR fund)", "2023-01-01", "2025-07-01"),
       ("2025-07..2026-02-10 (2x long SMU/SMUP only)", "2025-07-01", "2026-02-11"),
       ("2026-02-11.. (SMZ -2x exists)", "2026-02-11", "2026-12-31"))
for thr in (5, 8):
    for lab, s, e in WIN:
        w = a[(a.date >= s) & (a.date < e) & (a.x.abs() >= thr)]
        smr = w[w.t == "SMR"]
        ctl = w[w.t.isin(WITHOUT)].groupby("date").c.mean()
        print(f"thr {thr}% {lab}: SMR cont {stat(smr.c)} | SMR up-days y {stat(smr[smr.x>0].y)} | "
              f"down-days y {stat(smr[smr.x<0].y)} | control cont {stat(ctl)}")
