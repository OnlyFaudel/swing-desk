"""A Level Analyst call that fails never arms a setup, and setups armed without it are judged again (Improver, Dec 4 2026).

Dec 3-4: the analyst's call crashed on every Patient Level setup (desk_memory.events() returned the event calendar, see
t71). The scan's fallback armed each one as "rules (agents off)": 63 setups in two sessions (on Dec 1-2 the analyst had
skipped 178 of 180), 3 filled, all 3 hit their stops, and 5 more were still resting on Friday night. This runs the real
scan (run.refresh_candidates) with the same crash, then with a working analyst, then with the agents switched off."""
import os, sys, json, tempfile, datetime as dt, types
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import run, failures

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


d = tempfile.mkdtemp()
failures.PATH = os.path.join(d, "failures.json")
today = dt.date(2026, 12, 4)
S = {"setup": "patient_level", "zone": 66.75, "entry": 67.02, "stop": 65.95, "target": 68.81, "reward_risk": 1.68, "dist_to_entry_pct": 0.4,
     "max_days": 3, "valid_sessions": 5}
run.T[:] = ["CCJ"]
run.CFG["sync"]["pulse_filter"] = False
run.market.fetch_hourly = lambda T: {}
run.market.next_earnings = lambda t: None
run.market.trading_days_until = lambda x: None
run.market.snapshot = lambda *a, **k: {}
run.skew_veto = lambda st, t: False
run.patient.setup_now = lambda h, p: dict(S)
run.patient.volume_profile = lambda h, e: None
run.lessons = lambda st: []
run.research_lab.highlights = lambda st: []
run.memory.playbook = lambda st, t: {}
run.active_theses = lambda st, t: []
run.dossier.for_agent = lambda t: {}
run.discovery.brief = lambda n: []
run.sessions_after = lambda d0, n: "2026-12-10"
canceled = []
run.BROKER["b"] = types.SimpleNamespace(cancel=lambda oid: canceled.append(oid))
CALENDAR = {"built": "2026-12-03", "events": [], "health": {}}  # what desk_memory.events() returned on Dec 3-4
GOOD = [{"ticker": "CCJ", "date": "2026-11-20", "title": "Cameco share sale", "type": "offering_dilution", "r0": -5.6, "r5": 13.3, "r20": None}]
asked = []


def desk(available=True, reply=None):
    def level_trader(setups, ctx):
        asked.append(list(setups))
        return reply or {"setups": {"CCJ": {"decision": "SKIP", "reason": "too far from the zone"}}}
    return types.SimpleNamespace(available=available, level_trader=level_trader)


def state(cands=None, armed=None):
    return {"candidates": dict(cands or {}), "armed": dict(armed or {}), "book": {"lots": {}}, "setup_log": [], "news_feed": [], "flags": {}}


def scan(st, dk):
    run.refresh_candidates(st, dk, {"CCJ": None}, {"CCJ": 67.5}, today, {}, force=True)


# 1. the Dec 3-4 crash: the analyst is on, its context can't be built
run.desk_memory.events = lambda: CALENDAR
st = state()
scan(st, desk())
check("CCJ" not in st["candidates"], "the analyst's call crashes: the setup is NOT armed")
check(not any(x.get("reason") == "rules (agents off)" for x in st["setup_log"]), "and it is not logged as taken on the rules alone")
check("Level Analyst's call failed" in (st.get("setup_status") or {}).get("CCJ", ""), "the stock's status line says the call failed")
F = json.load(open(failures.PATH))["items"] if os.path.exists(failures.PATH) else []
check(len([f for f in F if "level" in f.get("tags", [])]) == 1 and "TypeError" in F[-1]["happened"], "the failure is in the failure log, with the error")
scan(st, desk())
F = json.load(open(failures.PATH))["items"]
check(len([f for f in F if "level" in f.get("tags", [])]) == 1 and "CCJ" not in st["candidates"], "a second failed scan: still not armed, logged once per day")

# 2. the analyst works again: its judgment decides
run.desk_memory.events = lambda: GOOD
run.desk_memory.playbook = lambda etype, tickers=None: {"n": 1}
st = state()
scan(st, desk(reply={"setups": {"CCJ": {"decision": "ARM", "reason": "thick node under the entry"}}}))
check(st["candidates"].get("CCJ", {}).get("reason") == "thick node under the entry", "a working analyst that says ARM: armed with its reason")
st = state()
scan(st, desk())
check("CCJ" not in st["candidates"] and st["setup_log"][-1]["decision"] == "SKIP", "a working analyst that says SKIP: skipped and logged")

# 3. a setup armed without the analyst is judged again once it is back; its resting order is canceled if it says skip
unjudged = {**S, "created": "2026-12-03", "valid_until": "2026-12-09", "reason": "rules (agents off)"}
st = state({"CCJ": unjudged}, {"CCJ": {"order_id": "o-1", "entry": 67.02, "stop": 65.95, "target": 68.81}})
del asked[:]
scan(st, desk())
check(asked == [["CCJ"]], "an unjudged resting setup is put to the analyst")
check("CCJ" not in st["candidates"] and "CCJ" not in st["armed"] and canceled == ["o-1"], "the analyst skips it: the setup is dropped and its resting buy canceled")
st = state({"CCJ": unjudged})
scan(st, desk(reply={"setups": {"CCJ": {"decision": "ARM", "reason": "level holds on volume"}}}))
check(st["candidates"].get("CCJ", {}).get("reason") == "level holds on volume", "the analyst takes it: armed again, now with its reason")
judged = {**unjudged, "reason": "thick node under the entry"}
st = state({"CCJ": judged})
del asked[:]
scan(st, desk())
check(asked == [] and st["candidates"].get("CCJ") == judged, "a setup the analyst already judged is left alone")

# 4. agents switched off (no key, budget spent): the rules arm, as before
st = state()
scan(st, desk(available=False))
check(st["candidates"].get("CCJ", {}).get("reason") == "rules (agents off)", "agents off: the rules arm the setup, as before")
st = state({"CCJ": unjudged})
scan(st, desk(available=False))
check(st["candidates"].get("CCJ") == unjudged, "agents off: a rules-armed setup stays")

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
