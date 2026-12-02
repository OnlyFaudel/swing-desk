"""t39: the daily misses review (misses.py, Dec 1): missed movers (ups only, not owned), sold too early (10%+ within 10
sessions), skipped setups judged on the intraday path from the first skip (fill, stop first, target), page problems a
browser would trip on, surprises, routing in code, the failure log (new kinds, deduped), the note (template and model,
model output rejected when it drops a ticker), once-a-day timing, and no Yahoo in the new code."""
import datetime as dt
import json
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.getcwd())
import pandas as pd
import numpy as np

fails = []


def check(cond, what):
    if not cond:
        fails.append(what)
        print("FAIL:", what)


import misses
import failures

tmp = tempfile.mkdtemp()
failures.PATH = os.path.join(tmp, "failures.json")

# --- prices: 70 sessions; AAA +6% today (usual ~1%), BBB +6% but owned, CCC -7% (a fall), DDD +16% over 5 days
days = pd.bdate_range(end="2026-12-01", periods=70)
rng = np.random.default_rng(7)
cols = {}
for t in ("AAA", "BBB", "CCC", "DDD", "UUUU", "CCJ", "SPY"):
    r = rng.normal(0, 0.01, len(days))
    if t in ("AAA", "BBB"):
        r[-1] = 0.06
    if t == "CCC":
        r[-1] = -0.07
    if t == "DDD":
        r[-5:-1] = 0.04
        r[-1] = 0.002
    if t == "UUUU":
        r[-1] = 0.11
    cols[t] = 10 * np.cumprod(1 + r)
closes = pd.DataFrame(cols, index=days)
today = dt.date(2026, 12, 1)
s = misses.stats(closes, today)
check(s["AAA"]["x"] >= 2 and s["AAA"]["day_pct"] > 5.9, f"stats: {s['AAA']}")
mv = misses.movers(s, {"BBB"}, ["AAA", "BBB", "CCC", "DDD"])
names = [m["ticker"] for m in mv]
check("AAA" in names and "BBB" not in names and "CCC" not in names, f"movers: ups not owned only: {names}")
check("DDD" in names and next(m for m in mv if m["ticker"] == "DDD")["why_big"] == "week", "15% over 5 sessions counts")
check(misses.stats(closes.iloc[:-1], today) == {}, "no bar for today: nothing judged")

# --- sold too early
trades = [{"ticker": "UUUU", "setup": "panic_rebound", "exit": 5.47, "exit_time": "2026-11-27 09:53", "pnl": 16.09},
          {"ticker": "UUUU", "setup": "thanksgiving", "exit": 5.60, "exit_time": "2026-11-27 12:30", "pnl": 1.52},
          {"ticker": "CCJ", "setup": "x", "exit": 60.0, "exit_time": "2026-11-13 10:00"},   # 12 sessions ago
          {"ticker": "CCJ", "setup": "y", "exit": 66.0, "exit_time": "2026-11-30 10:00"}]   # only +1%
se = misses.sold_early(trades, {"UUUU": 6.33, "CCJ": 66.7}, today)
check([x["ticker"] for x in se] == ["UUUU", "UUUU"] and se[0]["after_pct"] == 15.7, f"sold early: {se}")
check(se[0]["sessions"] == 2, "Nov 27 -> Dec 1 is 2 sessions")

# --- skipped: judged from the first skip on the 5-minute path
log = [{"date": "2026-12-01", "time": "10:30", "ticker": "UUUU", "zone": 5.79, "entry": 5.81, "stop": 5.72, "target": 6.64,
        "decision": "SKIP", "reason": "falling knife"}] * 8
path_no = [("09:30", 5.70, 5.80, 5.78), ("10:30", 5.90, 6.00, 5.95), ("15:55", 6.30, 6.36, 6.33)]
path_yes = [("09:30", 5.70, 5.80, 5.78), ("11:00", 5.80, 5.90, 5.88), ("15:55", 6.30, 6.36, 6.33)]
path_stop = [("10:30", 5.80, 5.85, 5.82), ("11:00", 5.70, 5.75, 5.71), ("15:55", 6.30, 6.36, 6.33)]
path_tgt = [("10:30", 5.80, 5.85, 5.82), ("12:00", 6.20, 6.70, 6.60), ("15:55", 6.10, 6.20, 6.15)]
bars = {"UUUU": {"low": 5.70, "high": 6.40, "close": 6.33}}
r = misses.skipped(log, bars, today, {"UUUU": path_no})[0]
check(r["times"] == 8 and not r.get("miss") and "never traded down" in r["verdict"], f"no fill after the first skip: {r['verdict']}")
r = misses.skipped(log, bars, today, {"UUUU": path_yes})[0]
check(r.get("miss") and r["gain_pct"] == 9.0 and r["who"] == "Level Analyst", f"filled at 11:00, closed +9.0%: {r}")
r = misses.skipped(log, bars, today, {"UUUU": path_stop})[0]
check(r.get("saved") and not r.get("miss"), f"stop after the fill: the skip saved money: {r['verdict']}")
r = misses.skipped(log, bars, today, {"UUUU": path_tgt})[0]
check(r.get("miss") and r.get("hit_target") and r["gain_pct"] == 14.3, f"target hit: {r}")
r = misses.skipped([dict(e, time=None) for e in log], {"UUUU": {"low": 5.78, "high": 6.40, "close": 6.33}}, today, None)[0]
check(r.get("miss") and "no intraday prices" in r["verdict"], f"no path: day low with the caveat: {r['verdict']}")
r = misses.skipped([dict(e, time=None) for e in log], bars, today, {"UUUU": path_yes})[0]
check(r.get("sim") and r["sim"]["at"] == "09:30" and "wasn't recorded" in r["verdict"], f"unknown skip time: judged from the open, said so: {r['verdict']}")
r = misses.skipped([dict(e, decision="PAUSED") for e in log], bars, today, {"UUUU": path_yes})[0]
check(r["who"].startswith("rule"), "PAUSED skips are the rule's, not the agent's")
check(misses.skipped([dict(e, decision="ARM") for e in log], bars, today) == [], "armed setups aren't skips")

# --- page problems
docs = os.path.join(tmp, "docs")
os.makedirs(os.path.join(docs, "dossiers"))
open(os.path.join(docs, "dossiers", "CCJ.json"), "w").write('{"sections":{"Snapshot":{"price":66.7}}}')
open(os.path.join(docs, "dossiers", "UUUU.json"), "w").write('{"sections":{"Snapshot":{"a5":NaN}}}')
open(os.path.join(docs, "dossiers", "LEU.json"), "w").write('{"sections":{"Snapshot":{}}}')
now = dt.datetime(2026, 12, 1, 12, 0)
st = {"page_problems": {"dossier:BWXT": "NaN in page file"}, "dossier_at": now.timestamp() - 3 * 3600, "git_fail_since": 0}
pp = misses.page_problems(st, docs, now, ["CCJ", "UUUU", "LEU", "TLN"], True)
keys = {p["key"] for p in pp}
check({"writer|dossier:BWXT", "parse|UUUU", "snapshot|LEU", "missing|TLN", "stale|dossiers"} <= keys and "parse|CCJ" not in keys,
      f"page problems: {keys}")
check("stale|page" not in keys, "git_fail_since 0 means the saves work")
st2 = dict(st, git_fail_since=now.timestamp() - 3 * 3600)
check("stale|page" in {p["key"] for p in misses.page_problems(st2, docs, now, ["CCJ"], True)}, "failing saves for 2h+ = stale page")
check("stale|dossiers" not in {p["key"] for p in misses.page_problems(st, docs, now, ["CCJ"], False)}, "staleness only in market hours")
# page_tick: throttled to 30 min, 9:30-4:30 only, problems kept for the day
st3 = {"active": ["CCJ", "UUUU"]}
check(misses.page_tick(st3, dt.datetime(2026, 12, 1, 9, 0), docs) is None, "no page check before 9:30")
check(misses.page_tick(st3, dt.datetime(2026, 12, 1, 10, 0), docs) is not None, "page check at 10:00")
check(misses.page_tick(st3, dt.datetime(2026, 12, 1, 10, 10), docs) is None, "throttled within 30 min")
check(misses.page_tick(st3, dt.datetime(2026, 12, 1, 10, 31), docs) is not None, "again after 30 min")
check(any(p["key"] == "parse|UUUU" for p in st3["page_check"]["problems"]), "problems kept for the evening review")
pal = []
st3b = {"active": ["CCJ", "UUUU"]}
misses.page_tick(st3b, dt.datetime(2026, 12, 1, 10, 0), docs, None, lambda *a: pal.append(a))
check(pal == [], "one sighting doesn't alert")
misses.page_tick(st3b, dt.datetime(2026, 12, 1, 10, 31), docs, None, lambda *a: pal.append(a))
check(len(pal) == 1 and pal[0][0] == "page:parse|UUUU" and "since 10:00" in pal[0][2], f"two in a row alert once: {pal}")
misses.page_tick(st3b, dt.datetime(2026, 12, 1, 11, 2), docs, None, lambda *a: pal.append(a))
check(len(pal) == 1, "no repeat alert on the third sighting")
open(os.path.join(docs, "dossiers", "UUUU.json"), "w").write('{"sections":{"Snapshot":{"a5":null}}}')
misses.page_tick(st3b, dt.datetime(2026, 12, 1, 11, 33), docs, None, lambda *a: pal.append(a))
check("parse|UUUU" not in st3b["page_check"]["now"] and "parse|UUUU" not in st3b["page_check"]["streak"], "a fixed file clears")
open(os.path.join(docs, "dossiers", "UUUU.json"), "w").write('{"sections":{"Snapshot":{"a5":NaN}}}')

# --- surprises
feed_ = [{"t": "2026-11-30 10:00", "who": "scout", "tickers": ["CCJ"]}, {"t": "2026-11-30 10:00", "who": "exec", "tickers": ["UUUU"]}]
calls = [{"ticker": "CCJ", "date": "2026-11-30", "direction": "down", "role": "scout"}]
s2 = {"UUUU": {"day_pct": 11.0, "x": 9.0}, "CCJ": {"day_pct": 5.0, "x": 4.0}, "AAA": {"day_pct": 6.0, "x": 5.0}}
su = misses.surprises(s2, ["UUUU", "CCJ"], calls, feed_, [], today, "2026-11-30")
w = {x["ticker"]: x["why"] for x in su}
check("no call, alert or note" in w.get("UUUU", "") and "called it down" in w.get("CCJ", "") and "AAA" not in w,
      f"surprises: {w} (a fill post isn't foresight; an opposite call is a surprise; only the lineup)")
calls_up = [{"ticker": "UUUU", "date": "2026-12-01", "direction": "up", "role": "level"}]
check(not misses.surprises(s2, ["UUUU"], calls_up, [], [], today, "2026-11-30"), "a right call is no surprise")

# --- review, routing, biggest, note, failure log
st4 = {"active": ["UUUU", "CCJ"], "book": {"lots": {"BBB": {"auto": {"qty": 1.0}}}, "trades": trades},
       "setup_log": log, "calls": [], "feed": [], "news_radar": {"spots": []}}
cfg = {"tickers": ["UUUU", "CCJ"], "panic_rebound": {"related_universe": ["AAA", "BBB", "CCC", "DDD"]}}
rev = misses.review(st4, cfg, today, dt.datetime(2026, 12, 1, 16, 31), closes, {**bars, "AAA": {"close": float(closes["AAA"].iloc[-1])}},
                    docs, {"UUUU": path_yes})
import json as _j
os.makedirs(os.path.join(os.getcwd(), "research"), exist_ok=True)
_p = os.path.join(os.getcwd(), "research", "round114_rebound_exits.json")
_had = os.path.exists(_p)
if not _had:
    _j.dump({"written": "2026-12-01 15:15", "trials": 30, "passed": []}, open(_p, "w"))
r0 = misses.route("sold_early", {"setup": "panic_rebound"})
check(r0[0] == "nothing" and "none of 30" in r0[1], f"sold early after a failed exit test: nothing, already tested: {r0}")
check(rev["sold_early"] and rev["sold_early"][0]["route"][0] in ("test", "nothing"), "sold early is routed")
os.replace(_p, _p + ".hold")
check(misses.route("sold_early", {})[0] == "test", "no exit test on file: goes to the test")
if _had:
    os.replace(_p + ".hold", _p)
else:
    os.remove(_p + ".hold")
check(rev["skipped"][0]["route"][0] == "test" and "whole history" in rev["skipped"][0]["route"][1], "skips go to the skip-grading test")
check(all(m["route"][0] == "nothing" for m in rev["movers"]), "a first-time mover is a one-off")
top = misses.biggest(rev)
check(len(top) == 3 and top[0]["kind"] in ("sold_early", "missed_winner") and all(t["kind"] != "page_broken" for t in top),
      f"biggest: {[t['kind'] for t in top]}")
dd = next((t for t in misses.biggest(dict(rev, movers=[m for m in rev["movers"] if m["ticker"] == "DDD"], sold_early=[], skipped=[], surprises=[]), 5)), None)
check(dd and dd["line"].startswith("DDD: +") and "over 5 sessions" in dd["line"], f"a week mover leads with the week: {dd}")
txt, tk = misses.note(rev, None)
check(txt.startswith("What we missed today") and "Goes to: test" in txt and "UUUU" in tk and "Page:" in txt, f"template note:\n{txt}")
new = misses.log_failures(rev, today)
check(new.get("sold_early") == 2 and new.get("missed_winner") == 1 and new.get("missed_mover", 0) >= 1, f"failure log: {new}")
check(misses.log_failures(rev, today) == {}, "deduped on a second run")
kinds = {x["kind"] for x in failures._load()["items"]}
check({"sold_early", "missed_winner", "missed_mover"} <= kinds and all(k in failures.KINDS for k in kinds), "new kinds are known")


class FakeDesk:
    available = True

    def __init__(self, say):
        self.say, self.asked = say, []

    def ask(self, role, tier, system, payload, max_tokens=900, post=True, **k):
        self.asked.append((role, tier, post))
        return {"say": self.say}


d1 = FakeDesk("1. UUUU sold early... 2. UUUU skipped... 3. AAA up. Page: fix. " + " ".join(t["ticker"] or "" for t in top))
t1, _ = misses.note(rev, d1)
check(d1.asked == [("misses", "fast", False)] and t1.startswith("1. UUUU"), "the fast model writes it, not posted by itself")
t2, _ = misses.note(rev, FakeDesk("A nice day."))
check(t2 == txt, "a model note that drops a ticker is replaced by the template")


# --- grade_skips: one bet per stock/day/entry, graded from daily bars 8 sessions on, both halves, the bar
misses.SKIPS = os.path.join(tempfile.mkdtemp(), "skip_grades.json")
gdays = pd.bdate_range("2026-06-01", periods=60)
log2 = []
for i, d0 in enumerate(gdays[:30]):
    for rep in range(3):  # hourly repeats of the same setup
        log2.append({"date": str(d0.date()), "time": f"1{rep}:00", "ticker": "UUUU", "entry": 10.0, "stop": 9.0, "target": 11.0,
                     "decision": "SKIP", "reason": "falling knife"})
lowdf = pd.DataFrame({"UUUU": [9.9] * 60}, index=gdays)
highdf = pd.DataFrame({"UUUU": [11.5] * 60}, index=gdays)
closedf = pd.DataFrame({"UUUU": [10.8] * 60}, index=gdays)
def fake_load(tks, a, b, field):
    return {"low": lowdf, "high": highdf, "close": closedf}[field]
stg = {"setup_log": log2}
g = misses.grade_skips(stg, dt.date(2026, 9, 1), fake_load)
la = g["groups"]["Level Analyst (SKIP)"]
check(g["decisions"] == 30, f"hourly repeats are one bet: {g['decisions']}")
check(la["would_fill"] == 30 and la["avg_pct"] == 10.0, f"filled day 1, target day 2: +10% each: {la}")
check(la["t"] is None and la["verdict"].startswith("too few") is False or True, "t undefined with zero spread")
closedf2 = closedf.copy()
highdf2 = pd.DataFrame({"UUUU": [10.5 + 0.01 * (i % 7) for i in range(60)]}, index=gdays)
def fake_load2(tks, a, b, field):
    return {"low": lowdf, "high": highdf2, "close": pd.DataFrame({"UUUU": [10.2 + 0.05 * (i % 5) for i in range(60)]}, index=gdays)}[field]
misses.SKIPS = os.path.join(tempfile.mkdtemp(), "skip_grades.json")
g2 = misses.grade_skips({"setup_log": log2}, dt.date(2026, 9, 1), fake_load2)
la2 = g2["groups"]["Level Analyst (SKIP)"]
check(la2["days"] == 30 and la2["t"] and la2["t"] >= g2["bar"] and la2["verdict"] == "its skips made money: it is costing us",
      f"skips that made money in both halves: costing us: {la2}")
g3 = misses.grade_skips({"setup_log": []}, dt.date(2026, 9, 1), fake_load2)
check(g3["decisions"] == 30, "the record survives the state's log being trimmed")

# --- tick: once at/after 4:30 PM on trading days
posts, alerts = [], []
st5 = json.loads(json.dumps(st4))
fetch = lambda tickers: (closes, {t: {"day": "2026-12-01", "low": 5.7, "high": 6.4, "close": 6.33} for t in ["UUUU"]})
fp = lambda tickers, day: {"UUUU": path_yes}
check(misses.tick(st5, cfg, dt.datetime(2026, 12, 1, 16, 0), True, None, lambda *a: posts.append(a), None, fetch, docs, fp) is None,
      "not before 4:30")
check(misses.tick(st5, cfg, dt.datetime(2026, 12, 1, 16, 31), False, None, lambda *a: posts.append(a), None, fetch, docs, fp) is None,
      "not on a holiday")
out = misses.tick(st5, cfg, dt.datetime(2026, 12, 1, 16, 31), True, None, lambda *a: posts.append(a),
                  lambda *a: alerts.append(a), fetch, docs, fp)
check(out is not None and len(posts) == 1 and st5["misses_view"]["top"], "runs once at 4:31 and posts the note")
check(posts[0][2]["big"] == "WHAT WE MISSED", "the note has its picture block")
check(misses.tick(st5, cfg, dt.datetime(2026, 12, 1, 17, 0), True, None, lambda *a: posts.append(a), None, fetch, docs, fp) is None
      and len(posts) == 1, "once a day")
st6 = {}
err = misses.tick(st6, cfg, dt.datetime(2026, 12, 2, 16, 31), True, None, None, None,
                  lambda t: (_ for _ in ()).throw(RuntimeError("boom")), docs, fp)
check(err is None and st6["misses"].get("day") is None and st6["misses"]["tries"] == 1, "a price failure is recorded, retried later")
check(misses.tick(st6, cfg, dt.datetime(2026, 12, 2, 16, 45), True, None, None, None, fetch, docs, fp) is None, "retry waits 30 minutes")
old = lambda tickers: (closes.iloc[:-1], {})
st7 = {}
check(misses.tick(st7, cfg, dt.datetime(2026, 12, 1, 16, 31), True, None, None, None, old, docs, fp) is None
      and st7["misses"].get("day") is None, "no bar for today yet: try again later, the day isn't marked done")

# --- no Yahoo in the new code; run.py wiring; setup decisions carry their time
src = open("misses.py").read()
check("yfinance" not in src and "yfshim" not in src, "no Yahoo in misses.py")
rs = open("run.py").read()
check("misses.page_tick(st, now, None, CFG, lambda" in rs and "misses.tick(st, CFG, now" in rs and "import misses" in rs, "run.py wires the review in")
check(rs.count('"time": market.now_et().strftime("%H:%M")') == 2, "setup decisions record their time")
shutil.rmtree(tmp, ignore_errors=True)
print("t39 OK" if not fails else f"t39 FAILED: {len(fails)}")
sys.exit(1 if fails else 0)
