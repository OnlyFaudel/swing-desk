"""Round 67 (2026-11-29, Night Shift): the whole-account simulator (research/round64_darwin_sweep.py, unchanged, live
settings) run on a precious-metals desk instead of the nuclear one, and the two desks combined.

The sweep's source is read and run with three substitutions: the daily data file (DAILY), the core list (NUCL, JSON) and
the related list (RELL, JSON); the equity curve is saved to EQOUT. Everything else (rules, sizes, parking, costs, tier-2
list) is the live desk's. The AI-power rule finds no CEG/VST/TLN in the precious-metals data, so it never fires there.

Run:  python3 research/next_sector/round67_pm_rules.py --download   (once; /tmp/pm/raw.pkl)
      python3 research/round64_data.py                               (once; /tmp/sz, /tmp/wide)
      python3 research/next_sector/round67_pm_account.py
"""
import json, os, subprocess, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
SWEEP = os.path.join(HERE, "..", "round64_darwin_sweep.py")
sys.path.insert(0, HERE)

if os.environ.get("INNER") == "1":  # child process: run the sweep with the substitutions
    src = open(SWEEP).read()
    src = src.replace("N=pd.read_pickle('/tmp/sz/daily_max.pkl')", "N=pd.read_pickle(__import__('os').environ.get('DAILY','/tmp/sz/daily_max.pkl'))")
    a = src.index("NUC=[\"CCJ\""); b = src.index("\n", a)
    src = src[:a] + "NUC=json.loads(__import__('os').environ['NUCL']) if __import__('os').environ.get('NUCL') else " + src[a:b].replace("NUC=", "", 1) + src[b:]
    a = src.index("REL=[t for t"); b = src.index("\n", a)
    src = src[:a] + "REL=[t for t in json.loads(__import__('os').environ['RELL']) if t in C and t not in NUC] if __import__('os').environ.get('RELL') else " + src[a:b].replace("REL=", "", 1) + src[b:]
    src += "\ne.to_pickle(__import__('os').environ['EQOUT'])\n"
    exec(compile(src, SWEEP, "exec"), {"__file__": SWEEP, "__name__": "__main__"})
    sys.exit()

from round67_pm_rules import ORIG, JUNIORS_NEW, MAJORS, SILVER_ALL
raw = pd.read_pickle("/tmp/pm/raw.pkl")
os.makedirs("/tmp/pm", exist_ok=True)
raw.to_pickle("/tmp/pm/daily_pm.pkl")
LIVE = dict(RES="0.1", SLOTSWAP="sharp", GMIN="0.06", MUT="psize=0.75")


def sim(tag, **env):
    e = dict(os.environ, INNER="1", EQOUT=f"/tmp/pm/eq_{tag}.pkl", TROUT=f"/tmp/pm/tr_{tag}.pkl", **LIVE, **env)
    out = subprocess.run([sys.executable, os.path.abspath(__file__)], env=e, capture_output=True, text=True)
    lines = [l for l in out.stdout.splitlines() if l.startswith(("QUAD", "WITHOUT"))]
    print(f"--- {tag}\n" + "\n".join(lines) + (out.stderr[-800:] if out.returncode else ""), flush=True)
    return pd.read_pickle(f"/tmp/pm/eq_{tag}.pkl")


def stats(e):
    f = lambda x: ((x.iloc[-1] / x.iloc[0]) ** (365.25 / (x.index[-1] - x.index[0]).days) - 1) * 100
    dd = lambda x: (x / x.cummax() - 1).min() * 100
    q = [(a, b) for a, b in (("2008", "2012"), ("2013", "2018"), ("2019", "2022"), ("2023", "2026"))]
    return (f"{f(e):5.1f}%/yr (08-18 {f(e.loc[:'2018']):5.1f}, 19-26 {f(e.loc['2019':]):5.1f}; quads "
            + " ".join(f"{f(e.loc[a:b]):5.1f}" for a, b in q) + f") worst {dd(e):6.1f}%")


if __name__ == "__main__":
    PM = dict(DAILY="/tmp/pm/daily_pm.pkl", NUCL=json.dumps(ORIG), RELL=json.dumps(JUNIORS_NEW))
    runs = {
        "nuclear_live": sim("nuclear_live", WIDE="1"),
        "nuclear_notier2": sim("nuclear_notier2", WIDE="0"),
        "pm_live": sim("pm_live", WIDE="1", **PM),
        "pm_notier2": sim("pm_notier2", WIDE="0", **PM),
        "pm_core15_only": sim("pm_core15_only", WIDE="0", DAILY=PM["DAILY"], NUCL=PM["NUCL"], RELL="[]"),
        "parking_only": sim("parking_only", WIDE="0", NUCL="[]", RELL="[]", DROPRULE="ai"),
    }
    print("\nSummary (equity curves, $1,000 start, 2008-2026):")
    for k, e in runs.items():
        print(f"{k:22s} {stats(e)}")
    for a, b in (("nuclear_live", "pm_live"), ("nuclear_notier2", "pm_notier2")):
        both = runs[a] + runs[b].reindex(runs[a].index).ffill()
        print(f"{'50/50 ' + a + '+' + b.split('_')[0]:22s} {stats(both)}  "
              f"daily corr {runs[a].pct_change().corr(runs[b].pct_change()):.2f}")
    # how much of each desk's gain comes from the stock rules vs parking (excess over the parking-only curve)
    pk = runs["parking_only"]
    for k in ("nuclear_live", "pm_live", "nuclear_notier2", "pm_notier2"):
        e = runs[k]
        print(f"{k:22s} ends at {e.iloc[-1] / pk.iloc[-1]:.2f}x the parking-only account")
