# t87: breeding a code island (after-reset item 10, Dec 7 2026).
#
# Faudel, Dec 3: "Yes to breeding new species inside the Improver's and Hunter's runs, within the research budget. Breed
# mostly around new information (insider filings, event cards, power prices, fund flows) rather than new settings on
# the same price features, and track which kind of breeding produces islands that pass."
#
# research/galapagos/breed.py tests one child the way every island was tested, next to holding its field, turns copies
# away, and keeps the score by kind of breeding. Every child tested is a lab trial, born or not. Here: made-up stocks
# where one pattern really pays (a 5% drop is followed by two 3% days), and children whose fate is known.
import datetime as dt, importlib.util, json, os, sys, tempfile
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import numpy as np
import pandas as pd
import islands, islandrun

ok = True
def check(c, m):
    global ok
    print(("PASS " if c else "FAIL ") + m)
    ok = ok and bool(c)

spec_ = importlib.util.spec_from_file_location("breed", os.path.join("research", "galapagos", "breed.py"))
B = importlib.util.module_from_spec(spec_); spec_.loader.exec_module(B)
tmp = tempfile.mkdtemp()
B.SPECIES, B.LOG, B.INBOX = (os.path.join(tmp, n) for n in ("species.json", "breeding_log.json", "trials_inbox.json"))
islands.BREED_LOG = B.LOG
json.dump({"items": []}, open(B.INBOX, "w"))
CFG = json.load(open("config.json"))

days = pd.bdate_range("2016-01-04", "2026-12-04")
n = len(days)


def stock(phase, seed, pays=True):
    """Flat with a little noise; every 20th session it drops 5%. When the pattern pays it gains 3% on each of the next two."""
    rng = np.random.default_rng(seed)
    r = rng.normal(0, 0.002, n)
    for k in range(phase, n - 20, 20):
        r[k] = -0.05
        if pays:
            r[k + 1], r[k + 2] = 0.03, 0.03
        else:  # it keeps falling for two more sessions, then climbs back slowly: buying the drop loses
            r[k + 1], r[k + 2] = -0.01, -0.01
            r[k + 3:k + 20] = 0.0042
    c = 40 * np.cumprod(1 + r)
    o = np.r_[c[0], c[:-1]]  # each open is the close before: no gap
    return pd.DataFrame({"Open": o, "High": np.maximum(o, c) * 1.001, "Low": np.minimum(o, c) * 0.999, "Close": c, "Volume": 2e6}, index=days)


data = {"CCJ": stock(3, 1), "UEC": stock(9, 2), "DNN": stock(15, 3), "NXE": stock(6, 4, pays=False), "SPY": stock(0, 9, pays=False)}
data["^VIX"] = pd.DataFrame({"Open": 18.0, "High": 18.0, "Low": 18.0, "Close": 18.0, "Volume": 0.0}, index=days)
raw = {t: pd.DataFrame({"open": d["Open"], "close": d["Close"], "ret": d["Close"].pct_change(), "ron": d["Open"] / d["Close"].shift(1) - 1}).dropna(subset=["open", "close"])
       for t, d in data.items() if t not in ("SPY", "^VIX")}
F = islandrun.features_for(data)
FIELD = ["CCJ", "UEC", "DNN", "NXE"]
feats = {c for f in F.values() for c in f.columns}
rule = lambda **k: {"conditions": [{"f": "ret_1d", "op": "<=", "v": -4.0}], "horizon": 2, "tickers": FIELD, "rank": {"f": "ret_1d", "order": "asc"}, **k}
child = lambda **k: {"nick": "Drop Catcher", "parents": [], "by": "improver", "does": "Buys a stock the day after it falls 4%+; holds 2 sessions.",
                     "why": "In this made-up market a 5% drop is followed by two 3% days.", "breeding": "new settings", "rule": rule(), **k}
doc = {"about": "test", "updated": "2026-12-04", "species": []}

# 1. a child that can't be tested isn't a trial
check(B.check_child({"nick": "x"}) and "'why' is missing" in B.check_child({"nick": "x", "does": "d", "breeding": "new settings", "rule": rule()}),
      "a child without its 'why' (written before the test) isn't tested")
check(any("information" in b for b in B.check_child(child(breeding="new information"))), "a new-information child says which information")
check(any("no feature called 'insider_buys_30d'" in b for b in B.check_child(child(rule=rule(conditions=[{"f": "insider_buys_30d", "op": ">=", "v": 1}])), feats)),
      "a rule on a feature that doesn't exist yet isn't tested: the feature is built and tested first")
check(not B.check_child(child(), feats) and not os.path.exists(B.LOG), "a complete child passes the check; nothing is recorded until a test runs")

# 2. a child whose pattern really pays: born, with its edge over holding its field in both halves
r1 = B.test_child(child(), doc["species"], data, raw, F, CFG, "2026-12-04", n_trials=21)
e = r1["vs_hold"]
check(r1["born"] and r1["spec"]["id"] == "c-001" and all(e[k]["edge_pct"] > 2 and e[k]["buy_days"] >= 10 for k in ("2016-20", "2021-26")),
      f"the drop catcher is born: its edge over holding its field is {e['2016-20']['edge_pct']}% and {e['2021-26']['edge_pct']}% a trade in the two halves")
check(r1["passes"] and r1["bar"] == islands.bar(21) and r1["history"]["2021-26"]["hold"]["stocks"] == 4 and "edge_t" in r1["history"]["2021-26"]["split"],
      f"and it passes: t {e['2016-20']['edge_t']} and {e['2021-26']['edge_t']} against a luck bar of {r1['bar']}; its card carries the hold and the split")
line = B.record(child(), r1, doc, today=dt.date(2026, 12, 4))
saved = json.load(open(B.SPECIES))
log = json.load(open(B.LOG))
check(line["verdict"] == "born" and [s["id"] for s in saved["species"]] == ["c-001"] and saved["species"][0]["born_by"] == "improver, new settings"
      and saved["species"][0]["rule"]["size_pct"] == 20 and saved["species"][0]["history"]["variants"] == 0,
      "born: it joins the species file with its rule, its history and who bred it how")
check(log["by_kind"] == {"new settings": {"tested": 1, "born": 1, "passed": 1}}, f"the score by kind of breeding: {log['by_kind']}")
inbox = json.load(open(B.INBOX))["items"]
check(len(inbox) == 1 and inbox[0]["family"] == "galapagos_species" and inbox[0]["n"] == 1 and "edge over holding its field" in inbox[0]["verdict"],
      "the trial is in the trials inbox: " + inbox[0]["verdict"][:90])

# 3. the same rule again: a copy, turned away, and still a trial
doc = json.load(open(B.SPECIES))
r2 = B.test_child(child(nick="Drop Catcher Two"), doc["species"], data, raw, F, CFG, "2026-12-04", n_trials=22)
check(not r2["born"] and "a copy of c-001" in r2["why_not"][0] and r2["variety"]["max_corr"] > 0.99, "the same rule under another name is a copy: " + r2["why_not"][0])
B.record(child(nick="Drop Catcher Two"), r2, doc, today=dt.date(2026, 12, 4))
check(len(json.load(open(B.SPECIES))["species"]) == 1 and islands.turned_away() == 1, "it doesn't join the lab")
reg = islands.sync({"species": {}}, {**CFG, "galapagos": {**islands.cfg_lab(CFG), "ai_islands": []}})
base = sum(1 + int((r.get("history") or {}).get("variants") or 0) for r in reg["species"].values())
check(reg["turned_away"] == 1 and islands.lab_trials(reg) == base + 1, f"but it was a trial: the lab counts {islands.lab_trials(reg)} ({base} species and variants + 1 turned away)")

# 4. a rule with no edge: buying the stock whose drops don't come back
dud = child(nick="Dud Buyer", breeding="new information", information="event cards",
            does="Buys NXE the day after it falls 4%+; holds 2 sessions.", rule=rule(tickers=["NXE"]))
r3 = B.test_child(dud, doc["species"], data, raw, F, CFG, "2026-12-04", n_trials=23)
check(not r3["born"] and not r3["passes"] and any("no edge over holding its field" in w for w in r3["why_not"]), "a rule that only catches drops that don't come back is turned away: " + "; ".join(r3["why_not"])[:120])
B.record(dud, r3, doc, today=dt.date(2026, 12, 4))
log = json.load(open(B.LOG))
check(log["by_kind"]["new information: event cards"] == {"tested": 1, "born": 0, "passed": 0} and log["by_kind"]["new settings"] == {"tested": 2, "born": 1, "passed": 1}
      and len(log["children"]) == 3 and log["children"][-1]["why"], f"the log keeps every child and the score by kind: {log['by_kind']}")

# 5. no free slice: a good child waits until one is benched
B.MAX_CODE = 1
r4 = B.test_child(child(nick="Later Catcher", rule=rule(horizon=1)), doc["species"], data, raw, F, CFG, "2026-12-04", n_trials=24)
check(not r4["born"] and "no free slice" in r4["why_not"][-1], "with every slice taken a good child is turned away with that reason: " + r4["why_not"][-1][:80])
B.MAX_CODE = 12

# 6. the real files and the instructions
src = open("research/galapagos/breed.py").read()
check("new information" in B.KINDS and "AS IT WAS KNOWN" in src and "officialdaily.known()" in src, "the tool's notes say how new information becomes a feature: as it was known on each day")
md = open("CLAUDE.md").read()
check("research/galapagos/breed.py" in md and "one child" in md.lower(), "CLAUDE.md tells the Improver's and Hunter's runs how to breed")
print("ALL OK" if ok else "FAILED")
sys.exit(0 if ok else 1)
