"""Round 111 (Creator, thread 5 data scout, 2026-12-01): how fast does the bot see our companies' own news, and does the SEC
filing feed alone cover their deal headlines?

Why: round 109 found that a company's own deal-headline pop fades (-5% vs SPY over 20 sessions, 2023-26). To watch that live,
the bot must (a) see the company's own release quickly and (b) know it IS the company's own release. The obvious official
route is the SEC: data.sec.gov/submissions is "updated in real-time as filings are disseminated" (typical delay < 1 second,
per the SEC EDGAR API page) and carries acceptanceDateTime, and news.py already polls it for every ticker in the fast lane.

PART A (coverage, no web): for each curated deal headline in round109 DEALS on a core-10 name, is there an 8-K/6-K in the
bot's SEC backfill (memory/events.json, source 'SEC (backfill)') on day d, or within d-3..d+6? OKLO/SMR/NNE are not in the
backfill, so they are reported as 'not covered by backfill' rather than as misses.

PART B (latency, from the vault): every saved entry has ts (publisher time) and seen (when the bot saved it). For entries
routed to one of our tickers and published in the last 48 h of each vault day, report seen - ts by source family
(SEC filing, Yahoo per-ticker RSS, Google News, PR Newswire energy, NRC, other), median and 90th percentile, and list
items whose title names one of our companies with the lag. Entries whose ts is an exact hour are date-only
stamps (EFTS full-text hits at 12:00 UTC, NRC release PDFs at 10:00 UTC) and are dropped from the latency numbers. Publisher ts for Google News is the article time, so a long lag
there can mean Google indexed it late, not that we polled late. Old items (re-surfaced weeks later) are excluded by the
48 h window.

Run: python3 research/round111_news_latency.py  -> research/round111_news_latency.json
Grows as data/vault/ fills (one file per day since 2026-11-29); rerun weekly on the VM.
"""
import datetime as dt
import glob
import gzip
import json
import os
import re
import statistics as st

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "research", "round111_news_latency.json")
CORE = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
NAMES = re.compile(r"cameco|nexgen|uranium energy|denison|energy fuels|centrus|bwx|constellation|vistra|talen|oklo|nuscale|"
                   r"nano nuclear|global laser enrichment|\bgle\b", re.I)


def part_a():
    src = open(os.path.join(ROOT, "research", "round109_deal_pops.py")).read()
    deals = eval(re.search(r"DEALS = (\[.*?\n\])", src, re.S).group(1))  # literal list of tuples in our own file
    sec = [e for e in json.load(open(os.path.join(ROOT, "memory", "events.json"))) if "SEC" in (e.get("source") or "")]
    rows, tally = [], {"same_day": 0, "near": 0, "none": 0, "not_in_backfill": 0}
    for d, t, kind, what in deals:
        d0 = dt.date.fromisoformat(d)
        if t not in CORE:
            rows.append({"day": d, "ticker": t, "kind": kind, "what": what, "sec": "not in backfill"})
            tally["not_in_backfill"] += 1
            continue
        near = sorted((e["date"], e["title"]) for e in sec if e["ticker"] == t
                      and -3 <= (dt.date.fromisoformat(e["date"]) - d0).days <= 6)
        same = [x for x in near if x[0] == d]
        tag = "same_day" if same else ("near" if near else "none")
        tally[tag] += 1
        rows.append({"day": d, "ticker": t, "kind": kind, "what": what, "sec": tag, "filings": near})
    by_t = {}
    for r in rows:
        if r["sec"] != "not in backfill":
            b = by_t.setdefault(r["ticker"], [0, 0])
            b[0] += 1
            b[1] += r["sec"] == "same_day"
    return {"tally": tally, "same_day_by_ticker": {k: f"{v[1]}/{v[0]}" for k, v in sorted(by_t.items())}, "rows": rows}


def fam(src):
    s = src or ""
    if s == "SEC filing" or s.startswith("SEC"):
        return "SEC filing"
    for k in ("Yahoo", "PR Newswire", "NRC", "Cameco"):
        if s.startswith(k):
            return k
    if s.startswith("Google News"):
        return "Google News"
    return "other feeds"


def part_b():
    rows = []
    for f in sorted(glob.glob(os.path.join(ROOT, "data", "vault", "*.jsonl.gz"))):
        rows += [json.loads(line) for line in gzip.open(f, "rt")]
    lag, named = {}, []
    for r in rows:
        if r.get("k") not in ("news", "filing", "intel") or not r.get("ts") or not r.get("seen"):
            continue
        L = (r["seen"] - r["ts"]) / 60
        if not (-5 <= L <= 48 * 60) or not r.get("tk"):
            continue
        if r["ts"] % 3600 == 0:  # date-only stamps (EFTS full-text 'mentions' at 12:00, NRC releases at 10:00 UTC): no real time
            continue
        lag.setdefault(fam(r.get("src")), []).append(L)
        if NAMES.search(r.get("t") or "") and r.get("k") == "news":
            named.append({"src": r.get("src"), "title": (r.get("t") or "")[:140], "tk": r.get("tk"),
                          "published_utc": dt.datetime.fromtimestamp(r["ts"], dt.timezone.utc).strftime("%Y-%m-%d %H:%M"),
                          "lag_min": round(L, 1)})
    q = {}
    for k, v in lag.items():
        v = sorted(v)
        q[k] = {"n": len(v), "median_min": round(st.median(v), 1), "p90_min": round(v[int(0.9 * (len(v) - 1))], 1),
                "share_within_15min": round(sum(x <= 15 for x in v) / len(v), 2)}
    named.sort(key=lambda x: x["published_utc"])
    return {"vault_days": sorted(os.path.basename(f)[:10] for f in glob.glob(os.path.join(ROOT, "data", "vault", "*.jsonl.gz"))),
            "latency_by_source": q, "company_named_items": named}


if __name__ == "__main__":
    res = {"run": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "part_a_sec_coverage": part_a(),
           "part_b_latency": part_b()}
    json.dump(res, open(OUT, "w"), indent=1, default=str)
    a, b = res["part_a_sec_coverage"], res["part_b_latency"]
    print("A tally", a["tally"], a["same_day_by_ticker"])
    print("B days", b["vault_days"])
    for k, v in sorted(b["latency_by_source"].items()):
        print("B", k, v)
    print("B company-named items", len(b["company_named_items"]))
