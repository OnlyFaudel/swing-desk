"""Round 126 runner: whole-account simulator with vs without the live uranium_momentum rule (research/round126_umom_account.py),
live settings (WIDE=1 RES=0.1 SLOTSWAP=sharp GMIN=0.06 MUT=psize=0.75), BIL as the T-bill parking rate (round 125's stand-in
while DGS3MO is missing). Needs python3 research/round64_data_official.py first. Writes research/round126_umom_account.json.
Official data 2016-26 only (halves 2016-20 / 2021-26)."""
import json, os, re, subprocess, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
import officialdaily as od
SSO = "/tmp/wide/sso.pkl"
z0 = pd.read_pickle(SSO)
if float(np.nansum(np.abs(z0["^IRX"].values))) == 0.0:
    bil = od.load(["BIL"], "2016-01-01", "2026-12-31", "ret")["BIL"]; bil.index = pd.to_datetime(bil.index)
    z = z0.copy(); z["^IRX"] = bil.reindex(z.index).fillna(0.0) * 252 * 100; z.to_pickle(SSO); parking = "BIL (DGS3MO missing)"
else:
    parking = "DGS3MO"
PAT = re.compile(r"WITHOUT .*?:\s+([\d.-]+)%/yr \(16-20\s+([\d.-]+)%, 21-26\s+([\d.-]+)%\) worst\s+([\d.-]+)%")
def run(env_extra):
    env = dict(os.environ, WIDE="1", RES="0.1", SLOTSWAP="sharp", GMIN="0.06", MUT="psize=0.75", TROUT="/tmp/umom_tr.pkl", **env_extra)
    txt = subprocess.run([sys.executable, os.path.join(HERE, "round126_umom_account.py")], env=env, capture_output=True, text=True)
    a = PAT.search(txt.stdout)
    if not a: raise RuntimeError(txt.stdout[-1500:] + txt.stderr[-1500:])
    out = {"cagr": float(a.group(1)), "h1": float(a.group(2)), "h2": float(a.group(3)), "worst": float(a.group(4))}
    tr = pd.read_pickle("/tmp/umom_tr.pkl"); u = tr[tr.rule == "umom"]
    if len(u):
        out["umom_trades"] = {e: dict(n=int(len(g)), avg_pct=round(g.ret.mean() * 100, 2), won_pct=int((g.ret > 0).mean() * 100),
                                      buy_days=int(g.entry.nunique())) for e, g in u.groupby("era")}
    return out
cases = {"live_without_umom": {}, "with_umom_e2": {"UMOM": "1"}, "with_umom_e3": {"UMOM": "1", "UENTRY": "3"},
         "with_umom_e1_upper_bound": {"UMOM": "1", "UENTRY": "1"}, "with_umom_e2_hold10": {"UMOM": "1", "UHOLD": "10"},
         "with_umom_e2_size8": {"UMOM": "1", "USIZE": "0.08"}, "with_umom_e2_th10": {"UMOM": "1", "UTH": "0.10"}}
res = {"parking": parking, "settings": "WIDE=1 RES=0.1 SLOTSWAP=sharp GMIN=0.06 MUT=psize=0.75", "runs": {}}
for k, e in cases.items():
    res["runs"][k] = run(e); print(k, res["runs"][k], flush=True)
z0.to_pickle(SSO)
json.dump(res, open(os.path.join(HERE, "round126_umom_account.json"), "w"), indent=1)
