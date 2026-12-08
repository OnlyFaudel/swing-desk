"""Breeding a code island (after-reset item 10; Faudel, Dec 3 2026: "Yes to breeding new species inside the Improver's
and Hunter's runs, within the research budget. Breed mostly around new information (insider filings, event cards,
power prices, fund flows) rather than new settings on the same price features, and track which kind of breeding
produces islands that pass.").

One child per run, one definition, no parameter search. Every child tested is one lab trial, born or not, so the luck
bar rises with every test: write down why it should work BEFORE running it, and don't test a second version the same
day because the first one missed.

  python3 research/galapagos/breed.py child.json     test it, record it (it is a trial from this moment), print the verdict
  python3 research/galapagos/breed.py --features     the features a rule can use today
  python3 research/galapagos/breed.py --log          what each kind of breeding has produced so far

child.json:
  {"nick": "Insider Follower", "parents": ["c-006"], "by": "improver",
   "does": "one plain sentence a reader can check against the rule",
   "why": "why it should work, written before the test",
   "breeding": "new information",        (or "new settings", "new field", "new holding time")
   "information": "insider filings",     (for new information: which kind)
   "rule": {"conditions": [{"f": "ret_5d", "op": "<=", "v": -12.0}], "horizon": 5,
            "universe": "all",           (or "nuclear", "related", or "tickers": [...])
            "rank": {"f": "ret_5d", "order": "asc"}}}

What the test does (needs the private price files linked):
  1. the same history test as every island: islandrun.simulate on official prices 2016 on, with costs, both halves;
  2. next to holding its field (islandrun.vs_hold): the edge is timing + picking, by buy day, never the trades' average
     alone (Faudel: "+189% only counts as skill if it beat holding them");
  3. variety: a copy is turned away (daily returns 0.7+ correlated with a living island that trades the same stocks for
     the same time);
  4. the verdict:
       born          not a copy, 10+ buy days in each half, its edge above zero in both halves, and a free slice
       turned away   anything else, with the reason
     A born child joins research/galapagos/species.json; the VM gives it a paper slice at its next evening run. Born is
     not skill: "passes" means the luck bar on the edge in both halves, and graduation also needs a live record.
  5. the trial goes to research/trials_inbox.json and the line to research/galapagos/breeding_log.json, which keeps the
     score by kind of breeding (tested, born, passed).

New information first. A rule can only use a feature that exists (--features). Today they are all made from prices,
volume, the VIX and the calendar, so breeding on new information starts with the feature: a dated history of the
information AS IT WAS KNOWN on each day (a filing by its filing date, a card by the day it was built, an outside series
through officialdaily.known()), added to pattern_lab.features with its own test, through the normal pipeline. Then one
child on it. A child that only moves a threshold on the same price features is "new settings": allowed, counted, and
the log will show how rarely it passes.
"""
import datetime as dt
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import islands  # noqa: E402
import islandrun  # noqa: E402

SPECIES = os.path.join(ROOT, "research", "galapagos", "species.json")
LOG = os.path.join(ROOT, "research", "galapagos", "breeding_log.json")
INBOX = os.path.join(ROOT, "research", "trials_inbox.json")
KINDS = ("new information", "new settings", "new field", "new holding time")
MAX_CODE = 12      # living code islands: each holds a $5,000 paper slice of the lab's $100,000, next to 8 AI slots
MIN_DAYS = 10      # buy days a half needs before its edge says anything
HALVES = ("2016-20", "2021-26")


def check_child(child, features=None):
    """Why this child can't be tested ([] when it can)."""
    bad = []
    for k in ("nick", "does", "why", "breeding", "rule"):
        if not child.get(k):
            bad.append(f"'{k}' is missing")
    if child.get("breeding") and child["breeding"] not in KINDS:
        bad.append(f"breeding must be one of {', '.join(KINDS)}")
    if child.get("breeding") == "new information" and not child.get("information"):
        bad.append("new information needs 'information' (insider filings, event cards, power prices, fund flows ...)")
    rule = child.get("rule") or {}
    if not rule.get("conditions") or not rule.get("horizon"):
        bad.append("the rule needs conditions and a horizon")
    if not (rule.get("universe") or rule.get("tickers")):
        bad.append("the rule needs a universe or its own tickers")
    if features is not None:
        for c in list(rule.get("conditions") or []) + ([rule["rank"]] if rule.get("rank") else []):
            if c.get("f") not in features:
                bad.append(f"no feature called '{c.get('f')}' (see --features; a new one is built and tested first)")
    return bad


def next_id(species):
    n = max([int(m.group(1)) for s in species for m in [re.match(r"c-(\d+)$", s.get("id", ""))] if m] or [0])
    return f"c-{n + 1:03d}"


def test_child(child, species, data, raw, F, cfg, end, n_trials=None):
    """The history test and the verdict for one child. Returns {"spec", "history", "vs_hold", "variety", "verdict",
    "born", "passes", "why_not"}; writes nothing."""
    rule = {"size_pct": 20, "max_open": 5, **child["rule"]}
    spec = {"id": child.get("id") or next_id(species), "kind": "code", "rule": rule}
    book, curve = islandrun.simulate(dict(spec), data, raw, F, "2016-01-01", end, cfg)
    h = islandrun.halves(book, curve)
    vh = islandrun.vs_hold(spec, book, curve, data, cfg)
    mine = islandrun.daily_returns(curve)
    clash, top = [], 0.0
    for s in species:
        if s.get("kind") != "code" or s.get("status", "alive") != "alive" or not s.get("rule"):
            continue
        b2, c2 = islandrun.simulate(dict(s), data, raw, F, "2016-01-01", end, cfg)
        c = islandrun.corr(mine, islandrun.daily_returns(c2))
        top = max(top, c)
        same_stocks = (rule.get("tickers") or rule.get("universe")) == (s["rule"].get("tickers") or s["rule"].get("universe"))
        if c >= 0.7 and same_stocks and rule["horizon"] == s["rule"].get("horizon"):
            clash.append((s["id"], round(c, 3)))
    why_not = []
    if clash:
        why_not.append(f"a copy of {clash[0][0]} (daily returns {clash[0][1]} correlated, same stocks, same holding time)")
    for k in HALVES:
        x = vh.get(k) or {}
        if (x.get("buy_days") or 0) < MIN_DAYS:
            why_not.append(f"{k}: only {x.get('buy_days') or 0} buy days (needs {MIN_DAYS})")
        elif (x.get("edge_pct") or 0) <= 0:
            why_not.append(f"{k}: no edge over holding its field ({x.get('edge_pct')}% a trade against the field on any day)")
    alive = sum(1 for s in species if s.get("kind") == "code" and s.get("status", "alive") == "alive")
    if not why_not and alive >= MAX_CODE:
        why_not.append(f"no free slice ({alive} code islands alive, room for {MAX_CODE}): one has to be benched first")
    bar = islands.bar(n_trials) if n_trials else None
    passes = bool(bar) and not clash and all(((vh.get(k) or {}).get("edge_t") or -9) >= bar for k in HALVES)
    h["variants"] = 0
    for k in list(HALVES) + ["all"]:
        if k in vh and k in h:
            h[k]["hold"] = vh[k]["hold"]
            h[k]["split"] = {f: v for f, v in vh[k].items() if f != "hold"}
    h["as_of"] = str(data["SPY"].index[-1].date())
    return {"spec": spec, "history": h, "vs_hold": vh, "variety": {"max_corr": round(top, 3), "copies": clash},
            "born": not why_not, "passes": passes, "why_not": why_not, "bar": bar}


def record(child, res, species_doc, today=None, write=True):
    """The trial, the log line and (when born) the species file. Returns the log line."""
    today = today or dt.date.today()
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    sid = res["spec"]["id"]
    line = {"at": now, "by": child.get("by") or "chat", "id": sid if res["born"] else None, "nick": child["nick"],
            "breeding": child["breeding"], "information": child.get("information"), "parents": child.get("parents") or [],
            "does": child["does"], "why": child["why"], "rule": child["rule"],
            "edge": {k: {f: (res["vs_hold"].get(k) or {}).get(f) for f in ("buy_days", "trade_pct", "any_day_pct", "timing_pct", "picking_pct", "edge_pct", "edge_t")}
                     for k in list(HALVES) + ["all"]},
            "beat_hold": {k: (res["vs_hold"].get(k) or {}).get("beat_hold") for k in HALVES},
            "max_corr": res["variety"]["max_corr"], "bar": res["bar"],
            "verdict": "born" if res["born"] else "turned away: " + "; ".join(res["why_not"]), "passes": res["passes"]}
    if not write:
        return line
    try:
        log = json.load(open(LOG))
    except Exception:
        log = {"about": "Every child tested for the Galápagos, born or not, and the score by kind of breeding (Faudel, Dec 3 2026: "
                        "\"track which kind of breeding produces islands that pass\"). tested = history tests run (each one a lab "
                        "trial); born = joined the lab; passed = cleared the luck bar on its edge over holding its field in both "
                        "halves of history.", "children": [], "by_kind": {}}
    log["children"].append(line)
    score = {}
    for c in log["children"]:
        key = c["breeding"] + (f": {c['information']}" if c.get("information") else "")
        s = score.setdefault(key, {"tested": 0, "born": 0, "passed": 0})
        s["tested"] += 1
        s["born"] += c["verdict"] == "born"
        s["passed"] += bool(c.get("passes"))
    log["by_kind"], log["updated"] = score, now
    json.dump(log, open(LOG, "w"), indent=1)
    tb = json.load(open(INBOX))
    items = tb.setdefault("items", [])
    iid = f"{line['by']}-{today}-breed-{re.sub(r'[^a-z0-9]+', '-', child['nick'].lower()).strip('-')}"
    if not any(x.get("id") == iid for x in items):
        e = res["vs_hold"].get("all") or {}
        items.append({"id": iid, "at": now, "by": line["by"], "family": "galapagos_species", "n": 1,
                      "what": f"a child for the Galápagos ({child['breeding']}" + (f", {child['information']}" if child.get("information") else "")
                              + f"): {child['does']}",
                      "verdict": line["verdict"] + f" (edge over holding its field {e.get('edge_pct')}% a trade, t {e.get('edge_t')} by buy day)",
                      "for": "galapagos breeding"})
        open(INBOX, "w").write(json.dumps(tb, indent=1, ensure_ascii=True))
    if res["born"]:
        reg = {"species": {}}
        r = islands.register(reg, sid, child["nick"], child["does"], "code", parents=child.get("parents") or [],
                             sources=child.get("sources") or ["research"], cfg=json.load(open(os.path.join(ROOT, "config.json"))))
        spec = {**r, "rule": res["spec"]["rule"], "why": child["why"], "born_by": f"{line['by']}, {child['breeding']}"
                + (f" ({child['information']})" if child.get("information") else ""), "history": res["history"], "variety": res["variety"]}
        species_doc["species"].append(spec)
        species_doc["updated"] = str(today)
        open(SPECIES, "w").write(json.dumps(species_doc, indent=1))
    return line


def load_all(cfg, end, extra=()):
    for w in ("nuclear", "related", "all"):
        islandrun.universe_cache[w] = islandrun.universe(cfg, w)
    tick = sorted(set(islandrun.universe(cfg, "all")) | set(extra))
    data, raw = islandrun.frames(tick, "2016-01-01", end)
    return data, raw, islandrun.features_for(data)


def main(argv):
    cfg = json.load(open(os.path.join(ROOT, "config.json")))
    if "--log" in argv:
        try:
            log = json.load(open(LOG))
        except Exception:
            print("no child has been tested yet"); return 0
        for k, s in sorted(log["by_kind"].items()):
            print(f"{k}: tested {s['tested']}, born {s['born']}, passed {s['passed']}")
        return 0
    end = str(dt.date.today())
    doc = json.load(open(SPECIES))
    own = [t for s in doc["species"] for t in (s.get("rule") or {}).get("tickers") or []]
    if "--features" in argv:
        data, raw, F = load_all(cfg, end, own)
        cols = sorted({c for f in F.values() for c in f.columns if not c.startswith("_")})
        print(len(cols), "features:", ", ".join(cols))
        return 0
    child = json.load(open(argv[0]))
    bad = check_child(child)
    if bad:
        print("not tested (so not a trial):", "; ".join(bad)); return 2
    data, raw, F = load_all(cfg, end, own + list((child["rule"].get("tickers") or [])))
    bad = check_child(child, {c for f in F.values() for c in f.columns})
    if bad:
        print("not tested (so not a trial):", "; ".join(bad)); return 2
    try:  # the lab's count as the VM has it (founders, code and AI islands, variants, children turned away), plus this child
        reg = islands.load("registry.json", {"species": {}})
        reg["turned_away"] = islands.turned_away()
        n = islands.lab_trials(reg) + 1
    except Exception:
        n = len(doc["species"]) + islands.turned_away() + 1
    res = test_child(child, doc["species"], data, raw, F, cfg, end, n_trials=n)
    line = record(child, res, doc)
    print(json.dumps({k: line[k] for k in ("nick", "breeding", "information", "edge", "beat_hold", "max_corr", "bar", "verdict", "passes")}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
