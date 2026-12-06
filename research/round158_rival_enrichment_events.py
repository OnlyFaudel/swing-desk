"""Round 158 (Night Shift, 2026-12-06): the two rival-licence tests left from Faudel's Dec 5 "Send everything" hand-off.

Question: after an NRC licence / permit / government award for a U.S. enrichment RIVAL of Centrus (Urenco USA, Global Laser
Enrichment, Orano Oak Ridge, General Matter), how did LEU and the uranium miners move over the next 5 and 20 sessions?
Events (dates from NRC / company releases as reported by ANS Nuclear Newswire, Urenco, WNN, tn.gov; read Dec 6 2026):
"rival" = only rivals gained; "mixed" = Centrus won something the same day (kept apart). kind "nrc" = an NRC action.
No dated rival event was found for 2016-20 (GLE's 2016 DOE tails deal has no day on file), so the both-halves bar cannot be met.
Windows start at the close BEFORE the event date (so the event day is inside; dates known to +-1 day): 1, 5, 20 sessions.
Measures: LEU minus SPY, miners (CCJ, UEC, UUUU, DNN, NXE average) minus SPY, LEU minus miners. Baseline = every start day
from Sep 2024 on (LEU rose a lot in these years, so the plain average is not zero). Official daily prices only
(officialdaily.load). No costs: event reads, nothing traded. Variants: 3 horizons x 3 measures x 2 event sets (all rival,
NRC actions only) = 18, plus the mixed set for LEU at 5 and 20 = 2; total 20.
Run: python3 research/round158_rival_enrichment_events.py  (writes research/round158_rival_enrichment_events.json)
"""
import json, os, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import officialdaily as od

EVENTS = [
    ("2024-09-04", "rival", "site", "Orano names Oak Ridge as preferred enrichment site (Tennessee governor)"),
    ("2024-10-18", "mixed", "doe", "DOE HALEU enrichment contracts (late Oct 17): Centrus, General Matter, Orano, Urenco USA"),
    ("2024-12-10", "mixed", "doe", "DOE's six LEU contracts: Centrus plus GLE, General Matter, Orano, Urenco USA"),
    ("2024-12-11", "rival", "nrc", "NRC approves Urenco USA licence amendment for enrichment up to 10%"),
    ("2025-05-09", "rival", "tech", "GLE begins TRL-6 demonstration enrichment (ANS date)"),
    ("2025-05-19", "rival", "build", "Urenco USA feeds UF6 into its first new cascade"),
    ("2025-07-03", "rival", "nrc", "GLE completes Paducah licence application (ANS date; WNN says June)"),
    ("2025-08-06", "rival", "doe", "General Matter to build Paducah enrichment plant under DOE lease (ANS date)"),
    ("2025-09-30", "rival", "nrc", "NRC authorises Urenco USA to enrich up to 10% (company release Oct 2)"),
    ("2026-01-05", "mixed", "doe", "DOE $900M task orders: Centrus (HALEU), General Matter (HALEU), Orano (LEU); Centrus lost LEU"),
    ("2026-02-03", "rival", "doe", "DOE and General Matter fuel mission at Hanford"),
    ("2026-09-28", "rival", "nrc", "General Matter announces its NRC licence application"),
    ("2026-10-27", "rival", "nrc", "NRC final EIS for GLE's Paducah plant (announcement; issued ~Oct 26)"),
    ("2026-11-30", "rival", "nrc", "NRC licenses GLE's Paducah Laser Enrichment Facility"),
]
MINERS = ["CCJ", "UEC", "UUUU", "DNN", "NXE"]
f = {k: od.load(["LEU", "SPY"] + MINERS, "2016-01-01", None, k) for k in ("ret", "volume")}
ret = f["ret"].mask(~(f["volume"] > 0))
ret = ret[ret["SPY"].notna()]
ds = [str(d)[:10] for d in ret.index]
lg = np.log1p(ret)
cl = lg.cumsum()


def win(i, k, col):
    if i - 1 < 0 or i - 1 + k >= len(ds):
        return None
    if isinstance(col, list):
        v = [win(i, k, c) for c in col]
        return None if any(x is None for x in v) else float(np.mean(v))
    seg = ret[col].iloc[i:i + k]
    if seg.isna().any():
        return None
    return float(np.expm1(lg[col].iloc[i:i + k].sum()))


def measures(i, k):
    a, m, s = win(i, k, "LEU"), win(i, k, MINERS), win(i, k, "SPY")
    if None in (a, m, s):
        return None
    return {"leu_vs_spy": a - s, "miners_vs_spy": m - s, "leu_vs_miners": a - m}


def stat(x):
    x = np.array(x, float)
    if len(x) < 2:
        return {"n": int(len(x))}
    return {"n": int(len(x)), "mean": round(float(x.mean() * 100), 2), "median": round(float(np.median(x) * 100), 2),
            "t": round(float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))), 2), "up": int((x > 0).sum())}


def idx(d):
    return next(i for i, x in enumerate(ds) if x >= d)


out = {"data_through": ds[-1], "events": [], "sets": {}, "baseline": {}}
rows = []
for d, typ, kind, what in EVENTS:
    i = idx(d)
    r = {"date": d, "session": ds[i], "type": typ, "kind": kind, "what": what}
    for k in (1, 5, 20):
        m = measures(i, k)
        r[f"k{k}"] = None if m is None else {a: round(b * 100, 2) for a, b in m.items()}
    rows.append((i, typ, kind, r))
    out["events"].append(r)

i0 = idx("2024-09-01")
for k in (1, 5, 20):
    base = [measures(i, k) for i in range(i0, len(ds))]
    base = [b for b in base if b]
    out["baseline"][f"k{k}"] = {m: stat([b[m] for b in base]) | {"sd": round(float(np.std([b[m] for b in base]) * 100), 2)}
                                for m in ("leu_vs_spy", "miners_vs_spy", "leu_vs_miners")}

SETS = {"rival_all": lambda t, kd: t == "rival", "rival_nrc": lambda t, kd: t == "rival" and kd == "nrc",
        "mixed": lambda t, kd: t == "mixed"}
for name, ok in SETS.items():
    out["sets"][name] = {}
    for k in (1, 5, 20):
        sel = [(i, measures(i, k)) for i, t, kd, _ in rows if ok(t, kd)]
        sel = [(i, m) for i, m in sel if m]
        res = {}
        for m in ("leu_vs_spy", "miners_vs_spy", "leu_vs_miners"):
            x = [v[m] for _, v in sel]
            s = stat(x)
            b = out["baseline"][f"k{k}"][m]
            if s.get("n", 0) >= 2:  # how unusual is the event average vs random start days of the same count
                s["vs_baseline_z"] = round((s["mean"] - b["mean"]) / (b["sd"] / np.sqrt(s["n"])), 2)
            res[m] = s
        out["sets"][name][f"k{k}"] = res

# CCJ alone on the GLE events (it owns 49% of GLE)
gle = [i for i, t, kd, r in rows if "GLE" in r["what"] and t == "rival"]
out["ccj_on_gle_events"] = {f"k{k}": stat([w - s for w, s in ((win(i, k, "CCJ"), win(i, k, "SPY")) for i in gle)
                                           if w is not None and s is not None]) for k in (1, 5, 20)}
out["variants"] = 20
json.dump(out, open(os.path.join(ROOT, "research", "round158_rival_enrichment_events.json"), "w"), indent=1)
for r in out["events"]:
    print(r["date"], r["type"], r["kind"], {k: (r[k] or {}).get("leu_vs_spy") for k in ("k1", "k5", "k20")},
          {k: (r[k] or {}).get("leu_vs_miners") for k in ("k1", "k5", "k20")}, r["what"][:50])
for n, v in out["sets"].items():
    for k, res in v.items():
        print(n, k, json.dumps(res))
print("baseline", json.dumps(out["baseline"]))
print("ccj on gle", json.dumps(out["ccj_on_gle_events"]))
