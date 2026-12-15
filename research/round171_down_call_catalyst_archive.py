"""Round 171 (Night Shift, Dec 15 2026): do the team's archived down calls do better when they name a dated catalyst?

Queue items (Instant review fix, wrong_calls; asked Dec 7, 8, 9, 10, 11 and 14): "Require every down call to name a
dated catalyst (filing, vote, auction, or deadline) from an official source, and cap any down call without one at p 0.55;
test this against the archived down calls before adopting it." Round 146 covered the history side (state-only reasons and
price breaks, 2016-26): no state beat a coin flip. Headlines could not be replayed there. This round uses the only dated
record of headline-based down calls we have: the team's own graded calls in state.json "calls" (Nov 2026 onward).

Method: every graded down call (grading.py: claim as made, official close on the due day). Its "why" text (saved cut at
~230 characters) is sorted by keywords into CATALYST (names an event, filing, vote, results, outage, rule, deal or a
date) and STATE-ONLY (only basket / average / gate / trend / VIX / drawdown words). Calls are collapsed to one per
stock-day (a herd of agents is one bet), then averaged per day; t-stats are across days. Scored on the claim's result
and on the stock's move against the S&P in the called direction (positive = the down call was right in money).
No prices are read (the grades and moves are already in the calls). Percentages only in the output.
"""
import json, re, collections, statistics as stt, sys

S = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "state.json"))
DATE = re.compile(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? \d{1,2}\b|\b20\d\d-\d\d-\d\d\b|\b(Monday|Tuesday|Wednesday|Thursday|Friday|today|tomorrow)\b", re.I)
EVENT = re.compile(r"earnings|results|report(s|ed)? |guidance|8-K|10-Q|10-K|filing|filed|S-3|offering|dilution|ATM|convert|"
                   r"PUC|FERC|NRC|ERCOT|PJM|auction|vote|hearing|ruling|order |docket|moratorium|ban|tariff|sanction|"
                   r"outage|refuel|trip|shutdown|downgrade|deal|contract|award|lawsuit|investigation|CPI|Fed |FOMC|jobs report|"
                   r"deadline|headline|announce", re.I)
STATE = re.compile(r"10-day|50-day|200-day|average|basket|gate|pulse|trend|VIX|drawdown|below|regime|momentum|weak|falling", re.I)


def kind(why):
    w = why or ""
    if EVENT.search(w):
        return "catalyst_dated" if DATE.search(w) else "catalyst"
    if STATE.search(w):
        return "state_only"
    return "other"


def tstat(xs):
    if len(xs) < 3:
        return None
    sd = stt.stdev(xs)
    return round(stt.mean(xs) / (sd / len(xs) ** 0.5), 2) if sd else None


calls = [c for c in S.get("calls", []) if c.get("direction") == "down" and c.get("result") in ("right", "wrong")]
ups = [c for c in S.get("calls", []) if c.get("direction") == "up" and c.get("result") in ("right", "wrong")]
out = {"n_graded_down_calls": len(calls), "first": min(c["date"] for c in calls), "last": max(c["date"] for c in calls)}


def summarize(cs):
    # one bet per stock-day: majority result, mean excess in the called direction
    sd = collections.defaultdict(list)
    for c in cs:
        sd[(c["ticker"], c["date"])].append(c)
    bets = []
    for (t, d), g in sd.items():
        right = sum(x["result"] == "right" for x in g) / len(g)
        ex = [-x["excess_pct"] for x in g if x.get("excess_pct") is not None]  # down call: stock under the S&P = positive
        bets.append({"date": d, "right": right, "ex": stt.mean(ex) if ex else None})
    byday = collections.defaultdict(list)
    for b in bets:
        byday[b["date"]].append(b)
    dr = [stt.mean(b["right"] for b in g) for g in byday.values()]
    de = [stt.mean(b["ex"] for b in g if b["ex"] is not None) for g in byday.values() if any(b["ex"] is not None for b in g)]
    return {"calls": len(cs), "stock_days": len(bets), "days": len(byday),
            "right_pct_calls": round(100 * sum(c["result"] == "right" for c in cs) / len(cs), 1) if cs else None,
            "right_pct_by_day": round(100 * stt.mean(dr), 1) if dr else None,
            "right_t_vs_half": tstat([x - 0.5 for x in dr]),
            "vs_spy_in_called_dir_pct": round(stt.mean(de), 2) if de else None, "vs_spy_t": tstat(de)}


groups = collections.defaultdict(list)
for c in calls:
    groups[kind(c.get("why"))].append(c)
out["by_kind"] = {k: summarize(v) for k, v in sorted(groups.items())}
out["catalyst_any"] = summarize(groups["catalyst"] + groups["catalyst_dated"])
out["no_catalyst"] = summarize(groups["state_only"] + groups["other"])
out["all_down"] = summarize(calls)
out["all_up_for_reference"] = summarize([dict(c, excess_pct=-(c["excess_pct"]) if c.get("excess_pct") is not None else None) for c in ups])
# by month (regime check)
out["by_month"] = {m: {"catalyst": summarize([c for c in groups["catalyst"] + groups["catalyst_dated"] if c["date"][:7] == m]),
                       "no_catalyst": summarize([c for c in groups["state_only"] + groups["other"] if c["date"][:7] == m])}
                   for m in sorted({c["date"][:7] for c in calls})}
# the p-cap rule: Brier at the stated p versus p capped at 0.55, on calls without a catalyst that carry a p
pc = [c for c in groups["state_only"] + groups["other"] if c.get("p") is not None]
if pc:
    hit = [1.0 if c["result"] == "right" else 0.0 for c in pc]
    b0 = stt.mean((float(c["p"]) - h) ** 2 for c, h in zip(pc, hit))
    b1 = stt.mean((min(float(c["p"]), 0.55) - h) ** 2 for c, h in zip(pc, hit))
    out["p_cap"] = {"calls_with_p": len(pc), "share_above_055": round(sum(float(c["p"]) > 0.55 for c in pc) / len(pc), 2),
                    "brier_as_stated": round(b0, 4), "brier_capped_055": round(b1, 4), "brier_coin_050": 0.25}
pa = [c for c in calls if c.get("p") is not None]
out["p_stated_all_down"] = {"n": len(pa), "mean_p": round(stt.mean(float(c["p"]) for c in pa), 3) if pa else None,
                            "right_pct": round(100 * sum(c["result"] == "right" for c in pa) / len(pa), 1) if pa else None}
# reason texts are not saved: they can quote live prices
print(json.dumps(out, indent=1))
json.dump(out, open("research/round171_down_call_catalyst_archive.json", "w"), indent=1)
