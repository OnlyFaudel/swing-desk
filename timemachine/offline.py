"""Contestants that need more than a frame and the standard library (Blueprint v2, Dec 10 2026): the eight code islands
and the gradient-boosted model. Round 0 fixes their definitions (research/timemachine/rounds/round-000.json); this file
only carries them out. The nightly run cannot (it has no pandas or scikit-learn), so their answers are made in a
session, next to the linked price files, and pushed to the private repo's branch tm:

  python3 datarepo.py link ../swing-desk-data
  python3 -m timemachine.offline islands --tm <tm folder>
  python3 -m timemachine.offline gbm --tm <tm folder> --data ../swing-desk-data/data

Both answer only frames that have no answer from them yet, and both answer a frame by its hash.
"""
import json
import math
import os
import subprocess
import sys

from . import frames as F
from . import run as R

ISLANDS_AT = "432f405829131abcf0325fb27671f81154f270b6"  # research/galapagos/species.json as round 0 names it
TRAIN_FROM, TRAIN_TO = "2016-01-04", "2026-11-05"          # 10 sessions lie between the last training day and Nov 20
FEATURES = ("r1", "r5", "r20", "r60", "vol20", "off_hi20", "vr")
GBM = dict(max_depth=3, learning_rate=0.05, max_iter=200, l2_regularization=1.0, random_state=0)
CLIP = (0.3, 0.7)


def _todo(tm, cid):
    """Frames with no answer from this contestant yet, or an answer to an earlier build of the frame (one set aside
    and built again after failing a guard): [(day, kind, frame)]."""
    out = []
    for day, kind, p in R.frame_files(tm):
        frame = R._read(p)
        if R._stored(os.path.join(tm, "answers", cid, day, kind + ".json"), "frame") != frame["hash"]:
            out.append((day, kind, frame))
    return out


def _put(tm, cid, frame, p):
    R._write(os.path.join(tm, "answers", cid, frame["day"], frame["kind"] + ".json"),
             {"v": 0, "contestant": cid, "frame": frame["hash"], "t": frame["t"], "p": p})


# ---------------------------------------------------------------- the code islands
def island_day(frame):
    """The close an island's answer to this frame is read at: today's for the evening frame, the last finished
    session's for the two morning frames (the island decided last evening and buys at this open)."""
    return frame["day"] if frame["kind"] == "eve" else (frame["sessions"][-1] if frame.get("sessions") else None)


def island_answer(frame, signalled):
    return {t: 0.6 if t in signalled else 0.5 for t in frame["field"]}


def islands(tm, root="."):
    import islandrun
    import pattern_lab
    species = json.loads(subprocess.run(["git", "-C", root, "show", f"{ISLANDS_AT}:research/galapagos/species.json"],
                                        capture_output=True, text=True, check=True).stdout)["species"]
    specs = {s["id"]: s for s in species if s.get("kind") == "code" and s.get("rule")}
    cfg = islandrun.cfg_load()
    uni = pattern_lab.universe(cfg)
    for k, v in uni.items():
        islandrun.universe_cache[k] = list(v)
    data, _ = islandrun.frames(uni["all"], "2025-01-01")
    feats = islandrun.features_for(data)
    made = {}
    for sid, spec in sorted(specs.items()):
        cid = "island_" + sid
        for day, kind, frame in _todo(tm, cid):
            d = island_day(frame)
            if d is None:
                continue
            hits = set(islandrun.signals_on(spec, feats, d))
            p = island_answer(frame, hits)
            _put(tm, cid, frame, {str(h): p for h in (1, 5, 10)})
            made[cid] = made.get(cid, 0) + 1
    return made


# ---------------------------------------------------------------- the gradient-boosted model
def _ranks01(vals):
    """Each value's rank among the known ones on a 0..1 scale (ties share the mean place); unknown = 0.5."""
    known = [(v, i) for i, v in enumerate(vals) if v is not None and v == v]
    out = [0.5] * len(vals)
    if len(known) < 2:
        return out
    known.sort()
    i = 0
    while i < len(known):
        j = i
        while j + 1 < len(known) and known[j + 1][0] == known[i][0]:
            j += 1
        for k in range(i, j + 1):
            out[known[k][1]] = ((i + j) / 2.0) / (len(known) - 1)
        i = j + 1
    return out


def history(prices, field):
    """Per session and name, the numbers an evening frame of that session would hold (the same arithmetic as
    frames.numbers, on each name's own bars), and the moves that followed from the next open.
    Returns sessions, feats[session][ticker] = {feature: value}, fwd[h][session][ticker] = move as a fraction."""
    S = prices.sessions
    at = {d: i for i, d in enumerate(S)}
    feats, fwd = [dict() for _ in S], {1: [dict() for _ in S], 5: [dict() for _ in S]}
    for t in field:
        rows = prices.daily.get(t) or {}
        bars = [(d, F._f(r.get("ret")), F._f(r.get("volume"))) for d, r in sorted(rows.items())]
        bars = [b for b in bars if b[1] is not None]
        lv = [1.0]
        for _, r, _ in bars:
            lv.append(lv[-1] * (1.0 + r))
        for k in range(60, len(bars)):
            d = bars[k][0]
            rets = [b[1] for b in bars[k - 19:k + 1]]
            m = sum(rets) / 20.0
            e = {"r1": round(100 * bars[k][1], 2), "r5": round(100 * (lv[k + 1] / lv[k - 4] - 1), 2), "r20": round(100 * (lv[k + 1] / lv[k - 19] - 1), 2),
                 "r60": round(100 * (lv[k + 1] / lv[k - 59] - 1), 2), "vol20": round(100 * math.sqrt(sum((x - m) ** 2 for x in rets) / 20.0), 2),
                 "off_hi20": round(100 * (lv[k + 1] / max(lv[k - 18:k + 2]) - 1), 2)}
            vols = [b[2] for b in bars[k - 20:k + 1]]
            if all(v is not None for v in vols) and sum(vols[:-1]) > 0:
                e["vr"] = round(vols[-1] / (sum(vols[:-1]) / 20.0), 2)
            feats[at[d]][t] = e
        ret = {d: F._f(r.get("ret")) for d, r in rows.items()}
        ron = {d: F._f(r.get("ron")) for d, r in rows.items()}
        for i in range(len(S) - 1):
            a, b = ret.get(S[i + 1]), ron.get(S[i + 1])
            if a is None or b is None or b <= -1:
                continue
            v = (1.0 + a) / (1.0 + b)
            fwd[1][i][t] = v - 1.0
            rest = [ret.get(S[k]) for k in range(i + 2, i + 6)] if i + 5 < len(S) else [None]
            if all(x is not None for x in rest):
                for x in rest:
                    v *= 1.0 + x
                fwd[5][i][t] = v - 1.0
    return S, feats, fwd


def training_table(S, feats, fwd, h, first=TRAIN_FROM, last=TRAIN_TO, min_names=20):
    """X (features ranked within each day), y (1 if the name beat that day's median move over h sessions)."""
    import statistics
    X, y = [], []
    for i, d in enumerate(S):
        if not first <= d <= last:
            continue
        names = sorted(feats[i])  # ranked among every name with numbers that day, as a frame's names are
        if len(fwd[h][i]) < min_names or len(names) < min_names:
            continue
        med = statistics.median(fwd[h][i].values())  # the median of every name of the field that moved, as in outcomes
        cols = [_ranks01([feats[i][t].get(f) for t in names]) for f in FEATURES]
        for j, t in enumerate(names):
            if t in fwd[h][i] and fwd[h][i][t] != med:
                X.append([c[j] for c in cols])
                y.append(1 if fwd[h][i][t] > med else 0)
    return X, y


def frame_rows(frame):
    tick = frame["numbers"].get("tickers") or {}
    cols = [_ranks01([(tick.get(t) or {}).get(f) for t in frame["field"]]) for f in FEATURES]
    return [[c[j] for c in cols] for j in range(len(frame["field"]))]


def gbm(tm, data):
    from sklearn.ensemble import HistGradientBoostingClassifier
    todo = _todo(tm, "gbm_numbers")
    if not todo:
        return {"gbm_numbers": 0}
    field = todo[0][2]["field"]
    prices = F.load_prices(data, "2015-06-01", TRAIN_TO, names=set(field), back_days=0, intraday=False)
    S, feats, fwd = history(prices, field)
    models, info = {}, {}
    for h in (1, 5):
        X, y = training_table(S, feats, fwd, h)
        models[h] = HistGradientBoostingClassifier(**GBM).fit(X, y)
        info[h] = {"rows": len(y), "share_up": round(sum(y) / len(y), 4), "iterations": int(models[h].n_iter_)}
    for day, kind, frame in todo:
        rows = frame_rows(frame)
        p = {h: [min(CLIP[1], max(CLIP[0], float(v))) for v in models[h].predict_proba(rows)[:, 1]] for h in (1, 5)}
        ans = {h: {t: round(p[h][j], 4) for j, t in enumerate(frame["field"])} for h in (1, 5)}
        _put(tm, "gbm_numbers", frame, {"1": ans[1], "5": ans[5], "10": ans[5]})
    return {"gbm_numbers": len(todo), "trained": info}


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(prog="timemachine.offline")
    ap.add_argument("what", choices=("islands", "gbm"))
    ap.add_argument("--tm", required=True)
    ap.add_argument("--data")
    a = ap.parse_args(argv)
    print(json.dumps(islands(a.tm) if a.what == "islands" else gbm(a.tm, a.data), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
