# t94: the desk replayed, and the contestants from outside the brief (Dec 10 2026).
#
# Faudel: "today's real desk, including PM stances" and "the plain rules without the PM" are contestants like any other.
# Each reads one frame and nothing else. Checked here: which calls are still running, how calls on one name add up, that
# the PM's calls and the islands' stay out of the seats' pooled answer, what the PM's stance does, that the rules count
# only when their latest word on a name is ARM, and what each of the five extra contestants reads. All made up.
import os, sys
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import timemachine.baselines as B
import timemachine.desk as D
import timemachine.run as R

good = True
def check(c, m):
    global good
    print(("PASS " if c else "FAIL ") + m)
    good = good and bool(c)

FIELD = list("ABCDEFGH")
S = ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-07"]  # finished sessions; the frame is the morning of Dec 8
call = lambda role, t, way, days, date, p=None, seen=None: {"kind": "call", "layer": "desk", "role": role, "ticker": t, "direction": way, "days": days, "date": date,
                                                            "seen_at": seen or f"{date} 10:00", **({"p": p} if p is not None else {})}
def frame(items=(), kind="pre", numbers=None, core=()):
    return {"field": FIELD, "core": list(core), "sessions": S, "kind": kind, "t": "2026-12-08 09:15", "day": "2026-12-08", "hash": "ab" * 32,
            "items": list(items), "numbers": {"tickers": numbers or {}}}

live = lambda items: [(c["ticker"], c["date"]) for c in D.live_calls(frame(items), lambda r: True)]
check(live([call("scout", "A", "up", 3, "2026-12-02"), call("scout", "B", "up", 3, "2026-12-03"), call("scout", "C", "up", 5, "2026-12-01"), call("scout", "D", "down", 1, "2026-12-08")])
      == [("B", "2026-12-03"), ("C", "2026-12-01"), ("D", "2026-12-08")],
      "a call runs while fewer sessions have finished since its date than it was made for (three days from Dec 2 is over; five days from Dec 1 has one left)")
check(live([call("scout", "A", "sideways", 5, "2026-12-07"), call("scout", "B", "up", None, "2026-12-07"), call("scout", "C", "up", 5, None)]) == [], "a call with no direction, length or date is not counted")

a = D.desk_calls(frame([call("scout", "A", "up", 5, "2026-12-07", 0.55), call("level", "A", "up", 5, "2026-12-07", 0.58), call("risk", "B", "down", 5, "2026-12-07"),
                        call("macro", "C", "up", 5, "2026-12-07", 0.52), call("macro", "C", "down", 5, "2026-12-07", 0.52), call("pm", "D", "up", 5, "2026-12-07", 0.6),
                        call("island_bottom_fisher", "E", "up", 5, "2026-12-07", 0.6), call("scout", "ZZZ", "up", 5, "2026-12-07", 0.6)]
                       + [call("scout", "F", "down", 5, "2026-12-07", 0.6) for _ in range(4)]))
check(a == {"A": 0.63, "B": 0.45, "C": 0.5, "D": 0.5, "E": 0.5, "F": 0.3, "G": 0.5, "H": 0.5},
      "seats' calls add up by their own stated edge, to at most 0.2 either way; the PM's, the islands' and names outside the field stay out")
pm = D.desk_pm(frame([call("pm", "A", "down", 5, "2026-12-07", 0.55), call("scout", "B", "up", 5, "2026-12-07", 0.6),
                      {"kind": "stance", "layer": "desk", "seen_at": "2026-12-08 09:00", "tickers": {"A": 0.5, "C": 1.5, "D": 1, "E": 1.0}, "setups": {"sharp_drop": 0.5}}]))
check(pm == {"A": 0.4, "B": 0.5, "C": 0.55, "D": 0.5, "E": 0.5, "F": 0.5, "G": 0.5, "H": 0.5}, "the PM alone: its calls, plus one push down for a name it sizes down and one up for a name it sizes up")
su = lambda t, dec, date, time: {"kind": "setup", "layer": "desk", "ticker": t, "decision": dec, "date": date, "seen_at": f"{date} {time}"}
pr = D.plain_rules(frame([su("A", "ARM", "2026-12-07", "10:00"), su("B", "ARM", "2026-12-07", "10:00"), su("B", "PAUSED", "2026-12-07", "15:00"),
                          su("C", "SKIP", "2026-12-07", "10:00"), su("C", "ARM", "2026-12-08", "09:01"), su("D", "ARM", "2026-12-04", "15:00")]))
check(pr == {"A": 0.6, "B": 0.5, "C": 0.6, "D": 0.5, "E": 0.5, "F": 0.5, "G": 0.5, "H": 0.5}, "the plain rules: a name counts only if the rules' latest word on it, since the last finished session, is ARM")
empty = frame()
check(all(set(fn(empty).values()) == {0.5} for fn in D.DESK.values()), "with nothing said, the desk's answers are one half for every name")

num = {t: {"vol20": float(i + 1), "ah": float(i), "today": {"gap": float(i)}} for i, t in enumerate(FIELD)}
lv = B.low_vol(frame(numbers=num))
check(max(lv, key=lv.get) == "A" and min(lv, key=lv.get) == "H", "low_vol puts the calmest name highest")
check(set(B.gap_fade(frame(numbers=num)).values()) == {0.5} and min(B.gap_fade(frame(numbers=num, kind="am")), key=B.gap_fade(frame(numbers=num, kind="am")).get) == "H",
      "gap_fade answers only the 9:50 frame, and puts the biggest gap up lowest")
check(set(B.after_hours(frame(numbers=num, kind="eve")).values()) == {0.5} and max(B.after_hours(frame(numbers=num)), key=B.after_hours(frame(numbers=num)).get) == "H",
      "after_hours answers the two morning frames, and follows last night's move")
news = lambda t, at, layer="world": {"kind": "news", "layer": layer, "ticker": t, "public_at": at, "seen_at": at}
nc = B.news_count(frame([news("A", "2026-12-08 08:00"), news("A", "2026-12-07 20:00"), news("B", "2026-12-08 07:00"), news("C", "2026-12-06 08:00"), news("D", "2026-12-08 08:30", "desk")]))
check(nc["A"] > nc["B"] > nc["C"] and nc["C"] <= 0.5 and set(B.news_count(empty).values()) == {0.5}, "news_count ranks by public news in the last 24 hours, and says one half everywhere when there is none")
check(B.core_ten(frame(core=("A", "B"))) == {**{t: 0.5 for t in FIELD}, "A": 0.6, "B": 0.6}, "core_ten is 0.6 for the core names and nothing else")
full = frame([call("scout", "A", "up", 5, "2026-12-07", 0.55)], numbers=num, core=("A",))
check(all(set(fn(full)) == set(FIELD) and all(0.0 <= v <= 1.0 for v in fn(full).values()) for fn in R.ROSTER.values()) and len(R.ROSTER) == 13,
      "all thirteen frame-only contestants answer for exactly the field, with probabilities")
print("ALL OK" if good else "FAILED")
sys.exit(0 if good else 1)
