"""Faudel's post is only done once the team answered it (Dec 5 2026).

Dec 4, 2:38 AM: he pressed "Send everything to the team". The hand-off read the desk's playbooks, the event calendar had
been saving over desk memory's file since Dec 2 (fixed by the Improver that evening, t71), and the read raised
"string indices must be integers, not 'str'". The post had already been marked as read, so nobody ever answered it or
tried again, and the PM had lost its way to save a dated reminder on Dec 2.

1) One unreadable part never stops the hand-off: the week's digest still comes back.
2) A post that hits an error stays open: he is told at once, it is tried again after a short wait, and after three
   failures he gets a push and the Improver gets a request. A post that works on its second try is answered once.
3) A request he asks to run again (research/owner_replay.json) runs once, ever, with a line saying why.
4) "Send everything": the PM gets the whole week with the start of each story, saves dated reminders as his own, queues
   tests, and the answer goes to his phone at any hour.
5) The reminder list keeps his reminders and the nearest dates when it is full."""
import os, sys, json, tempfile, time, types, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import fakenet; fakenet.install()
sys.modules["trialbox"] = types.SimpleNamespace(add=lambda *a, **k: None)
import run, feed, events as E, failures, factcheck, inbox, collector, desk_memory

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


SEND = ("Send everything: here is the intel collector's last 7 days. Read all of it, tell me what matters for our stocks, save "
        "anything with a date as a reminder, and send anything worth testing to the Research Lab.")
d0 = tempfile.mkdtemp()
for k in ("OUT", "CARDS", "EXPECT", "GDPNOW_CACHE", "HISTORY", "VM_REQUESTS", "IMPROVER_REQ", "REQUESTS", "SEED", "DONE"):
    setattr(E, k, os.path.join(d0, k.lower() + ".json"))
factcheck.LOG = os.path.join(d0, "claim_checks.json")
for k in ("PATH", "OUT", "FILE"):
    if hasattr(failures, k):
        setattr(failures, k, os.path.join(d0, "failures.json"))
desk_memory.WA = os.path.join(d0, "watch.json")
today = dt.date.today()

# ---- 1) the Dec 4 error, in miniature: the playbooks can't be read, the digest still comes back
real_pb = desk_memory.all_playbooks


def broken(_):
    row = "calendar"  # (events() gave back the calendar's keys instead of event rows)
    return {"x": row["type"]}  # the same TypeError the calendar-in-the-wrong-file raised


try:
    broken(None)
    msg = ""
except TypeError as e:
    msg = str(e)
check(msg == "string indices must be integers, not 'str'", f"the test raises the Dec 4 error itself ({msg})")
desk_memory.all_playbooks = broken
try:
    dg = collector.digest(days=7, top=5, summaries=True)
    check(isinstance(dg.get("top_items"), list) and "unreadable (TypeError)" in json.dumps(dg["memory_playbooks_for_local_news"]),
          "the week's digest comes back with the playbooks marked unreadable instead of raising")
except Exception as e:
    check(False, f"the week's digest comes back when the playbooks can't be read ({type(e).__name__}: {e})")
desk_memory.all_playbooks = real_pb

# ---- 2) a post that hits an error stays open
st = {"flags": {}, "book": {"cash": 1000.0, "lots": {}}, "candidates": {}}
posts, pushes, logged, asked, calls = [], [], [], [], []
REAL = {"post": feed.post, "notify": run.notify, "log": failures.log, "ask": E.improver_request, "scan": run.owner_scan,
        "replays": run._owner_replays, "poll": inbox.poll}
feed.post = lambda who, text, *a, **k: posts.append((who, str(text)))
run.notify = lambda title, body, **k: pushes.append((title, body, k))
failures.log = lambda kind, *a, **k: logged.append((kind, k.get("key")))
E.improver_request = lambda what, why, ref="", **k: asked.append((what, ref))
run.CFG.setdefault("owner_posts", {})["enabled"] = True
box = [{"id": "A1", "time": 1, "text": SEND}]
inbox.poll = lambda since="24h": list(box)
run._owner_replays = lambda st=None, path=None, today=None: []
mode = {"fail": True}


def scan(st_, desk, ex, data, prices, today_, brk, text, again=False):
    calls.append((text[:15], again))
    if mode["fail"]:
        raise TypeError("string indices must be integers, not 'str'")


run.owner_scan = scan
go = lambda: run.handle_owner_posts(st, None, None, {}, {}, today, {})
go()
check(calls == [("Send everything", False)] and "A1" not in st["inbox_seen"] and st["owner_tries"]["A1"]["n"] == 1,
      "a post that hit an error is not marked as read")
check(any(w == "chief" and "hit an error on our side" in t and "try again" in t for w, t in posts) and not pushes,
      "he is told on the page at once that it failed and will be tried again")
check(logged and logged[0][0] == "owner_unanswered", "the failure is logged for the Improver's records")
check(run._owner_waiting(st, poll=lambda s: list(box)) is False, "a post that just failed waits before its next try (no cycle every minute)")
go()
check(len(calls) == 1, "no second try inside the wait")
st["owner_tries"]["A1"]["t"] -= run.OWNER_RETRY_S + 5
check(run._owner_waiting(st, poll=lambda s: list(box)) is True, "after the wait the post makes the next cycle run at once")
n_posts = len(posts)
go()
check(calls[-1] == ("Send everything", True) and st["owner_tries"]["A1"]["n"] == 2 and "A1" not in st["inbox_seen"],
      "the second try runs as a retry (his post isn't put on the page twice)")
check(not any("hit an error on our side" in t for _, t in posts[n_posts:]), "the 'hit an error' line is said once, not at every try")
st["owner_tries"]["A1"]["t"] -= run.OWNER_RETRY_S + 5
go()
check(len(calls) == 3 and "A1" in st["inbox_seen"] and "A1" not in st["owner_tries"], "after three failures the post is closed")
check(pushes and pushes[-1][0] == "Couldn't answer your post" and pushes[-1][2].get("direct") is True
      and "string indices" in pushes[-1][1], "he gets a push saying the team couldn't answer, and why")
check(asked and asked[-1][0].startswith("fix: Faudel's post got no answer") and "A1" in asked[-1][1],
      "and the Improver gets a request to fix it")
check(len([p for p in st["owner_posts"] if p["id"] == "A1"]) == 1, "three tries count as one post against the daily cap")

box.append({"id": "B2", "time": 2, "text": "hello team"})
calls.clear(); pushes.clear()
go()
check(calls == [("hello team", False)] and "B2" not in st["inbox_seen"], "a new post fails once")
mode["fail"] = False
st["owner_tries"]["B2"]["t"] -= run.OWNER_RETRY_S + 5
go()
check(calls[-1] == ("hello team", True) and "B2" in st["inbox_seen"] and not st["owner_tries"] and not pushes,
      "and is answered on the second try, with no failure push")
go()
check(len(calls) == 2, "an answered post is never run again")

# ---- 3) a request he asked to run again
run._owner_replays = REAL["replays"]
rp = os.path.join(run.ROOT, "research", "owner_replay.json")
os.makedirs(os.path.dirname(rp), exist_ok=True)
json.dump({"items": [{"id": "qNWdCK31iAo5", "added": str(today), "time": "2026-12-04 02:38", "text": SEND,
                      "note": "Running your Friday 2:38 AM request again: it hit an error and was never answered."},
                     {"id": "old1", "added": str(today - dt.timedelta(days=9)), "text": "an old one"}]}, open(rp, "w"))
box.clear(); calls.clear(); posts.clear()
check([m["id"] for m in run._owner_replays(st)] == ["replay:qNWdCK31iAo5"], "the replay file gives the request back; an entry older than a week is ignored")
check(run._owner_waiting(st, poll=lambda s: []) is True, "a waiting replay makes the next cycle run at once")
go()
check(calls == [("Send everything", False)] and posts and posts[0] == ("chief", "Running your Friday 2:38 AM request again: it hit an error and was never answered."),
      "the replay runs like a post of his, after a line saying why it runs again")
st["inbox_seen"].clear()  # (the seen list only keeps the last 300 posts)
go(); go()
check(len(calls) == 1 and st["owner_replayed"] == ["replay:qNWdCK31iAo5"] and run._owner_replays(st) == []
      and run._owner_waiting(st, poll=lambda s: []) is False, "a replay runs once, ever")
os.remove(rp)

# ---- 4) "Send everything": the whole week, his reminders, the tests
feed.post, failures.log, E.improver_request, run.owner_scan, inbox.poll = REAL["post"], REAL["log"], REAL["ask"], REAL["scan"], REAL["poll"]
pushes = []
st = run.load_state()
run.T[:] = st.get("active") or run.CFG["tickers"]
desk = run.Desk(run.CFG, st)
ex = run.Exec(st, run.brk.make(run.CFG, st))
seen = {}
soon, later = today + dt.timedelta(days=5), today + dt.timedelta(days=40)
ANSWER = {"say": "Three things matter this week: UEC reports, the Fed meets, PJM's auction closes.", "post": "The week: UEC, the Fed, PJM",
          "actions": [{"type": "remind", "date": str(soon), "ticker": "UEC", "text": "UEC reports fiscal Q1 before the open; the call is at 11 AM"},
                      {"type": "remind", "date": str(later), "ticker": "", "text": "PJM posts its capacity auction results"},
                      {"type": "remind", "date": "sometime", "text": "no date, not a reminder"},
                      {"type": "remind", "date": str(today - dt.timedelta(days=2)), "text": "already past"},
                      {"type": "test", "text": "Test whether the miners rise the week before PJM posts auction results, 2016-2026 official prices"}]}


def fake_ask(role, tier, prompt, ctx, **k):
    seen[role] = (prompt, ctx, tier, k)
    return ANSWER if role == "pm" else {"quiet": True}


desk.cfg["agents_enabled"] = True
desk.ask = fake_ask
run.notify = lambda title, body, **k: pushes.append((title, body, k))
q0 = len(st.get("research_queue") or [])
feed.THREADS.clear()
run.owner_scan(st, desk, ex, {}, st.get("last_prices") or {}, today, {}, SEND)
msgs = [m for t in feed.THREADS for m in t["msgs"]]
p, ctx, tier, kw = seen["pm"]
check("THIS POST HANDS YOU THE COLLECTOR'S WHOLE WEEK" in p and "remind" in p and tier == "smart" and kw.get("max_tokens", 0) >= 3000,
      "the PM is told to read the whole week and save reminders, on the stronger model with room to answer")
check(isinstance(ctx.get("local_intel"), dict) and "top_items" in ctx["local_intel"] and ctx.get("today") == str(today),
      "the PM gets the week's digest and today's date")
check("Never 'watch'" in p and "watch (focus" not in p, "a reminder needs a date: 'watch' still isn't an action")
w = json.load(open(desk_memory.WA))
mine = [x for x in w if x.get("owner")]
check(sorted(x["date"] for x in mine) == [str(soon), str(later)] and all(x["by"] == "pm" and not x["surfaced"] for x in mine),
      f"the two dated items are saved as his reminders; the undated and the past one are not ({[x['date'] for x in w]})")
done = [m["text"] for m in msgs if m["who"] == "exec" and m["text"].startswith("Done:")]
check(done and "saved 2 dated reminders" in done[-1] and "queued a test with the research team" in done[-1],
      f"the answer ends with what was saved and queued ({done[-1][:150] if done else ''})")
check(len(st.get("research_queue") or []) == q0 + 1 and st["research_queue"][-1]["from"] == "owner", "the testable claim is in the Research Lab's queue as his")
check(pushes and pushes[-1][0] == "Team answered your post" and pushes[-1][2].get("direct") is True,
      "the answer goes to his phone as a direct reply (it isn't held at night)")
hit = desk_memory.watch_mark(soon)
check([x["what"][:11] for x in hit if x.get("owner")] == ["UEC reports"], "on its date the reminder comes back marked as his")

# ---- 5) a full list keeps his reminders and the nearest dates
rows = [{"date": str(today - dt.timedelta(days=3)), "ticker": "", "what": f"old note {i}", "by": "scout", "written": "x", "surfaced": True} for i in range(5)]
rows += [{"date": str(today + dt.timedelta(days=1 + i // 20)), "ticker": "", "what": f"zq{i} event number {i}", "by": "scout", "written": "x", "surfaced": False}
         for i in range(desk_memory.WATCH_CAP - 5)]
json.dump(rows, open(desk_memory.WA, "w"))
desk_memory.watch_add([{"date": str(today + dt.timedelta(days=400)), "ticker": "", "what": "his far-off reminder"}], "pm", owner=True)
desk_memory.watch_add([{"date": str(today + dt.timedelta(days=1)), "ticker": "", "what": f"xk{i} aa{i} bb{i}"} for i in range(8)], "scout")
w = json.load(open(desk_memory.WA))
check(len(w) == desk_memory.WATCH_CAP and any(x.get("owner") and x["what"] == "his far-off reminder" for x in w),
      "a full list stays at its cap and never drops a reminder of his")
check(not any(x["what"].startswith("old note") for x in w) and sum(1 for x in w if x["what"].startswith("xk")) == 8
      and min(x["date"] for x in w) == str(today + dt.timedelta(days=1)),
      "what was already shown goes first, then the furthest dates: tomorrow's reminders all stay")

print("t78 OK" if ok else "t78 FAILED")
sys.exit(0 if ok else 1)
