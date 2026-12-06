"""A Level Analyst answer with no decision in it never arms a setup (Improver, Dec 5 2026).

Dec 4's fix (t72) covered a call that raises. One path was left: an answer that comes back without a decision (cut off at
its 600-token limit, or unreadable, which agents.py returns as {"_raw": ...}) fell through to a default of "ARM" with an
empty reason, and was kept in level_seen as a real judgment. Now it is a failed call: not armed, logged, asked again.
This runs the real scan (run.refresh_candidates) with such answers."""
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
today = dt.date(2026, 12, 7)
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
run.sessions_after = lambda d0, n: "2026-12-11"
run.desk_memory.events = lambda: []
run.desk_memory.playbook = lambda etype, tickers=None: {"n": 1}
run.BROKER["b"] = types.SimpleNamespace(cancel=lambda oid: None)


def desk(reply):
    return types.SimpleNamespace(available=True, level_trader=lambda setups, ctx: reply)


def scan(reply):
    st = {"candidates": {}, "armed": {}, "book": {"lots": {}}, "setup_log": [], "news_feed": [], "flags": {}}
    run.refresh_candidates(st, desk(reply), {"CCJ": None}, {"CCJ": 67.5}, today, {}, force=True)
    return st


for name, reply in (("an unreadable answer ({'_raw': ...})", {"_raw": '{"setups":{"CCJ":{"decision":"AR'}),
                    ("an empty answer", {}),
                    ("an answer with the stock but no decision", {"setups": {"CCJ": {"reason": "the zone held twice"}}}),
                    ("an answer about another stock only", {"setups": {"NXE": {"decision": "ARM", "reason": "x"}}})):
    st = scan(reply)
    check("CCJ" not in st["candidates"], f"{name}: the setup is NOT armed")
    check(not st["setup_log"] and "CCJ" not in (st.get("level_seen") or {}), f"{name}: not logged as taken, not kept as a judgment")
    check("Level Analyst's call failed" in (st.get("setup_status") or {}).get("CCJ", ""), f"{name}: the status line says the call failed")
F = json.load(open(failures.PATH))["items"] if os.path.exists(failures.PATH) else []
check(len([f for f in F if "level" in f.get("tags", [])]) == 1 and "no decision" in F[-1]["happened"], "the failure log has it once, with the reason")

st = scan({"say": "I would skip this one, the zone is thin."})
check("CCJ" not in st["candidates"] and st["setup_log"][-1]["decision"] == "SKIP", "no decision field but it says skip: skipped, as before")
st = scan({"setups": {"CCJ": {"decision": "arm", "reason": "thick node under the entry"}}})
check(st["candidates"].get("CCJ", {}).get("reason") == "thick node under the entry" and st["level_seen"]["CCJ"]["decision"] == "ARM",
      "a clear ARM still arms, with its reason")
st = scan({"decision": "ARM", "reason": "level holds"})
check("CCJ" in st["candidates"], "a top-level ARM still arms")
st = scan({"setups": {"CCJ": {"decision": "SKIP", "reason": "falling knife"}}})
check("CCJ" not in st["candidates"] and st["setup_log"][-1]["decision"] == "SKIP", "a clear SKIP still skips")

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
