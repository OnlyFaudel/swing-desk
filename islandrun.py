"""The Galápagos code islands' evening run, the morning orders and the history test (islands.py has the books and gates).

  python3 islandrun.py evening   after the official daily prices are in (the bot starts it from 6:40 PM on trading days)
  python3 islandrun.py morning   9:35 AM, live mode only: the planned buys and sells go to the lab's paper account

A code species is a fixed rule on the Pattern Lab's daily features (pattern_lab.FEATURES), on official prices only
(officialdaily: Alpaca daily bars, split-adjusted; never Yahoo): up to 4 conditions met at a session's close -> buy at the
next session's open, sell at the open `horizon` sessions after the entry (or the open after a close below the stop).
Each position is size_pct of the island's equity, at most max_open at once, cash that settles the next session, real
costs (islands.buy / islands.sell). The same code runs the history test at birth (simulate), so live and history match.

Shadow mode (until phase 2's gate opens): the evening fills each planned order at that session's official open, with
costs, and nothing goes to Alpaca. Live mode: the morning sends the orders to the lab account; the evening applies the
real fills (plus half the spread, since paper fills skip it) and checks that the islands' books add up to Alpaca's.
Every new signal also goes to the Kraken (kraken.py), which logs a take-or-pass decision on it.

The hand-over from shadow to live (Dec 6 2026): a position knows whether the lab account really holds it ("real": set
only when its buy came back as a fill). A position bought on paper before the island went live stays on paper to its
exit: it leaves at the official open like every shadow exit and is never sent to Alpaca as a sell (the account holds no
such shares, and on a paper account a sell with nothing behind it opens a short). Only real positions count when the
books are checked against the account, and a morning sell never goes past what the account holds.
"""
import datetime as dt
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
import islands  # noqa: E402

FIELDS = ("open", "high", "low", "close", "volume", "ret", "ron")


def cfg_load():
    return json.load(open(os.path.join(ROOT, "config.json")))


# ---------------------------------------------------------------------------------------------------- data
def universe(cfg, which):
    import pattern_lab
    u = pattern_lab.universe(cfg)
    return list(u.get(which) or u["all"])


def frames(tickers, start, end=None):
    """{ticker: DataFrame(Open, High, Low, Close, Volume)} on official daily prices, split-adjusted with the adjusted
    returns (the raw close times the adjustment), plus SPY and ^VIX (the VIX as late as Cboe's file really has it)."""
    import officialdaily as od
    import pandas as pd
    names = sorted(set(tickers) | {"SPY", "^VIX"})
    W = {f: od.load(names, start, end, f) for f in FIELDS}
    if W["close"].empty:
        return {}, None
    close, ret = W["close"], W["ret"]
    out, raw = {}, {}
    for t in names:
        if t not in close or close[t].dropna().empty:
            continue
        c = close[t]
        if t == "^VIX":  # Cboe's history file gets a day's close after the evening run (officialdaily.AVAILABLE, measured in
            v = c.shift(od.AVAILABLE.get("^VIX", 1)).ffill()  # data/daily/_arrivals.json), so the evening and the history test
            # both use the last close the run could really have. Round 159 (Dec 7): with the same day's close the Fear
            # Relief Buyer's history doubles, so the delay is worth removing once a permitted source or a pre-open pass has it.
            out[t] = pd.DataFrame({"Open": v, "High": v, "Low": v, "Close": v, "Volume": 0.0}).dropna(subset=["Close"])
            continue
        r = ret[t] if t in ret else c.pct_change()
        ok = c.notna()
        adj = (1 + r.where(ok).fillna(0)).cumprod()
        k = (adj / c).where(ok)
        k = k * (c.dropna().iloc[-1] / adj[c.dropna().index[-1]])  # scaled so the latest adjusted close is the real close
        d = pd.DataFrame({"Open": W["open"][t] * k, "High": W["high"][t] * k, "Low": W["low"][t] * k, "Close": c * k,
                          "Volume": W["volume"][t]}).dropna(subset=["Close"])
        if len(d) >= 60:
            out[t] = d
            raw[t] = pd.DataFrame({"open": W["open"][t], "close": c, "ret": r, "ron": W["ron"][t] if t in W["ron"] else None}).dropna(subset=["open", "close"])
    return out, raw


def features_for(data):
    import pattern_lab
    if "SPY" not in data or "^VIX" not in data:
        return {}
    ctx = pattern_lab.context(data)
    return {t: pattern_lab.features(d, ctx) for t, d in data.items() if t not in ("SPY", "^VIX")}


def signal_table(spec, F):
    """Every day each ticker met the rule (vectorized, for the history test): {day: [(ticker, rank value)]}."""
    import numpy as np
    import pattern_lab
    rule = spec["rule"]
    rk = (rule.get("rank") or {}).get("f")
    out = {}
    for t in rule.get("tickers") or universe_cache.get(rule.get("universe", "all")) or []:
        f = F.get(t)
        if f is None:
            continue
        m = pattern_lab.mask(f, rule["conditions"])
        vals = f[rk].to_numpy() if rk in f else np.zeros(len(f))
        for i in np.flatnonzero(m):
            v = vals[i]
            out.setdefault(str(f.index[i].date()), []).append((t, 0.0 if np.isnan(v) else float(v)))
    return out


def signals_on(spec, F, day):
    """Tickers whose rule is met at `day`'s close, best first (the rank feature, if the rule has one)."""
    import numpy as np
    import pandas as pd
    import pattern_lab
    rule = spec["rule"]
    rev = (rule.get("rank") or {}).get("order", "asc") == "desc"
    if spec.get("_table") is not None:
        return [t for t, _ in sorted(spec["_table"].get(str(day), []), key=lambda x: x[1], reverse=rev)]
    ts = pd.Timestamp(day)
    hits = []
    for t in rule.get("tickers") or universe_cache.get(rule.get("universe", "all")) or []:
        f = F.get(t)
        if f is None or ts not in f.index:
            continue
        row = f.loc[[ts]]
        if bool(pattern_lab.mask(row, rule["conditions"])[0]):
            rk = rule.get("rank") or {}
            v = row[rk["f"]].iloc[0] if rk.get("f") in row else 0.0
            hits.append((t, float(v) if not np.isnan(v) else 0.0))
    return [t for t, _ in sorted(hits, key=lambda x: x[1], reverse=rev)]


universe_cache = {}


def snapshot(F, t, day, fields=("ret_1d", "ret_5d", "ret_20d", "dist_20d", "dist_50d", "dist_200d", "rsi14", "vol_ratio",
                                 "range_ratio", "off_high_252d", "spy_dist_200d", "vix", "basket_ret_5d", "rel_5d")):
    """The signal's features at its close (percentages and ratios only), for the Kraken."""
    import math
    import pandas as pd
    f = F.get(t)
    if f is None or pd.Timestamp(day) not in f.index:
        return {}
    row = f.loc[pd.Timestamp(day)]
    return {k: round(float(row[k]), 3) for k in fields if k in row and not (isinstance(row[k], float) and math.isnan(row[k]))}


# ---------------------------------------------------------------------------------------------------- one island, one session
def step(sid, spec, book, day, data_day, F, cfg, mode, spreads=None, next_day=None, paper_plan=False):
    """Process one session for a code island (live mode applies the real fills in reconcile first).
    data_day: {ticker: {"open", "close"}} official prices for `day`. Returns (fills, new_signals).
    paper_plan: the plan in the book was made while the island was still on paper (its first live evening), so its
    buys fill on paper one last time; the plans made from this evening on go to the lab account."""
    rule = spec["rule"]
    fills, sigs = [], []
    plan = book.setdefault("plan", {"buy": [], "sell": []})
    on_paper = mode == "shadow" or paper_plan
    if not on_paper and (plan.get("buy") or any((book["pos"].get(t) or {}).get("real") for t in plan.get("sell") or [])):
        book["stale_plans"] = int(book.get("stale_plans", 0)) + 1  # orders the morning never sent are stale: start over
    for t in list(plan.get("sell") or []):  # exits planned last evening, at today's open: every paper position (all of
        d = data_day.get(t) or {}           # them in shadow; in live mode the ones bought before the island went live)
        p = book["pos"].get(t)
        if p and not p.get("real") and d.get("open") and d.get("ron") is not None:
            gross = p["val"] * (1 + float(d["ron"]))  # last close's value times the overnight move (split-safe)
            tr = islands.sell(book, t, gross, day, islands.half_spread_pct(t, cfg, spreads), cfg, p.get("exit_why") or "time")
            if tr:
                fills.append({"side": "sell", **tr})
    if not on_paper:
        book["plan"] = plan = {"buy": [], "sell": []}
    if on_paper:
        for b in list(plan.get("buy") or []):  # entries planned last evening, at today's open
            px = (data_day.get(b["t"]) or {}).get("open")
            if not px:
                continue
            p = islands.buy(book, b["t"], b["usd"], px, day, islands.half_spread_pct(b["t"], cfg, spreads),
                            {"exit_on": islands.sessions_after(day, int(rule.get("horizon", 5))), "why": b.get("why", ""),
                             "signal": b.get("signal"), "stop": None})
            if p:
                if rule.get("stop_pct"):
                    p["stop"] = round(p["px"] * (1 - float(rule["stop_pct"]) / 100), 4)
                fills.append({"side": "buy", "t": b["t"], "usd": p["cost"], "day": day})
        book["plan"] = plan = {"buy": [], "sell": []}
    islands.revalue(book, data_day, day)
    closes = {t: v.get("close") for t, v in data_day.items() if v.get("close")}
    # exits for tomorrow's open: the holding period is up, or the close fell through the stop
    nxt = next_day or islands.sessions_after(day, 1)
    for t, p in book["pos"].items():
        c = closes.get(t)
        if p.get("exit_on") and p["exit_on"] <= nxt:
            p["exit_why"] = f"held {rule.get('horizon')} sessions"
            plan["sell"].append(t)
        elif p.get("stop") and p.get("val") and p["val"] / p["qty"] < p["stop"]:
            p["exit_why"] = "closed below its stop"
            plan["sell"].append(t)
    # new signals at today's close -> buys at tomorrow's open
    eq = islands.equity(book, closes)
    slots = int(rule.get("max_open", 5)) - (len(book["pos"]) - len(plan["sell"]))
    cash = islands.free_cash(book, nxt)
    for t in signals_on(spec, F, day):
        if slots <= 0:
            break
        if t in book["pos"] and (t not in plan["sell"] or (mode == "live" and not book["pos"][t].get("real"))):
            continue  # still held (a paper position leaving tomorrow can't be rebought for real the same morning: its
            #           paper exit is booked in the evening, after the real fill would have to land in the book)
        usd = min(eq * float(rule.get("size_pct", 20)) / 100, cash)
        if usd < 25:
            break
        sig_id = f"{sid}:{t}:{day}"
        plan["buy"].append({"t": t, "usd": round(usd, 2), "signal": sig_id, "why": spec.get("does", "")[:120]})
        sigs.append({"id": sig_id, "island": sid, "t": t, "day": str(day), "horizon": int(rule.get("horizon", 5)),
                     "kind": "code", "features": snapshot(F, t, day)})
        cash -= usd
        slots -= 1
    islands.mark(book, closes, day)
    return fills, sigs


# ---------------------------------------------------------------------------------------------------- history (births)
def simulate(spec, data, raw, F, start, end, cfg, slice_usd=5000.0):
    """The same rule run day by day over history: the book, its trades and its daily equity. Shadow-style fills at the
    official open with the same costs as live."""
    import pandas as pd
    spec = dict(spec)
    spec["_table"] = signal_table(spec, F)
    book = islands.new_book(slice_usd, start)
    days = [d for d in data["SPY"].index if pd.Timestamp(start) <= d <= pd.Timestamp(end)]
    sess = [str(d.date()) for d in days]
    curve = []
    for i, d in enumerate(days):
        day = sess[i]
        dd = {}
        for t, r in raw.items():
            if d in r.index:
                row = r.loc[d]
                dd[t] = {"open": float(row["open"]), "close": float(row["close"]),
                         "ret": None if row["ret"] != row["ret"] else float(row["ret"]),
                         "ron": None if row["ron"] != row["ron"] else float(row["ron"])}
        nxt = sess[i + 1] if i + 1 < len(sess) else islands.sessions_after(day, 1)
        step(spec["id"], spec, book, day, dd, F, cfg, "shadow", next_day=nxt)
        curve.append((day, book["marks"][-1][1] if book["marks"] else book["start"]))
    return book, curve


def halves(book, curve):
    import math
    out = {}
    for name, a, b in (("2016-20", "2016-01-01", "2020-12-31"), ("2021-26", "2021-01-01", "2026-12-31")):
        tr = [t for t in book["trades"] if a <= t["in"] <= b]
        cv = [v for d, v in curve if a <= d <= b]
        rets = [t["ret_pct"] for t in tr]
        yrs = max(len(cv) / 252, 0.5)
        tot = (cv[-1] / cv[0] - 1) * 100 if len(cv) > 1 else 0.0
        out[name] = {"trades": len(tr), "ret_pct": round(tot, 2), "per_year_pct": round(((1 + tot / 100) ** (1 / yrs) - 1) * 100, 2),
                     "worst_pct": islands.worst_drop(cv), "avg_pct": round(sum(rets) / len(rets), 3) if rets else None,
                     "t": islands.tstat(rets), "won_pct": round(100 * sum(1 for r in rets if r > 0) / len(rets)) if rets else None}
    rets = [t["ret_pct"] for t in book["trades"]]
    out["all"] = {"trades": len(rets), "t": islands.tstat(rets), "avg_pct": round(sum(rets) / len(rets), 3) if rets else None,
                  "view_1000": islands.view_1000(book["trades"]) if rets else None}
    return out


def hold_curve(data, tickers, days):
    """The same money split equally over every stock of a field on the first day and left alone: [(day, value)] from 1,
    and how many stocks. A stock listed later waits in cash until its first day."""
    cols = []
    for t in tickers:
        d = data.get(t)
        if d is None:
            continue
        c = d["Close"].reindex(days)
        first = c.first_valid_index()
        if first is None:
            continue
        cols.append((c / c[first]).ffill().fillna(1.0))
    if not cols:
        return [], 0
    total = sum(cols) / len(cols)
    return [(str(d.date()), float(x)) for d, x in total.items()], len(cols)


def _day_t(by_day):
    """(t, mean, days) of values averaged within each buy day first (trades bought the same day are one bet)."""
    import math
    x = [sum(v) / len(v) for v in by_day.values()]
    if not x:
        return None, None, 0
    m = sum(x) / len(x)
    if len(x) < 3:
        return None, round(m, 3) + 0.0, len(x)
    sd = (sum((v - m) ** 2 for v in x) / (len(x) - 1)) ** 0.5
    return (round(m / (sd / math.sqrt(len(x))), 2) if sd > 1e-9 else None), round(m, 3) + 0.0, len(x)


def vs_hold(spec, book, curve, data, cfg):
    """An island's history next to just holding its field (Faudel, Dec 3 2026: "2021-26 was a huge run for nuclear
    stocks, so +189% only counts as skill if it beat holding them."). Per half and overall:
      hold      the field bought equally on the first day and left alone (return, per year, worst drop), no costs
      beat_hold did the island's slice end above it?
      and each trade's average, by buy day, taken apart:
        any_day_pct   what the field made over the island's holding time from any day's open (riding the field)
        timing_pct/t  what the field made from the island's buy days, minus that (choosing the days)
        picking_pct/t the island's trades minus the field over the same days (choosing the stocks)
        edge_pct/t    timing + picking together: the island's trades minus the field on any day
    An edge is timing + picking; the luck bar belongs on those, not on the trade's average alone."""
    import pandas as pd
    rule = spec["rule"]
    field = list(rule.get("tickers") or universe(cfg, rule.get("universe") or "all"))
    opens = pd.DataFrame({t: data[t]["Open"] for t in field if t in data})
    hz = int(rule.get("horizon") or 10)
    fwd = (opens.shift(-hz) / opens - 1).mean(axis=1) * 100
    sess = data["SPY"].index
    out = {}
    for name, a, b in (("2016-20", "2016-01-01", "2020-12-31"), ("2021-26", "2021-01-01", "2026-12-31"), ("all", "2016-01-01", "2026-12-31")):
        days = sess[(sess >= a) & (sess <= b)]
        hc, n = hold_curve(data, field, days)
        hv, cv = [v for _, v in hc], [v for d, v in curve if a <= d <= b]
        if len(hv) < 2 or len(cv) < 2:
            continue
        yrs = max(len(hv) / 252, 0.5)
        tot, mine = (hv[-1] / hv[0] - 1) * 100, (cv[-1] / cv[0] - 1) * 100
        any_day = fwd.reindex(days).dropna()
        any_day = float(any_day.mean()) if len(any_day) else 0.0
        pick, alone, timing, edge = {}, {}, {}, {}
        for t in book["trades"]:
            if not (a <= t["in"] <= b):
                continue
            try:
                w = (opens.loc[pd.Timestamp(t["out"])] / opens.loc[pd.Timestamp(t["in"])] - 1).dropna() * 100
            except KeyError:
                continue
            if not len(w):
                continue
            pick.setdefault(t["in"], []).append(t["ret_pct"] - float(w.mean()))
            alone.setdefault(t["in"], []).append(t["ret_pct"])
            edge.setdefault(t["in"], []).append(t["ret_pct"] - any_day)
            timing[t["in"]] = [float(w.mean()) - any_day]
        tp, mp, nd = _day_t(pick)
        te, me, _ = _day_t(edge)
        ta, ma, _ = _day_t(alone)
        tt, mt, _ = _day_t(timing)
        out[name] = {"hold": {"ret_pct": round(tot, 2), "per_year_pct": round(((1 + tot / 100) ** (1 / yrs) - 1) * 100, 2),
                              "worst_pct": islands.worst_drop(hv), "stocks": n},
                     "slice_pct": round(mine, 2), "beat_hold": bool(mine > tot), "buy_days": nd, "trade_pct": ma, "trade_t": ta,
                     "any_day_pct": round(any_day, 3), "timing_pct": mt, "timing_t": tt, "picking_pct": mp, "picking_t": tp,
                     "edge_pct": me, "edge_t": te}
    return out


def daily_returns(curve):
    out, prev = {}, None
    for d, v in curve:
        if prev:
            out[d] = v / prev - 1
        prev = v
    return out


def corr(a, b):
    ks = [k for k in a if k in b]
    if len(ks) < 60:
        return 0.0
    x, y = [a[k] for k in ks], [b[k] for k in ks]
    mx, my = sum(x) / len(x), sum(y) / len(y)
    sx = sum((v - mx) ** 2 for v in x) ** 0.5
    sy = sum((v - my) ** 2 for v in y) ** 0.5
    return round(sum((p - mx) * (q - my) for p, q in zip(x, y)) / (sx * sy), 3) if sx and sy else 0.0


# ---------------------------------------------------------------------------------------------------- the evening run
def evening(today=None, cfg=None):
    cfg = cfg or cfg_load()
    t0 = time.time()
    gates = islands.load("gates.json", {}).get("gates") or {}
    mode = "live" if (gates.get("phase2") or {}).get("open") else "shadow"
    run = {"date": None, "mode": mode, "ok": False, "errors": [], "signals": 0, "fills": 0}
    try:
        species = {k: v for k, v in islands.code_species().items()}
        reg = islands.load("registry.json", {"species": {}})
        tick = sorted({t for s in species.values() for t in (s["rule"].get("tickers") or universe(cfg, s["rule"].get("universe", "all")))})
        for w in ("nuclear", "related", "all"):
            universe_cache[w] = universe(cfg, w)
        today = today or dt.date.today()
        data, raw = frames(tick, str(today - dt.timedelta(days=460)), str(today))
        _mem(run)
        if not data or "SPY" not in data:
            run["note"] = "no official prices yet"
            return finish(run, t0)
        day = str(data["SPY"].index[-1].date())
        run["date"] = day
        if day != str(today):
            run["note"] = f"official prices end {day}, not today: nothing to do yet"
            run["ok"] = True
            run["skipped"] = True
            return finish(run, t0, record=False)
        bk = islands.load("books.json", {"books": {}})
        if bk.get("day") == day:
            run["note"] = "already ran for this session"
            run["ok"] = True
            run["skipped"] = True
            return finish(run, t0, record=False)
        F = features_for(data)
        _mem(run)
        spreads = {}
        try:
            sp = json.load(open(os.path.join(ROOT, "data", "labs", "spreads.json")))
            spreads = {t: (v.get("open_pct") or v.get("median_pct")) for t, v in (sp.get("tickers") or sp).items() if isinstance(v, dict)}
        except Exception:
            pass
        dd = {}
        for t, r in raw.items():
            if len(r) and str(r.index[-1].date()) == day:
                row = r.iloc[-1]
                dd[t] = {"open": float(row["open"]), "close": float(row["close"]),
                         "ret": None if row["ret"] != row["ret"] else float(row["ret"]),
                         "ron": None if row["ron"] != row["ron"] else float(row["ron"])}
        slice_usd = float(islands.cfg_lab(cfg).get("slice_usd", 5000))
        books = bk.get("books") or {}
        new_sigs = []
        if mode == "live":
            try:  # the code islands' fills, and the AI islands' once their own gate is open; then the books against Alpaca's
                ai_bk = islands.load("ai_books.json", {"books": {}})
                ai_live = bool((gates.get("ai") or {}).get("open"))
                gap = reconcile([books] + ([ai_bk.setdefault("books", {})] if ai_live else []), day, cfg, spreads)
                if ai_live:
                    islands.save("ai_books.json", ai_bk)
                run["recon_gap_pct"] = gap
            except Exception as e:
                run["errors"].append(f"reconcile: {islands.err(e)}")
        for sid, spec in species.items():
            benched = (reg.get("species", {}).get(sid) or {}).get("status") == "benched" or spec.get("status") == "benched"
            book = books.setdefault(sid, islands.new_book(slice_usd, day))
            was = book.get("mode")
            book["mode"] = "shadow" if benched else mode  # a benched species keeps being graded on paper, never live
            try:  # its first live evening: last evening's plan was made on paper and fills on paper one last time
                f, s = step(sid, spec, book, day, dd, F, cfg, book["mode"], spreads, paper_plan=book["mode"] == "live" and was != "live")
                run["fills"] += len(f)
                new_sigs += s
            except Exception as e:
                run["errors"].append(f"{sid}: {islands.err(e)}")
        islands.save("books.json", {"books": books, "day": day, "closes_day": day, "mode": mode})
        if new_sigs:
            islands.append_jsonl("signals.jsonl", new_sigs)
        run["signals"] = len(new_sigs)
        try:  # the Kraken: label what's due, refit, and log a take-or-pass on each new signal (shadow until its gate opens)
            import kraken
            kr = kraken.evening(new_sigs, data, raw, F, day, cfg, books)
            _mem(run)
            run["kraken"] = kr
        except Exception as e:
            run["errors"].append(f"kraken: {islands.err(e)}")
            print(islands.tb(), file=sys.stderr)
        run["ok"] = not run["errors"]
    except Exception as e:
        run["errors"].append(f"run: {islands.err(e, 200)}")
        print(islands.tb(), file=sys.stderr)
    return finish(run, t0)


def _mem(run):
    """The machine's free memory at one of the runner's heavy points; the lowest is kept (the gate's true low)."""
    try:
        import memmeter
        a = memmeter.avail_mb()
        if a is not None:
            run["avail_min_mb"] = min(run.get("avail_min_mb") or a, a)
    except Exception:
        pass


def finish(run, t0, record=True):
    import memmeter
    _mem(run)
    run["seconds"] = round(time.time() - t0, 1)
    run["peak_mb"] = memmeter.peak_self_mb()
    run["at"] = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    if record:
        h = islands.load("runs.json", {"runs": []})
        h["runs"] = (h.get("runs") or [])[-120:] + [run]
        islands.save("runs.json", h)
    print(json.dumps(run, default=str)[:600], flush=True)
    return run


# ---------------------------------------------------------------------------------------------------- live mode
def morning(cfg=None, st=None, broker=None):
    """Live only: send the planned exits and entries to the lab's paper account (sells first, then buys). Only real
    positions are sold there, and never more than the account holds; a paper position's exit stays in the plan for the
    evening, which fills it on paper at the official open."""
    cfg = cfg or cfg_load()
    gates = islands.load("gates.json", {}).get("gates") or {}
    if not (gates.get("phase2") or {}).get("open"):
        print("morning: phase 2's gate is closed, nothing to send (shadow mode)")
        return {"sent": 0, "mode": "shadow"}
    stamp = lambda: dt.datetime.now().strftime("%Y-%m-%d %H:%M")

    def done(out):  # every live morning leaves a record, also one that couldn't start (the bot reports its errors once)
        h = islands.load("mornings.json", {"runs": []})
        h["runs"] = (h.get("runs") or [])[-60:] + [out]
        islands.save("mornings.json", h)
        print(json.dumps(out)[:400], flush=True)
        return out
    if broker is None:
        try:
            import labbroker
            st = st or json.load(open(os.path.join(ROOT, "state.json")))
            broker = labbroker.LabBroker(st)
        except Exception as e:
            return done({"sent": 0, "errors": [f"the lab's broker couldn't start, so nothing was sent: {islands.err(e, 160)}"],
                         "mode": "live", "at": stamp()})
    bk = islands.load("books.json", {"books": {}})
    sent, errors = 0, []
    reg = islands.load("registry.json", {"species": {}})
    try:
        left = {t: float(q) for t, q in (broker.positions() or {}).items()}  # what the account holds, counted down as we sell
    except Exception as e:
        left = None
        errors.append(f"the lab account's positions couldn't be read, so nothing was sent: {islands.err(e, 120)}")
    for sid, book in (bk.get("books") or {}).items():
        if left is None:
            break
        if book.get("mode") == "shadow" or (reg.get("species", {}).get(sid) or {}).get("status") == "benched":
            continue  # benched species stay on paper in shadow
        plan = book.get("plan") or {}
        book.setdefault("sent", [])
        paper = []
        for t in plan.get("sell") or []:
            p = book["pos"].get(t)
            if not p:
                continue
            if not p.get("real"):
                paper.append(t)  # bought on paper before the island went live: the evening sells it on paper
                continue
            qty = min(float(p["qty"]), left.get(t, 0.0))
            if qty <= 1e-9:
                errors.append(f"{sid} sell {t}: the lab account holds none, nothing sent")
                continue
            if qty < float(p["qty"]) - 1e-6:
                errors.append(f"{sid} sell {t}: the lab account holds {qty:.6f} of the book's {float(p['qty']):.6f} shares; sold what it holds")
            try:
                o = broker.market_sell(t, qty, sid)
                left[t] = left.get(t, 0.0) - qty
                book["sent"].append({"t": t, "side": "sell", "client_id": o["client_id"], "at": stamp()})
                sent += 1
            except Exception as e:
                errors.append(f"{sid} sell {t}: {islands.err(e, 120)}")
        for b in plan.get("buy") or []:
            try:
                o = broker.market_buy(b["t"], b["usd"], sid)
                book["sent"].append({"t": b["t"], "side": "buy", "client_id": o["client_id"], "usd": b["usd"], "signal": b.get("signal"),
                                     "why": b.get("why"), "at": stamp()})
                sent += 1
            except Exception as e:
                errors.append(f"{sid} buy {b['t']}: {islands.err(e, 120)}")
        book["sent"] = book["sent"][-200:]
        book["plan"] = {"buy": [], "sell": paper}
    islands.save("books.json", bk)
    return done({"sent": sent, "errors": errors, "mode": "live", "at": stamp()})


LOOK_BACK_DAYS = 6  # fills are looked up this far back, so an evening that failed doesn't lose its fills for good


def reconcile(pools, day, cfg, spreads, broker=None, st=None):
    """Live: apply the lab's fills to each island's book (the island is in every order's id), with half the spread added
    since paper fills skip it, then compare the shares the books really hold with Alpaca's. Sells are applied before
    buys (an island that sells and rebuys a stock the same morning keeps the new position). Paper positions (bought
    before the island went live) are in no order and don't count. Returns the gap in % of the lab's equity."""
    if broker is None:
        import labbroker
        st = st or json.load(open(os.path.join(ROOT, "state.json")))
        broker = labbroker.LabBroker(st)
    after = dt.datetime.combine(dt.date.fromisoformat(day) - dt.timedelta(days=LOOK_BACK_DAYS), dt.time(4, 0)).astimezone()
    if isinstance(pools, dict):
        pools = [pools]
    books = {}
    for pl in pools:
        books.update(pl)  # the same book objects: updates land in each pool
    seen = set()
    for b in books.values():
        seen |= set(b.get("applied") or [])
    for f in sorted(broker.fills(after), key=lambda f: (f["side"] != "sell", str(f.get("at") or ""))):
        if f["id"] in seen:
            continue
        sid = _island_of(f["client_id"])
        book = books.get(sid)
        if book is None:
            continue
        sym = f["symbol"]
        hs = islands.half_spread_pct(sym, cfg, spreads)
        sent = next((s for s in book.get("sent") or [] if s.get("client_id") == f["client_id"]), {})
        if f["side"] == "buy":
            usd = f["qty"] * f["price"]
            meta = {"why": sent.get("why", ""), "signal": sent.get("signal")}
            if sid.startswith("a-"):
                meta["hold"] = sent.get("hold")
            else:
                meta["exit_on"] = islands.sessions_after(day, int((islands.code_species().get(sid) or {}).get("rule", {}).get("horizon", 5)))
            p = islands.buy(book, sym, usd * (1 + hs / 100), f["price"], day, hs, meta)
            if not p:
                continue  # the book couldn't take it (it still holds the stock, or no settled cash): it stays in the gap
            p["qty"], p["val"], p["real"] = f["qty"], round(f["qty"] * f["price"], 4), True  # the real share count and value
            stop_pct = (islands.code_species().get(sid) or {}).get("rule", {}).get("stop_pct")
            if stop_pct:  # the same stop a paper buy gets
                p["stop"] = round(p["px"] * (1 - float(stop_pct) / 100), 4)
        else:
            p = book["pos"].get(sym)
            if not p or not p.get("real"):
                continue  # no real position behind this sale: nothing in the book to close (it shows in the gap)
            rest = None
            if f["qty"] < float(p["qty"]) - 1e-6:  # the order sold part of the position: close that part, keep the rest
                k = f["qty"] / float(p["qty"])
                rest = {**p, "qty": float(p["qty"]) - f["qty"], "cost": round(p["cost"] * (1 - k), 4), "val": round(p["val"] * (1 - k), 4)}
                p.update(qty=f["qty"], cost=round(p["cost"] * k, 4), val=round(p["val"] * k, 4))
            tr = islands.sell(book, sym, f["qty"] * f["price"], day, hs, cfg, p.get("exit_why") or "exit")
            if tr:
                tr["real"] = True
            if rest:
                book["pos"][sym] = rest
        book.setdefault("applied", []).append(f["id"])
        book["applied"] = book["applied"][-300:]
    ours = {}
    for b in books.values():
        for t, p in (b.get("pos") or {}).items():
            if p.get("real"):
                ours[t] = ours.get(t, 0) + float(p["qty"])
    theirs = broker.positions()
    try:
        worth = broker.values()
    except Exception:
        worth = {}
    acct = broker.account()
    gap_usd = 0.0
    for t in set(ours) | set(theirs):
        diff = abs(ours.get(t, 0) - theirs.get(t, 0))
        if diff < 1e-6:
            continue
        px = (worth.get(t, 0) / abs(theirs[t])) if theirs.get(t) and worth.get(t) else 0  # the account's own value per share
        px = px or next((float(b["pos"][t]["px"]) for b in books.values() if t in (b.get("pos") or {})), 0) or 0
        gap_usd += diff * px
    return round(100 * gap_usd / max(acct.get("equity") or 1, 1), 3)


def _island_of(client_id):
    import labbroker
    return labbroker.island_of(client_id)


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "evening"
    if what == "evening":
        evening()
    elif what == "morning":
        morning()
