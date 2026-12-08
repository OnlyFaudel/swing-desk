"""Round 160 (Dec 7 2026): every island's history next to just holding the same stocks over the same years.

Faudel, Dec 3: "Show every island's history next to just holding the same stocks over the same years. 2021-26 was a
huge run for nuclear stocks, so +189% only counts as skill if it beat holding them."

For each code island, on official prices 2016 on, the island side with its real costs (islandrun.vs_hold):
1. The slice against the hold: the island's history slice (islandrun.simulate, as on its card) next to the same money
   split equally over every stock of its field at the start of each half and left alone. Return and worst drop.
2. Each trade taken apart, by buy day: what the field made from any day over the island's holding time (riding the
   field) + what the field made from the island's buy days on top of that (timing) + the island's trades minus the
   field over the same days (picking). A rule that only rides a rising field has timing and picking of zero, however
   good its trades look alone. The luck bar belongs on timing and picking.
No new rule is tried: nothing here counts as a lab trial. c-001 is also shown with the same day's VIX close (round
159's variant, already counted there).

The field itself was chosen in 2026, knowing which stocks did well: the hold is flattered by that hindsight, and so is
every island that trades the same field, which is why the comparison is with the field and not with the S&P.

Run:  python3 research/round160_hold.py [--write]     (needs the private price files linked)
Writes research/round160_hold.json; with --write also each island's card (research/galapagos/species.json: its history
numbers as of today, the hold and the split per half).
"""
import datetime as dt
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import islands  # noqa: E402
import islandrun  # noqa: E402

SPECIES = os.path.join(ROOT, "research", "galapagos", "species.json")
SPLIT = ("slice_pct", "beat_hold", "buy_days", "trade_pct", "trade_t", "any_day_pct", "timing_pct", "timing_t", "picking_pct", "picking_t",
         "edge_pct", "edge_t")


def one(spec, data, raw, F, cfg, end):
    book, curve = islandrun.simulate(dict(spec), data, raw, F, "2016-01-01", end, cfg)
    return islandrun.halves(book, curve), islandrun.vs_hold(spec, book, curve, data, cfg)


def show(sid, name, vh):
    print(sid, name, flush=True)
    for k, x in vh.items():
        print(f"   {k:8s} slice {x['slice_pct']:+8.1f}%  hold {x['hold']['ret_pct']:+8.1f}% (worst {x['hold']['worst_pct']:.0f}%, {x['hold']['stocks']} stocks)"
              f"  {'BEAT' if x['beat_hold'] else 'did not beat'} | {x['buy_days']} buy days: {x['trade_pct']}% a trade (t {x['trade_t']}) = any day "
              f"{x['any_day_pct']}% + timing {x['timing_pct']}% (t {x['timing_t']}) + picking {x['picking_pct']}% (t {x['picking_t']})", flush=True)


def main():
    import officialdaily as od
    import pandas as pd
    cfg = json.load(open(os.path.join(ROOT, "config.json")))
    sp = json.load(open(SPECIES))
    end = str(dt.date.today())
    for w in ("nuclear", "related", "all"):
        islandrun.universe_cache[w] = islandrun.universe(cfg, w)
    data, raw = islandrun.frames(islandrun.universe(cfg, "all"), "2016-01-01", end)
    F = islandrun.features_for(data)
    last = str(data["SPY"].index[-1].date())
    try:
        n = islands.lab_trials(islands.load("registry.json", {"species": {}}))
    except Exception:
        n = None
    n = max(int(n or 0), sum(1 + int((x.get("history") or {}).get("variants") or 0) for x in sp["species"]) + 11)
    out = {"about": "each code island's history slice next to holding its field, and each trade taken apart into riding the field, "
                    "timing and picking; official prices 2016 on; the island side with its costs, the hold side without",
           "run": end, "prices_through": last, "trials": n, "bar": islands.bar(n), "islands": {}}
    for spec in sp["species"]:
        if spec.get("kind") != "code" or not spec.get("rule"):
            continue
        h, vh = one(spec, data, raw, F, cfg, end)
        out["islands"][spec["id"]] = {"name": spec.get("nick") or spec.get("name"), "vs_hold": vh,
                                      "card_2016_20_reproduced": (spec.get("history") or {}).get("2016-20", {}).get("trades") == h["2016-20"]["trades"]}
        show(spec["id"], out["islands"][spec["id"]]["name"], vh)
        if "--write" in sys.argv:
            hist = spec.setdefault("history", {})
            for k in ("2016-20", "2021-26", "all"):
                hist.setdefault(k, {}).update(h.get(k) or {})
                if k in vh:
                    hist[k]["hold"] = vh[k]["hold"]
                    hist[k]["split"] = {f: vh[k][f] for f in SPLIT}
            hist["as_of"] = last
    # c-001 with the same day's VIX close (round 159): only the VIX frame changes
    c1 = next(x for x in sp["species"] if x["id"] == "c-001")
    v = od.load(["^VIX"], "2016-01-01", end, "close")["^VIX"].reindex(data["SPY"].index).ffill()
    same = dict(data)
    same["^VIX"] = pd.DataFrame({"Open": v, "High": v, "Low": v, "Close": v, "Volume": 0.0}).dropna(subset=["Close"])
    _, vh = one(c1, same, raw, islandrun.features_for(same), cfg, end)
    out["c-001 with the same day's VIX"] = vh
    show("c-001*", "Fear Relief Buyer with the same day's VIX (round 159)", vh)
    if "--write" in sys.argv:
        a = vh["all"]
        for r in c1.get("retests") or []:
            if r.get("round") == 159:
                r["vs_hold"] = {k: {"hold": x["hold"], "split": {f: x[f] for f in SPLIT}} for k, x in vh.items()}
                r["vs_hold_note"] = (
                    f"Next to holding the same stocks (round 160): {vh['2016-20']['slice_pct']:+.0f}% against {vh['2016-20']['hold']['ret_pct']:+.0f}% in 2016-20 and "
                    f"{vh['2021-26']['slice_pct']:+.0f}% against {vh['2021-26']['hold']['ret_pct']:+.0f}% in 2021-26. Of its {a['trade_pct']:+.2f}% a trade, "
                    f"{a['any_day_pct']:+.2f}% is the field on any day, {a['timing_pct']:+.2f}% the days it picks (t {a['timing_t']}) and "
                    f"{a['picking_pct']:+.2f}% the stocks it picks (t {a['picking_t']}); the luck bar is {out['bar']}.")
        sp["updated"] = end
        open(SPECIES, "w").write(json.dumps(sp, indent=1))
    json.dump(out, open(os.path.join(ROOT, "research", "round160_hold.json"), "w"), indent=1)
    beat = {sid: [k for k in ("2016-20", "2021-26") if x["vs_hold"][k]["beat_hold"]] for sid, x in out["islands"].items()}
    print("luck bar:", out["bar"], "for", n, "trials | halves in which an island beat holding its field:", beat)


if __name__ == "__main__":
    main()
