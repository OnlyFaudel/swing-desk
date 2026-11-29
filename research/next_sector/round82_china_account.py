"""Round 82 check 3 and 4 (2026-11-29, Sector Scout run 5): the whole-account simulator (research/round64_darwin_sweep.py,
unchanged, live settings WIDE=1 RES=0.1 SLOTSWAP=sharp GMIN=0.06 MUT=psize=0.75) on a China ADR desk, and the daily-return
correlation of that account with the nuclear desk's. Same substitution method as round67_pm_account.py and round77_steel_account.py: only
the daily data file (DAILY), the core list (NUCL) and the related list (RELL) change. The China data has no CEG/VST/TLN,
so the AI-power rule never fires there.

Run:  python3 research/next_sector/round82_china_adrs.py --download   (once; /tmp/r82/raw.pkl)
      python3 research/round64_data.py                           (once; /tmp/sz, /tmp/wide)
      python3 research/next_sector/round82_china_account.py
"""
import json, os, subprocess, sys
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
SWEEP = os.path.join(HERE, "..", "round64_darwin_sweep.py")

if os.environ.get("INNER") == "1":  # child process: run the sweep with the substitutions (as round67_pm_account.py)
    src = open(SWEEP).read()
    src = src.replace("N=pd.read_pickle('/tmp/sz/daily_max.pkl')", "N=pd.read_pickle(__import__('os').environ.get('DAILY','/tmp/sz/daily_max.pkl'))")
    a = src.index("NUC=[\"CCJ\""); b = src.index("\n", a)
    src = src[:a] + "NUC=json.loads(__import__('os').environ['NUCL']) if __import__('os').environ.get('NUCL') else " + src[a:b].replace("NUC=", "", 1) + src[b:]
    a = src.index("REL=[t for t"); b = src.index("\n", a)
    src = src[:a] + "REL=[t for t in json.loads(__import__('os').environ['RELL']) if t in C and t not in NUC] if __import__('os').environ.get('RELL') else " + src[a:b].replace("REL=", "", 1) + src[b:]
    src += "\ne.to_pickle(__import__('os').environ['EQOUT'])\n"
    exec(compile(src, SWEEP, "exec"), {"__file__": SWEEP, "__name__": "__main__"})
    sys.exit()

CORE = ["BABA", "PDD", "JD", "BIDU", "NTES", "TCOM", "EDU", "TAL", "VIPS", "HTHT", "BILI", "NIO", "LI", "XPEV", "FUTU", "BEKE"]
NEWA = ["SOHU", "MLCO", "JOYY", "ATHM", "WB", "MOMO", "IQ", "TME", "YMM", "ZTO", "NOAH", "QFIN", "FINV", "LX", "GOTU",
        "HUYA", "DOYU", "KC", "TIGR", "GDS", "MNSO", "BZ", "YRD", "XNET", "CAAS", "UTSI"]
NUCLEAR = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN", "OKLO", "SMR", "NNE", "URA"]
OUT = "/tmp/r82"
raw = pd.read_pickle(f"{OUT}/raw.pkl")
raw = raw.loc[raw["Close"]["SPY"].notna()]
raw = raw.drop(columns=[c for c in raw.columns if c[1] in NUCLEAR or "." in c[1]])
raw.to_pickle(f"{OUT}/daily_china.pkl")
LIVE = dict(RES="0.1", SLOTSWAP="sharp", GMIN="0.06", MUT="psize=0.75")


def sim(tag, **env):
    e = dict(os.environ, INNER="1", EQOUT=f"{OUT}/eq_{tag}.pkl", TROUT=f"{OUT}/tr_{tag}.pkl", **LIVE, **env)
    out = subprocess.run([sys.executable, os.path.abspath(__file__)], env=e, capture_output=True, text=True)
    lines = [l for l in out.stdout.splitlines() if l.startswith(("QUAD", "WITHOUT"))]
    print(f"--- {tag}\n" + "\n".join(lines) + (out.stderr[-800:] if out.returncode else ""), flush=True)
    return pd.read_pickle(f"{OUT}/eq_{tag}.pkl")


def stats(e):
    f = lambda x: ((x.iloc[-1] / x.iloc[0]) ** (365.25 / (x.index[-1] - x.index[0]).days) - 1) * 100
    dd = lambda x: (x / x.cummax() - 1).min() * 100
    q = (("2008", "2012"), ("2013", "2018"), ("2019", "2022"), ("2023", "2026"))
    return (f"{f(e):5.1f}%/yr (08-18 {f(e.loc[:'2018']):5.1f}, 19-26 {f(e.loc['2019':]):5.1f}; quads "
            + " ".join(f"{f(e.loc[a:b]):5.1f}" for a, b in q) + f") worst {dd(e):6.1f}%")


if __name__ == "__main__":
    S = dict(DAILY=f"{OUT}/daily_china.pkl")
    runs = {
        "nuclear_live": sim("nuclear_live", WIDE="1"),
        "china_core_newA_related": sim("china_live", WIDE="1", NUCL=json.dumps(CORE), RELL=json.dumps(NEWA), **S),
        "china_core_only": sim("china_core", WIDE="1", NUCL=json.dumps(CORE), RELL="[]", **S),
        "china_newA_only (no hindsight core)": sim("china_new", WIDE="1", NUCL=json.dumps(NEWA), RELL="[]", **S),
        "china_core_newA_no_tier2": sim("china_notier2", WIDE="0", NUCL=json.dumps(CORE), RELL=json.dumps(NEWA), **S),
        "parking_only": sim("parking_only", WIDE="0", NUCL="[]", RELL="[]", DROPRULE="ai"),
    }
    print("\nSummary (equity curves, $1,000 start, 2008-2026):")
    for k, e in runs.items():
        print(f"{k:38s} {stats(e)}")
    nu = runs["nuclear_live"]
    for k in [k for k in runs if k.startswith("china")]:
        s = runs[k].reindex(nu.index).ffill()
        both = nu / nu.iloc[0] * 500 + s / s.iloc[0] * 500
        print(f"50/50 nuclear + {k:22s} {stats(both)}  daily corr with nuclear {nu.pct_change().corr(s.pct_change()):.2f}"
              f" (08-18 {nu.pct_change().loc[:'2018'].corr(s.pct_change().loc[:'2018']):.2f}, 19-26 "
              f"{nu.pct_change().loc['2019':].corr(s.pct_change().loc['2019':]):.2f})")
    pk = runs["parking_only"]
    for k, e in runs.items():
        print(f"{k:38s} ends at {e.iloc[-1] / pk.iloc[-1]:.2f}x the parking-only account")
    for k in [k for k in runs if k.startswith("china")]:
        x = (runs[k].pct_change() - pk.pct_change()).dropna(); y = (nu.pct_change() - pk.pct_change()).dropna()
        print(f"excess over parking, daily corr {k:34s} vs nuclear {x.corr(y):.2f} (08-18 {x.loc[:'2018'].corr(y.loc[:'2018']):.2f},"
              f" 19-26 {x.loc['2019':].corr(y.loc['2019':]):.2f})")
