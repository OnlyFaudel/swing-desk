# t61: a run whose mark lands just before a restart still counts on the agent clock. Dec 2: the Questioner ran at
# 8:06 PM, a code update restarted the bot before the clock's next look, the clock never saw the run and alerted
# "the 2-hourly question hasn't run for 166 minutes" at 8:48 PM.
import os, sys, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import agentclock as ac

E = next(e for e in ac.AGENTS["questioner"]["entries"] if e.get("prefix") == "questioner")
T = lambda h, m: dt.datetime(2026, 12, 2, h, m)

st = {"flags": {"questioner:2026-12-02:8": True, "events:2026-12-01": True}, "agent_clock": {}}
ac._SEEN.clear(); ac.scan(st, T(16, 30))                     # a start: nothing recorded, the counts kept
assert "questioner" not in st["agent_clock"]["flag_at"], st["agent_clock"]
assert st["agent_clock"]["flag_n"]["questioner"] == 1
st["flags"]["questioner:2026-12-02:9"] = True; ac.scan(st, T(18, 2))   # the 6 PM run, seen by a normal look
assert st["agent_clock"]["flag_at"]["questioner"] == "2026-12-02 18:02"

st["flags"]["questioner:2026-12-02:10"] = True                 # the 8:06 PM run ...
ac._SEEN.clear(); ac.scan(st, T(20, 8))                        # ... then a restart before the next look
assert st["agent_clock"]["flag_at"]["questioner"] == "2026-12-02 20:08", st["agent_clock"]["flag_at"]
assert ac._late(st, E, T(20, 53), None) is None, "the 8 PM run counts, so no missed-schedule alert at 8:53"

# without the run, the same look would have alerted (the alert itself still works)
st2 = {"flags": {"questioner:2026-12-02:9": True}, "agent_clock": {"since": "2026-12-02 07:00",
                                                                   "flag_at": {"questioner": "2026-12-02 18:02"}}}
assert "hasn't run" in (ac._late(st2, E, T(20, 53), None) or ""), ac._late(st2, E, T(20, 53), None)

# the first start with this code (no counts kept yet) records nothing, so no run is invented
st3 = {"flags": {"questioner:2026-12-02:10": True}, "agent_clock": {"flag_at": {"questioner": "2026-12-02 18:02"}}}
ac._SEEN.clear(); ac.scan(st3, T(20, 8))
assert st3["agent_clock"]["flag_at"]["questioner"] == "2026-12-02 18:02"
print("ALL OK")
