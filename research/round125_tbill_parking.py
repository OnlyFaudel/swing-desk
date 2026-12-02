"""Round 125 (Night Shift, 2026-12-02): what the missing DGS3MO did to the official whole-account simulator.

Problem: data/daily has no DGS3MO (the bot's FRED and Treasury fetches have not landed it as of the Dec 1 18:02 refresh),
so research/round64_data_official.py writes ^IRX = 0 and every official simulator run since Dec 1 parks cash at 0% below
the S&P 200-day. Open item in the Night Shift log since Dec 1; the Hunter bounded the bias at < 0.9%/yr.

Fix used here (no new data, no network): BIL (SPDR 1-3 Month T-Bill ETF) is already in data/daily with Alpaca's
dividend-adjusted daily `ret`, so its total return IS what parked cash earns in T-bills, net of BIL's 0.1356% fee
(checked: BIL 2019 +2.03%, 2023 +4.94%, 2024 +5.20%, 2025 +4.14%; Treasury 3-month averages ~2.1/5.1/5.0/4.2%).
The sweep turns ^IRX into a daily rate as ^IRX/100/252, so ^IRX = BIL ret * 252 * 100 makes parked cash earn BIL's
exact daily return. Independent check: SGOV (0-3 month T-bills, 0.09% fee) from its first full month (Jul 2020),
BIL before that.

Runs research/round64_darwin_sweep.py unchanged (live settings, WIDE=1 RES=0.1 SLOTSWAP=sharp GMIN=0.06 MUT=psize=0.75)
with three /tmp/wide/sso.pkl versions (zero, BIL, SGOV-spliced) x (live + 7 leave-one-out) = 24 runs, plus the round-123
group-crash add-on (GROUP=1, URA 20%) and the sharp-drop second buy (SADD=1) with zero vs BIL parking.
Needs: python3 research/round64_data_official.py first (writes the /tmp files). Writes research/round125_tbill_parking.json.
Official data 2016-26 only (halves 2016-20 / 2021-26); no pre-2016 source.
"""
import json
import os
import re
import subprocess
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import officialdaily as od  # noqa: E402

SSO = "/tmp/wide/sso.pkl"
z0 = pd.read_pickle(SSO)
if float(np.nansum(np.abs(z0["^IRX"].values))) != 0.0:
    raise SystemExit("sso.pkl already has a non-zero ^IRX (DGS3MO landed?): rebuild with round64_data_official.py --force "
                     "and compare against that instead")
z0.to_pickle("/tmp/wide/sso_zero.pkl")

r = od.load(["BIL", "SGOV", "SPY"], "2016-01-01", "2026-12-31", "ret")
r.index = pd.to_datetime(r.index)
bil = r["BIL"].reindex(z0.index).fillna(0.0)
sg = r["SGOV"].reindex(z0.index)
sgov = bil.copy()
cut = pd.Timestamp("2020-07-01")
sgov[sgov.index >= cut] = sg[sg.index >= cut].fillna(0.0)

out = {"what": __doc__.split("\n")[0], "written": "2026-12-02 Night Shift run 5", "yearly_parking_return_pct": {}}
for name, s in (("BIL", bil), ("SGOV_spliced", sgov)):
    out["yearly_parking_return_pct"][name] = {str(y): round(float(((1 + g).prod() - 1) * 100), 2)
                                              for y, g in s.groupby(s.index.year)}

spy = z0["SPY"]
below = (spy < spy.rolling(200).mean()).shift(1).fillna(False)
st = pd.Timestamp("2016-10-17")
m = below.index >= st
out["share_of_days_below_200d"] = {
    "2016-20": round(float(below[m & (below.index.year <= 2020)].mean()), 3),
    "2021-26": round(float(below[m & (below.index.year >= 2021)].mean()), 3)}
out["bil_earned_on_below_days_pct_total"] = {
    "2016-20": round(float(((1 + bil[m & below & (bil.index.year <= 2020)]).prod() - 1) * 100), 2),
    "2021-26": round(float(((1 + bil[m & below & (bil.index.year >= 2021)]).prod() - 1) * 100), 2)}
print(json.dumps(out, indent=1))

versions = {}
for name, s in (("zero", None), ("BIL", bil), ("SGOV", sgov)):
    z = z0.copy()
    z["^IRX"] = 0.0 if s is None else s * 252 * 100
    p = f"/tmp/wide/sso_{name}.pkl"
    z.to_pickle(p)
    versions[name] = p

PAT = re.compile(r"WITHOUT .*?:\s+([\d.-]+)%/yr \(16-20\s+([\d.-]+)%, 21-26\s+([\d.-]+)%\) worst\s+([\d.-]+)%")
QPAT = re.compile(r"QUAD (.*)")


def run(script, env_extra, ver):
    z = pd.read_pickle(versions[ver])
    z.to_pickle(SSO)
    env = dict(os.environ, WIDE="1", RES="0.1", SLOTSWAP="sharp", GMIN="0.06", MUT="psize=0.75", **env_extra)
    txt = subprocess.run([sys.executable, os.path.join(HERE, script)], env=env, capture_output=True, text=True).stdout
    a = PAT.search(txt)
    q = QPAT.search(txt)
    if not a:
        raise RuntimeError(txt[-2000:])
    return {"cagr": float(a.group(1)), "h1": float(a.group(2)), "h2": float(a.group(3)), "worst": float(a.group(4)),
            "quad": q.group(1).strip() if q else ""}


res = {}
cases = [("live", "round64_darwin_sweep.py", {})] + \
        [(f"without_{d}", "round64_darwin_sweep.py", {"DROPRULE": d}) for d in ("panic", "sharp", "comeback", "fear", "ai", "yearend", "tg")] + \
        [("group_ura20_addon", "round123_group_account.py", {"GROUP": "1", "GINST": "ura", "GSIZE": "0.20"}),
         ("sharp_second_buy", "round64_darwin_sweep.py", {"SADD": "1", "SCAP": "0.45"})]
for case, script, env in cases:
    res[case] = {}
    for ver in ("zero", "BIL", "SGOV"):
        if case in ("group_ura20_addon", "sharp_second_buy") and ver == "SGOV":
            continue
        res[case][ver] = run(script, env, ver)
        print(case, ver, res[case][ver], flush=True)

z0.to_pickle(SSO)  # leave /tmp as the builder wrote it

# rule contributions (live minus without) under each parking version
contrib = {}
for ver in ("zero", "BIL", "SGOV"):
    L = res["live"][ver]
    contrib[ver] = {c.replace("without_", ""): [round(L[k] - res[c][ver][k], 1) for k in ("cagr", "h1", "h2")]
                    for c in res if c.startswith("without_")}
out["runs"] = res
out["rule_adds_cagr_h1_h2"] = contrib
json.dump(out, open(os.path.join(HERE, "round125_tbill_parking.json"), "w"), indent=1)
print(json.dumps(contrib, indent=1))
