"""Scores: skill above the base rate, with the day as the unit of evidence (Blueprint v2, Dec 9 2026).

Faudel: "Probabilities first, money second. A few weeks of paper profit is noise; skill above the base rate shows far
sooner." "Days are the unit of evidence." "A missing or broken answer scores as the base rate and counts against it."

For one contestant on one frame and horizon (the field is the 84; y is 1 for a name that beat the field's median):
  brier_gain    how much closer its probabilities were than saying one half for every name (above 0 = better);
  log_gain      the same in log score (probabilities clipped to 1%..99%);
  ic            rank correlation between its probabilities and the moves that followed;
  top_vs_field  the average move of its top fifth minus the field's average, in percentage points, before costs.
One half for every name scores exactly 0 on all four. So does any single number for every name on the last two, and
worse than 0 on the first two: a lean cannot score.

Two more numbers are reported and decide nothing (Dec 11): winner_recall, the share of the window's winners (the
tenth of the field that moved most) that sat in the contestant's top fifth, where chance is about 20%; and
false_alarm, the share of its top fifth that finished below the field's median, where chance is 50%.

A day's value is the average over that day's frames. The t-statistic is on days, widened for windows that overlap
(Newey-West, lag h-1) and never narrower than the plain one. A contestant is also placed among its shuffled twins: the
same answers with the names relabelled, one relabelling per twin held across every frame, so a twin keeps the
contestant's habits (how spread its numbers are, how it changes them day to day) and loses only its picking.

Nothing here decides anything alone: thresholds, the trial count for the luck bar and the sealed days come from the
round file, which is committed before the round runs.
"""
import hashlib
import json
import math
import random
import statistics

CLIP = 0.01
METRICS = ("brier_gain", "log_gain", "ic", "top_vs_field")
REPORTED = ("winner_recall", "false_alarm")  # shown, never part of a verdict


def read_answer(ans, field, horizons):
    """An answer as a probability for every name of the field, per horizon. A name left out, or a value that is not a
    probability, becomes one half and is counted; something that is not an answer at all is one half everywhere."""
    src = ans.get("p") if isinstance(ans, dict) else None
    broken = not isinstance(src, dict)
    p, missing = {}, 0
    for h in horizons:
        got = (src or {}).get(str(h)) if not broken else None
        got = got if isinstance(got, dict) else {}
        row = {}
        for t in field:
            v = got.get(t)
            ok = isinstance(v, (int, float)) and not isinstance(v, bool) and 0.0 <= v <= 1.0
            missing += 0 if ok else 1
            row[t] = float(v) if ok else 0.5
        p[h] = row
    return p, {"missing": missing, "broken": broken}


def _ranks(xs):
    """Average ranks (ties share the mean of their places)."""
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    out, i = [0.0] * len(xs), 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            out[order[k]] = (i + j) / 2.0
        i = j + 1
    return out


def _corr(a, b):
    ma, mb = statistics.fmean(a), statistics.fmean(b)
    va, vb = sum((x - ma) ** 2 for x in a), sum((x - mb) ** 2 for x in b)
    if va <= 1e-18 or vb <= 1e-18:
        return 0.0
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(va * vb)


def _top_share(xs, part):
    """How much of each name is in the top 1/part by xs: 1, 0, or a share for names tied on the edge. Returns the
    weights and how many places there are."""
    k = math.ceil(len(xs) / part)
    edge = sorted(xs, reverse=True)[k - 1]
    above, tied = sum(1 for v in xs if v > edge), sum(1 for v in xs if v == edge)
    w = (k - above) / tied
    return [1.0 if v > edge else (w if v == edge else 0.0) for v in xs], k


def _top_fifth(q, r):
    """Average move of the fifth of names with the highest probabilities; names tied on the edge share the last places."""
    w, k = _top_share(q, 5)
    return sum(a * b for a, b in zip(w, r)) / k


def frame_scores(p, o):
    """One contestant on one frame and one horizon. p: {ticker: probability}; o: that horizon's outcome block."""
    names = sorted(t for t in o["y"] if t in p)
    q, y, r = [p[t] for t in names], [o["y"][t] for t in names], [o["r"][t] for t in names]
    qc = [min(1.0 - CLIP, max(CLIP, v)) for v in q]
    flat = len(set(q)) == 1
    picks, k = _top_share(q, 5)
    winners, kw = _top_share(r, 10)
    return {"n": len(names),
            "winner_recall": sum(a * b for a, b in zip(picks, winners)) / kw,
            "false_alarm": sum(a * (1.0 - b) for a, b in zip(picks, y)) / k,
            "brier_gain": statistics.fmean((0.5 - b) ** 2 for b in y) - statistics.fmean((a - b) ** 2 for a, b in zip(q, y)),
            "log_gain": statistics.fmean(b * math.log(a) + (1.0 - b) * math.log(1.0 - a) for a, b in zip(qc, y)) - math.log(0.5),
            "ic": 0.0 if flat else _corr(_ranks(q), _ranks(r)),
            "top_vs_field": 0.0 if flat else _top_fifth(q, r) - statistics.fmean(r)}


def by_day(rows):
    """[(day, value)], one per frame -> [(day, the mean of that day's frames)], oldest first."""
    d = {}
    for day, v in rows:
        d.setdefault(day, []).append(v)
    return [(day, statistics.fmean(v)) for day, v in sorted(d.items())]


def t_days(xs, lag=0):
    """t of the mean of daily values. Overlapping windows make neighbouring days alike, so the variance is widened by
    their autocovariances (Newey-West), and never allowed below the plain sample variance."""
    n = len(xs)
    if n < 3:
        return None
    m = statistics.fmean(xs)
    d = [x - m for x in xs]
    plain = sum(v * v for v in d) / (n - 1)
    L = max(0, min(int(lag), n - 2))
    nw = sum(v * v for v in d) / n
    for k in range(1, L + 1):
        nw += 2.0 * (1.0 - k / (L + 1.0)) * sum(d[i] * d[i - k] for i in range(k, n)) / n
    var = max(plain, nw * n / (n - 1))
    return None if var <= 1e-18 else m / math.sqrt(var / n)


def twin_place(frames, k=200, seed=0):
    """frames: [(day, p, o)] for one contestant and horizon. Its mean daily ic and brier_gain against k shuffled twins.
    Returns, per measure, the share of twins that did at least as well (with the usual +1), and how many twins."""
    if not frames:
        return None
    names = sorted(set.intersection(*(set(o["y"]) & set(p) for _, p, o in frames)))
    if len(names) < 4:
        return None
    prep = []
    for day, p, o in frames:
        q, y, r = [p[t] for t in names], [o["y"][t] for t in names], [o["r"][t] for t in names]
        prep.append((day, q, _ranks(q), y, _ranks(r), statistics.fmean((0.5 - b) ** 2 for b in y)))

    def run(perm):
        ic, bg = [], []
        for day, q, rq, y, rr, base in prep:
            ic.append((day, _corr([rq[i] for i in perm], rr)))
            bg.append((day, base - statistics.fmean((q[i] - b) ** 2 for i, b in zip(perm, y))))
        return (statistics.fmean(v for _, v in by_day(ic)), statistics.fmean(v for _, v in by_day(bg)))

    own = run(list(range(len(names))))
    rng = random.Random(seed)
    beat = [0, 0]
    for _ in range(k):
        perm = list(range(len(names)))
        rng.shuffle(perm)
        tw = run(perm)
        for j in (0, 1):
            beat[j] += 1 if tw[j] >= own[j] - 1e-15 else 0
    return {"k": k, "ic": round((1 + beat[0]) / (k + 1), 4), "brier_gain": round((1 + beat[1]) / (k + 1), 4)}


def sealed(day, rule):
    """True for a day kept back for the final exam: one day in `one_in`, picked by a hash of the date and the salt."""
    return int(hashlib.sha256(f"{rule['salt']}|{day}".encode()).hexdigest(), 16) % int(rule["one_in"]) == 0


def rule_hash(rule):
    return hashlib.sha256(json.dumps(rule, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def bar(trials):
    """The luck bar: the t a result must clear once every contestant and horizon tried counts as a trial
    (the same rule as trialbox.bar)."""
    return round(max(2.0, math.sqrt(2.0 * math.log(max(int(trials), 2)))), 2)


def summarize(frames, h, twins=200, seed=0):
    """frames: [(day, p, o)] for one contestant and horizon, sealed days already left out."""
    per = [(day, frame_scores(p, o)) for day, p, o in frames]
    out = {"frames": len(per), "days": len({d for d, _ in per})}
    for m in METRICS:
        xs = [v for _, v in by_day([(d, s[m]) for d, s in per])]
        if xs:
            t = t_days(xs, h - 1)
            out[m] = {"mean": round(statistics.fmean(xs), 5), "t": None if t is None else round(t, 2)}
    for m in REPORTED:
        xs = [v for _, v in by_day([(d, s[m]) for d, s in per])]
        if xs:
            out[m] = {"mean": round(statistics.fmean(xs), 4)}
    out["twins"] = twin_place(frames, twins, seed) if twins else None
    return out


def verdict(s, h, bar_t, min_days, twin_max=0.05, measure="ic"):
    """The round's reading of one contestant and horizon. 'too early to tell' is a verdict, and the usual one."""
    if s["days"] < max(3, min_days):
        return "too early to tell"
    t = (s.get(measure) or {}).get("t")
    if t is None:
        return "no skill shown"  # the same value every day: one number for every name, which ranks nothing
    place = (s.get("twins") or {}).get(measure)
    if t >= bar_t and s["brier_gain"]["mean"] > 0 and place is not None and place <= twin_max:
        return "skill shown"
    if t <= -bar_t:
        return "worse than a coin"
    return "no skill shown"
