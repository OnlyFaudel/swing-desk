"""Change log (changelog.py): researchers' inbox + the bot's own entries merged once each, the 9 PM post (counts first, then
what shipped, passed, failed), a 'shipped' entry when the bot starts on new code (code commits only), and the weekly
table for the Saturday report."""
import os, sys, json, subprocess, tempfile, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import changelog as C
import bootguard as B

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


d0 = tempfile.mkdtemp()
C.INBOX, C.OWN = os.path.join(d0, "inbox.json"), os.path.join(d0, "memory", "changelog.json")
items = [
    {"id": "imp-1", "at": "2026-12-02 19:10", "by": "Improver", "kind": "tried", "what": "Exit after 2 closes below the 10-day line",
     "why": "t=1.4 vs bar 2.61 (31 trials)", "family": "rebound_exits"},
    {"id": "imp-2", "at": "2026-12-02 19:40", "by": "Improver", "kind": "passed", "what": "Skip setups on FOMC days",
     "why": "t=2.9 vs bar 2.7, both halves", "family": "calendar_filters"},
    {"id": "imp-3", "at": "2026-12-02 20:05", "by": "Improver", "kind": "shipped", "what": "Licence news marks milestones done",
     "commit": "5804a3fc"},
    {"id": "imp-4", "at": "2026-12-02 20:06", "by": "Improver", "kind": "failed", "what": "Options-wall entries", "why": "t=0.3"},
    {"id": "imp-4", "at": "2026-12-02 20:06", "by": "Improver", "kind": "failed", "what": "Options-wall entries (duplicate id)"},
    {"id": "old", "at": "2026-11-20 10:00", "by": "Improver", "kind": "shipped", "what": "an old change"},
]
json.dump({"about": C.ABOUT, "items": items}, open(C.INBOX, "w"))
C.add({"kind": "rolled_back", "what": "code abc12345 rolled back to def67890", "why": "it exited at start 3 times in 2 minutes"})
own = json.load(open(C.OWN))["entries"]
own[-1]["at"] = "2026-12-02 18:30"
json.dump({"entries": own}, open(C.OWN, "w"))

ents = C.entries("2026-12-01 21:00", "2026-12-02 21:05")
check([e["id"] for e in ents if e.get("id")].count("imp-4") == 1 and len(ents) == 5, f"merged once each by id, the old one left out ({len(ents)})")
posts = []
st = {"flags": {}}
check(C.daily(st, dt.datetime(2026, 12, 2, 20, 55), posts.append) is None and not posts, "not before 9 PM")
st["changelog_posted_to"] = "2026-12-01 21:00"
txt = C.daily(st, dt.datetime(2026, 12, 2, 21, 2), posts.append)
print(txt)
check(txt.startswith("Changelog Wed Dec 2: tried 1, passed 1, shipped 1, failed 1, rolled back 1."), "counts first")
check(txt.index("Shipped:") < txt.index("Rolled back:") < txt.index("Passed") < txt.index("Failed:") < txt.index("Tried:"), "shipped and rollbacks lead")
check("t=2.9 vs bar 2.7" in txt and "[Improver]" in txt and "Options-wall entries:" in txt, "each line says the test result and who")
check(C.daily(st, dt.datetime(2026, 12, 2, 22, 0), posts.append) is None and len(posts) == 1, "once a day")
txt2 = C.daily(st, dt.datetime(2026, 12, 3, 21, 1), posts.append)
check(txt2 and "nothing tried, shipped or failed today" in txt2, "a quiet day still gets its line: " + txt2[:80])
check(st["changelog_view"]["counts"]["tried"] == 0 and st["changelog_posted_to"] == "2026-12-03 21:01", "the page view and the cursor update")

# weekly table
w = C.weeks(dt.datetime(2026, 12, 5, 9, 0), 3)
check(w[0]["week"] == "2026-11-30" and w[0]["shipped"] == 1 and w[0]["rolled_back"] == 1 and w[1]["week"] == "2026-11-23",
      f"weeks start Monday; this week's counts {w[0]}")
check(w[2]["shipped"] == 1 and w[2]["shipped_what"] == ["an old change"], "older weeks keep their own entries")
import scoreboard
ln = scoreboard.lines_improvements(dt.datetime(2026, 12, 5, 9, 0))
check(ln[0].startswith("Week of:") and any("2026-11-30: 1 / 1 / 1 / 1 / 1" in x for x in ln), "the Saturday report's table: " + " | ".join(ln[:2]))

# a new code version at start: one 'shipped' line naming the code commits, not the bot's saves
repo = os.path.join(d0, "repo")
os.makedirs(repo)
def sh(*a):
    return subprocess.run(a, cwd=repo, capture_output=True, text=True, check=True).stdout.strip()
sh("git", "init", "-q", "-b", "main")
sh("git", "config", "user.name", "t"); sh("git", "config", "user.email", "t@example.com")
open(os.path.join(repo, "run.py"), "w").write("v=1\n"); sh("git", "add", "-A"); sh("git", "commit", "-q", "-m", "v1")
B.ROOT = C.ROOT = repo
fp1, c1 = B.fingerprint()
st2 = {"flags": {}}
check(C.note_version(st2, fp1, c1) is None and st2["code_version"]["fp"] == fp1, "first start: remembered, nothing to compare")
open(os.path.join(repo, "state.json"), "w").write("{}"); sh("git", "add", "-A"); sh("git", "commit", "-q", "-m", "desk 2026-12-02 18:00")
open(os.path.join(repo, "run.py"), "w").write("v=2\n"); sh("git", "add", "-A"); sh("git", "commit", "-q", "-m", "Exit rule: sell after 2 weak closes")
os.makedirs(os.path.join(repo, "research"), exist_ok=True)
open(os.path.join(repo, "research", "x.py"), "w").write("x=1\n"); sh("git", "add", "-A"); sh("git", "commit", "-q", "-m", "research script")
fp2, c2 = B.fingerprint()
e = C.note_version(st2, fp2, c2)
check(e and e["kind"] == "shipped" and "Exit rule" in e["why"] and "desk 2026" not in e["why"] and "research script" not in e["why"],
      f"new code: shipped, naming the code commit only ({e and e['why']})")
check(C.note_version(st2, fp2, c2) is None, "same version again: nothing")
print("t44 OK" if ok else "t44 FAILED")
sys.exit(0 if ok else 1)
