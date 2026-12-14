"""The whole-account simulator closes a lot whose stock stops trading (Improver, Dec 10 2026, imp-20261209-1).

research/earned_sizing.py used to keep a lot open while its stock had no prices and book it at the first price after:
EXE's (old Chesapeake) panic buy of 2020-06-26 was held 157 days through the bankruptcy and booked -0.2%, and was marked
at its entry price all the while. Now, after more than DARK_MAX (5) dark sessions, the lot is closed at its last traded
price less DARK_LOSS (90%). A made-up history: CCJ falls 17% on a day SPY falls 2.5% (a panic buy), then doesn't trade
for 8 sessions. Fails on the old simulator (the lot is still open, or booked at 0%).
Dec 12: also checks the hook for a rule under test (S["extra"], research/round165_catchup_sim.py).
Dec 13: and a fill price inside the day for such a rule, sold through S["exits"] (research/round169_patient_levels_sim.py)."""
import os, sys, subprocess, tempfile, json
import numpy as np, pandas as pd

ROOT = os.getcwd()
tmp = tempfile.mkdtemp()
idx = pd.bdate_range("2020-01-02", periods=60)
NUC = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
tick = ["SPY"] + NUC
c = pd.DataFrame(np.nan, index=idx, columns=tick)
c["SPY"] = 300.0; c["CCJ"] = 60.0
d0 = 30                                    # the panic day
c.iloc[d0:, 0] = 292.5                      # SPY -2.5%
c.iloc[d0, 1] = 50.0                        # CCJ -16.7%, 16.7% under its 20-day high
c.iloc[d0 + 1:d0 + 9, 1] = np.nan            # 8 sessions without a trade
c.iloc[d0 + 9:, 1] = 50.0
v = c.notna() * 1e6
N = pd.concat({"Close": c, "Low": c, "Volume": v, "Open": c, "High": c}, axis=1)
os.makedirs(os.path.join(tmp, "sz")); os.makedirs(os.path.join(tmp, "wide"))
N.to_pickle(os.path.join(tmp, "sz", "daily_max.pkl"))
pd.concat({"Close": pd.DataFrame({"^VIX": 20.0, "NVDA": 100.0}, index=idx)}, axis=1).to_pickle(os.path.join(tmp, "sz", "cross.pkl"))
pd.DataFrame({"SSO": 50.0, "^IRX": 0.0}, index=idx).to_pickle(os.path.join(tmp, "wide", "sso.pkl"))
w = pd.DataFrame({"SPY": 300.0}, index=idx)
pd.concat({"Close": w, "Low": w, "Volume": w, "Open": w}, axis=1).to_pickle(os.path.join(tmp, "wide", "wide.pkl"))

code = """
import sys, json; sys.path.insert(0, 'research'); sys.path.insert(0, '.')
import earned_sizing as es
out = {}
for name, dl in (("default", "x"), ("old booking", None)):
    S = dict(es.BASE, _used={}) if dl == "x" else dict(es.BASE, _used={}, dark_loss=None)
    r = es.run("2020-01-02", S, rules=("panic",))
    out[name] = dict(trades=[(str(t.entry.date()), str(t.exit.date()), round(t.ret, 4), t.tk) for t in r['trades'].itertuples()],
                     open=[o['tk'] for o in r['open_lots']], dark_max=getattr(es, 'DARK_MAX', None), dark_loss=getattr(es, 'DARK_LOSS', None))
r = es.run("2020-01-02", dict(es.BASE, _used={}, extra={"x": lambda i, held: ([(es.CI["CCJ"], 0.1)], i + 1) if i == 10 else None}), rules=("x",))
out["extra"] = [(str(t.entry.date()), str(t.exit.date()), t.tk, t.rule) for t in r['trades'].itertuples()]
r = es.run("2020-01-02", dict(es.BASE, _used={}, extra={"y": lambda i, held: ([(es.CI["CCJ"], 0.1, 50.0)], i + 1) if i == 10 else None},
                              exits={"y": lambda p, i: ("sell", 55.0) if i > p['i'] else "hold"}), rules=("y",))
out["fill_price"] = [(str(t.entry.date()), str(t.exit.date()), round(t.ret, 5)) for t in r['trades'].itertuples()]
print(json.dumps(out))
"""
env = dict(os.environ, ES_SZ_DIR=os.path.join(tmp, "sz"), ES_WIDE_DIR=os.path.join(tmp, "wide"))
p = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, text=True, timeout=300)
ok = True
def check(name, cond):
    global ok
    print(("ok   " if cond else "FAIL ") + name)
    ok = ok and bool(cond)

check("the simulator runs on the small files", p.returncode == 0)
if p.returncode != 0:
    print(p.stderr[-2000:]); sys.exit(1)
out = json.loads(p.stdout.strip().splitlines()[-1])
dflt, old = out["default"], out["old booking"]
buy = str(idx[d0].date())
ccj = [t for t in dflt["trades"] if t[3] == "CCJ" and t[0] == buy]
check("the panic buy is made on the panic day", len(ccj) == 1 or "CCJ" in dflt["open"])
check("DARK_MAX is 5 and DARK_LOSS 0.9", dflt["dark_max"] == 5 and dflt["dark_loss"] == 0.9)
check("the dark lot is closed on the 6th dark session", bool(ccj) and ccj[0][1] == str(idx[d0 + 6].date()))
check("at about -90% after costs", bool(ccj) and -0.91 < ccj[0][2] < -0.89)
check("not left open", "CCJ" not in dflt["open"])
old_ccj = [t for t in old["trades"] if t[3] == "CCJ" and t[0] == buy]
check("dark_loss=None keeps the old booking (no close while dark)", not old_ccj or old_ccj[0][1] > str(idx[d0 + 8].date()))
check("a rule under test (S['extra']) buys at the close and sells at its exit day's close (round 165)",
      out.get("extra") == [[str(idx[10].date()), str(idx[11].date()), "CCJ", "x"]])
check("a rule under test may carry its own fill price, and S['exits'] its exit price (round 169)",
      out.get("fill_price") == [[str(idx[10].date()), str(idx[11].date()), round(55.0 * 0.999 / (50.0 * 1.001) - 1, 5)]])
print("ALL OK" if ok else "FAILED")
sys.exit(0 if ok else 1)
