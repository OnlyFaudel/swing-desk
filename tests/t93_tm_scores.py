# t93: the Time Machine's scores, baselines and nightly run (Dec 9 2026).
#
# Faudel: "Days are the unit of evidence." "A missing or broken answer scores as the base rate and counts against it."
# "Proof before money ... every test and contestant counted as a trial."
# Checked here: one half for every name scores exactly nothing and a lean scores below it; a missing or broken answer
# becomes one half and is counted; the t is by day and never narrower for overlapping windows; a contestant that really
# can pick is found, and one that cannot is not; sealed days are never scored outside the exam; nothing is scored
# without a written-down round; the nightly run builds each frame once and only after its session's night.
# Everything is made up.
import csv, datetime as dt, gzip, json, math, os, random, sys, tempfile
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import trialbox
import timemachine.baselines as B
import timemachine.frames as F
import timemachine.outcomes as O
import timemachine.run as R
import timemachine.score as S

good = True
def check(c, m):
    global good
    print(("PASS " if c else "FAIL ") + m)
    good = good and bool(c)

near = lambda a, b, e=1e-9: abs(a - b) < e
FIELD = [f"T{i:02d}" for i in range(20)]
rnd = random.Random(11)

# ---- answers
p, prob = S.read_answer({"p": {"1": {t: 0.7 for t in FIELD[:15]}, "5": {**{t: 0.5 for t in FIELD}, "T00": 1.5, "T01": float("nan"), "T02": True, "T03": "0.9"}}}, FIELD, (1, 5))
check(prob == {"missing": 9, "broken": False} and p[1]["T19"] == 0.5 and p[1]["T00"] == 0.7 and all(p[5][t] == 0.5 for t in FIELD[:4]),
      "a name left out, or a value that is not a probability, becomes one half and is counted")
p2, prob2 = S.read_answer("sorry, I cannot answer", FIELD, (1, 5))
p3, prob3 = S.read_answer(None, FIELD, (1,))
check(prob2["broken"] and prob2["missing"] == 40 and prob3["broken"] and set(p2[1].values()) == {0.5}, "something that is not an answer is one half everywhere, and counted as broken")

# ---- one frame
r = {t: rnd.uniform(-5, 5) for t in FIELD}
med, y = O.target(r)
o = {"r": r, "y": y}
flat = S.frame_scores({t: 0.5 for t in FIELD}, o)
check(all(flat[m] == 0 for m in S.METRICS), "one half for every name scores exactly 0 on every measure")
lean = S.frame_scores({t: 0.6 for t in FIELD}, o)
check(near(lean["brier_gain"], -0.01) and lean["log_gain"] < 0 and lean["ic"] == 0 and lean["top_vs_field"] == 0, "a lean (0.6 for every name) scores below one half and ranks nothing")
order = sorted(FIELD, key=lambda t: r[t])
oracle = {t: 0.4 + 0.2 * i / 19 for i, t in enumerate(order)}
best, worst = S.frame_scores(oracle, o), S.frame_scores({t: 1 - v for t, v in oracle.items()}, o)
check(near(best["ic"], 1) and near(worst["ic"], -1) and best["brier_gain"] > 0 > worst["brier_gain"] and best["top_vs_field"] > 0 > worst["top_vs_field"],
      "ranking the names in the order they finished scores 1; the reverse scores -1")
check(near(flat["winner_recall"], 4 / 20) and near(flat["false_alarm"], 0.5) and near(lean["winner_recall"], 0.2) and near(lean["false_alarm"], 0.5),
      "an answer that cannot rank recalls winners at the chance rate (its top fifth is a fifth of everything) and is wrong half the time")
check(near(best["winner_recall"], 1) and near(best["false_alarm"], 0) and near(worst["winner_recall"], 0) and near(worst["false_alarm"], 1),
      "the perfect ranking has every winner in its top fifth and no pick below the median; the reverse has none and all")
half = S.frame_scores({t: (0.6 if i < 10 else 0.4) for i, t in enumerate(FIELD)}, o)
top = sum(r[t] for t in FIELD[:10]) * (4 / 10) / 4
check(near(half["top_vs_field"], top - sum(r.values()) / 20), "names tied on the edge of the top fifth share its last places instead of being picked by name")

# ---- days
check(S.by_day([("d1", 1.0), ("d1", 3.0), ("d2", 5.0)]) == [("d1", 2.0), ("d2", 5.0)], "a day's value is the mean of its frames")
xs = [0.03 + 0.02 * math.sin(i / 2.0) for i in range(30)]
check(S.t_days(xs[:2]) is None and S.t_days(xs, 4) <= S.t_days(xs, 0) and S.t_days([-v for v in xs]) == -S.t_days(xs),
      "the t is by day, absent under three days, and never larger once overlapping windows are allowed for")
check(S.t_days([0.0] * 10) is None, "ten identical days give no t at all (no variance is not certainty)")
check(S.bar(1) == 2.0 and S.bar(100) == trialbox.bar(n=100) == 3.03 and S.bar(15) == trialbox.bar(n=15), "the luck bar is the desk's own: it rises with every contestant and horizon tried")

# ---- twins
frames = []
for i in range(12):
    rr = {t: rnd.uniform(-5, 5) for t in FIELD}
    _, yy = O.target(rr)
    frames.append((f"d{i:02d}", rr, yy))
skilled = [(d_, {t: 0.5 + 0.02 * rr[t] + rnd.uniform(-0.05, 0.05) for t in FIELD}, {"r": rr, "y": yy}) for d_, rr, yy in frames]
lucky = [(d_, {t: rnd.uniform(0.3, 0.7) for t in FIELD}, {"r": rr, "y": yy}) for d_, rr, yy in frames]
flat_frames = [(d_, {t: 0.5 for t in FIELD}, {"r": rr, "y": yy}) for d_, rr, yy in frames]
tw_s, tw_l, tw_f = S.twin_place(skilled, 200, 1), S.twin_place(lucky, 200, 1), S.twin_place(flat_frames, 200, 1)
check(tw_s["ic"] <= 0.01 and tw_s["brier_gain"] <= 0.01, "a contestant that really picks is better than nearly all its shuffled twins")
check(tw_l["ic"] > 0.05 and tw_f["ic"] == 1.0, "one that guesses sits among its twins; one that says one half everywhere is tied with all of them")
check(S.twin_place(skilled, 200, 1) == tw_s and S.twin_place([], 10) is None, "the twins are the same every time (seeded)")
s = S.summarize(skilled, 1, twins=200, seed=1)
check(0.2 < s["winner_recall"]["mean"] <= 1 and s["false_alarm"]["mean"] < 0.5 and "t" not in s["winner_recall"], "winner recall and false alarms are reported as plain averages by day")
check(s["days"] == 12 and s["ic"]["t"] > S.bar(10) and S.verdict(s, 1, S.bar(10), 10) == "skill shown" and S.verdict(s, 1, S.bar(10), 20) == "too early to tell",
      "skill is called only with enough days, over the bar, and ahead of the twins")
check(S.verdict(S.summarize(lucky, 1, twins=200, seed=1), 1, S.bar(10), 10) == "no skill shown", "guessing is called no skill")

# ---- sealed days
rule = {"salt": "t93", "one_in": 5}
many = [(dt.date(2026, 1, 1) + dt.timedelta(days=i)).isoformat() for i in range(1000)]
share = sum(S.sealed(day, rule) for day in many) / 1000
check(0.15 < share < 0.25 and S.sealed(many[0], rule) == S.sealed(many[0], dict(rule)) and S.rule_hash(rule) != S.rule_hash({"salt": "other", "one_in": 5}),
      "about one day in five is sealed, by a rule that gives the same days every time and whose hash changes with it")

# ---- baselines
fr = {"field": FIELD, "hash": "ab" * 32, "t": "2026-12-01 09:15", "numbers": {"tickers": {t: {"r20": float(i), "r5": float(-i)} for i, t in enumerate(FIELD) if t != "T05"}}}
mom, rev = B.momentum(fr), B.reversal(fr)
check(max(mom, key=mom.get) == "T19" and min(mom, key=mom.get) == "T00" and near(mom["T19"], 0.6) and near(mom["T00"], 0.4), "momentum puts the strongest 20 sessions highest, inside 0.4 to 0.6")
check(max(rev, key=rev.get) == "T19" and 0.49 < mom["T05"] < 0.51, "reversal puts the weakest 5 sessions highest (here the same names); a name with no history sits in the middle")
ra, rb = B.random_ranks(fr), B.random_ranks(dict(fr, hash="cd" * 32))
check(ra == B.random_ranks(fr) and ra != rb and sorted(ra.values()) == sorted(mom.values()), "random is a fresh shuffle per frame, the same every time for the same frame")
a = B.answer("always_up", fr)
check(set(a["p"]) == {"1", "5", "10"} and set(a["p"]["1"].values()) == {0.6} and a["frame"] == fr["hash"] and {"hold_field", "always_up", "momentum", "reversal", "random"} <= set(B.BASELINES),
      "a baseline's answer covers every name and horizon and names the frame it answered")

# ---- the nightly run, on made-up files in the private repo's layout
tmp = tempfile.mkdtemp()
data, tm = os.path.join(tmp, "data"), os.path.join(tmp, "tm")
days, d = [], dt.date(2026, 10, 1)
while len(days) < 26:
    if d.weekday() < 5:
        days.append(d.isoformat())
    d += dt.timedelta(days=1)
rows_d, rows_i = {}, {}
for t in FIELD + ["SPY"]:
    for day in days:
        rows_d.setdefault(day[:7], []).append({"t": t, "date": day, "open": "10", "high": "10", "low": "10", "close": "10", "volume": str(rnd.randint(100, 900)),
                                               "ret": f"{rnd.uniform(-.04, .04):.5f}", "ron": f"{rnd.uniform(-.01, .01):.5f}"})
        rows_i.setdefault(day[:7], []).append({"t": t, "date": day, "open": "50", "px935": "50.1", "px945": "50.2", "px1000": f"{50 * (1 + rnd.uniform(-.01, .01)):.4f}",
                                               "px1530": "50.3", "close": f"{50 * (1 + rnd.uniform(-.02, .02)):.4f}", "ah_px": "50.4"})
os.makedirs(os.path.join(data, "daily")); os.makedirs(os.path.join(data, "intraday"))
for month, rows in rows_d.items():
    with gzip.open(os.path.join(data, "daily", month + ".csv.gz"), "wt", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for month, rows in rows_i.items():
    with open(os.path.join(data, "intraday", month + ".csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
since = days[5]
early = R.nightly(data, None, None, tm, since=since, now=f"{days[-1]} 20:00", field=FIELD)
check(early["frames"] == 3 * (len(days) - 6) and not os.path.exists(os.path.join(tm, "frames", days[-1])), "a session's frames are built the night after it, not the same evening")
did = R.nightly(data, None, None, tm, since=since, now=f"{(dt.date.fromisoformat(days[-1]) + dt.timedelta(days=1)).isoformat()} 03:17", field=FIELD)
n_days = len(days) - 5
check(did["frames"] == 3 * n_days and did["frames_new"] == 3 and did["frames_refused"] == 0 and did["days"] == n_days and did["key"] == "not checked", "the next night adds the last session's three frames")
again = R.nightly(data, None, None, tm, since=since, now=f"{days[-1]} 23:59", field=FIELD)
check(again["frames_new"] == 0 and again["answers_new"] == 0 and again["frames"] == did["frames"], "a frame is built once: running again adds nothing")
check(did["ripe"]["1"] == 3 * n_days - 1 and did["ripe"]["1"] > did["ripe"]["5"] > did["ripe"]["10"] > 0, "outcomes ripen: every window but the last evening's has one session, fewer have five, fewer ten")
check(all(os.path.exists(os.path.join(tm, "answers", b, days[-1], "eve.json")) for b in R.ROSTER) and set(R.ROSTER) >= set(B.BASELINES) | {"desk_calls", "desk_pm", "plain_rules"}
      and json.load(open(os.path.join(tm, "status.json")))["frames"] == did["frames"],
      "every contestant that answers from a frame alone has answered every frame, and the run leaves its counts in status.json")
# a frame format change: rebuilt while no round is written down, left alone once one is
day0, kind0, path0 = R.frame_files(tm)[0]
old_frame = json.load(open(path0))
older = dict(old_frame, v=old_frame["v"] - 1)
older["hash"] = F.digest(older)
json.dump(older, open(path0, "w"))
kept = R.nightly(data, None, None, tm, since=since, now=f"{days[-1]} 23:59", field=FIELD, frozen=True)
check(kept["frames_new"] == 0 and json.load(open(path0))["hash"] == older["hash"], "once a round is written down, a stored frame is never rebuilt, whatever its format")
redo = R.nightly(data, None, None, tm, since=since, now=f"{days[-1]} 23:59", field=FIELD)
check(redo["frames_new"] == 1 and json.load(open(path0))["hash"] == old_frame["hash"] and redo["answers_new"] == 0
      and json.load(open(os.path.join(tm, "answers", "momentum", day0, kind0 + ".json")))["frame"] == old_frame["hash"],
      "before that, a frame in an older format is built again (here back to the same frame, so its answers stand)")

# a contestant that reads the answer key (to show the pipeline finds skill when it is there), and one that answers a different build
for day, kind, path in R.frame_files(tm):
    frame, o = json.load(open(path)), json.load(open(os.path.join(tm, "outcomes", day, kind + ".json")))
    key = (o["h"]["1"] or {}).get("y") or {}
    R._write(os.path.join(tm, "answers", "oracle", day, kind + ".json"), {"frame": frame["hash"], "p": {h: {t: 0.5 + 0.2 * (key.get(t, 0.5) - 0.5) + rnd.uniform(-0.08, 0.08) for t in FIELD} for h in ("1", "5")}})
    R._write(os.path.join(tm, "answers", "stale", day, kind + ".json"), {"frame": "0" * 64, "p": {h: {t: 0.9 for t in FIELD} for h in ("1", "5")}})
# a stored frame that fails a guard is set aside and built again, even once a round is written down
dayR, kindR, pathR = R.frame_files(tm)[1]
good_frame = json.load(open(pathR))
bad_frame = dict(good_frame, items=[{"kind": "post", "layer": "desk", "seen_at": "2099-01-01 00:00", "text": "from the future"}])
bad_frame["hash"] = F.digest(bad_frame)
json.dump(bad_frame, open(pathR, "w"))
R._write(os.path.join(tm, "answers", "momentum", dayR, kindR + ".json"), B.answer("momentum", bad_frame))
fixed = R.nightly(data, None, None, tm, since=since, now=f"{days[-1]} 23:59", field=FIELD, frozen=True)
aside = os.path.join(tm, "frames_retired", dayR, f"{kindR}.{bad_frame['hash'][:12]}.json")
check(fixed["frames_repaired"] == [f"{dayR}/{kindR}"] and json.load(open(pathR))["hash"] == good_frame["hash"] and os.path.exists(aside) and "seen_at" in json.load(open(aside))["why"][0]
      and json.load(open(os.path.join(tm, "answers", "momentum", dayR, kindR + ".json")))["frame"] == good_frame["hash"],
      "a stored frame holding something from after its minute is set aside with the reason, built again, and answered again")
check(R.nightly(data, None, None, tm, since=since, now=f"{days[-1]} 23:59", field=FIELD, frozen=True)["frames_repaired"] == [], "a clean store needs no repair")
ids = ["hold_field", "always_up", "momentum", "reversal", "random", "oracle", "stale", "absent"]
rd = {"id": "round-t93", "window": {"from": since}, "horizons": [1, 5], "contestants": [{"id": c} for c in ids], "sealed": {"salt": "t93", "one_in": 3}, "min_days": {"1": 5, "5": 5}, "twins": 100, "seed": 1}
rf = os.path.join(tmp, "round-t93.json")
json.dump(rd, open(rf, "w"))
out = R.score_round(tm, rf)
sealed_days = sum(1 for day in days[5:] if S.sealed(day, rd["sealed"]))
res = out["results"]
check(0 < sealed_days == out["days_kept_back"] and out["days"] == n_days - sealed_days and out["frames"] == 3 * out["days"] and out["bar"] == S.bar(len(ids) * 2),
      "sealed days are left out of the round, and the bar counts every contestant and horizon as a trial")
check(res["hold_field"]["1"]["ic"]["mean"] == 0 and res["hold_field"]["1"]["brier_gain"]["mean"] == 0 and near(res["always_up"]["1"]["brier_gain"]["mean"], -0.01, 1e-5),
      "holding the field scores 0 and the lean scores below it, on any days")
check(res["oracle"]["1"]["verdict"] == "skill shown" and res["oracle"]["1"]["ic"]["mean"] > 0.6 and res["random"]["1"]["verdict"] == "no skill shown" and res["always_up"]["1"]["verdict"] == "no skill shown"
      and res["hold_field"]["1"]["verdict"] == "no skill shown",
      "a contestant that truly picks is found; a shuffle and a lean are not")
check(res["stale"]["answers"]["broken"] == 2 * out["frames"] - sum(1 for h in ("1", "5") for day, kind, _, in [(a_, b_, c_) for a_, b_, c_ in R.frame_files(tm) if not S.sealed(a_, rd["sealed"])]
                                                                 if not json.load(open(os.path.join(tm, "outcomes", day, kind + ".json")))["h"][h])
      and res["stale"]["1"]["ic"]["mean"] == 0 and res["stale"]["1"]["brier_gain"]["mean"] == 0,
      "an answer to another build of the frame scores as one half and is counted against the contestant")
check(res["absent"]["1"] == {"frames": 0, "days": 0, "verdict": "too early to tell"} and res["absent"]["answers"]["not_asked"] > 0 and res["absent"]["answers"]["broken"] == 0,
      "a contestant nobody has asked yet has no score and no verdict: that is waiting, not failing")
os.remove(os.path.join(tm, "answers", "oracle", days[-2], "pre.json"))
part = R.score_round(tm, rf)["results"]["oracle"]
check(part["1"]["verdict"] == "too early to tell" and part["answers"]["not_asked"] >= 1 and part["1"]["ic"]["mean"] > 0.6, "with one frame still unasked, even a real picker gets no verdict yet")
try:
    R.score_round(tm, rf, exam=True)
    ran = True
except SystemExit:
    ran = False
check(not ran, "sealed days cannot be scored unless the round file itself declares the exam")
exam = R.score_round(tm, json.dump(dict(rd, exam=True), open(rf, "w")) or rf, exam=True)
check(exam["days"] == sealed_days and os.path.exists(os.path.join(tm, "scores", "round-t93.exam.json")), "the declared exam scores the sealed days and nothing else")
day, kind, path = next(x for x in R.frame_files(tm) if not S.sealed(x[0], rd["sealed"]))
frame = json.load(open(path))
frame["numbers"]["tickers"][FIELD[0]]["r1"] = 99.0
json.dump(frame, open(path, "w"))
try:
    R.score_round(tm, rf)
    ran = True
except SystemExit:
    ran = False
check(not ran, "a stored frame that no longer matches its hash stops the scoring")
print("ALL OK" if good else "FAILED")
sys.exit(0 if good else 1)
