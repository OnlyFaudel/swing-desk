"""When a phone push goes out, and how loud (pushpolicy.py; Faudel, Dec 5 2026: "keep high priority for things I need to
act on"; a 5:44 AM licensing-news push was "another night-time push").

1) High priority only with act=True; everything else is sent at "default" whatever the caller asked for.
2) Night (11 PM to 8 AM New York): only what he must act on, and the answer to a post he just sent, reaches the phone.
   The rest is kept and goes out as ONE push when the night ends.
3) run.notify follows both, and no call in the code asks for high priority without saying he has to act.
4) The once-a-day alerts he must act on (a refused key, a blocked save...) are high; the rest aren't.
5) The VM's data-out alert: only past $1 a month of extra cost, once a month.
6) The "Key tests" post: once a day, and again only when a key is refused or a refused key works again."""
import ast, os, sys, json, tempfile, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import pushpolicy as P, egress, keycheck

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


# ---- 1) priority
check(P.level("high") == "default" and P.level("urgent") == "default" and P.level(None) == "default" and P.level("low") == "low",
      "without act, 'high' and 'urgent' go out at default priority")
check(P.level("high", act=True) == "high" and P.level("default", act=True) == "high" and P.level("urgent", act=True) == "urgent",
      "with act, the push is high (urgent stays urgent)")

# ---- 2) the night
at = lambda h, m=0, d=5: dt.datetime(2026, 12, d, h, m)
check(P.quiet(at(23)) and P.quiet(at(2, 38)) and P.quiet(at(5, 44)) and P.quiet(at(7, 59)), "11 PM, 2:38 AM, 5:44 AM and 7:59 AM are night")
check(not P.quiet(at(8)) and not P.quiet(at(8, 25)) and not P.quiet(at(22, 59)), "8:00 AM, 8:25 AM and 10:59 PM are not")
check(not P.quiet(at(3), {"quiet_hours": False}) and P.quiet(at(21, 30), {"quiet_from": "21:00", "quiet_to": "07:00"})
      and not P.quiet(at(7, 30), {"quiet_from": "21:00", "quiet_to": "07:00"}), "the hours come from config.json and can be switched off")
cfg = json.load(open("config.json"))["notify"]
check(cfg.get("quiet_from") == "23:00" and cfg.get("quiet_to") == "08:00" and cfg.get("quiet_hours") is True, "config.json: 11 PM to 8 AM")
held = os.path.join(tempfile.mkdtemp(), "push_held.json")
P.hold("NRC LICENSING NEWS", "NRC issues license for GLE's laser enrichment facility in Kentucky", at(5, 44), held)
P.hold("Swing Desk online", "Always-on mode started", at(1, 5), held)
P.hold("Swing Desk online", "Always-on mode started", at(3, 5), held)
sent = []
check(P.flush(at(7, 30), None, lambda t, b: sent.append((t, b)), held) is None and not sent and len(json.load(open(held))) == 3,
      "nothing goes out while it is still night")
got = P.flush(at(8, 1), None, lambda t, b: sent.append((t, b)), held)
check(got and len(sent) == 1 and sent[0][0] == "Overnight: 3 updates", f"at 8 AM everything kept goes out as one push ({sent[0][0] if sent else None})")
body = sent[0][1] if sent else ""
check("5:44 AM NRC LICENSING NEWS: NRC issues license" in body and "1:05 AM Swing Desk online (x2)" in body and body.count("Swing Desk online") == 1,
      "one line per alert with its time; the same alert twice is one line with a count")
check(json.load(open(held)) == [] and P.flush(at(8, 2), None, lambda t, b: sent.append((t, b)), held) is None and len(sent) == 1,
      "and it is sent once")

P.hold("Your reminders for today", "- " + "A long reminder about what happens today and why it matters to us. " * 6 + "\n- The second reminder, in full.", at(7, 0, 7), held, solo=True)
P.hold("Open watch UEC", "gap up", at(7, 30, 7), held)
sent.clear()
P.flush(at(8, 0, 7), None, lambda t, b: sent.append((t, b)), held)
check([t for t, _ in sent] == ["Overnight: 1 update", "Your reminders for today"] and sent[1][1].endswith("- The second reminder, in full.") and len(sent[1][1]) > 400,
      "his own reminders, kept from 7 AM, go out at 8 AM as their own push, whole, after the morning push")
P.hold("Your reminders for today", "- Fed decision at 2:00 PM", at(7, 0, 9), held, solo=True)
sent.clear()
P.flush(at(8, 0, 9), None, lambda t, b: sent.append((t, b)), held)
check(sent == [("Your reminders for today", "- Fed decision at 2:00 PM")], "with nothing else kept, the reminders are the only push")

# ---- 3) run.notify
import run, feed, market
feed.post = lambda *a, **k: None
feed.say = lambda *a, **k: None
out = []
run._push = lambda title, body, tags="x", priority="default": out.append((title, priority)) or True
run.MOCK = False
run.ntfy_topic = lambda: "topic"
P.HELD = os.path.join(tempfile.mkdtemp(), "push_held.json")
clock = {"now": at(5, 44)}
market.now_et = lambda: clock["now"]
run.notify("NRC LICENSING NEWS", "an old licence", tags="scroll", priority="high", who="engineer")
run.notify("BOUGHT CCJ at support", "1 sh", tags="moneybag")
check(out == [] and len(json.load(open(P.HELD))) == 2, "5:44 AM: a news alert and a fill are kept for the morning, not pushed")
run.notify("EXIT FAILED CCJ", "stop: broker error", tags="rotating_light", priority="high", act=True)
run.notify("KILL SWITCH", "Account is down 20%", tags="rotating_light", priority="urgent", act=True)
run.notify("Team answered your post", "the week: UEC, the Fed, PJM", tags="speech_balloon", who="pm", direct=True)
check(out == [("EXIT FAILED CCJ", "high"), ("KILL SWITCH", "urgent"), ("Team answered your post", "default")],
      f"at night a failed exit and the kill switch go out loud, and his answer goes out at normal priority ({out})")
out.clear()
clock["now"] = at(10, 15)
run.notify("POWER DEAL NEWS", "a new deal", tags="handshake", priority="high", who="engineer")
run.notify("Promotion gate PASSED", "paper record passed", tags="trophy", priority="high", act=True)
check(out == [("POWER DEAL NEWS", "default"), ("Promotion gate PASSED", "high")], f"by day: news at default, his decision at high ({out})")
out.clear()
st = {"flags": {}}
for key in ("keytest:TIINGO_API_KEY:HTTP 401", "eia_key", "eia_limit", "secrets_block:10:EIA_API_KEY", "price_block:2026-12-05:x", "git_push",
            "cycle_error", "disk:2026-12-05", "sync_blocked"):
    run.notify_once(st, key, "t " + key, "b")
check(len(out) == 9 and all(p == "high" for _, p in out), f"a refused key, a blocked or failing save, a crashing cycle, a full disk: high ({[p for _, p in out]})")
out.clear()
for key in ("egress", "keytest_down:ERCOT_USERNAME", "eia_down", "hunt_quiet:2026-12-05", "restart_wait", "agent_error", "page:x", "gate_block",
            "websearch:2026-12-05", "daily_limit:x", "tiingo:limit"):
    run.notify_once(st, key, "t " + key, "b")
check(len(out) == 11 and all(p == "default" for _, p in out), "a service that doesn't answer, paused research, a waiting restart: normal priority")
out.clear()
run.notify_once(st, "eia_key", "again", "b")
check(out == [], "once a day per alert, as before")
clock["now"] = at(8, 3, 6)
sent2 = run.push_flush(clock["now"])
check(sent2 and out == [("Overnight: 2 updates", "default")], f"the main loop's morning push ({out})")
out.clear()
clock["now"] = at(7, 0, 7)
run.notify("Your reminders for today", "- UEC fiscal Q1 results before the open\n- CPI 8:30 AM ET", tags="calendar", who="chief", solo=True)
check(out == [] and json.load(open(P.HELD))[0].get("solo") is True, "at 7 AM his reminders wait")
clock["now"] = at(8, 0, 7)
run.push_flush(clock["now"])
check(out == [("Your reminders for today", "default")], f"and reach his phone at 8 AM as their own push ({out})")
out.clear()
clock["now"] = at(9, 0, 7)
run.notify("Your reminders for today", "- x", tags="calendar", who="chief", solo=True)
check(out == [("Your reminders for today", "default")], "after 8 AM they go out at once")

bad = []
tree = ast.parse(open("run.py").read())
n_act = 0
for node in ast.walk(tree):
    if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "notify":
        kw = {k.arg: k.value for k in node.keywords}
        loud = any(isinstance(c, ast.Constant) and c.value in ("high", "urgent", "max") for c in ast.walk(kw["priority"])) if "priority" in kw else False
        act = isinstance(kw.get("act"), ast.Constant) and kw["act"].value is True
        n_act += act
        if loud and not act:
            bad.append(node.lineno)
check(not bad and n_act >= 6, f"no notify() in run.py asks for high priority without act=True (lines {bad}; {n_act} act calls)")
src = open("run.py").read()
check('who="pm", direct=True)' in src and 'who="chief", direct=True)' in src, "the answer to his post, and the 'couldn't answer' notice, are direct")
check('notify("Your reminders for today"' in src and 'who="chief", solo=True)' in src, "the morning's reminders he asked for are sent as their own push")
check("push_flush(now)" in src[src.index("def main("):], "the main loop sends the morning push")

# ---- 5) the VM's data out
check(egress.extra_cost(2500) == 0.18 and egress.extra_cost(900) == 0 and egress.extra_cost(1000) == 0,
      "2.5 GB a month is 18 cents past the free tier; under 1 GB is nothing")
e = {"projected_month_mb": 2500, "split_pct": {"github": 60, "ai": 30, "other": 10}}
check(egress.alert(e, "2026-12", 10) is None and "alerted_month" not in e, "18 cents a month: no alert")
check(egress.alert({"projected_month_mb": 9300}, "2026-12", 10) is None, "$1.00 a month exactly: still no alert")
e = {"projected_month_mb": 12000, "split_pct": {"github": 60, "ai": 30, "other": 10}}
check(egress.alert(dict(e), "2026-12", 2) is None, "not on two days of data")
a = egress.alert(e, "2026-12", 10)
check(a and a[0] == "VM data out: about $1.32 extra this month" and "12.0 GB" in a[1] and "github 60%" in a[1] and "once a month" in a[1],
      f"past $1 a month: one alert with the cost and the biggest senders ({a[0] if a else None})")
check(egress.alert(e, "2026-12", 11) is None and egress.alert(e, "2026-12", 25) is None, "once a month at most")
check(egress.alert(e, "2027-01", 5) is not None, "a new month can alert again")
check("egress.alert(e, month, tracked_days)" in src and "heading past the free 1 GB" not in src, "run.py uses the cost rule (the old 'past 1 GB' alert is gone)")

# ---- 6) the "Key tests" post
posts, alerts = [], []
res = {"now": {}}
keycheck.run_all = lambda st: {k: dict(v) for k, v in res["now"].items()}
okr = lambda: {"ok": True, "asked": "x", "status": 200, "items": 1, "why": ""}
down = lambda: {"ok": False, "asked": "x", "status": None, "items": None, "why": "timed out"}
refused = lambda: {"ok": False, "asked": "x", "status": 401, "items": None, "why": "HTTP 401 refused"}
st = {"flags": {}, "online_at": 100}
tick = lambda day, hour, **k: keycheck.tick(st, dt.datetime(2026, 12, day, hour, 0), posts.append, lambda *a: alerts.append(a), **k)
res["now"] = {"YOUTUBE_API_KEY": okr(), "COURTLISTENER_TOKEN": down(), "TIINGO_API_KEY": okr()}
tick(5, 9)
check(len(posts) == 1 and "CourtListener didn't answer" in posts[0], "the first run of the day posts the results")
for h in (10, 11, 12, 13):
    st["key_tests"]["t"] -= keycheck.RETRY_S + 5  # the hourly retry of the test that got no answer
    check(tick(5, h) is not None, f"{h}:00 the retry runs") if h == 10 else tick(5, h)
check(len(posts) == 1 and not alerts, "hourly retries of a service that doesn't answer post nothing more")
st["online_at"] = 200  # a restart the same day
tick(5, 14)
check(len(posts) == 1, "a restart the same day doesn't post the list again")
res["now"]["TIINGO_API_KEY"] = refused()
st["key_tests"]["t"] -= keycheck.RETRY_S + 5
tick(5, 15)
check(len(posts) == 2 and "Tiingo FAILED" in posts[1] and any(a[0].startswith("keytest:TIINGO_API_KEY") for a in alerts),
      "a refused key posts at once and alerts")
st["key_tests"]["t"] -= keycheck.RETRY_S + 5
tick(5, 16)
check(len(posts) == 2, "the same refused key an hour later: no new post")
res["now"]["TIINGO_API_KEY"] = okr()
st["key_tests"]["t"] -= keycheck.RETRY_S + 5
tick(5, 17)
check(len(posts) == 3 and "Tiingo works" in posts[2], "the key works again: one post saying so")
st["online_at"] = 300
tick(6, 9)
check(len(posts) == 4, "the next day: one post")

print("t79 OK" if ok else "t79 FAILED")
sys.exit(0 if ok else 1)
