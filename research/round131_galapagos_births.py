"""Round 131: the Galápagos' first code species (Dec 2 2026), bred by the chat session for phase 2.

Each species is one fixed rule (islandrun.py: conditions on the Pattern Lab's daily features at a close, buy at the next
open, sell at the open `horizon` sessions later), 20% of its island's equity per position, at most 5 at once, on a
$5,000 slice of the lab's paper account, with real costs (half the spread each way, the SEC fee and FINRA's TAF on
sells). History test on official prices only (Alpaca daily, split-adjusted, 2016 on): the same code as the live run,
split into 2016-20 and 2021-26. Variety at birth: daily returns correlated under 0.7 with every other species, or
different stocks, or a different holding period. One definition each, no parameter search, so each species is one
trial (family galapagos_species). They live in the lab whatever their history says; graduation needs the luck bar in
both halves, the $1,000 view and no deeper worst drop.

Writes research/galapagos/species.json (the VM reads it) and research/galapagos/births_2026-12-02.json (the report),
and appends the trials to research/trials_inbox.json.
"""
import datetime as dt
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import islands  # noqa: E402
import islandrun  # noqa: E402

UTILS = ["DUK", "SO", "D", "NEE", "ETR", "AEP", "XEL", "PEG", "PCG", "AEE", "EVRG", "PNW", "DTE", "WEC", "EXC", "NRG", "PPL",
         "EIX", "ED", "FE", "CEG", "VST", "TLN"]
SPECIES = [
    {"nick": "Fear Relief Buyer", "parents": ["f-pattern"], "sources": ["pattern_lab"],
     "does": "Buys stocks sitting 3%+ under their 20-day average on a day the VIX drops 8%+ from 17 or higher; holds 10 sessions.",
     "why": "The Pattern Lab's 'VIX relief, related names' test (Dec 2, t 2.42 overall but weak in one era): fear fading "
            "lifts the names it hit hardest.",
     "rule": {"conditions": [{"f": "vix_chg_1d", "op": "<=", "v": -8.0}, {"f": "vix", "op": ">=", "v": 17.0},
                             {"f": "dist_20d", "op": "<=", "v": -3.0}], "horizon": 10, "universe": "all",
              "rank": {"f": "dist_20d", "order": "asc"}}},
    {"nick": "Washout Buyer", "parents": [], "sources": ["research"],
     "does": "Buys a stock down 12%+ in 5 sessions with its RSI under 28 while the S&P is above its 200-day average; holds 5.",
     "why": "Forced selling in a healthy market tends to snap back within a week.",
     "rule": {"conditions": [{"f": "ret_5d", "op": "<=", "v": -12.0}, {"f": "rsi14", "op": "<=", "v": 28.0},
                             {"f": "spy_dist_200d", "op": ">=", "v": 0.0}], "horizon": 5, "universe": "all",
              "rank": {"f": "ret_5d", "order": "asc"}}},
    {"nick": "Breakout Rider", "parents": [], "sources": ["research"],
     "does": "Buys a close at a new 52-week high, up 2%+ on 1.5 times normal volume; holds 20 sessions.",
     "why": "Momentum: new highs on heavy volume tend to keep going for weeks.",
     "rule": {"conditions": [{"f": "off_high_252d", "op": ">=", "v": -0.5}, {"f": "vol_ratio", "op": ">=", "v": 1.5},
                             {"f": "ret_1d", "op": ">=", "v": 2.0}], "horizon": 20, "universe": "all",
              "rank": {"f": "vol_ratio", "order": "desc"}}},
    {"nick": "Trend Joiner", "parents": [], "sources": ["research"],
     "does": "Buys a strong trend (8%+ over its 200-day average, up 4%+ in 20 sessions) when it's back near its 50-day average; holds 10.",
     "why": "Pullbacks to the 50-day line in a strong trend are where trend followers add.",
     "rule": {"conditions": [{"f": "dist_50d", "op": "between", "v": [0.0, 3.0]}, {"f": "dist_200d", "op": ">=", "v": 8.0},
                             {"f": "ret_20d", "op": ">=", "v": 4.0}], "horizon": 10, "universe": "all",
              "rank": {"f": "dist_200d", "order": "desc"}}},
    {"nick": "Gap Reverser", "parents": ["f-daytrade"], "sources": ["concept"],
     "does": "Buys a stock that opened 4%+ lower and closed 2%+ above its open; holds 3 sessions.",
     "why": "A day-trader concept: buyers who absorb a gap-down often keep pushing for a few days.",
     "rule": {"conditions": [{"f": "gap", "op": "<=", "v": -4.0}, {"f": "intraday", "op": ">=", "v": 2.0}], "horizon": 3,
              "universe": "all", "rank": {"f": "gap", "order": "asc"}}},
    {"nick": "Volume Surge Buyer", "parents": [], "sources": ["research"],
     "does": "Buys a beaten-down stock (25%+ under its 52-week high) that jumps 4%+ on 3 times normal volume; holds 10.",
     "why": "A heavy-volume jump off a low is often the first day of a re-rating.",
     "rule": {"conditions": [{"f": "vol_ratio", "op": ">=", "v": 3.0}, {"f": "ret_1d", "op": ">=", "v": 4.0},
                             {"f": "off_high_252d", "op": "<=", "v": -25.0}], "horizon": 10, "universe": "all",
              "rank": {"f": "vol_ratio", "order": "desc"}}},
    {"nick": "Utility Dip Buyer", "parents": [], "sources": ["research"],
     "does": "Buys a utility or power producer down 5%+ in 5 sessions while above its 200-day average; holds 5.",
     "why": "Utilities in an uptrend tend to recover quick dips; a different set of stocks from the rest of the lab.",
     "rule": {"conditions": [{"f": "ret_5d", "op": "<=", "v": -5.0}, {"f": "dist_200d", "op": ">=", "v": 0.0}], "horizon": 5,
              "tickers": UTILS, "rank": {"f": "ret_5d", "order": "asc"}}},
    {"nick": "Low Bouncer", "parents": [], "sources": ["research"],
     "does": "Buys a stock within 4% of its 52-week low that rises 3%+ on 1.5 times normal volume; holds 10.",
     "why": "A volume-backed bounce off a yearly low can mark sellers running out.",
     "rule": {"conditions": [{"f": "off_low_252d", "op": "<=", "v": 4.0}, {"f": "ret_1d", "op": ">=", "v": 3.0},
                             {"f": "vol_ratio", "op": ">=", "v": 1.5}], "horizon": 10, "universe": "all",
              "rank": {"f": "ret_1d", "order": "desc"}}},
]


def main():
    cfg = json.load(open(os.path.join(ROOT, "config.json")))
    today = dt.date.today()
    for w in ("nuclear", "related", "all"):
        islandrun.universe_cache[w] = islandrun.universe(cfg, w)
    tick = sorted(set(islandrun.universe(cfg, "all")) | set(UTILS))
    data, raw = islandrun.frames(tick, "2016-01-01", str(today))
    F = islandrun.features_for(data)
    reg = islands.sync({"species": {}}, {**cfg, "galapagos": {**islands.cfg_lab(cfg), "ai_islands": []}})
    out, curves, rep = [], {}, []
    for i, s in enumerate(SPECIES, 1):
        sid = f"c-{i:03d}"
        r = islands.register(reg, sid, s["nick"], s["does"], "code", parents=s["parents"], sources=s["sources"], cfg=cfg)
        spec = {**r, "rule": {"size_pct": 20, "max_open": 5, **s["rule"]}, "why": s["why"], "born_by": "chat session, round 131"}
        book, curve = islandrun.simulate(spec, data, raw, F, "2016-01-01", str(today), cfg)
        h = islandrun.halves(book, curve)
        h["variants"] = 0
        spec["history"] = h
        curves[sid] = islandrun.daily_returns(curve)
        out.append(spec)
        rep.append((sid, r["name"], h))
        print(sid, r["name"], json.dumps({k: h[k] for k in ("2016-20", "2021-26")}), flush=True)
    # variety at birth: correlated under 0.7 with every other species, or different stocks, or a different holding period
    for a in out:
        clash = []
        for b in out:
            if a is b:
                continue
            c = islandrun.corr(curves[a["id"]], curves[b["id"]])
            same_stocks = (a["rule"].get("tickers") or a["rule"].get("universe")) == (b["rule"].get("tickers") or b["rule"].get("universe"))
            same_hold = a["rule"]["horizon"] == b["rule"]["horizon"]
            if c >= 0.7 and same_stocks and same_hold:
                clash.append((b["id"], c))
        a["variety"] = {"max_corr": max((islandrun.corr(curves[a["id"]], curves[b["id"]]) for b in out if b is not a), default=0),
                        "copies": clash}
    keep = [a for a in out if not a["variety"]["copies"]]
    for a in out:
        a.pop("_table", None)
    os.makedirs(os.path.join(ROOT, "research", "galapagos"), exist_ok=True)
    json.dump({"about": "The Galápagos' code species: one fixed rule each (islandrun.py), bred and history-tested in the "
                        "cloud sessions (the Improver's and Hunter's runs, or a chat session). The VM reads this file every "
                        "evening. Names, families and parents never change; the breeders may update rule, history and status "
                        "(alive | benched | graduated).", "updated": str(today), "species": keep},
              open(os.path.join(ROOT, "research", "galapagos", "species.json"), "w"), indent=1)
    json.dump({"made": str(today), "species": [{"id": a["id"], "name": a["name"], "history": a["history"], "variety": a["variety"]}
                                               for a in out], "rejected_as_copies": [a["id"] for a in out if a not in keep]},
              open(os.path.join(ROOT, "research", "galapagos", f"births_{today}.json"), "w"), indent=1)
    tb = json.load(open(os.path.join(ROOT, "research", "trials_inbox.json")))
    items = tb.setdefault("items", [])
    iid = f"chat-{today}-round131-galapagos-births"
    if not any(x.get("id") == iid for x in items):
        items.append({"id": iid, "at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "by": "chat", "family": "galapagos_species",
                      "n": len(out), "what": "round 131: the Galápagos' first 8 code species (one definition each, no parameter "
                                             "search), history-tested on official prices 2016-20 and 2021-26",
                      "verdict": f"{len(keep)} born, {len(out) - len(keep)} turned away as copies; they trade in shadow until "
                                 "phase 2's gate opens", "for": "galapagos phase 2"})
        json.dump(tb, open(os.path.join(ROOT, "research", "trials_inbox.json"), "w"), indent=1)
    return out


if __name__ == "__main__":
    main()
