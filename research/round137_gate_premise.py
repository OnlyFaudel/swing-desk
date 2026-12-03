"""Round 137 (Night Shift, 2026-12-03): is the basket gate actually closed when the agents say it is?

The Questioner, Risk, Level Analyst, Review and huddle seats kept saying "the basket is below its 10-day average, so the
gate blocks new buys" from Nov 30 to Dec 2. This script compares those statements with the bot's own gate reading
(state.json "sync": pulse_up, basket_vs_avg_pct and the 140-bar hourly basket/avg series that arm() uses).

Read-only: it reads state.json (never commit it) and prints/saves a summary. No prices, no trading variants.
Bar mapping: Yahoo hourly bars, 7 per full session (9:30 ... 15:30), 4 on the Nov 27 half day; the last bar is the
"sync.time" session close. Check: bar for the Dec 1 close reads +6.27% vs fact 140's bot read +6.35% (official +6.7%).

Usage: python3 research/round137_gate_premise.py [state.json]
"""
import collections
import json
import re
import sys

PAT_TALK = re.compile(r"(basket|sector)[^.]{0,60}(below|under|beneath)[^.]{0,20}(10-day|ten-day|70-hour)"
                      r"|(below|under)[^.]{0,15}(its|the) (10-day|ten-day) average[^.]{0,40}(gate|block|pause)", re.I)
PAT_SKIP = re.compile(r"basket[^.]{0,60}(below|under)|(below|under)[^.]{0,15}(10-day|ten-day)", re.I)
SINCE = "2026-11-30 10:30"   # first COMPLETED hourly bar above the average (Nov 30 9:30 bar; the code uses completed bars only)


def main(path="state.json"):
    s = json.load(open(path))
    sy = s["sync"]
    b, a = sy["series"]["basket"], sy["series"]["avg"]
    gap = [round((x / y - 1) * 100, 2) if y else None for x, y in zip(b, a)]
    # walk back from the last bar to the last bar below the average
    last_below = max(i for i, g in enumerate(gap) if g is not None and g < 0)
    above = gap[last_below + 1:]
    out = {"sync_time": sy.get("time"), "pulse_up": sy.get("pulse_up"), "basket_vs_avg_pct_now": sy.get("basket_vs_avg_pct"),
           "bars_above_since_last_below": len(above), "min_gap_since": min(above) if above else None,
           "max_gap_since": max(above) if above else None, "last_22_bars": gap[-22:],
           "pulsehold_flags": sorted(k for k, v in s.get("flags", {}).items() if k.startswith("pulsehold") and v)}

    talk = collections.Counter()
    roles = collections.Counter()
    for c in s.get("chats", []):
        for m in c.get("msgs", []):
            ts = c["start"][:10] + " " + m.get("t", "")
            if ts >= SINCE and PAT_TALK.search(m.get("text", "")):
                talk[ts[:10]] += 1
                roles[m.get("who")] += 1
    out["false_premise_msgs_by_day"] = dict(sorted(talk.items()))
    out["false_premise_msgs_by_role"] = dict(roles.most_common())

    # run.py patient scan: when sync.pulse_up is False it logs decision PAUSED and never asks the Level Analyst, so an AI
    # SKIP exists only while the code had the gate OPEN; a SKIP that blames a closed gate is wrong by construction
    # (the PAUSED path exists since Nov 29/30: none logged before Nov 30).
    by_day = collections.defaultdict(lambda: {"ai_skips": 0, "ai_skips_citing_closed_gate": 0, "code_paused": 0})
    for x in s.get("setup_log", []):
        d = by_day[x.get("date", "")]
        if x.get("decision") == "PAUSED":
            d["code_paused"] += 1
        if x.get("decision") == "SKIP":
            d["ai_skips"] += 1
            d["ai_skips_citing_closed_gate"] += bool(PAT_SKIP.search(x.get("reason") or ""))
    out["setup_log_by_day"] = dict(sorted(by_day.items()))
    skips = []
    for x in s.get("setup_log", []):
        if x.get("date", "") >= SINCE[:10] and x.get("decision") == "SKIP" and PAT_SKIP.search(x.get("reason") or ""):
            skips.append({"date": x["date"], "ticker": x["ticker"], "entry": x.get("entry"),
                          "dist_to_entry_pct": x.get("dist_to_entry_pct"), "reason": (x.get("reason") or "")[:160]})
    out["level_skips_citing_basket"] = skips
    out["armed_now"] = {t: {"entry": v.get("entry"), "valid_until": v.get("valid_until")} for t, v in (s.get("armed") or {}).items()}
    out["lessons_injected_into_every_agent"] = [x.get("lesson") for x in s.get("lessons", [])[-6:]]
    return out


if __name__ == "__main__":
    r = main(sys.argv[1] if len(sys.argv) > 1 else "state.json")
    print(json.dumps(r, indent=1))
    json.dump(r, open("research/round137_gate_premise.json", "w"), indent=1)
