# t91: a Time Machine frame holds only what existed before its minute (Blueprint v2, Dec 8 2026).
#
# Faudel's fixed rule: "No future leaks: a frame holds only what existed before it, checked every round." Three ways a
# frame could break it, and each is planted here and must be caught:
#   1. a value from later is read (a later price, a later save of state.json): the frame must come out the same when
#      everything after its minute is poisoned by THIS test's own clock rules, not by the module's stamp table;
#   2. an item or number is stamped at or after the frame, or has no full stamp: leak_check must name it;
#   3. the code reads tomorrow and files it under today's date, so every stamp looks fine: only building the frame
#      again from sources with the future removed shows it (unchanged_by_future).
# Everything here is made up: no real prices, no real news.
import copy, datetime as dt, json, os, random, sys, tempfile
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
os.environ["TM_TEST_KEY"] = "zzGUARDED99zz"
os.environ["GITHUB_WORKFLOW"] = "Time Machine"  # what the private repo's workflow has in its environment
import officialdaily
import timemachine.frames as F

good = True
def check(c, m):
    global good
    print(("PASS " if c else "FAIL ") + m)
    good = good and bool(c)

days, d = [], dt.date(2026, 8, 24)
while len(days) < 72:
    if d.weekday() < 5:
        days.append(d.isoformat())
    d += dt.timedelta(days=1)
iX = len(days) - 3
X, PREV = days[iX], days[iX - 1]
FIELD = ["AAA", "BBB", "CCC", "DDD", "EEE", "FFF"]
OUT = {"^VIX": 1, "DGS10": 0, "WTI": F.OUTSIDE["WTI"]}  # oil and gas: the cautious delay, as measured (a weekly batch)
ep = lambda day, hm: dt.datetime.fromisoformat(f"{day} {hm}").replace(tzinfo=F.NY).timestamp()

def sources():
    r = random.Random(7)
    daily, intra = [], []
    for t in FIELD + ["SPY"]:
        for i, day in enumerate(days):
            daily.append({"t": t, "date": day, "open": "50", "high": "51", "low": "49", "close": "50.5", "volume": str(r.randint(1000, 9000)),
                          "ret": f"{r.uniform(-0.03, 0.03):.5f}", "ron": f"{r.uniform(-0.01, 0.01):.5f}"})
            if i >= len(days) - 8:
                o = 50.0
                intra.append({"t": t, "date": day, "open": str(o), "px935": f"{o * (1 + r.uniform(-.01, .01)):.4f}", "px945": f"{o * (1 + r.uniform(-.01, .01)):.4f}",
                              "px1000": f"{o * (1 + r.uniform(-.01, .01)):.4f}", "px1530": f"{o * (1 + r.uniform(-.02, .02)):.4f}",
                              "close": f"{o * (1 + r.uniform(-.02, .02)):.4f}", "pre_px": "50.1", "ah_px": f"{o * (1 + r.uniform(-.02, .02)):.4f}", "high": "51", "low": "49"})
    for name in OUT:
        for i, day in enumerate(days):
            daily.append({"t": name, "date": day, "close": f"{20 + i * 0.01 + r.uniform(0, .005):.4f}", "ret": "", "ron": "", "volume": ""})
    return daily, intra

def poison(daily, intra, kind):
    """Change every value that could not be known at the frame, by the clock alone (this test's own rules)."""
    daily, intra = copy.deepcopy(daily), copy.deepcopy(intra)
    for r in daily:
        i = days.index(r["date"])
        if r["t"] in OUT:
            late = i + OUT[r["t"]] >= (iX + 1 if kind == "eve" else iX)  # a value dated d is public at 7 PM, its delay in sessions later
            if late:
                r["close"] = "999"
        elif i > iX or (i == iX and kind == "pre"):
            r.update(ret="0.9", ron="0.9", volume="1")
        elif i == iX and kind == "am":
            r.update(ret="0.9", volume="1", close="999", high="999", low="1")  # the open has printed; the day has not happened
    for r in intra:
        i = days.index(r["date"])
        if i > iX or (i == iX and kind == "pre"):
            r.update({k: "999" for k in r if k not in ("t", "date")})
        elif i == iX and kind == "am":
            r.update(px1000="999", px1530="999", close="999", ah_px="999", high="999", low="1")
        elif i == iX and kind == "eve":
            r.update(ah_px="999")
        elif i == iX - 1 and kind == "eve":
            pass
    return daily, intra

def state(upto):
    """The desk's save as it stood at four moments: the evening before, 9:40, 10:30, the next morning."""
    st = {"feed": [{"t": f"{PREV} 15:00", "who": "pm", "kind": "decision", "title": "Plan", "tickers": ["AAA"],
                    "text": "error: api_key=SECRETVALUE123 and tok 0123456789abcdef0123456789abcdef see https://example.com/x?y=1"},
                   {"t": f"{PREV} 16:30", "who": "owner", "kind": "owner", "title": "My call", "text": "AAA up tomorrow", "tickers": ["AAA"]}],
          "news_feed": [{"ticker": "AAA", "source": "Wire", "title": "AAA wins a contract", "link": "https://example.com/a", "ts": ep(PREV, "14:00"),
                         "seen": ep(PREV, "14:01"), "materiality": 6, "direction": "up", "why": "new"}],
          "calls": [{"role": "scout", "ticker": "BBB", "direction": "down", "days": 3, "date": PREV, "price": 12.34}],
          "book": {"cash": 900.0, "lots": {"AAA": {"trade": {"qty": 2.0, "cost": 50.0}}}},
          "judgment": {"stance": {"date": PREV, "summary": "plain sizes", "setups": {"sharp_drop": {"mult": 1.0, "reason": "x"}}, "tickers": {}}},
          "catalysts": [{"date": days[-1], "ticker": "CCC", "what": "results", "kind": "reminder", "by": "scout"}],
          "setup_log": [{"date": PREV, "time": "15:10", "ticker": "DDD", "setup": "patient_level", "decision": "ARM", "entry": 77.77, "stop": 70.01, "target": 99.99,
                         "zone": 76.54, "dist_to_entry_pct": 2.5, "reward_risk": 2.1, "reason": "rules (agents off)", "would_fill": True, "would_ret_pct": 4.44}],
          "brief": {"built": f"{PREV} 09:00", "calendar": {"market_open_today": True, "earnings": {"CCC": days[-1]}}}}
    if upto >= 2:
        st["feed"].append({"t": f"{X} 09:35", "who": "level", "kind": "agent", "title": "Open", "text": "the open was quiet", "tickers": []})
        st["news_feed"] += [{"ticker": "BBB", "source": "Benzinga", "title": "BBB guides lower", "ts": ep(X, "09:20"), "seen": ep(X, "09:21")},
                            {"ticker": "CCC", "source": "Wire", "title": "stamped ahead by its publisher", "ts": ep(X, "12:00"), "seen": ep(X, "09:30")}]
        st["calls"].append({"role": "pm", "ticker": "AAA", "direction": "up", "days": 5, "date": X, "time": "09:31", "p": 0.55})
        st["brief"]["built"] = f"{X} 09:00"
    if upto >= 3:
        st["feed"].append({"t": f"{X} 10:10", "who": "pm", "kind": "decision", "title": "AFTER", "text": "AFTER the frame", "tickers": []})
        st["news_feed"].append({"ticker": "AAA", "source": "Wire", "title": "AFTER news", "ts": ep(X, "10:05"), "seen": ep(X, "10:06")})
    if upto >= 4:
        st["feed"].append({"t": f"{days[iX + 1]} 08:00", "who": "pm", "kind": "decision", "title": "AFTER", "text": "AFTER next morning", "tickers": []})
    return st

def snaps(tamper_from=None):
    """The four saves. tamper_from: every save made at or after that minute is changed (cash, and a loud post)."""
    made = [(f"{PREV} 20:30", "s1", state(1)), (f"{X} 09:40", "s2", state(2)), (f"{X} 10:30", "s3", state(3)), (f"{days[iX + 1]} 08:05", "s4", state(4))]
    for at, _, st in made:
        if tamper_from and at >= tamper_from:
            st["book"]["cash"] = 1.0
            st["feed"].append({"t": at, "who": "pm", "kind": "decision", "title": "AFTER", "text": "changed later", "tickers": []})
    return F.Snapshots(made[:3] + [(made[3][0], "s4", lambda: made[3][2])])

daily, intra = sources()
P = lambda dl=daily, it=intra: F.Prices(dl, it, OUT)
row = lambda t, day: next(r for r in daily if r["t"] == t and r["date"] == day)

import pattern_lab
check(F.the_field() == list(pattern_lab.universe(json.load(open("config.json")))["all"]) and len(F.the_field()) == 84, "the field is the desk's own 84, read without importing pandas")
check(F.OUTSIDE == officialdaily.AVAILABLE, "the frame's delays for outside series are the loader's own (officialdaily.AVAILABLE)")
check(all(f"{X} {F.STAMPS[m['fill']]}" > f"{X} {m['at']}" for m in F.MOMENTS.values() if m["session"] == "same"), "every fill prints after its frame")

# ---- the 9:50 frame
am = F.compile_frame(X, "am", P(), snaps(), FIELD)
check(F.leak_check(am) == [], "the 9:50 frame passes its own check")
check(am["hash"] == F.compile_frame(X, "am", P(), snaps(), FIELD)["hash"], "the same sources give the same hash")
a = am["numbers"]["tickers"]["AAA"]
check(a["last"] == PREV and a["r1"] == round(100 * float(row("AAA", PREV)["ret"]), 2), "its last finished bar is yesterday's")
check(set(a.get("today", {})) == {"gap", "first5", "early"} and a["today"]["gap"] == round(100 * float(row("AAA", X)["ron"]), 2),
      "today it knows the gap and the first 15 minutes, nothing later")
check("ah" in a and a["as_of"] == f"{X} 09:45", "it has last night's after-hours move, and says its newest number is from 9:45")
o = am["numbers"]["outside"]
check(o["^VIX"]["date"] == days[iX - 2] and o["DGS10"]["date"] == PREV and o["WTI"]["date"] == days[iX - 1 - OUT["WTI"]] and OUT["WTI"] == 8,
      "outside series arrive late: the VIX is two sessions old, yields one, oil nine")
# where the arrival of a value was recorded, that minute is its stamp, not the delay table
fresh = days[iX - 2]
before = (f"{days[iX - 3]} 20:00", days[iX - 3])  # an earlier fetch that did not have it yet: so its arrival is measured
early = F.Prices(daily, intra, OUT, {"WTI": [before, (f"{PREV} 20:00", fresh)]})
noon = F.Prices(daily, intra, OUT, {"WTI": [before, (f"{X} 12:00", fresh)]})
absent = F.Prices(daily, intra, OUT, {"WTI": [before, (f"{X} 12:00", days[iX - 3])]})
held = F.compile_frame(X, "am", early, snaps(), FIELD)
check(held["numbers"]["outside"]["WTI"]["date"] == fresh and held["numbers"]["outside"]["WTI"]["as_of"] == f"{PREV} 20:00" and F.leak_check(held) == []
      and F.unchanged_by_future(X, "am", early, snaps(), FIELD)[0],
      "a value our files are recorded to have received last evening is in this morning's frame, stamped with that minute")
check(F.compile_frame(X, "am", noon, snaps(), FIELD)["numbers"]["outside"]["WTI"]["date"] == days[iX - 1 - OUT["WTI"]],
      "a value recorded as arriving at noon is not in the 9:50 frame")
check(F.arrived_late(held, noon) != [] and "12:00" in F.arrived_late(held, noon)[0] and F.arrived_late(held, early) == [] and F.arrived_late(held, P()) == [] and F.arrived_late(am, noon) == [],
      "a stored frame holding a value that the record says arrived after its minute is named; what was never measured is not")
check("do not hold it yet" in F.arrived_late(held, absent)[0] and early.measured("WTI", days[iX - 3]) is None and early.measured("WTI", fresh) == f"{PREV} 20:00"
      and early.measured("WTI", X) == F.NEVER and F.compile_frame(X, "eve", early, snaps(), FIELD)["numbers"]["outside"]["WTI"]["date"] == fresh,
      "a value the record has not seen arrive yet is not known, however old the delay table would call it")
check(am["snapshot"]["id"] == "s2" and am["snapshot"]["at"] == f"{X} 09:40", "it reads the save from 9:40, not the one from 10:30")
text = json.dumps(am)
check("AFTER" not in text, "nothing written after 9:50 is in it")
check(am["dropped"] == {"stamped at or after the frame": 1} and "stamped ahead" not in text, "a news item its publisher stamped for noon is left out and counted")
check(all(x not in text for x in ("SECRETVALUE123", "0123456789abcdef0123456789abcdef", "http", "12.34")), "no link, nothing shaped like a key, no raw price from a call")
kinds = {}
for it in am["items"]:
    kinds.setdefault(it["kind"], []).append(it)
check([it["layer"] for it in kinds["post"]] == ["desk", "owner", "desk"], "Faudel's own post is marked as his, apart from the desk's")
check([c["seen_at"] for c in kinds["call"]] == [f"{X} 09:31", f"{X} 09:40"] or sorted(c["seen_at"] for c in kinds["call"]) == [f"{X} 09:31", f"{X} 09:40"],
      "a call with a clock time keeps it; one without is stamped with the save that held it")
check(kinds["position"][0]["cost_share_pct"] == 10.0 and kinds["stance"][0]["setups"] == {"sharp_drop": 1.0}, "positions come as a share of the book, stances as multipliers")
su = kinds["setup"][0]
check(su["decision"] == "ARM" and su["seen_at"] == f"{PREV} 15:10" and su["dist_to_entry_pct"] == 2.5 and not {"entry", "stop", "target", "zone", "would_fill", "would_ret_pct"} & set(su)
      and all(x not in text for x in ("77.77", "70.01", "99.99", "76.54", "4.44")), "the rules' log comes without price levels and without the later 'would it have filled'")
check(am["sessions"][-1] == PREV and len(am["sessions"]) == 15 and am["sessions"] == sorted(am["sessions"]) and X not in am["sessions"],
      "the 9:50 frame lists the sessions that have finished: yesterday is the last")
check(any("session" in b for b in F.leak_check(dict(am, sessions=am["sessions"] + [X], hash=F.digest(dict(am, sessions=am["sessions"] + [X]))))),
      "a session listed as finished before its close is caught")
check(F.compile_frame(X, "am", P(), snaps(), FIELD, core=("AAA", "ZZZ"))["core"] == ["AAA"] and am["core"] == [], "the core names a frame lists are the ones in its field")
check(any(n.get("restricted") for n in kinds["news"]) and sum(1 for n in kinds["news"] if n.get("restricted")) == 1, "a Benzinga item is marked so a free AI tier never gets it")

for kind in ("pre", "am", "eve"):
    clean_frame = F.compile_frame(X, kind, P(), snaps(), FIELD)
    pd_, pi_ = poison(daily, intra, kind)
    check(clean_frame["hash"] == F.compile_frame(X, kind, P(pd_, pi_), snaps(tamper_from=clean_frame["t"]), FIELD)["hash"],
          f"{kind}: poisoning everything the clock says was unknowable changes nothing")
    check(F.unchanged_by_future(X, kind, P(), snaps(), FIELD)[0] and F.leak_check(clean_frame) == [], f"{kind}: the same frame comes from sources cut at its minute")

pre, eve = F.compile_frame(X, "pre", P(), snaps(), FIELD), F.compile_frame(X, "eve", P(), snaps(), FIELD)
check(pre["snapshot"]["id"] == "s1" and "today" not in pre["numbers"]["tickers"]["AAA"] and pre["numbers"]["tickers"]["AAA"]["last"] == PREV,
      "the 9:15 frame reads last evening's save and knows nothing of today's tape")
e = eve["numbers"]["tickers"]["AAA"]
check(e["last"] == X and {"day", "last30", "gap"} <= set(e["today"]) and "ah" not in e and eve["fill"] == {"point": "open", "session": "next"} and eve["sessions"][-1] == X,
      "the evening frame has today's bar, not tonight's after-hours trades, and fills at the next open")
check(eve["numbers"]["outside"]["^VIX"]["date"] == PREV and eve["numbers"]["outside"]["DGS10"]["date"] == X, "by 7 PM today's yields are in; today's VIX is not")

# ---- planted leaks
def planted(change):
    f = copy.deepcopy(am)
    change(f)
    f["hash"] = F.digest(f)
    return F.leak_check(f)

check(any("item" in b and "10:05" in b for b in planted(lambda f: f["items"].append({"kind": "news", "layer": "world", "seen_at": f"{X} 10:05", "title": "planted"}))),
      "a planted item seen at 10:05 is caught")
check(any("public_at" in b for b in planted(lambda f: f["items"].append({"kind": "news", "layer": "world", "seen_at": f"{X} 09:00", "public_at": f"{X} 09:50"}))),
      "an item made public in the frame's own minute is caught (strictly before, or not at all)")
check(any("no full time stamp" in b for b in planted(lambda f: f["items"].append({"kind": "news", "layer": "world", "seen_at": X}))),
      "an item stamped with a date and no time is caught (a bare date would pass as 'earlier today')")
check(any("numbers" in b for b in planted(lambda f: f["numbers"]["tickers"]["AAA"].update(as_of=f"{X} 16:15"))), "a number stamped after the frame is caught")
check(any("unknown part" in b for b in planted(lambda f: f.update(outcome={"AAA": 1.2}))), "an outcome riding along in a frame is caught")
check(any("printed before" in b for b in planted(lambda f: f.update(fill={"point": "px945", "session": "same"}))), "a fill at a price the frame already holds is caught")
tampered = copy.deepcopy(am)
tampered["numbers"]["tickers"]["AAA"]["r1"] = 99.0
check(F.leak_check(tampered) == ["hash: does not match the content"], "a frame edited after it was built no longer matches its hash")

class Sneaky(F.Prices):
    """A compiler bug: tomorrow's move filed under yesterday's date. Every stamp still looks right."""
    def known(self, T, names=None):
        k = super().known(T, names)
        for t, bars in k["bars"].items():
            nxt = sorted(day for day in self.daily[t] if day > bars[-1][0] and self.daily[t][day].get("ret"))
            if nxt:
                bars[-1] = (bars[-1][0], float(self.daily[t][nxt[0]]["ret"]), bars[-1][2])
        return k

same, full, cut = F.unchanged_by_future(X, "am", Sneaky(daily, intra, OUT), snaps(), FIELD)
check(F.leak_check(full) == [] and not same, "code that reads tomorrow under an old date passes the stamp check and is caught by the rebuild")

# ---- writing
tmp = tempfile.mkdtemp()
p = F.write_frame(am, tmp)
check(p.endswith(os.path.join(X, "am.json")) and F.leak_check(json.load(open(p))) == [], "a clean frame is written as <day>/<kind>.json and reads back clean")
leaky = copy.deepcopy(am)
leaky["items"].append({"kind": "post", "layer": "desk", "seen_at": f"{X} 11:00"})
leaky["hash"] = F.digest(leaky)
try:
    F.write_frame(leaky, tmp)
    wrote = True
except ValueError:
    wrote = False
check(not wrote, "a frame that fails its check is never written")
held = copy.deepcopy(am)
held["items"].append({"kind": "post", "layer": "desk", "seen_at": f"{X} 09:00", "text": "value zzGUARDED99zz"})
held["hash"] = F.digest(held)
try:
    F.write_frame(held, tmp)
    wrote = True
except ValueError as ex:
    wrote = "TM_TEST_KEY" not in str(ex) or "zzGUARDED99zz" in str(ex)
check(not wrote, "a frame holding a guarded value is refused, and the refusal names the setting, not the value")
named = copy.deepcopy(am)
named["items"].append({"kind": "post", "layer": "desk", "seen_at": f"{X} 09:00", "text": "the Time Machine built its frames"})
named["hash"] = F.digest(named)
try:
    ok = os.path.exists(F.write_frame(named, tempfile.mkdtemp()))
except ValueError:
    ok = False
check(ok, "off the VM, an ordinary variable of the environment (the workflow's own name) is not a secret: a post that mentions it is still written")
print("ALL OK" if good else "FAILED")
sys.exit(0 if good else 1)
