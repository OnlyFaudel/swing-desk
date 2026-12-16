"""Round 173 (Explorer, credit_macro beat, run 2). Do rising 10-year yields hit our cash-burning names harder than
the market, and does a yield jump PREDICT anything for them?

Why: the world brief of Dec 13 (desk fact) says rate pressure "falls hardest on the money-losing names". Round 144
could only read yields through IEF; the Treasury's own DGS10 is now in data/daily (Dec 7 fix), so this reads the real
series with officialdaily.known() (outside series at the day a 7 PM decision could have it; DGS10 delay 0 sessions).

Baskets (equal weight of names trading that day, official adjusted ret):
  burners : pre-revenue / cash-burning names. 2016-20: LTBR UEC DNN UUUU. 2021-26 adds OKLO SMR NNE ASPI when listed.
  power   : contracted power, CEG VST TLN (VST only before 2022).
Tests (all minus SPY; one number per calendar month for t-stats so overlapping days aren't independent):
  A same-day: basket ret on days the 10-year rose >= 8bp vs fell >= 8bp (descriptive: the beta claim).
  B predictive: 10-year up >= 30bp over 20 sessions (known at close t), basket next 10 sessions from close t+1,
    minus the era's average 10-session result, 0.2% costs. Both halves must agree.
Variants: 2 baskets x (A + B) = 4.
Run: python3 datarepo.py link ../swing-desk-data ; python3 research/round173_yield_burners.py
"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import officialdaily as od

BURN = ["LTBR", "UEC", "DNN", "UUUU", "OKLO", "SMR", "NNE", "ASPI"]
POWER = ["CEG", "VST", "TLN"]
ERAS = [("2016-20", "2016-01-01", "2020-12-31"), ("2021-26", "2021-01-01", "2026-12-31")]


def tstat(s):
    m = s.groupby(s.index.to_period("M")).mean().dropna()
    return (m.mean() / (m.std(ddof=1) / np.sqrt(len(m)))) if len(m) > 2 else np.nan, len(m)


def main():
    spy = od.load(["SPY"], field="close").SPY.dropna(); idx = spy.index
    ret = od.load(BURN + POWER + ["SPY"], field="ret").reindex(idx)
    vol = od.load(BURN + POWER, field="volume").reindex(idx)
    ret[BURN + POWER] = ret[BURN + POWER].where(vol > 0)
    y = od.known(["DGS10", "SPY"], field="close").DGS10.reindex(idx).ffill()
    dy1 = (y - y.shift(1)) * 100; dy20 = (y - y.shift(20)) * 100
    print("DGS10 coverage:", y.first_valid_index(), "to", y.last_valid_index(), "| last", round(y.iloc[-1], 2))
    out = []
    for name, names in (("burners", BURN), ("power", POWER)):
        b = ret[names].mean(axis=1) - ret.SPY
        cum = (1 + b.fillna(0)).cumprod()
        fwd10 = cum.shift(-11) / cum.shift(-1) - 1 - 0.002          # enter close t+1, hold 10 sessions
        for era, a, z in ERAS:
            sel = (idx >= a) & (idx <= z)
            bb, d1, d20, f = b[sel], dy1[sel], dy20[sel], fwd10[sel]
            up, dn = bb[d1 >= 8].dropna(), bb[d1 <= -8].dropna()
            tu, nu = tstat(up); td, nd = tstat(dn)
            sig = f[(d20 >= 30)].dropna(); base = f.dropna().mean()
            ts, ns = tstat(sig - base)
            out.append((name, era, len(up), up.mean() * 100, tu, len(dn), dn.mean() * 100, td,
                        len(sig), (sig.mean() - base) * 100, ts, ns))
    print(f"{'basket':8} {'era':8} | {'n up':>5} {'up%':>6} {'t':>5} | {'n dn':>5} {'dn%':>6} {'t':>5} | "
          f"{'n sig':>5} {'edge10%':>7} {'t':>5} {'mo':>3}")
    for r in out:
        print(f"{r[0]:8} {r[1]:8} | {r[2]:5d} {r[3]:6.2f} {r[4]:5.2f} | {r[5]:5d} {r[6]:6.2f} {r[7]:5.2f} | "
              f"{r[8]:5d} {r[9]:7.2f} {r[10]:5.2f} {r[11]:3d}")
    # current state
    print("last 20-session 10y change (bp):", round(dy20.iloc[-1], 1), "| last day:", round(dy1.iloc[-1], 1), idx[-1].date())


if __name__ == "__main__":
    main()
