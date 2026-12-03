"""The Kraken's history test (its gate's first condition; rerun monthly in a cloud session as the records grow).

On every code species' signals over 2016-2026 (official prices only), with the live code (islandrun.signal_table,
kraken.label/inputs/train/decide):
  - each signal labeled Patient levels' way (next open, a stop one ATR below, a target 1.5 ATRs above, 3 sessions, after
    costs);
  - inputs built from what was known before the signal (an island's record only from labels already complete);
  - walk-forward by year: the model for year Y is fitted on signals whose labels were known 10 sessions before Y began;
  - four books at our real size ($1,000, settled cash, one open trade, each trade 20% of the account): the Kraken's
    picks, every signal, a random filter taking as many signals as the Kraken (median of 200 draws), and Patient levels
    alone. Patient levels' own trades can't be rebuilt here, but the Kraken only uses the cash and slots the rules leave
    free, so "beats Patient levels alone" means its own book makes money after costs.
Pass: in BOTH halves (2016-20 and 2021-26) the Kraken's book makes money, beats every-signal and the random filter, has
no deeper worst drop than every-signal, and took at least 10 picks. Anything else keeps its gate closed; it keeps
logging in shadow. Writes research/galapagos/kraken_history.json and one trial (family kraken) to the trials inbox.
"""
import datetime as dt
import json
import os
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import islands  # noqa: E402
import islandrun  # noqa: E402
import kraken  # noqa: E402

VERSION = "v1 (Dec 2 2026): logistic scorecard on 5 inputs, Platt-calibrated, takes at 55% when its island clears the luck bar"


def book(trades, start=1000.0, size=0.20):
    """One open trade at a time, 20% of the account each, settled cash: trades [(day_in, day_out, ret_pct)]."""
    eq, curve, busy_until, n = start, [start], "", 0
    for d_in, d_out, r in sorted(trades):
        if d_in <= busy_until:
            continue
        eq *= 1 + size * r / 100
        curve.append(eq)
        busy_until = d_out
        n += 1
    return {"ret_pct": round((eq / start - 1) * 100, 2), "worst_pct": islands.worst_drop(curve), "trades": n}


def main():
    cfg = json.load(open(os.path.join(ROOT, "config.json")))
    today = dt.date.today()
    for w in ("nuclear", "related", "all"):
        islandrun.universe_cache[w] = islandrun.universe(cfg, w)
    species = islands.code_species()
    tick = sorted({t for s in species.values() for t in (s["rule"].get("tickers") or islandrun.universe(cfg, s["rule"].get("universe", "all")))})
    data, raw = islandrun.frames(tick, "2016-01-01", str(today))
    F = islandrun.features_for(data)
    days = [str(d.date()) for d in data["SPY"].index]
    pos = {d: i for i, d in enumerate(days)}
    sigs = []
    for sid, spec in species.items():
        for day, hits in islandrun.signal_table(spec, F).items():
            for t, _ in hits:
                y = kraken.label(data[t], day, cfg)
                if y is None or day not in pos:
                    continue
                i = pos[day]
                sigs.append({"id": f"{sid}:{t}:{day}", "island": sid, "t": t, "day": day, "y": y,
                             "known": days[min(i + 4, len(days) - 1)], "out": days[min(i + 4, len(days) - 1)]})
    sigs.sort(key=lambda s: s["day"])
    by_day = {}
    for s in sigs:
        by_day.setdefault(s["day"], []).append((s["island"], s["t"]))
    # point-in-time inputs
    done, pairs = [], set()
    j = 0
    for s in sigs:
        while j < len(sigs) and sigs[j]["known"] <= s["day"]:
            done.append((sigs[j]["island"], kraken.bucket(sigs[j]["day"]), sigs[j]["y"]))
            j += 1
        pairs.add((s["island"], s["t"]))
        s["bucket"] = kraken.bucket(s["day"])
        x = kraken.inputs(s, done, by_day.get(s["day"], []), set(), len(pairs))
        s["xv"] = x
    picks, yearly = [], {}
    for year in range(2017, today.year + 1):
        start = f"{year}-01-01"
        cut = days[max(0, next((i for i, d in enumerate(days) if d >= start), len(days)) - 10)]
        train = [{"x": [s["xv"][k] for k in kraken.X_NAMES], "y": 1 if s["y"] > 0 else 0, "day": s["day"]}
                 for s in sigs if s["known"] < cut]
        m = kraken.train(train)
        test = [s for s in sigs if s["day"][:4] == str(year)]
        took = 0
        for s in test:
            d = kraken.decide(s, s["xv"], m, cfg, "code", step_mult=1.0)
            if d["take"]:
                picks.append(s)
                took += 1
        yearly[year] = {"signals": len(test), "takes": took, "model": bool(m), "trained_on": len(train)}
    out, verdict, why = {}, "pass", []
    for name, a, b in (("2016-20", "2016-01-01", "2020-12-31"), ("2021-26", "2021-01-01", "2026-12-31")):
        S = [s for s in sigs if a <= s["day"] <= b]
        K = [s for s in picks if a <= s["day"] <= b]
        kb = book([(s["day"], s["out"], s["y"]) for s in K])
        ab = book([(s["day"], s["out"], s["y"]) for s in S])
        rate = len(K) / max(1, len(S))
        rnd = [book([(s["day"], s["out"], s["y"]) for s in R]) for R in kraken.random_filter_books(S, rate)]
        rmed = statistics.median([r["ret_pct"] for r in rnd]) if rnd else 0.0
        out[name] = {"signals": len(S), "kraken": kb, "every_signal": ab, "random_median_ret_pct": round(rmed, 2), "take_rate": round(rate, 4)}
        if kb["trades"] < 10:
            verdict = "fail"
            why.append(f"{name}: only {kb['trades']} picks (needs 10)")
            continue
        if kb["ret_pct"] <= 0:
            verdict = "fail"
            why.append(f"{name}: its picks lost {kb['ret_pct']}%")
        if kb["ret_pct"] <= ab["ret_pct"]:
            verdict = "fail"
            why.append(f"{name}: {kb['ret_pct']}% vs every signal {ab['ret_pct']}%")
        if kb["ret_pct"] <= rmed:
            verdict = "fail"
            why.append(f"{name}: {kb['ret_pct']}% vs a random filter {rmed}%")
        if kb["worst_pct"] < ab["worst_pct"]:
            verdict = "fail"
            why.append(f"{name}: worst drop {kb['worst_pct']}% vs {ab['worst_pct']}%")
    res = {"made": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "verdict": verdict,
           "why": "; ".join(why) if why else "beat every signal and a random filter in both halves after costs, no deeper drop",
           "halves": out, "years": yearly, "signals": len(sigs), "species": len(species), "version": VERSION}
    if "--vm" in sys.argv:  # the VM's monthly rerun: same version on more data, so not a new trial; written to memory/
        os.makedirs(os.path.dirname(kraken.VM_HISTORY), exist_ok=True)
        json.dump(res, open(kraken.VM_HISTORY, "w"), indent=1)
        print(json.dumps({k: res[k] for k in ("verdict", "why", "signals")}))
        return res
    os.makedirs(os.path.join(ROOT, "research", "galapagos"), exist_ok=True)
    json.dump(res, open(kraken.HISTORY, "w"), indent=1)
    tb = json.load(open(os.path.join(ROOT, "research", "trials_inbox.json")))
    iid = f"chat-{today}-kraken-history-v1"
    if not any(x.get("id") == iid for x in tb.setdefault("items", [])):
        tb["items"].append({"id": iid, "at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "by": "chat", "family": "kraken", "n": 1,
                            "what": "the Kraken v1's history test on the code species' signals 2016-2026, walk-forward by year",
                            "verdict": f"{verdict}: {res['why'][:200]}", "for": "kraken gate"})
        json.dump(tb, open(os.path.join(ROOT, "research", "trials_inbox.json"), "w"), indent=1)
    print(json.dumps({k: res[k] for k in ("verdict", "why", "halves", "signals")}, indent=1))
    return res


if __name__ == "__main__":
    main()
