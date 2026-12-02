"""Round 121 (Night Shift, 2026-12-02): the Dec 1 'India' news burst tagged to CCJ, and the TLN Nov 17 Form 4.

Questioner items (Dec 1): (1) pull the six India-tagged stories, check for RAPP-8 criticality or a new bilateral deal
with a dated source; (2) check each story's original date / whether it is recycled, and whether CCJ reverses within 5
sessions; (3) TLN Nov 17 Form 4: 10b5-1 plan or open market, and do other TLN insider sales cluster after it.

Sources: memory/intel/items.json (the burst items and their links), World Nuclear News Dec 1 2026 'First criticality for
Indian plant' (NPCIL: RAPP-8 first criticality Nov 30 2026 03:35 IST), Cameco 6-K exhibit 99.1 (Mar 2 2026 India
agreement), memory/insider_trades.json (the bot's SEC Form 4 parse, plan flag read from the form's 10b5-1 box).
Prices: officialdaily (Alpaca official daily). No yfinance. 0 trading variants (descriptive checks only).

Run: python3 research/round121_india_burst.py
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import officialdaily  # noqa: E402

MINERS = ["NXE", "UEC", "DNN", "UUUU", "URG"]  # CCJ's peers, the yardstick for a CCJ-specific move


def burst_items():
    d = json.load(open(os.path.join(ROOT, "memory", "intel", "items.json")))
    items = d if isinstance(d, list) else d.get("items", [])
    out = [x for x in items if x.get("date", "") >= "2026-11-21"
           and re.search(r"india|rajasthan|rapp|rawatbhata|kaiga|npcil", x.get("title", ""), re.I)]
    return sorted(out, key=lambda x: x.get("ts") or 0)


def ccj_vs_peers(start, end):
    r = officialdaily.load(["CCJ", "SPY"] + MINERS, start, end, "ret").sort_index() * 100
    r["peers"] = r[MINERS].mean(axis=1)
    r["ccj_minus_peers"] = r["CCJ"] - r["peers"]
    return r[["CCJ", "peers", "SPY", "ccj_minus_peers"]].round(2)


def tln_insiders():
    d = json.load(open(os.path.join(ROOT, "memory", "insider_trades.json")))
    agg = {}
    for x in d["trades"]["TLN"]:
        if x["date"] < "2026-10-01":
            continue
        k = (x["date"], x["who"], x["role"], x["code"], bool(x.get("plan_10b5_1")), x["filed"])
        a = agg.setdefault(k, [0.0, 0.0])
        a[0] += x["shares"] or 0
        a[1] += x.get("value_usd") or 0
    return [dict(zip(["date", "who", "role", "code", "plan_10b5_1", "filed"], k), shares=int(v[0]), usd=round(v[1]))
            for k, v in sorted(agg.items())]


if __name__ == "__main__":
    print("== India-tagged items since Nov 21 (intel collector) ==")
    for x in burst_items():
        print(x["date"], x["title"][:110])
    print("\n== RAPP-8 window: CCJ vs its miner peers (first session after criticality = Mon Nov 30) ==")
    print(ccj_vs_peers("2026-11-24", "2026-12-31"))
    print("\n== Cameco-India supply deal (announced Sun Mar 1/Mon Mar 2 2026) ==")
    print(ccj_vs_peers("2026-02-25", "2026-03-10"))
    print("\n== TLN Form 4s since Oct 1 ==")
    for row in tln_insiders():
        print(row)
    c = officialdaily.load(["TLN", "SPY", "XLU"], "2026-11-10", "2026-12-31", "close").sort_index()
    print("\nTLN/SPY/XLU from Nov 17 close to last close (%):", ((c.iloc[-1] / c.loc["2026-11-17"] - 1) * 100).round(2).to_dict(),
          "last", c.index[-1].date())
