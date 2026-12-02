"""Conditions like now (moment.py) and the evening pre-open post (preopen.py): a setup presses one tier only once its
deep-drawdown bets are proven better than its other bets (t over the bar, 8+ bets, 2+ years), backs off when its live
bets in these conditions lose, and nothing changes outside a deep drawdown. The post: conditions, press/back off, sizes,
what's next; evenings before a trading day only, once."""
import os, sys, json, tempfile, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import moment, sizing, account, preopen

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


d0 = tempfile.mkdtemp()
moment.CACHE = os.path.join(d0, "series.json")
today = dt.date(2026, 12, 2)
# miners deep (-55%) in 2020 and 2022 and from Nov 2026; normal otherwise (a week counts by the close before its Monday)
s = {}
d = dt.date(2016, 1, 4)
while d <= today:
    if d.weekday() < 5:
        deep_ = (dt.date(2020, 3, 1) <= d <= dt.date(2020, 6, 30)) or (dt.date(2022, 6, 1) <= d <= dt.date(2022, 9, 30)) or d >= dt.date(2026, 11, 1)
        s[str(d)] = (-0.55 if deep_ else -0.10, 0.2)
    d += dt.timedelta(days=1)
moment._C.update(day=str(today), s=s, days=sorted(s))
moment.series = lambda today=None, rebuild=False: s
sizing.bar = lambda fam: 2.0


def wk(d):
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


hist = []
for i in range(80):  # normal weeks: small mixed bets
    day = dt.date(2017, 1, 2) + dt.timedelta(weeks=i)
    hist.append({"week": wk(day), "closed": str(day + dt.timedelta(days=4)), "ret": 0.01 if i % 2 else -0.008})
for day in [dt.date(2020, 3, 2) + dt.timedelta(weeks=i) for i in range(6)] + [dt.date(2022, 6, 6) + dt.timedelta(weeks=i) for i in range(6)]:
    hist.append({"week": wk(day), "closed": str(day + dt.timedelta(days=4)), "ret": 0.06 + 0.01 * (day.day % 3)})
sizing.history = lambda: {"sharp_drop": hist, "panic_rebound": hist[:80]}

st = {"book": account.new_book(1000.0), "flags": {}}
adj, why = moment.adjust(st, "sharp_drop", today)
ev = st["moment"]["setups"]["sharp_drop"]["evidence"]
check(adj == 1 and why.startswith("press") and ev["n_deep"] == 11 and ev["years"] == ["2020", "2022"], f"proven in deep drawdowns: press ({why})")
adj2, why2 = moment.adjust(st, "panic_rebound", today)
check(adj2 == 0 and "normal" in why2, "no deep-drawdown record: normal sizes")
tr, info = sizing.tier(st, "sharp_drop", today, None)
check(info["moment"] == 1 and info["tier"] == min(3, sizing.TIERS.index(info["earned_tier"]) + 1), f"earned tier {info['earned_tier']} -> {info['tier_name']} while deep")
# outside a deep drawdown: nothing changes
st2 = {"book": account.new_book(1000.0), "flags": {}}
adj, why = moment.adjust(st2, "sharp_drop", dt.date(2026, 6, 3))
check(adj == 0 and "not in a deep" in why, "outside the condition nothing changes")
# back off: the last 6 live bets in deep conditions lose
st3 = {"book": account.new_book(1000.0), "flags": {}}
tr_ = []
for i in range(6):
    e = dt.date(2026, 12, 1) + dt.timedelta(weeks=i)
    tr_.append({"ticker": "UEC", "setup": "sharp_drop", "entry_time": f"{e} 10:00", "exit_time": f"{e + dt.timedelta(days=2)} 15:50",
                "dollars": 100, "pnl": -4, "realistic_pnl": -4.2})
st3["book"]["trades"] = tr_
later = dt.date(2027, 1, 20)
s2 = dict(s)
dd_ = later - dt.timedelta(days=60)
while dd_ <= later:
    if dd_.weekday() < 5:
        s2[str(dd_)] = (-0.5, 0.1)
    dd_ += dt.timedelta(days=1)
moment._C.update(day=str(later), s=s2, days=sorted(s2))
moment.series = lambda today=None, rebuild=False: s2
adj, why = moment.adjust(st3, "sharp_drop", later)
check(adj == -1 and why.startswith("back off") and "-4.2%" in why, f"losing live bets in deep conditions: back off ({why})")

# the post
mv = {"deep": True, "miners_vs_2y_high_pct": -59.5, "miners_off_60d_low_pct": 21.0, "term": {"month": "2026-10", "usd": 98.0, "record": True},
      "setups": {"sharp_drop": {"action": "normal", "name": "Sharp drop", "why": "normal: deep-drawdown bets average +4.7% vs +1.1% otherwise, t 1.57 under the bar 2.92 (34 bets)"},
                 "panic_rebound": {"action": "back off", "name": "Panic rebound", "why": "back off: its last 6 live bets in deep drawdowns average -2.0%"}}}
tiers = [{"setup": "ai_power", "name": "AI power day", "tier_name": "Best"}, {"setup": "sharp_drop", "name": "Sharp drop", "tier_name": "New"},
         {"setup": "panic_rebound", "name": "Panic rebound", "tier_name": "New"}]
txt = preopen.build({}, today, tiers, mv, "uranium rising, nervous market, S&P uptrend", [("Test a 2-close exit for rebounds", "UUUU sold 15% early")])
print(txt)
check(txt.startswith("Before the open, Thu Dec 3.") and "a record" in txt and "-60% from their 2-year high" in txt, "conditions first")
check("Back off: Panic rebound" in txt and "Sizes: Best (AI power day); New (Sharp drop, Panic rebound)" in txt, "back off and sizes")
check("Improving next: Test a 2-close exit for rebounds: UUUU sold 15% early." in txt, "what the team improves next")
mv2 = dict(mv, setups={"sharp_drop": mv["setups"]["sharp_drop"]})
txt2 = preopen.build({}, today, tiers, mv2, "calm", [])
check("Press or back off: none yet" in txt2 and "Closest: Sharp drop" in txt2, "nothing proven: says so, and the closest")
# timing
moment.view = lambda st, today, setups=None, cfg=None: mv
sizing.table = lambda st, today, cfg=None: tiers
posts = []
st4 = {"flags": {}}
check(preopen.tick(st4, dt.datetime(2026, 12, 2, 20, 30), {}, posts.append) is None, "not before 8:45 PM")
check(preopen.tick(st4, dt.datetime(2026, 12, 2, 20, 50), {}, posts.append) and len(posts) == 1, "Wednesday evening: posted")
check(preopen.tick(st4, dt.datetime(2026, 12, 2, 21, 50), {}, posts.append) is None, "once")
check(preopen.tick(st4, dt.datetime(2026, 12, 4, 20, 50), {}, posts.append) is None, "Friday evening: no (the next session is Monday)")
check(preopen.tick(st4, dt.datetime(2026, 12, 6, 20, 50), {}, posts.append) and "Before the open, Mon Dec 7" in posts[-1], "Sunday evening: posted for Monday")
check(preopen.tick(st4, dt.datetime(2026, 12, 24, 20, 50), {}, posts.append, lambda d: d == dt.date(2026, 12, 25)) is None, "not the evening before a holiday")
print("t46 OK" if ok else "t46 FAILED")
sys.exit(0 if ok else 1)
