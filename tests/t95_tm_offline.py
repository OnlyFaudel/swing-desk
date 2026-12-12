# t95: the two round-0 contestants that are built outside the nightly run (Dec 10 2026): the code islands and the
# gradient-boosted model. Their definitions are fixed in rounds/round-000.json; this checks the parts that carry them
# out: the model's training numbers are the very numbers an evening frame holds, its targets are the scorer's own
# outcomes, names are ranked the same way in training and in a frame, and an island answers the right close.
# No scikit-learn and no pandas needed here; everything is made up.
import datetime as dt, os, random, sys
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import timemachine.frames as F
import timemachine.offline as X
import timemachine.outcomes as O

good = True
def check(c, m):
    global good
    print(("PASS " if c else "FAIL ") + m)
    good = good and bool(c)

days, d = [], dt.date(2026, 6, 1)
while len(days) < 90:
    if d.weekday() < 5:
        days.append(d.isoformat())
    d += dt.timedelta(days=1)
FIELD = [f"T{i:02d}" for i in range(24)]
rnd = random.Random(5)
daily = []
for t in FIELD:
    for i, day in enumerate(days):
        if t == "T23" and i < 10:
            continue  # a young name: too few sessions for numbers at first
        if t == "T22" and i == 70:
            continue  # a name that skipped a session
        daily.append({"t": t, "date": day, "ret": f"{rnd.uniform(-.04, .04):.5f}", "ron": f"{rnd.uniform(-.01, .01):.5f}",
                      "volume": "" if (t == "T21" and i == 60) else str(rnd.randint(100, 900))})
P = F.Prices(daily, [], {})
S, feats, fwd = X.history(P, FIELD)
i = 75
frame = F.compile_frame(days[i], "eve", P, None, FIELD, extra=())
same = all({k: v for k, v in frame["numbers"]["tickers"][t].items() if k in X.FEATURES} == feats[i].get(t, {}) for t in FIELD if t in frame["numbers"]["tickers"] and frame["numbers"]["tickers"][t]["n"] == 60)
check(S == days and same and len(feats[i]) >= 22, "the model's training numbers for a day are exactly the numbers that day's evening frame holds")
check("T23" not in feats[45] and "T23" in feats[i] and "vr" not in feats[70].get("T21", {"vr": 1}) and "T22" not in feats[70], "a name with under 61 sessions, a missing volume or no bar that day is handled as a frame handles it")
_, mv = O.moves(P, days[i], "eve", FIELD)
check(all(abs(mv[1]["r"][t] - fwd[1][i][t]) < 1e-12 for t in mv[1]["r"]) and all(abs(mv[5]["r"][t] - fwd[5][i][t]) < 1e-12 for t in mv[5]["r"]) and set(mv[5]["r"]) == set(fwd[5][i]),
      "its targets are the scorer's own outcomes: the next open to the 1st and 5th close")
check(fwd[5][len(days) - 5] == {} and fwd[1][len(days) - 2] != {} and fwd[1][len(days) - 1] == {}, "a day whose window has not finished gives no target")
Xs, ys = X.training_table(S, feats, fwd, 1, first=days[61], last=days[80])
check(len(Xs) == len(ys) and set(ys) == {0, 1} and 0.45 < sum(ys) / len(ys) < 0.55 and all(len(r) == 7 and all(0 <= v <= 1 for v in r) for r in Xs) and len(ys) > 20 * 20,
      "a training row is seven ranks between 0 and 1 and a target that half the field meets")
none = X.training_table(S, feats, fwd, 1, first=days[81], last=days[80])
check(none == ([], []), "no training row lies outside the stated dates")
check(X._ranks01([3.0, None, 1.0, 3.0, 2.0]) == [0.875, 0.5, 0.0, 0.875, 1 / 3] or [round(v, 4) for v in X._ranks01([3.0, None, 1.0, 3.0, 2.0])] == [0.8333, 0.5, 0.0, 0.8333, 0.3333],
      "ranks run 0 to 1, ties share a place, an unknown value sits in the middle")
rows = X.frame_rows(frame)
check(len(rows) == len(frame["field"]) and rows[frame["field"].index("T00")] == [c for c in (X._ranks01([(frame["numbers"]["tickers"].get(t) or {}).get(f) for t in frame["field"]])[frame["field"].index("T00")] for f in X.FEATURES)],
      "a frame's names are ranked the same way, in the frame's own order")
eve, pre = {"kind": "eve", "day": "2026-12-08", "sessions": ["2026-12-07", "2026-12-08"], "field": ["A", "B"]}, {"kind": "pre", "day": "2026-12-09", "sessions": ["2026-12-07", "2026-12-08"], "field": ["A", "B"]}
check(X.island_day(eve) == "2026-12-08" and X.island_day(pre) == "2026-12-08" and X.island_day(dict(pre, kind="am")) == "2026-12-08" and X.island_answer(eve, {"B", "ZZZ"}) == {"A": 0.5, "B": 0.6},
      "an island answers the evening frame from that day's close, and the next two morning frames from the same close")
import json, tempfile
import timemachine.run as R
tm = tempfile.mkdtemp()
fr = dict(frame, hash="aa" * 32)
R._write(os.path.join(tm, "frames", fr["day"], "eve.json"), fr)
check([x[:2] for x in X._todo(tm, "island_c-001")] == [(fr["day"], "eve")], "a frame nobody has answered is on the list")
X._put(tm, "island_c-001", fr, {"1": {}})
check(X._todo(tm, "island_c-001") == [], "an answered frame is not")
R._write(os.path.join(tm, "frames", fr["day"], "eve.json"), dict(fr, hash="bb" * 32))
check([x[:2] for x in X._todo(tm, "island_c-001")] == [(fr["day"], "eve")], "a frame built again after failing a guard is back on the list: the old answer was to another frame")
check(X.TRAIN_TO == "2026-11-05" and X.GBM == {"max_depth": 3, "learning_rate": 0.05, "max_iter": 200, "l2_regularization": 1.0, "random_state": 0} and X.CLIP == (0.3, 0.7)
      and X.FEATURES == ("r1", "r5", "r20", "r60", "vol20", "off_hi20", "vr") and X.ISLANDS_AT.startswith("432f4058"), "the model and the islands are the ones round 0 wrote down")
print("ALL OK" if good else "FAILED")
sys.exit(0 if good else 1)
