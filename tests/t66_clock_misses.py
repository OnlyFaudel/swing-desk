# t66: the Misses Review's run counts on the agent clock. Dec 3: the review ran and posted at 4:30 PM, and at 5:30 PM the
# clock alerted "Misses Review missed the 4:30 PM misses review". The clock looked for today's date under
# misses_view["day"]; misses.py writes its done mark to st["misses"]["day"] and the card's date to misses_view["date"],
# so the mark was never seen and the alert would have gone out every trading day.
import os, sys, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import agentclock as ac

E = next(e for e in ac.AGENTS["misses"]["entries"] if e.get("key") == "@misses")
T = lambda h, m: dt.datetime(2026, 12, 3, h, m)
clock = lambda: {"since": "2026-12-02 17:45", "flag_at": {}}

# the state exactly as misses.tick leaves it after a run (Dec 3's real keys)
ran = {"flags": {}, "agent_clock": clock(),
       "misses": {"tries_day": "2026-12-03", "tries": 1, "day": "2026-12-03"},
       "misses_view": {"date": "2026-12-03", "note": "Three misses and one green"}}
assert ac._late(ran, E, T(17, 31), None) is None, ac._late(ran, E, T(17, 31), None)
ac._SEEN.clear(); ac.scan(ran, T(16, 29)); ac.scan(ran, T(16, 31))
assert ran["agent_clock"]["flag_at"].get("misses") == "2026-12-03 16:31", ran["agent_clock"]["flag_at"]
assert ac.view(ran, T(17, 31), None, posts={})["misses"]["late"] is None

# the card's date alone (the done mark lost) is enough too
card = {"flags": {}, "agent_clock": clock(), "misses_view": {"date": "2026-12-03"}}
assert ac._late(card, E, T(17, 31), None) is None

# a review that really didn't run still alerts: tried but no prices (no done mark), or yesterday's card only
tried = {"flags": {}, "agent_clock": clock(), "misses": {"tries_day": "2026-12-03", "tries": 2, "day": "2026-12-02"},
         "misses_view": {"date": "2026-12-02"}}
assert "missed the 4:30 PM misses review" in (ac._late(tried, E, T(17, 31), None) or ""), ac._late(tried, E, T(17, 31), None)
assert ac._late(tried, E, T(17, 29), None) is None, "not late before 5:30 PM"
assert "missed" in (ac._late({"flags": {}, "agent_clock": clock()}, E, T(17, 31), None) or "")
print("ALL OK")
