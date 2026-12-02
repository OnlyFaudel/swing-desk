"""Econometrics: what moved each stock, what leads what, and which relationships broke (Faudel, Dec 1 2026: "for every
stock, split each move into what came from the whole market, from the AI-power group, from the uranium price, and from
rates, the dollar and energy prices, so the team knows what's truly stock-specific. Test what leads what (does the term
price or power prices move before our stocks?), check when old relationships break, and re-test when they do. Use the
luck bar on all of it.")

Official daily prices (data/daily, Alpaca adjusted returns), every Saturday before the report:
- Split. Each stock's daily returns over the last year on six factors, taken in order so each one only gets what the
  ones before it didn't explain: the market (SPY), the AI-power group (VST, CEG, TLN, NRG, GEV, VRT), the uranium group
  (CCJ, NXE, UEC, DNN, UUUU; the stock itself left out of its own group), rates (IEF), the dollar (UUP) and energy
  (XLE). The uranium price has no free daily series (Cameco's is monthly), so the uranium group stands in for it day to
  day and the monthly term price is tested on its own below. What's left over is the stock's own move.
- Leads. Does a factor's move today predict our stock tomorrow, or over the next week, beyond today's moves? 2016-26,
  and each half on its own; and does the monthly term price lead the stocks' next month (or the other way round)?
  Every pair is a trial in family econ_leadlag; a lead counts only when it clears max(2, sqrt(2 ln N)) over the whole
  period and points the same way in both halves.
- Breaks. Each stock's sensitivity to the market and to its group over the last 60 days against the last year; a gap of
  3+ standard errors is a broken relationship, and any lead that counted is re-tested on the last year when it happens.
Power prices: no wholesale power price history is collected yet (only grid load), so natural gas (Henry Hub), which sets
most power prices, stands in; ERCOT hub prices are a data request.
Writes memory/econ.json (st["econ_view"] for the team). Paper research only: nothing here changes trading by itself.
"""
import datetime as dt
import json
import math
import os

import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "memory", "econ.json")
OURS = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN", "OKLO", "SMR", "NNE"]
URAN = ["CCJ", "NXE", "UEC", "DNN", "UUUU"]
AIP = ["VST", "CEG", "TLN", "NRG", "GEV", "VRT"]
MACRO = [("rates", "IEF"), ("dollar", "UUP"), ("energy", "XLE")]
ORDER = ["market", "ai_power", "uranium", "rates", "dollar", "energy"]
LEADERS = ["market", "ai_power", "uranium", "rates", "dollar", "energy", "gas", "oil", "vix"]
FAMILY = "econ_leadlag"


def load(end=None):
    import officialdaily as od
    end = end or str(dt.date.today())
    names = sorted(set(OURS + URAN + AIP + ["SPY", "IEF", "UUP", "XLE", "HENRYHUB", "WTI", "^VIX"]))
    return od.load(names, "2016-01-01", end, "ret")


def _group(R, members, me):
    cols = [c for c in members if c != me and c in R]
    return R[cols].mean(axis=1, skipna=True)


def factors(R, me):
    """The six factor return series for stock `me` (groups leave the stock out)."""
    import pandas as pd
    f = pd.DataFrame({"market": R["SPY"], "ai_power": _group(R, AIP, me), "uranium": _group(R, URAN, me)})
    for name, t in MACRO:
        f[name] = R[t]
    return f


def _ols(y, X):
    """Coefficients, residuals, robust (White) standard errors. X includes the constant."""
    XtX = X.T @ X
    inv = np.linalg.pinv(XtX)
    b = inv @ X.T @ y
    e = y - X @ b
    meat = (X * e[:, None]).T @ (X * e[:, None])
    se = np.sqrt(np.maximum(np.diag(inv @ meat @ inv), 0))
    return b, e, se


def split(R, me, days=252, recent=(5, 20)):
    """Variance shares over the last `days` sessions and the last 5 and 20 sessions' moves split by factor."""
    import pandas as pd
    df = pd.concat([R[me].rename("y"), factors(R, me)], axis=1).dropna().iloc[-days:]
    if len(df) < 120:
        return None
    y = df["y"].values
    F = df[ORDER].values.copy()
    Z = np.zeros_like(F)
    for k in range(F.shape[1]):  # each factor keeps only what the earlier ones didn't explain
        if k == 0:
            Z[:, 0] = F[:, 0] - F[:, 0].mean()
            continue
        X = np.column_stack([np.ones(len(F)), Z[:, :k]])
        b, e, _ = _ols(F[:, k], X)
        Z[:, k] = e
    X = np.column_stack([np.ones(len(y)), Z])
    b, e, se = _ols(y, X)
    vy = y.var()
    shares = {ORDER[k]: round(100 * (b[k + 1] ** 2) * Z[:, k].var() / vy, 1) for k in range(len(ORDER))}
    shares["own"] = round(max(0.0, 100 - sum(shares.values())), 1)
    out = {"days": len(y), "shares_pct": shares, "betas": {ORDER[k]: round(float(b[k + 1]), 2) for k in range(len(ORDER))}}
    for n in recent:
        contrib = {ORDER[k]: round(100 * float((b[k + 1] * Z[-n:, k]).sum()), 1) for k in range(len(ORDER))}
        total = round(100 * float(y[-n:].sum()), 1)
        contrib["own"] = round(total - sum(contrib.values()), 1)
        out[f"last{n}"] = {"total_pct": total, **contrib, "to": str(df.index[-1].date())}
    return out


def _leaders(R, me):
    import pandas as pd
    f = factors(R, me)
    lev = pd.DataFrame({"gas": R["HENRYHUB"], "oil": R["WTI"], "vix": R["^VIX"]})
    return pd.concat([f, lev], axis=1)


def lead(R, me, name, horizon=1, start=None, end=None):
    """t of the factor's move today on the stock's next `horizon` days, beyond today's factor move and the stock's own
    move today. (coefficient %, t, days)"""
    import pandas as pd
    L = _leaders(R, me)[name]
    y = R[me]
    fwd = sum(y.shift(-k) for k in range(1, horizon + 1))
    df = pd.concat([fwd.rename("fwd"), L.rename("x"), y.rename("own")], axis=1)
    if start:
        df = df[df.index >= pd.Timestamp(start)]
    if end:
        df = df[df.index <= pd.Timestamp(end)]
    df = df.replace([np.inf, -np.inf], np.nan).dropna()
    if len(df) < 200:
        return None
    X = np.column_stack([np.ones(len(df)), df["x"].values, df["own"].values])
    b, e, se = _ols(df["fwd"].values, X)
    if horizon > 1:  # overlapping windows: widen the error by the overlap (Newey-West-like, conservative)
        se = se * math.sqrt(horizon)
    return round(float(b[1]), 4), round(float(b[1] / se[1]), 2) if se[1] > 0 else None, len(df)


def term_monthly(R, me, reverse=False):
    """Monthly: does the term price change lead the stock's next month (or the stock lead the term price)? (t, months)"""
    import pandas as pd
    try:
        u = json.load(open(os.path.join(ROOT, "memory", "intel", "uranium_price.json")))["long_term"]
    except Exception:
        return None
    term = pd.Series({pd.Timestamp(k + "-01"): float(v) for k, v in u.items()}).sort_index().pct_change()
    m = (1 + R[me].dropna()).resample("MS").prod() - 1
    df = pd.concat([m.rename("s"), term.rename("u")], axis=1).dropna()
    if reverse:
        df = pd.concat([df["u"].shift(-1).rename("y"), df["s"].rename("x")], axis=1).dropna()
    else:
        df = pd.concat([df["s"].shift(-1).rename("y"), df["u"].rename("x")], axis=1).dropna()
    if len(df) < 36:
        return None
    X = np.column_stack([np.ones(len(df)), df["x"].values])
    b, e, se = _ols(df["y"].values, X)
    return (round(float(b[1] / se[1]), 2) if se[1] > 0 else None), len(df)


def breaks(R, me, short=60, long=252):
    """Sensitivity to the market and to the stock's group: last 60 days vs the last year, in standard errors."""
    import pandas as pd
    f = factors(R, me)
    out = {}
    for name in ("market", "uranium" if me in URAN + ["LEU"] else "ai_power"):
        df = pd.concat([R[me].rename("y"), f[name].rename("x")], axis=1).dropna()
        if len(df) < long:
            continue
        res = []
        for w in (short, long):
            d = df.iloc[-w:]
            X = np.column_stack([np.ones(len(d)), d["x"].values])
            b, e, se = _ols(d["y"].values, X)
            res.append((float(b[1]), float(se[1])))
        z = (res[0][0] - res[1][0]) / res[0][1] if res[0][1] > 0 else 0.0
        out[name] = {"beta_60d": round(res[0][0], 2), "beta_1y": round(res[1][0], 2), "z": round(z, 2), "broke": abs(z) >= 3}
    return out


def run(R=None, today=None):
    today = today or dt.date.today()
    R = R if R is not None else load()
    per = {}
    for s in OURS:
        if s in R and R[s].notna().sum() >= 150:
            per[s] = split(R, s)
    tests = []
    for s in OURS:
        if s not in R or R[s].notna().sum() < 400:
            continue
        for name in LEADERS:
            for h in (1, 5):
                full = lead(R, s, name, h)
                a = lead(R, s, name, h, end="2020-12-31")
                b = lead(R, s, name, h, start="2021-01-01")
                if full is None:
                    continue
                tests.append({"stock": s, "leader": name, "horizon_days": h, "coef": full[0], "t": full[1], "days": full[2],
                              "t_2016_20": a[1] if a else None, "t_2021_26": b[1] if b else None})
    for s in URAN + ["LEU"]:
        for rev in (False, True):
            r = term_monthly(R, s, rev)
            if r:
                tests.append({"stock": s, "leader": "stocks lead the term price" if rev else "term price", "horizon_days": 21,
                              "t": r[0], "months": r[1]})
    n = len(tests)
    bar = max(2.0, math.sqrt(2 * math.log(n))) if n > 1 else 2.0

    def counts(x):
        if x.get("t") is None or abs(x["t"]) < bar:
            return False
        if "t_2016_20" not in x:
            return True
        sa, sb = x.get("t_2016_20"), x.get("t_2021_26")
        return sa is not None and sb is not None and sa * x["t"] > 0 and sb * x["t"] > 0
    passed = [x for x in tests if counts(x)]
    brk = {s: breaks(R, s) for s in OURS if s in R and R[s].notna().sum() >= 260}
    retest = []
    for x in passed:  # a lead that counted: does it still hold over the last year?
        if x["leader"] in LEADERS:
            r = lead(R, x["stock"], x["leader"], x["horizon_days"], start=str(today - dt.timedelta(days=365)))
            if r:
                retest.append({**x, "t_last_year": r[1], "still_holds": r[1] is not None and r[1] * x["t"] > 0 and abs(r[1]) >= 1.0})
    out = {"written": str(today), "about": __doc__.split("\n\n")[0], "split": per, "tests": n, "family": FAMILY, "luck_bar": round(bar, 2),
           "leads_that_count": passed, "retest": retest,
           "strongest": sorted(tests, key=lambda x: -abs(x.get("t") or 0))[:12],
           "breaks": {s: v for s, v in brk.items() if any(z.get("broke") for z in v.values())},
           "data_requests": ["ERCOT hub day-ahead price history (the ERCOT key is already on the VM) for a real power-price lead test"]}
    return out


def lines(e):
    """The Saturday report's section, plain words."""
    if not e:
        return ["The econometrics haven't run yet (Saturdays before the report)."]
    out = []
    nice = {"market": "market", "ai_power": "AI-power group", "uranium": "uranium group", "rates": "rates", "dollar": "dollar",
            "energy": "energy", "own": "its own news"}
    for s, v in (e.get("split") or {}).items():
        if not v:
            continue
        sh = v["shares_pct"]
        top = sorted(((k, sh[k]) for k in sh if k != "own"), key=lambda kv: -kv[1])[:2]
        w = v.get("last5") or {}
        moves = ", ".join(f"{nice[k]} {w[k]:+.1f}" for k in ORDER + ["own"] if k in w and abs(w[k]) >= 0.5)
        out.append(f"{s}: over the year {sh['own']:.0f}% of its daily moves were its own; the rest mostly {nice[top[0][0]]} ({top[0][1]:.0f}%)"
                   + (f" and {nice[top[1][0]]} ({top[1][1]:.0f}%)" if top[1][1] >= 3 else "")
                   + (f". This week {w['total_pct']:+.1f}%: {moves}." if w else "."))
    lc = e.get("leads_that_count") or []
    out.append(f"What leads what: {e['tests']} pairs tested, luck bar {e['luck_bar']}. "
               + ("Leads that count (same direction in 2016-20 and 2021-26): " + "; ".join(
                   f"{x['leader']} -> {x['stock']} over {x['horizon_days']} day(s), t {x['t']}" for x in lc[:6]) + "."
                  if lc else "None clears the bar in both halves: no factor reliably moves before our stocks."))
    for x in e.get("retest") or []:
        if not x.get("still_holds"):
            out.append(f"Broke: {x['leader']} -> {x['stock']} no longer holds over the last year (t {x['t_last_year']}); its use is benched until it re-tests.")
    for s, v in (e.get("breaks") or {}).items():
        for k, z in v.items():
            if z.get("broke"):
                out.append(f"Relationship change: {s}'s sensitivity to the {nice.get(k, k)} is {z['beta_60d']} over 60 days vs {z['beta_1y']} over the year "
                           f"({z['z']:+.1f} standard errors).")
    return out


def tick(st, now, post=None):
    """Saturdays from 6 AM, once, before the 9 AM report."""
    if now.weekday() != 5 or now.time() < dt.time(6, 0) or st["flags"].get(f"econ:{now.date()}"):
        return None
    st["flags"][f"econ:{now.date()}"] = True
    e = run(today=now.date())
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(e, open(OUT + ".tmp", "w"), indent=1, default=str)
    os.replace(OUT + ".tmp", OUT)
    try:
        import trialbox
        trialbox.add(FAMILY, 0, f"{e['tests']} lead-lag pairs re-run weekly; {len(e['leads_that_count'])} count", "econ.py", set_total=e["tests"])
    except Exception as ex:
        print("econ trials", type(ex).__name__)
    st["econ_view"] = {"written": e["written"], "lines": lines(e)[:20]}
    if post:
        post(" ".join(lines(e)[:3])[:1100])
    return e
