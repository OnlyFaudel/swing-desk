# t92: the Time Machine's outcomes: what happened after a frame, and the target a contestant is scored on (Dec 9 2026).
#
# Faudel: "Probabilities first, money second." The target is whether a name beat the MEDIAN move of the field from the
# frame's fill to the close of the h-th session. Half the field does, whatever the market did, so a lean scores nothing.
# Checked here: the arithmetic of each fill, that a window which hasn't finished gives no outcome, that the evening
# frame and the next morning's frame share a fill, that adjusted and unadjusted files are never mixed, and that
# frames.py cannot reach this module. Everything is made up.
import ast, datetime as dt, os, random, sys
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import timemachine.frames as F
import timemachine.outcomes as O

good = True
def check(c, m):
    global good
    print(("PASS " if c else "FAIL ") + m)
    good = good and bool(c)

days, d = [], dt.date(2026, 10, 1)
while len(days) < 14:
    if d.weekday() < 5:
        days.append(d.isoformat())
    d += dt.timedelta(days=1)
FIELD = ["AAA", "BBB", "CCC", "DDD", "EEE", "FFF"]
rnd = random.Random(3)
daily, intra = [], []
for t in FIELD:
    for day in days:
        daily.append({"t": t, "date": day, "open": "10", "close": "10", "ret": f"{rnd.uniform(-.04, .04):.5f}", "ron": f"{rnd.uniform(-.01, .01):.5f}", "volume": "100"})
        intra.append({"t": t, "date": day, "open": "50", "px1000": f"{50 * (1 + rnd.uniform(-.01, .01)):.4f}", "close": f"{50 * (1 + rnd.uniform(-.02, .02)):.4f}"})
P = F.Prices(daily, intra, {})
D = lambda t, day: next(r for r in daily if r["t"] == t and r["date"] == day)
I = lambda t, day: next(r for r in intra if r["t"] == t and r["date"] == day)
ret = lambda t, day: float(D(t, day)["ret"])
close = lambda a, b: abs(a - b) < 1e-12
X = days[3]

fill, mv = O.moves(P, X, "pre", FIELD)
want1 = (1 + ret("AAA", X)) / (1 + float(D("AAA", X)["ron"])) - 1
check(fill == X and close(mv[1]["r"]["AAA"], want1) and mv[1]["last"] == X, "the morning frame fills at the open: one session is the open to that day's close")
want5 = 1 + want1
for k in range(4, 8):
    want5 *= 1 + ret("AAA", days[k])
check(close(mv[5]["r"]["AAA"], want5 - 1) and mv[5]["last"] == days[7], "five sessions chain the daily returns to the fifth close, counting the fill's own")
_, am = O.moves(P, X, "am", FIELD)
check(close(am[1]["r"]["AAA"], float(I("AAA", X)["close"]) / float(I("AAA", X)["px1000"]) - 1), "the 9:50 frame fills at the 10:00 price, from the intraday file's own close")
fe, eve = O.moves(P, X, "eve", FIELD)
_, nxt = O.moves(P, days[4], "pre", FIELD)
check(fe == days[4] and eve[1]["r"] == nxt[1]["r"] and eve[5]["r"] == nxt[5]["r"], "the evening frame fills at the next open: its windows are the next morning frame's, to the cent")

_, late = O.moves(P, days[-3], "pre", FIELD)
check(late[1] is not None and late[5] is None and late[10] is None, "a window whose last close hasn't happened gives no outcome")
_, last_eve = O.moves(P, days[-1], "eve", FIELD)
check(all(v is None for v in last_eve.values()), "the last evening's frame has no outcome at all yet")
holes = [r for r in daily if not (r["t"] in ("AAA", "BBB") and r["date"] == X)]
_, thin = O.moves(F.Prices(holes, intra, {}), X, "pre", FIELD)
check(thin[1] is None, "with a third of the field missing, the window does not count")

med, y = O.target(mv[1]["r"])
check(sum(y.values()) == len(FIELD) / 2 and set(y.values()) == {0.0, 1.0}, "exactly half the field beats the median")
med5, y5 = O.target({k: v for k, v in list(mv[1]["r"].items())[:5]})
check(sum(y5.values()) == 2.5 and sorted(y5.values())[2] == 0.5, "with an odd field the middle name counts one half, so the base rate stays one half")
up = {t: v + 0.5 for t, v in mv[1]["r"].items()}
check(O.target(up)[1] == y, "add fifty points to every name and the target does not move: the market's direction is not in it")

scaled = [dict(r, **{k: str(float(r[k]) * 0.97) for k in ("open", "px1000", "close")}) for r in intra]
levels = [dict(r, open="999", close="1") for r in daily]
check(O.moves(F.Prices(levels, scaled, {}), X, "am", FIELD)[1][5]["r"] == am[5]["r"] or
      all(close(a, b) for a, b in zip(O.moves(F.Prices(levels, scaled, {}), X, "am", FIELD)[1][5]["r"].values(), am[5]["r"].values())),
      "a dividend adjustment (every intraday price of a day scaled, daily levels changed) moves no outcome")

frame = F.compile_frame(X, "pre", P, None, FIELD, extra=())
o = O.of_frame(P, frame)
check(o["frame"] == frame["hash"] and o["fill"] == {"session": X, "point": "open"} and set(o["h"]) == {"1", "5", "10"} and o["h"]["1"]["n"] == 6
      and o["h"]["10"]["last"] == days[12] and abs(o["h"]["1"]["r"]["AAA"] - round(100 * want1, 4)) < 1e-9, "the outcome file names its frame, its fill and each window's last session, in percent")
check(F.leak_check(dict(frame, outcome=o)) != [], "an outcome placed inside a frame fails the frame's check")

tree = ast.parse(open(os.path.join("timemachine", "frames.py")).read())
mods = [n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)] + [a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names]
check(not any(m.startswith("timemachine") or m in ("", "outcomes", "score", "baselines", "run") for m in mods) and all(n.level == 0 for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)),
      "frames.py imports nothing from the Time Machine: the code that builds a frame cannot reach an outcome")
print("ALL OK" if good else "FAILED")
sys.exit(0 if good else 1)
