"""The Kraken: the bridge from the Galápagos to Patient levels, trade by trade (Faudel, Dec 2 2026; plan approved 7:28 PM
with "one open trade at the smallest tier to start" and "AI islands feed it after 30 live signals and the luck bar").

One model makes the signal (an island); a second decides whether Patient levels should take it, and how big (meta-
labeling). For every island signal it asks: if Patient levels took this trade its own way (entry at the next open, a stop
one day's average range below, a target 1.5 times that above, 3 sessions at most, after costs), would it make money?

Inputs, all from our own records at the moment of the signal (no look-ahead):
  rec_like_now   the island's average result on its past signals in conditions like now (conditions.py bucket),
                 shrunk toward zero when it has few
  rec_n          how many such past signals it has (log)
  t_vs_bar       the island's t on all its labeled signals minus the luck bar for every island-stock pair watched
  agree          other islands signaling the same stock the same day
  crowd          the main book or another island already holds it (the same bet counts once)
The playbook card and the options market are logged with each signal but stay out of the model until their live
record shows they help (the options recorder is days old).

The model: a logistic scorecard (L2), calibrated so 60% means 60% (Platt scaling on walk-forward predictions), fitted
only from 60 labeled signals on; before that every signal is passed ("not enough labeled signals"). Size: the normal
CDF rule (2*Phi((p-0.5)/sqrt(p(1-p)))-1) times its ladder step (a quarter of a normal size to start; half, three
quarters and full after 8, 20 and 40 live bets that clear the luck bar; a bad run drops a step).

Shadow from the day it's built: every decision is logged next to what Patient levels did. Its first live pick waits for
its gate (ready()): the history test on the code islands passed (research/kraken_history.py: walk-forward, both halves,
after costs, beating all signals and a random filter without a deeper worst drop), at least 10 sessions of shadow
decisions, and no errors in its last 3 evenings. Live picks go through Patient levels' own rules and caps; the rules
keep first claim on cash and slots; one open Kraken trade to start. Paper only.
"""
import datetime as dt
import json
import math
import os
import random

ROOT = os.path.dirname(os.path.abspath(__file__))
HISTORY = os.path.join(ROOT, "research", "galapagos", "kraken_history.json")
X_NAMES = ["rec_like_now", "rec_n", "t_vs_bar", "agree", "crowd"]
MIN_LABELS = 60


def kcfg(cfg):
    return (cfg or {}).get("kraken") or {}


# ---------------------------------------------------------------------------------------------------- labels
def atr_pct(d, i, n=14):
    """Average true range over n sessions before and including row i, in % of the close (adjusted OHLC frame d)."""
    lo = max(1, i - n + 1)
    trs = []
    for j in range(lo, i + 1):
        h, l, pc = float(d["High"].iloc[j]), float(d["Low"].iloc[j]), float(d["Close"].iloc[j - 1])
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    c = float(d["Close"].iloc[i])
    return 100 * sum(trs) / len(trs) / c if trs and c else None


def label(d, day, cfg=None, max_days=3, rr=1.5, cost_pct=0.2):
    """Patient levels' way on a signal at `day`'s close: buy the next open, stop one ATR below, target rr ATRs above,
    out at the close after max_days sessions. Returns the net % after costs, or None if the window hasn't passed."""
    import pandas as pd
    c = kcfg(cfg).get("label") or {}
    max_days, rr, cost_pct = int(c.get("max_days", max_days)), float(c.get("rr", rr)), float(c.get("cost_pct", cost_pct))
    try:
        i = d.index.get_loc(pd.Timestamp(day))
    except KeyError:
        return None
    if i + max_days >= len(d) or i < 15:
        return None
    a = atr_pct(d, i)
    if not a:
        return None
    entry = float(d["Open"].iloc[i + 1])
    stop, target = entry * (1 - a / 100), entry * (1 + rr * a / 100)
    out = None
    for j in range(i + 1, i + 1 + max_days):
        o, h, l, cl = (float(d[k].iloc[j]) for k in ("Open", "High", "Low", "Close"))
        if j > i + 1 and o <= stop:
            out = o
            break
        if l <= stop:  # if both the stop and the target were reachable on the same day, the stop is assumed first
            out = stop
            break
        if j > i + 1 and o >= target:
            out = o
            break
        if h >= target:
            out = target
            break
        out = cl
    return round((out / entry - 1) * 100 - cost_pct, 3)


# ---------------------------------------------------------------------------------------------------- inputs
def bar(n):
    return round(max(2.0, math.sqrt(2 * math.log(max(int(n), 2)))), 2)


def _t(x):
    n = len(x)
    if n < 2:
        return 0.0
    m = sum(x) / n
    sd = math.sqrt(sum((v - m) ** 2 for v in x) / (n - 1))
    return m / (sd / math.sqrt(n)) if sd > 0 else 0.0


def bucket(day):
    try:
        import conditions
        return conditions.key(conditions.tag(day))
    except Exception:
        return "?"


def inputs(sig, past, same_day, held, n_pairs):
    """The five inputs for one signal. past: [(island, bucket, label)] known before the signal; same_day: [(island,
    ticker)] signals the same session; held: tickers the main book or another island holds."""
    mine = [p for p in past if p[0] == sig["island"]]
    b = sig.get("bucket") or "?"
    like = [p[2] for p in mine if p[1] == b]
    rec = (sum(like) / len(like)) * len(like) / (len(like) + 20) if like else 0.0
    t = _t([p[2] for p in mine])
    agree = len({i for i, tk in same_day if tk == sig["t"] and i != sig["island"]})
    return {"rec_like_now": round(rec, 4), "rec_n": round(math.log1p(len(like)), 4), "t_vs_bar": round(t - bar(n_pairs), 4),
            "agree": agree, "crowd": 1 if sig["t"] in held else 0, "_n_island": len(mine), "_t": round(t, 2), "_like": len(like),
            "_bucket": b}


# ---------------------------------------------------------------------------------------------------- the model
def _sig(z):
    return 1 / (1 + math.exp(-max(-30, min(30, z))))


def fit_logit(X, y, l2=1.0, iters=50):
    """Logistic regression with an intercept, by Newton steps (numpy), standardized inputs. Returns the model dict."""
    import numpy as np
    X, y = np.asarray(X, float), np.asarray(y, float)
    mu, sd = X.mean(0), X.std(0)
    sd[sd == 0] = 1
    Z = np.hstack([np.ones((len(X), 1)), (X - mu) / sd])
    w = np.zeros(Z.shape[1])
    R = np.eye(Z.shape[1]) * l2
    R[0, 0] = 0
    for _ in range(iters):
        p = 1 / (1 + np.exp(-np.clip(Z @ w, -30, 30)))
        g = Z.T @ (p - y) + R @ w
        H = (Z * (p * (1 - p))[:, None]).T @ Z + R
        step = np.linalg.solve(H, g)
        w -= step
        if np.abs(step).max() < 1e-8:
            break
    return {"w": w.tolist(), "mu": mu.tolist(), "sd": sd.tolist(), "a": 1.0, "b": 0.0}


def raw_score(m, x):
    z = m["w"][0] + sum(wi * (xi - mi) / si for wi, xi, mi, si in zip(m["w"][1:], x, m["mu"], m["sd"]))
    return z


def prob(m, x):
    return _sig(m.get("a", 1.0) * raw_score(m, x) + m.get("b", 0.0))


def platt(z, y):
    """Calibration: p = sigmoid(a*z + b) fitted on out-of-sample scores."""
    m = fit_logit([[v] for v in z], y, l2=0.01)
    a = m["w"][1] / m["sd"][0]
    b = m["w"][0] - m["w"][1] * m["mu"][0] / m["sd"][0]
    return a, b


def train(rows):
    """rows: [{"x": [...], "y": 0/1, "day": "YYYY-MM-DD"}] oldest first. Fit on all, calibrate on walk-forward scores
    (each fifth fitted on the earlier rows only). Returns the model, or None under MIN_LABELS."""
    if len(rows) < MIN_LABELS:
        return None
    rows = sorted(rows, key=lambda r: r["day"])
    k = len(rows) // 5
    zs, ys = [], []
    for f in range(1, 5):
        tr, te = rows[:f * k], rows[f * k:(f + 1) * k]
        if len(tr) < 20 or len({r["y"] for r in tr}) < 2:
            continue
        m = fit_logit([r["x"] for r in tr], [r["y"] for r in tr])
        zs += [raw_score(m, r["x"]) for r in te]
        ys += [r["y"] for r in te]
    if len({r["y"] for r in rows}) < 2:
        return None
    m = fit_logit([r["x"] for r in rows], [r["y"] for r in rows])
    if len(zs) >= 20 and len(set(ys)) == 2:
        m["a"], m["b"] = platt(zs, ys)
    m["n"] = len(rows)
    m["base"] = round(sum(r["y"] for r in rows) / len(rows), 3)
    return m


def bet_size(p):
    """The normal-CDF sizing rule: 0 at 50%, rising to 1 as the probability nears certainty."""
    if p <= 0.5:
        return 0.0
    z = (p - 0.5) / math.sqrt(p * (1 - p))
    return round(min(1.0, 2 * 0.5 * (1 + math.erf(z / math.sqrt(2))) - 1), 3)


# ---------------------------------------------------------------------------------------------------- decisions
def ladder_step(cfg, live_bets, live_t, bad_run=False):
    c = kcfg(cfg)
    mult = c.get("ladder", [0.25, 0.5, 0.75, 1.0])
    need = c.get("ladder_bets", [8, 20, 40])
    b = bar(max(2, live_bets))
    step = 0
    for i, n in enumerate(need):
        if live_bets >= n and live_t >= b:
            step = i + 1
    if bad_run:
        step = max(0, step - 1)
    return step, float(mult[min(step, len(mult) - 1)])


def decide(sig, x, model, cfg, island_kind="code", ai_live_signals=0, step_mult=0.25):
    """Take or pass, the size (as a multiple of a normal Patient-levels size) and the top reasons."""
    c = kcfg(cfg)
    reasons = []
    if x.get("crowd"):
        return {"take": False, "p": None, "size": 0.0, "why": ["the same bet is already held (counts once)"]}
    if island_kind == "ai" and ai_live_signals < int(c.get("ai_island_min_live_signals", 30)):
        return {"take": False, "p": None, "size": 0.0,
                "why": [f"an AI island needs {c.get('ai_island_min_live_signals', 30)} live signals first ({ai_live_signals} so far)"]}
    if model is None:
        return {"take": False, "p": None, "size": 0.0, "why": [f"not enough labeled signals yet to trust anyone (needs {MIN_LABELS})"]}
    v = [x[k] for k in X_NAMES]
    p = prob(model, v)
    size = round(bet_size(p) * step_mult, 3)
    if x["_n_island"] >= 1:
        reasons.append(f"record in {x['_bucket']} markets: {x['rec_like_now']:+.2f}% over {x['_like']} signals")
    reasons.append(f"t {x['_t']} vs bar {round(x['_t'] - x['t_vs_bar'], 2)}")
    if x["agree"]:
        reasons.append(f"{x['agree']} other island(s) agree")
    need_p = float(c.get("take_p", 0.55))
    cleared = x["_n_island"] >= 10 and x["t_vs_bar"] >= 0
    take = p >= need_p and size > 0 and cleared
    if not cleared:
        reasons.insert(0, "its island hasn't cleared the luck bar")
    elif p < need_p:
        reasons.insert(0, f"chance {p:.0%} is under {need_p:.0%}")
    return {"take": take, "p": round(p, 3), "size": size if take else 0.0, "why": reasons[:3]}


# ---------------------------------------------------------------------------------------------------- the evening (in islandrun)
def evening(new_sigs, data, raw, F, day, cfg, books):
    """Label what's due, refit, decide on the new code signals. Logs to memory/galapagos/; returns a summary."""
    import islands
    gate = (islands.load("gates.json", {}).get("gates") or {}).get("kraken") or {}
    mode = "live" if gate.get("open") else "shadow"
    labels = islands.load("kraken_labels.json", {"labels": {}})
    L = labels.setdefault("labels", {})
    sigs = islands.read_jsonl("signals.jsonl") + islands.read_jsonl("ai_signals.jsonl")
    done = 0
    for s in sigs:
        if s["id"] in L or s["t"] not in data:
            continue
        v = label(data[s["t"]], s["day"], cfg)
        if v is not None:
            L[s["id"]] = {"y": v, "island": s["island"], "day": s["day"], "bucket": s.get("bucket") or bucket(s["day"])}
            done += 1
    labels["updated"] = day
    islands.save("kraken_labels.json", labels)
    rows, past = [], []
    by_day = {}
    for s in sigs:
        by_day.setdefault(s["day"], []).append((s["island"], s["t"]))
    n_pairs = max(2, len({(s["island"], s["t"]) for s in sigs}))
    for s in sorted(sigs, key=lambda s: s["day"]):
        if s["id"] in L and s.get("x"):
            rows.append({"x": [s["x"][k] for k in X_NAMES], "y": 1 if L[s["id"]]["y"] > 0 else 0, "day": s["day"]})
    model = train(rows)
    islands.save("kraken_model.json", {"model": model, "labels": len(rows), "day": day, "min": MIN_LABELS,
                                       "inputs": X_NAMES})
    for lab in L.values():
        if lab["day"] < day:
            past.append((lab["island"], lab["bucket"], lab["y"]))
    held = {t for b in books.values() for t in (b.get("pos") or {})}
    try:
        st = json.load(open(os.path.join(ROOT, "state.json")))
        held |= {t for t, Lt in ((st.get("book") or {}).get("lots") or {}).items()
                 if any((v or {}).get("qty", 0) > 1e-6 for v in (Lt or {}).values())}
    except Exception:
        pass
    step, mult = ladder_from_log(cfg)
    out, takes = [], 0
    same = [(s["island"], s["t"]) for s in new_sigs]
    for s in new_sigs:
        s["bucket"] = bucket(s["day"])
        x = inputs(s, past, same, held, n_pairs)
        s["x"] = {k: x[k] for k in X_NAMES}
        d = decide(s, x, model, cfg, "code", step_mult=mult)
        takes += d["take"]
        out.append({"id": s["id"], "day": day, "island": s["island"], "t": s["t"], "mode": mode, **d})
    if new_sigs:  # rewrite today's signals with their inputs (the history the model trains on)
        all_sigs = islands.read_jsonl("signals.jsonl")
        xs = {s["id"]: s for s in new_sigs}
        rows_ = [xs.get(s["id"], s) for s in all_sigs]
        os.makedirs(islands.DIR, exist_ok=True)
        with open(islands.path("signals.jsonl"), "w") as fh:
            for r in rows_[-6000:]:
                fh.write(json.dumps(r, separators=(",", ":")) + "\n")
    if out:
        islands.append_jsonl("kraken_log.jsonl", out)
    for f_, k_ in (("kraken_log.jsonl", 6000), ("ai_signals.jsonl", 6000)):
        islands.trim_jsonl(f_, k_)
    if mode == "live":
        q = islands.load("kraken_picks.json", {"picks": []})
        for o in out:
            if o["take"]:
                a = None
                try:
                    import pandas as pd
                    a = atr_pct(data[o["t"]], data[o["t"]].index.get_loc(pd.Timestamp(day)))
                except Exception:
                    pass
                q["picks"].append({"id": o["id"], "t": o["t"], "made": day, "size": o["size"], "why": o["why"], "status": "pending",
                                   "atr_pct": round(a, 2) if a else None})
        q["picks"] = q["picks"][-200:]
        islands.save("kraken_picks.json", q)
    return {"labeled": done, "labels": len(rows), "model": bool(model), "decided": len(out), "takes": takes, "mode": mode,
            "step": step}


def ladder_from_log(cfg):
    """The ladder step from the Kraken's own live record (closed live picks)."""
    import islands
    q = islands.load("kraken_picks.json", {"picks": []})
    res = [p["ret_pct"] for p in q.get("picks") or [] if p.get("status") == "closed" and p.get("ret_pct") is not None]
    bad = len(res) >= 4 and sum(1 for r in res[-4:] if r <= 0) == 4
    return ladder_step(cfg, len(res), _t(res), bad)


def decide_ai(st, sig, cfg, ai_live_signals):
    """An AI island's signal, decided at once (main process). Logs it; returns the decision."""
    import islands
    gate = (islands.gates(st).get("kraken") or {})
    mode = "live" if gate.get("open") else "shadow"
    m = islands.load("kraken_model.json", {}).get("model")
    L = islands.load("kraken_labels.json", {"labels": {}}).get("labels") or {}
    past = [(v["island"], v["bucket"], v["y"]) for v in L.values() if v["day"] < sig["day"]]
    sig["bucket"] = bucket(sig["day"])
    held = set()
    for b in (islands.load("books.json", {}).get("books") or {}).values():
        held |= set((b.get("pos") or {}).keys())
    for sid, b in (islands.load("ai_books.json", {}).get("books") or {}).items():
        if sid != sig["island"]:
            held |= set((b.get("pos") or {}).keys())
    held |= {t for t, Lt in ((st.get("book") or {}).get("lots") or {}).items()
             if any((v or {}).get("qty", 0) > 1e-6 for v in (Lt or {}).values())}
    x = inputs(sig, past, [], held, max(2, len({(v['island'], k.split(':')[1]) for k, v in L.items() if ':' in k})))
    sig["x"] = {k: x[k] for k in X_NAMES}
    _, mult = ladder_from_log(cfg)
    d = decide(sig, x, m, cfg, "ai", ai_live_signals, mult)
    islands.append_jsonl("kraken_log.jsonl", [{"id": sig["id"], "day": sig["day"], "island": sig["island"], "t": sig["t"],
                                                "mode": mode, **d}])
    if mode == "live" and d["take"]:
        q = islands.load("kraken_picks.json", {"picks": []})
        q["picks"].append({"id": sig["id"], "t": sig["t"], "made": sig["day"], "size": d["size"], "why": d["why"], "status": "pending"})
        islands.save("kraken_picks.json", q)
    return d


# ---------------------------------------------------------------------------------------------------- its gate and its page
VM_HISTORY = os.path.join(ROOT, "memory", "galapagos", "kraken_history.json")  # the VM's own monthly rerun


def history_verdict(now=None):
    hs = []
    for f in (HISTORY, VM_HISTORY):
        try:
            hs.append(json.load(open(f)))
        except Exception:
            pass
    if not hs:
        return None, "its history test hasn't run yet (research/kraken_history.py)"
    h = max(hs, key=lambda x: x.get("made") or "")  # the newest run, wherever it ran
    made = h.get("made") or ""
    try:
        age = ((now or dt.datetime.now()).date() - dt.date.fromisoformat(made[:10])).days
    except ValueError:
        age = 999
    if age > 35:
        return None, f"its history test is {age} days old (it's rerun monthly)"
    if h.get("verdict") != "pass":
        return False, f"its history test didn't pass ({h.get('why') or h.get('verdict')}); it keeps logging and is retested monthly"
    return True, f"its history test passed on {made[:10]} ({h.get('why')})"


def shadow_sessions():
    import islands
    return len({r["day"] for r in islands.read_jsonl("kraken_log.jsonl") if r.get("mode") == "shadow"})


def ready(st, cfg, now):
    """The gate for its first live pick: history test passed, 10+ sessions in shadow, no errors in its last 3 evenings."""
    import islands
    ok, why = history_verdict(now)
    if not ok:
        return False, why
    need = int(((islands.cfg_lab(cfg).get("gates") or {}).get("kraken") or {}).get("shadow_sessions", 10))
    n = shadow_sessions()
    if n < need:
        return False, f"{n} of {need} sessions in shadow so far; {why}"
    runs = [r for r in islands.runner_history() if not r.get("skipped")][-3:]
    bad = [r for r in runs if any(str(e).startswith("kraken") for e in r.get("errors") or [])]
    if bad:
        return False, f"the Kraken had errors in {len(bad)} of its last 3 evenings"
    return True, f"{why}; {n} sessions in shadow; no errors in its last 3 evenings"


def view(st, cfg):
    import islands
    log = islands.read_jsonl("kraken_log.jsonl", last=400)
    last_day = max((r["day"] for r in log), default=None)
    today = [r for r in log if r["day"] == last_day]
    m = islands.load("kraken_model.json", {})
    hv, hwhy = history_verdict()
    q = islands.load("kraken_picks.json", {"picks": []}).get("picks") or []
    closed = [p for p in q if p.get("status") == "closed"]
    res = [p.get("ret_pct") or 0 for p in closed]
    step, mult = ladder_from_log(cfg)
    t = round(_t(res), 2)
    return {"day": last_day, "taken": [r for r in today if r.get("take")], "passed": [r for r in today if not r.get("take")][:30],
            "labels": m.get("labels"), "model": bool(m.get("model")), "min_labels": MIN_LABELS,
            "shadow_sessions": shadow_sessions(), "history": {"ok": hv, "why": hwhy}, "live_bets": len(res),
            "live_avg_pct": round(sum(res) / len(res), 2) if res else None, "t": t, "bar": bar(max(2, len(res))),
            "fog": not (len(res) >= 10 and t >= bar(max(2, len(res)))), "step": step, "size_mult": mult,
            "gate": islands.gates(st).get("kraken")}


# ---------------------------------------------------------------------------------------------------- the history test helper
def random_filter_books(signals, take_rate, n=200, seed=7):
    """For the history test: books that take the same share of signals at random (the bar the Kraken must beat)."""
    rnd = random.Random(seed)
    return [[s for s in signals if rnd.random() < take_rate] for _ in range(n)]
