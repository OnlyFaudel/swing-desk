"""Econometrics (econ.py) on made-up prices with known answers: the factor split adds up and finds the stock's own share,
a planted next-day lead is found and counted only when it holds in both halves and clears the luck bar, a changed
sensitivity is flagged as a break, and the Saturday lines say it in plain words."""
import os, sys, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import numpy as np
import pandas as pd
import econ

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


rng = np.random.default_rng(7)
days = pd.bdate_range("2016-01-04", "2026-11-30")
n = len(days)
cols = {}
mkt = rng.normal(0, 0.01, n)
cols["SPY"] = mkt
ura = rng.normal(0, 0.02, n)
aip = rng.normal(0, 0.015, n)
for t in econ.URAN:
    cols[t] = 1.2 * mkt + ura + rng.normal(0, 0.015, n)
for t in econ.AIP:
    cols[t] = 0.9 * mkt + aip + rng.normal(0, 0.012, n)
for t in ("IEF", "UUP", "XLE", "HENRYHUB", "WTI", "^VIX"):
    cols[t] = rng.normal(0, 0.008, n)
gas = cols["HENRYHUB"]
lead = np.r_[0, gas[:-1]]  # yesterday's gas move
cols["LEU"] = 1.0 * mkt + 0.6 * ura + 0.9 * lead + rng.normal(0, 0.012, n)  # planted: gas leads LEU by a day
own = rng.normal(0, 0.03, n)
cols["BWXT"] = 0.8 * mkt + own  # mostly its own moves
brk = 1.0 * mkt.copy()
brk[-60:] = 3.0 * mkt[-60:]  # its market sensitivity jumped in the last 60 days
cols["CEG"] = brk + 0.8 * aip + rng.normal(0, 0.01, n)
for t in ("OKLO", "SMR", "NNE"):
    cols[t] = np.r_[np.full(n - 300, np.nan), (1.5 * mkt + rng.normal(0, 0.03, n))[-300:]]
R = pd.DataFrame(cols, index=days)

sp = econ.split(R, "BWXT")
check(sp and abs(sum(sp["shares_pct"].values()) - 100) < 1.0, f"the shares add up to 100% ({sp['shares_pct']})")
check(sp["shares_pct"]["own"] > 70 and sp["shares_pct"]["uranium"] < 3, "BWXT's moves are mostly its own here")
w = sp["last5"]
check(abs(w["total_pct"] - sum(v for k, v in w.items() if k not in ("total_pct", "to"))) < 0.2, "this week's move splits exactly into its parts")
sc = econ.split(R, "CCJ")
check(sc["shares_pct"]["uranium"] > 30 and sc["shares_pct"]["market"] > 15, f"a miner is the market plus the uranium group ({sc['shares_pct']})")
r = econ.lead(R, "LEU", "gas", 1)
check(r and r[1] > 5, f"the planted gas -> LEU next-day lead is found (t {r and r[1]})")
r2 = econ.lead(R, "BWXT", "gas", 1)
check(r2 and abs(r2[1]) < 3, f"no lead where none was planted (t {r2 and r2[1]})")
b = econ.breaks(R, "CEG")
check(b["market"]["broke"] and b["market"]["beta_60d"] > 2, f"CEG's jump in market sensitivity is a break ({b['market']})")
check(not econ.breaks(R, "BWXT")["market"]["broke"], "BWXT's didn't change: no break")
econ.term_monthly = lambda R, s, rev=False: None
e = econ.run(R, dt.date(2026, 11, 30))
counted = {(x["leader"], x["stock"], x["horizon_days"]) for x in e["leads_that_count"]}
check(("gas", "LEU", 1) in counted and e["luck_bar"] > 3, f"the lead counts after the luck bar ({e['tests']} tests, bar {e['luck_bar']})")
check(len(counted) <= 3, f"almost nothing else passes by luck ({sorted(counted)})")
ln = econ.lines(e)
check(any(l.startswith("BWXT: over the year") and "its own" in l for l in ln), "plain words per stock")
check(any("gas -> LEU" in l for l in ln) and any("Relationship change: CEG" in l for l in ln), "leads and breaks in the report")
print("t47 OK" if ok else "t47 FAILED")
sys.exit(0 if ok else 1)
