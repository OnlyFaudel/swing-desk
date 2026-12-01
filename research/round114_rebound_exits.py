"""Round 114: exits for the rebound setups (Faudel, Dec 1 2026, #4): "For the rebound setups, over the full history, compare:
the current +10% target, a trailing stop that lets winners run, and a split (sell half at the target, trail the rest).
Count the trials, use the luck bar, and change nothing unless a new rule clears it."

Setups (today's exits): panic rebound (+10% close or 6 sessions), sharp drop (+10% close or 10 sessions), comeback (15% stop,
20 sessions), fear fading (20 sessions), year-end (to Jan 13). Six new exits each, 30 trials in the family rebound_exits
(luck bar sqrt(2 ln 30) = 2.61):
  trail w   sell at the close when it closes w usual daily moves under its best close since entry (w = 1, 1.5, 2; the
            usual move = median absolute daily return over the 60 sessions before the buy); the time limit stays
  split w   sell half at a +10% close, trail the other half with width w; before +10% the lot keeps today's rules
            (time limit; the comeback keeps its 15% stop in every variant)
Two measurements, both on official prices (Alpaca SIP daily bars, round64_data_official.py) with 0.2% round-trip costs:
  1. The average bet, paired: every signal the rule gave 2016-10-17 to 2026-11-30 (the uncapped run), each lot exited both
     ways; lots bought by one rule in one ISO week are one bet; difference per bet, t-stat across bets, in both halves
     (entries before / from 2021-07-01).
  2. The whole account: the approved live settings (luck-bar tiers, caps 20/30/60, 1x S&P fund, stocks + fund at most 80%
     overnight) with only this setup's exit changed (its tier record also rebuilt with the new exit). A new exit must not
     deepen the account's worst drop.
A new exit passes only if it beats today's on the average bet in both halves, its t on the difference is at or above the
bar, and the account's worst drop is no deeper. Output: research/round114_rebound_exits.json; the 30 trials go to
research/trials_inbox.json. Run on the sandbox or the VM:  python3 research/round114_rebound_exits.py
"""
import datetime as dt
import json
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import earned_sizing as E  # noqa: E402  (loads the official daily data and the simulator)

C, L, O, R, idx, P, CI = E.C, E.L, E.O, E.R, E.idx, E.P, E.CI
USUAL = R.abs().rolling(60, min_periods=20).median().shift(1)
HOLD = {"panic": P['phold'], "sharp": P['shold'], "comeback": P['chold']}
SETUPS = ("panic", "sharp", "comeback", "fear", "yearend")
NAMES = {"panic": "panic rebound", "sharp": "sharp drop", "comeback": "comeback", "fear": "fear fading", "yearend": "year-end"}
WIDTHS = (1.0, 1.5, 2.0)
VARIANTS = [(f"trail {w:g}", w, False) for w in WIDTHS] + [(f"split {w:g}", w, True) for w in WIDTHS]
COST = 0.002
SPLIT_DAY = pd.Timestamp("2021-07-01")
N_TRIALS = len(SETUPS) * len(VARIANTS)
BAR = round(max(2.0, float(np.sqrt(2 * np.log(N_TRIALS)))), 2)


def time_index(k, i0):
    """The time exit (index) of a lot bought on i0 under today's rules."""
    if k in HOLD:
        return i0 + HOLD[k]
    if k == "fear":
        return i0 + int(P['fhold'])
    if k == "yearend":
        d = idx[i0]
        later = idx[idx >= pd.Timestamp(d.year + 1, 1, 13)]
        return int(np.searchsorted(idx, later[0])) if len(later) else len(idx) - 1
    return None


def make_exit(k, w, split):
    """The simulator hook: "hold" | ("sell", px) | ("part", frac)."""
    def f(p, i):
        j = p['j']
        px = C.iat[i, j]
        if np.isnan(px):
            return "hold"
        tx = p.get('x') if k in ("fear", "yearend") else p['i'] + HOLD.get(k, 10 ** 9)
        if k == "comeback":
            stop = p['e'] * P['cstop']
            if L.iat[i, j] <= stop:
                o_ = O.iat[i, j]
                return ("sell", min(stop, o_) if not np.isnan(o_) else stop)
        u = USUAL.iat[p['i'], j]
        u = 0.03 if (np.isnan(u) or u <= 0) else float(u)
        if split and not p.get('half'):
            if px >= p['e'] * 1.10:
                p['half'] = True
                p['best'] = px
                return ("part", 0.5)
            return ("sell", px) if (tx is not None and i >= tx) else "hold"
        p['best'] = max(p.get('best', p['e']), px)
        if px <= p['best'] * (1 - w * u):
            return ("sell", px)
        return ("sell", px) if (tx is not None and i >= tx) else "hold"
    return f


def path_return(k, i0, j, variant=None):
    """One lot on its own (no account): the return after costs under today's exit (variant None) or a variant.
    None if the lot hasn't exited by the end of the data."""
    e = C.iat[i0, j]
    if np.isnan(e) or e <= 0:
        return None
    buy = e * (1 + COST / 2)
    tx = time_index(k, i0)
    if variant is None:
        for i in range(i0 + 1, len(idx)):
            px = C.iat[i, j]
            if np.isnan(px):
                continue
            if k == "comeback":
                stop = e * P['cstop']
                if L.iat[i, j] <= stop:
                    o_ = O.iat[i, j]
                    return min(stop, o_ if not np.isnan(o_) else stop) * (1 - COST / 2) / buy - 1
            if k in ("panic", "sharp") and px >= e * (1 + (P['ptp'] if k == "panic" else P['stp'])):
                return px * (1 - COST / 2) / buy - 1
            if tx is not None and i >= tx:
                return px * (1 - COST / 2) / buy - 1
        return None
    _, w, split = variant
    f = make_exit(k, w, split)
    p = {'j': j, 'e': e, 'i': i0, 'x': tx}
    sold = 0.0
    got = 0.0
    for i in range(i0 + 1, len(idx)):
        act = f(p, i)
        if isinstance(act, tuple) and act[0] == "part":
            got += act[1] * C.iat[i, j] * (1 - COST / 2)
            sold += act[1]
        elif isinstance(act, tuple) and act[0] == "sell":
            got += (1 - sold) * act[1] * (1 - COST / 2)
            return got / buy - 1
    return None


def tstat(x):
    x = np.asarray(x, dtype=float)
    if len(x) < 3 or x.std(ddof=1) == 0:
        return None
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))


def paired(buys, k, variant):
    """Per bet (rule, ISO week): average lot return today vs the variant; the difference and its t, overall and by half."""
    rows = []
    for d, kk, tk, _, _ in buys.itertuples(index=False):
        if kk != k or tk not in CI:
            continue
        i0 = int(np.searchsorted(idx, pd.Timestamp(d)))
        base = path_return(k, i0, CI[tk])
        var = path_return(k, i0, CI[tk], variant)
        if base is None or var is None:
            continue
        wk = pd.Timestamp(d).isocalendar()
        rows.append({"bet": f"{wk[0]}-W{wk[1]:02d}", "d": pd.Timestamp(d), "tk": tk, "base": base, "var": var})
    if not rows:
        return {"lots": 0, "bets": 0}
    df = pd.DataFrame(rows)
    g = df.groupby("bet").agg(d=("d", "min"), base=("base", "mean"), var=("var", "mean"), lots=("tk", "count"))
    g["diff"] = g["var"] - g["base"]

    def part(x):
        return {"bets": int(len(x)), "base_pct": round(float(x["base"].mean() * 100), 2) if len(x) else None,
                "new_pct": round(float(x["var"].mean() * 100), 2) if len(x) else None,
                "diff_pct": round(float(x["diff"].mean() * 100), 2) if len(x) else None,
                "t": round(tstat(x["diff"]), 2) if tstat(x["diff"]) is not None else None}
    out = {"lots": int(len(df)), **part(g), "first_half": part(g[g["d"] < SPLIT_DAY]), "second_half": part(g[g["d"] >= SPLIT_DAY])}
    return out


def account(k, variant, start, base_rec=None):
    """The approved live settings with only setup k's exit changed (its record rebuilt with the same exit)."""
    ex = {k: make_exit(k, variant[1], variant[2])} if variant else {}
    unc = E.run(start, dict(E.BASE, _used={}, exits=ex))
    res = E.run(start, dict(E.APPROVED, _used={}, exits=ex, ext_rec=unc['rec']))
    st = E.stats(res)
    return {"cagr_19_26": st["cagr_19_26"], "worst_drop_19_26": st["worst_drop_19_26"], "cagr_16_26": st["full_2016_26"]["cagr"],
            "worst_drop_16_26": st["full_2016_26"]["worst_drop"], "jan28_to_nov20_2026": st["jan28_to_nov20_2026"]}, unc


def uuuu_example(variant):
    """Our Nov 20 UUUU panic buy at $4.94 (sold Nov 27 at $5.47, +10.7%): what each exit would have done on daily closes."""
    if "UUUU" not in CI:
        return None
    i0 = int(np.searchsorted(idx, pd.Timestamp("2026-11-20")))
    if idx[i0] != pd.Timestamp("2026-11-20"):
        return None
    r = path_return("panic", i0, CI["UUUU"], variant)
    return round(r * 100, 1) if r is not None else "still open"


if __name__ == "__main__":
    t0 = time.time()
    start = str(max(pd.Timestamp("2016-01-01"), E.sma.first_valid_index()).date())
    if os.environ.get("TIMING") == "1":
        a, _ = account("panic", None, start)
        print("one account run pair:", round(time.time() - t0), "s", a)
        sys.exit(0)
    base_acct, base_unc = account(None, None, start)
    buys = base_unc["buys"]
    print(f"baseline account: {base_acct} ({time.time() - t0:.0f}s)", flush=True)
    out = {"written": time.strftime("%Y-%m-%d %H:%M"), "start": start, "end": str(idx[-1].date()), "family": "rebound_exits",
           "trials": N_TRIALS, "bar": BAR, "cost_round_trip": COST, "halves": f"entries before / from {SPLIT_DAY.date()}",
           "baseline_account": base_acct, "setups": {}, "passed": [],
           "uuuu_nov20": {"today": uuuu_example(None), **{v[0]: uuuu_example(v) for v in VARIANTS}}}
    for k in SETUPS:
        out["setups"][k] = {"name": NAMES[k], "today": "", "variants": {}}
        for v in VARIANTS:
            t1 = time.time()
            pr = paired(buys, k, v)
            if pr.get("bets", 0) == 0:
                out["setups"][k]["variants"][v[0]] = {"paired": pr, "verdict": "no signals"}
                continue
            acct, _ = account(k, v, start)
            fh, sh = pr["first_half"], pr["second_half"]
            ok = (pr.get("t") is not None and pr["t"] >= BAR and (fh.get("diff_pct") or 0) > 0 and (sh.get("diff_pct") or 0) > 0
                  and acct["worst_drop_16_26"] >= base_acct["worst_drop_16_26"] - 0.05
                  and acct["worst_drop_19_26"] >= base_acct["worst_drop_19_26"] - 0.05)
            why = ("passes: beats today's exit in both halves, t at or above the bar, no deeper worst drop" if ok else
                   "fails: " + "; ".join(x for x in [
                       f"t {pr.get('t')} under the bar {BAR}" if (pr.get("t") is None or pr["t"] < BAR) else "",
                       "loses to today's exit in the first half" if (fh.get("diff_pct") or 0) <= 0 else "",
                       "loses to today's exit in the second half" if (sh.get("diff_pct") or 0) <= 0 else "",
                       "deeper worst drop" if (acct["worst_drop_16_26"] < base_acct["worst_drop_16_26"] - 0.05
                                               or acct["worst_drop_19_26"] < base_acct["worst_drop_19_26"] - 0.05) else ""] if x))
            out["setups"][k]["variants"][v[0]] = {"paired": pr, "account": acct, "passes": ok, "verdict": why}
            if ok:
                out["passed"].append({"setup": k, "exit": v[0], "t": pr["t"], "diff_pct": pr["diff_pct"]})
            print(f"{k:9s} {v[0]:9s} bets {pr['bets']:4d} today {pr['base_pct']:+6.2f}% new {pr['new_pct']:+6.2f}% diff {pr['diff_pct']:+6.2f}% "
                  f"t {pr['t']} | halves {fh.get('diff_pct')} / {sh.get('diff_pct')} | acct {acct['cagr_19_26']}%/yr worst "
                  f"{acct['worst_drop_19_26']}% (16-26 {acct['cagr_16_26']}%, {acct['worst_drop_16_26']}%) | {'PASS' if ok else 'fail'} "
                  f"({time.time() - t1:.0f}s)", flush=True)
    json.dump(out, open(os.path.join(HERE, "round114_rebound_exits.json"), "w"), indent=1, default=str)
    ib = os.path.join(HERE, "trials_inbox.json")
    d = json.load(open(ib))
    items = d.get("items") if isinstance(d.get("items"), list) else d.setdefault("entries", [])
    rid = "chat-2026-12-01-round114"
    if not any(x.get("id") == rid for x in items):
        items.append({"id": rid, "at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "by": "chat", "family": "rebound_exits",
                      "n": N_TRIALS, "what": "round 114: 5 rebound setups x 6 exits (trailing stop at 1/1.5/2 usual daily moves "
                      "under the best close; split: half at +10%, trail the rest) vs today's exits, official prices 2016-10-17 "
                      "to 2026-11-30, 0.2% costs, paired per bet + whole account (approved live settings)",
                      "verdict": ("passed: " + ", ".join(f"{p['setup']} {p['exit']}" for p in out["passed"])) if out["passed"]
                      else "none passed: today's exits stay", "for": "Faudel Dec 1 #4"})
        json.dump(d, open(ib, "w"), indent=1)
    print("done", round(time.time() - t0), "s; passed:", out["passed"])
