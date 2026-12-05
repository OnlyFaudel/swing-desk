"""The desk's long-term memory and the event calendar keep separate files (Improver, Dec 4 2026).

Dec 2, 8:15 PM: the new event calendar (events.py) saved memory/events.json, the file desk_memory kept its list of 2,170
past events in. From then on desk_memory.events() returned the calendar (a dict). The evening memory job stopped at its
first line, and the Level Analyst's call crashed while its context was built, so every Patient Level setup was armed
without it (Dec 3-4: 63 setups armed as "rules (agents off)", 3 filled, 3 stopped out). The list has its own file now,
events() always returns a list, and the first read restores the last list the bot saved."""
import os, sys, json, tempfile
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import desk_memory, events

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


check(os.path.abspath(desk_memory.EV) != os.path.abspath(events.OUT), "desk memory and the event calendar save to different files")
seed = getattr(desk_memory, "SEED", "")
real = json.load(open(seed)) if os.path.exists(seed) else []
check(len(real) >= 2000 and any(e.get("source") == "SEC (backfill)" for e in real),
      f"the saved copy of the last list is in the repo ({len(real):,} events, SEC backfill included)")
check(all(e.get("price") is None for e in real), "no raw prices in the saved copy")

d = tempfile.mkdtemp()
calendar = {"built": "2026-12-03", "events": [{"kind": "cpi", "when": "2026-12-10T08:30"}], "health": {"BEA (GDP, PCE)": {"ok": True, "n": 70}}}
desk_memory.DIR = d
desk_memory.OLD = os.path.join(d, "events.json")
desk_memory.EV = os.path.join(d, "desk_events.json")
desk_memory.WA = os.path.join(d, "watch.json")
desk_memory.SEED = os.path.join(d, "none.json")
json.dump(calendar, open(desk_memory.OLD, "w"))

# 1. the calendar in the old file, no saved copy: an empty list, never the calendar
ev = desk_memory.events()
check(ev == [], "the calendar's file is never read as the desk's memory")
try:
    pb = desk_memory.all_playbooks(None)
    sim = desk_memory.similar("Cameco signs uranium supply contract", "CCJ")
    check(pb == {} and sim == [], "playbooks and similar events answer (empty) instead of crashing")
except Exception as e:
    check(False, f"playbooks and similar events answer instead of crashing ({type(e).__name__}: {e})")
try:  # the line the Level Analyst's context is built with (run.py)
    [e for e in desk_memory.events() if e["ticker"] == "CCJ" and e["date"] >= "2026-11-01"]
    any(e.get("source") == "SEC (backfill)" for e in desk_memory.events())  # the evening memory job's first line
    check(True, "the Level Analyst's context line and the evening job's first line run")
except Exception as e:
    check(False, f"the Level Analyst's context line and the evening job's first line run ({type(e).__name__}: {e})")

# 2. the saved copy brings the list back on the first read, once
rows = [{"ticker": "CCJ", "date": "2026-11-20", "title": "Cameco share sale", "type": "offering_dilution", "source": "SEC (backfill)",
         "r0": -5.6, "r1": 6.1, "r5": 13.3, "r20": 4.0, "r60": None, "x5": 0.7, "x20": 1.0},
        {"ticker": "UEC", "date": "2026-11-24", "title": "UEC share sale", "type": "offering_dilution", "source": "SEC (backfill)",
         "r0": -3.0, "r1": 1.0, "r5": 2.0, "r20": 5.0, "r60": None, "x5": 0.1, "x20": 0.5},
        {"ticker": "LEU", "date": "2026-11-25", "title": "Centrus share sale", "type": "offering_dilution", "source": "Google News",
         "r0": -4.0, "r1": 2.0, "r5": 3.0, "r20": 6.0, "r60": None, "x5": 0.2, "x20": 0.6}]
desk_memory.SEED = os.path.join(d, "seed.json")
json.dump(rows, open(desk_memory.SEED, "w"))
ev = desk_memory.events()
check(len(ev) == 3 and os.path.exists(desk_memory.EV), "the first read restores the list from the saved copy into its own file")
check(desk_memory.playbook("offering_dilution").get("n") == 3, "the playbook reads the restored events")
desk_memory.add_event("CCJ", "Cameco signs supply contract with a Polish utility", "contract_deal", date="2026-12-04", source="test")
check(len(json.load(open(desk_memory.EV))) == 4, "a new event is added to the desk's own file")
check(json.load(open(desk_memory.OLD)) == calendar, "the calendar's file is left as it was")
os.remove(desk_memory.SEED)
check(len(desk_memory.events()) == 4, "later reads come from the desk's own file (the saved copy is only for the first)")

# 3. a list still in the old file (a copy the calendar never ran on) moves over as it is
d2 = tempfile.mkdtemp()
desk_memory.DIR, desk_memory.OLD, desk_memory.EV = d2, os.path.join(d2, "events.json"), os.path.join(d2, "desk_events.json")
json.dump(rows[:2], open(desk_memory.OLD, "w"))
check(len(desk_memory.events()) == 2 and len(json.load(open(desk_memory.EV))) == 2, "a list still in the old file moves to the new one")

# 4. a broken own file reads as empty and is not overwritten by the saved copy
open(desk_memory.EV, "w").write("{not json")
check(desk_memory.events() == [], "an unreadable file reads as empty")

# 5. optspec reads the desk's file by its new name
import optspec, inspect
src = inspect.getsource(optspec.history_moves)
check('"desk_events.json"' in src and '("events.json"' not in src, "optspec reads the desk's events under the new name")

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
