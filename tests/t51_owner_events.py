"""Faudel's event questions (run.py owner_scan + events.py, Dec 2 2026): a known event gets its card from the official
calendar before the team talks, the team's context holds the calendar and the rule that dates come only from it, a
question about an event with no card type is a logged miss queued for the Improver, and every answer ends in something
concrete (an order, a card, a queued test or a graded call); a vague answer is itself a logged miss and a queued test."""
import os, sys, json, tempfile, datetime as dt, types
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import fakenet; fakenet.install()
import numpy as np
import pandas as pd
sys.modules["trialbox"] = types.SimpleNamespace(add=lambda *a, **k: None)
import run, feed, events as E, failures, market

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


d0 = tempfile.mkdtemp()
for k in ("OUT", "CARDS", "EXPECT", "GDPNOW_CACHE", "HISTORY", "VM_REQUESTS", "IMPROVER_REQ", "REQUESTS", "SEED", "DONE"):
    setattr(E, k, os.path.join(d0, k.lower() + ".json"))
for k in ("PATH", "OUT", "FILE"):
    if hasattr(failures, k):
        setattr(failures, k, os.path.join(d0, "failures.json"))
today = dt.date.today()
when = str(today + dt.timedelta(days=21)) + "T08:30"
json.dump({"built": str(today), "health": {}, "events": [
    {"id": "gdp-x", "kind": "gdp", "stage": "third", "title": "GDP, third estimate for Q3 2026 (BEA)", "when": when, "source": E.BEA_ICS,
     "time_known": True, "important": True}]}, open(E.OUT, "w"))
json.dump({"track": [], "latest": ["2026-11-25", 2.9], "bea_latest": ["Q3 2026", 4.3, "Nov 25, 2026"]}, open(E.GDPNOW_CACHE, "w"))
json.dump({"gdp": {str(d.date()): "third" for d in pd.date_range("2016-03-25", "2026-09-30", freq="QS-MAR") + pd.Timedelta(days=27)}},
          open(E.SEED, "w"))
days = pd.bdate_range("2016-01-04", str(today))
cols = sorted({t for g in E.GROUPS.values() for t in g})
R = pd.DataFrame(np.random.default_rng(3).normal(0, 0.02, (len(days), len(cols))), index=days, columns=cols)
orig_ctx = E._load_ctx
E._load_ctx = lambda today, fetch=None, load_returns=None: orig_ctx(today, fetch, lambda: R)

st = run.load_state()
run.T[:] = st.get("active") or run.CFG["tickers"]
desk = run.Desk(run.CFG, st)
br = run.brk.make(run.CFG, st)
ex = run.Exec(st, br)
prices = st.get("last_prices") or {}
seen = {}


def fake_ask(role, tier, prompt, ctx, **k):
    seen[role] = (prompt, ctx)
    if role != "pm":
        return {"quiet": True}
    return ANSWER


desk.cfg["agents_enabled"] = True  # MOCK mode: available without a key
desk.ask = fake_ask
run.notify = lambda *a, **k: None


def ask_owner(text):
    feed.THREADS.clear()
    run.owner_scan(st, desk, ex, {}, prices, today, {}, text)
    msgs = [m for t in feed.THREADS for m in t["msgs"]]
    return msgs


ANSWER = {"say": "BEA's calendar has no GDP release tomorrow; the next one is the third estimate.", "post": "No GDP tomorrow",
          "actions": [{"type": "expect", "date": str(today + dt.timedelta(days=1)), "p": 0.55, "text": "miners up tomorrow"}]}
msgs = ask_owner("you guys are taking into account the gdp tmr right?")
txt = "\n".join(m["text"] for m in msgs)
check(any(m["who"] == "events" and m["text"].startswith("From the official calendar: GDP, third estimate") for m in msgs),
      "the GDP card from the official calendar, before the team answers")
check("Verdict:" in txt and "Odds registered" in txt, "the whole card reaches the thread (split between lines, not cut)")
p, ctx = seen["pm"]
check("EVENT_CALENDAR" in ctx and ctx["EVENT_CALENDAR"]["next_by_kind"]["gdp"]["when"].startswith(when.replace("T", " "))
      and "gdp" in ctx["EVENT_CARDS_FOR_THIS_POST"] and "ONLY from EVENT_CALENDAR" in ctx["EVENT_RULES"],
      "the team sees the calendar, the card and the rule that dates come only from the calendar")
check("watch (focus" not in p and "Never 'watch'" in p and "expect" in p and "no_card" in p, "'watch' is gone; concrete actions only")
done = [m["text"] for m in msgs if m["who"] == "exec" and m["text"].startswith("Done:")]
check(done and "posted the GDP, third estimate" in done[-1] and "registered the call" in done[-1], f"the answer ends in what was done ({done[-1][:160] if done else ''})")
reg = json.load(open(E.EXPECT))["items"]
check(any(r["event"].startswith("pm: miners up tomorrow") and r["p_up"] == 0.55 for r in reg), "the team's call is registered, to be graded")

ANSWER = {"say": "Retail sales could matter for the S&P.", "post": "Retail sales", "actions": [{"type": "watch", "ticker": "SPY"}]}
q0 = len(st.get("research_queue") or [])
msgs = ask_owner("what about retail sales next week")
txt = "\n".join(m["text"] for m in msgs)
imp = json.load(open(E.IMPROVER_REQ))["items"]
check("We have no card for retail sales yet" in txt and any(i["what"] == "build a card for retail sales" for i in imp),
      "an event with no card type: a logged miss, queued for the Improver")

ANSWER = {"say": "Interesting idea.", "post": "Idea", "actions": [{"type": "watch", "ticker": "CCJ"}]}
bw0 = json.dumps(st.get("boss_watch") or {}, sort_keys=True)
msgs = ask_owner("my friend thinks uranium squeezes in spring")
done = [m["text"] for m in msgs if m["who"] == "exec" and m["text"].startswith("Done:")]
check(done and "logged as a miss" in done[-1] and len(st.get("research_queue") or []) > q0
      and any(i["what"] == "answer with a card or test" for i in json.load(open(E.IMPROVER_REQ))["items"]),
      "a vague answer ('watch') isn't an action: logged as a miss, the question queued as a test")
check(json.dumps(st.get("boss_watch") or {}, sort_keys=True) == bw0, "no 5-day 'watch' was set")

print("t51 OK" if ok else "t51 FAILED")
sys.exit(0 if ok else 1)
