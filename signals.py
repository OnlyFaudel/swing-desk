"""Signals registry, pre-open nowcast and weekly drift monitor (the feedback loop).

Research result (research/ccj_leadlag.py, Nov 2026): Asia's close predicts the US opening GAP for CCJ/TSM/ETN
out-of-sample, but nothing after the open. So the nowcast is information only: it says where the open will
probably land relative to the resting buy and the stop. It never places or sizes a trade by itself.

Registry statuses: research -> shadow -> live -> retired. Only `live` signals may touch orders, and only after the
promotion gate. Every new variant tried anywhere adds to research/trial_ledger.json (it raises the DSR hurdle).
"""
import json, os, datetime as dt
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REG = os.path.join(HERE, "research", "signals_registry.json")
ASIA = ["^N225", "^KS11", "^HSI", "^AXJO"]
# Faudel, Nov 29 2026: off Yahoo with official stand-ins. U.S.-listed country ETFs on Alpaca trade before the open (4 AM)
# and in the overnight session (8 PM-4 AM), so the bot sees Asia as it trades instead of waiting for Yahoo's index close.
ETF_ASIA = {"EWJ": "Japan", "EWA": "Australia", "FXI": "China and Hong Kong", "EWY": "Korea"}
ETF_HIST = os.path.join(HERE, "memory", "asia_etf_history.json")


def registry():
    with open(REG) as f:
        return json.load(f)


def _closes(tickers, period="3y"):
    import yfshim as yf
    raw = yf.download(list(tickers), period=period, auto_adjust=True, progress=False)
    out = {}
    for t in tickers:
        try:
            df = raw.xs(t, axis=1, level=1).dropna()
            df.index = pd.to_datetime(df.index).tz_localize(None).normalize()
            out[t] = df
        except KeyError:
            pass
    return out


def asia_composite(D, us_ticker):
    """Standardised Asia close move with the prior US session removed (what Asia added overnight)."""
    us = D[us_ticker].index
    spy_prev = D["SPY"].Close.pct_change().reindex(us).shift(1)
    own_prev = D[us_ticker].Close.pct_change().shift(1)
    zs = []
    for t in ASIA:
        if t not in D:
            continue
        # Asia rows dated after the last US session are today's pre-open info: extend the US index to include them
        idx = us.union(D[t].index[D[t].index > us[-1]][:1])
        a = D[t].Close.pct_change().reindex(idx)
        X = pd.concat([a, spy_prev.reindex(idx).ffill(limit=1), own_prev.reindex(idx)], axis=1)
        if X.index[-1] > us[-1]:  # today's row: prior session = last US session
            X.iloc[-1, 1] = D["SPY"].Close.pct_change().iloc[-1]
            X.iloc[-1, 2] = D[us_ticker].Close.pct_change().iloc[-1]
        fit = X.dropna().iloc[-500:]
        A = np.c_[np.ones(len(fit)), fit.iloc[:, 1:]]
        b = np.linalg.lstsq(A, fit.iloc[:, 0], rcond=None)[0]
        e = X.iloc[:, 0] - np.c_[np.ones(len(X)), X.iloc[:, 1:]] @ b
        zs.append(e / (fit.iloc[:, 0] - A @ b).std())
    return pd.concat(zs, axis=1).mean(axis=1) if zs else pd.Series(dtype=float)


def _et_now():
    from zoneinfo import ZoneInfo
    return dt.datetime.now(ZoneInfo("America/New_York"))


def etf_history(days=520, max_age_h=20):
    """Each past session: the Asia ETFs' price at 8:45 ET (what a 9:00 check sees on the 15-minute-delayed feed)
    against the prior regular close. Cached (memory/asia_etf_history.json), rebuilt daily."""
    try:
        doc = json.load(open(ETF_HIST))
        if (dt.datetime.now() - dt.datetime.fromisoformat(doc["built"])).total_seconds() < max_age_h * 3600:
            return doc
    except Exception:
        pass
    import yfshim
    end = dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=16)
    start = end - dt.timedelta(days=int(days * 1.45))
    syms = list(ETF_ASIA)
    daily = yfshim._bars(syms, start, end, "1d", True, False)
    intra = yfshim._bars(syms, start, end, "15m", True, True)
    moves = {}
    for sym in syms:
        d, b = daily.get(sym), intra.get(sym)
        if d is None or b is None or not len(d) or not len(b):
            continue
        closes = d["Close"]
        pre = b[(b.index.time >= dt.time(4, 0)) & (b.index.time <= dt.time(8, 30))]  # bars that end by 8:45
        last_pre = pre.groupby(pre.index.date)["Close"].last()
        out = {}
        days_ = list(closes.index.date)
        for day, px in last_pre.items():
            prev = [x for x in days_ if x < day]
            if prev:
                c0 = float(closes.loc[closes.index.date == prev[-1]].iloc[-1])
                if c0 > 0:
                    out[str(day)] = round(float(px) / c0 - 1, 5)
        moves[sym] = out
    doc = {"built": dt.datetime.now().isoformat(timespec="minutes"), "moves": moves,
           "how": "ETF price at 8:45 ET (last 15-minute bar ending by then, 4 AM on) vs the prior regular close; Alpaca SIP"}
    os.makedirs(os.path.dirname(ETF_HIST), exist_ok=True)
    json.dump(doc, open(ETF_HIST, "w"), separators=(",", ":"))
    return doc


def etf_live():
    """The Asia ETFs right now vs their last regular close: the overnight session (8 PM-4 AM ET, Alpaca's free
    'overnight' feed: indicative quotes, 15-minute-delayed trades), else the pre-market (SIP bars, 15 minutes behind)."""
    import urllib.parse
    import yfshim
    now = _et_now()
    syms = list(ETF_ASIA)
    end = dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=16)
    daily = yfshim._bars(syms, end - dt.timedelta(days=10), end, "1d", True, False)
    last_close = {s_: float(df["Close"].iloc[-1]) for s_, df in daily.items() if len(df)}
    # the last close must be a finished session: before 4 PM on a trading day, yesterday's
    for s_, df in daily.items():
        if len(df) and df.index[-1].date() == now.date() and now.time() < dt.time(16, 0) and len(df) > 1:
            last_close[s_] = float(df["Close"].iloc[-2])
    px, where = {}, None
    if now.time() >= dt.time(20, 0) or now.time() < dt.time(4, 0):
        try:
            d = yfshim._alpaca("https://data.alpaca.markets/v2/stocks/snapshots?" + urllib.parse.urlencode({"symbols": ",".join(syms), "feed": "overnight"}))
            for s_, sn in (d or {}).items():
                q = sn.get("latestQuote") or {}
                mid = (q.get("bp", 0) + q.get("ap", 0)) / 2 if q.get("bp") and q.get("ap") else None
                p_ = mid or (sn.get("latestTrade") or {}).get("p") or (sn.get("minuteBar") or {}).get("c")
                if p_:
                    px[s_] = float(p_)
            where = "overnight session (indicative)"
        except Exception as e:
            where = f"overnight feed failed: {str(e)[:80]}"
    elif dt.time(4, 0) <= now.time() < dt.time(9, 30):
        b = yfshim._bars(syms, end - dt.timedelta(hours=6), end, "15m", True, True)
        for s_, df in b.items():
            df = df[df.index.date == now.date()]
            if len(df):
                px[s_] = float(df["Close"].iloc[-1])
        where = "pre-market (15 minutes behind)"
    moves = {s_: round(px[s_] / last_close[s_] - 1, 5) for s_ in px if last_close.get(s_)}
    return {"at": now.strftime("%Y-%m-%d %H:%M"), "where": where, "moves": moves}


def etf_composite(hist=None, live=None):
    """(history of the composite z by day, today's composite z): each ETF's move over its own typical move, averaged."""
    hist = hist or etf_history()
    M = pd.DataFrame({s_: pd.Series(v) for s_, v in (hist.get("moves") or {}).items()})
    if M.empty:
        return pd.Series(dtype=float), None
    M.index = pd.to_datetime(M.index)
    M = M.sort_index()
    sd = M.iloc[-500:].std()
    comp = (M / sd).mean(axis=1)
    today = None
    if live and live.get("moves"):
        zs = [live["moves"][s_] / sd[s_] for s_ in live["moves"] if s_ in sd and sd[s_] > 0]
        today = float(np.mean(zs)) if zs else None
    return comp, today


def nowcast_etf(tickers, D=None):
    """Before 9:30 ET: expected opening gap per ticker from the Asia ETFs' pre-market/overnight move (official data)."""
    D = D or _closes(set(tickers) | {"SPY"})
    comp, today_z = etf_composite(live=etf_live())
    out = {}
    for t in tickers:
        if t not in D or comp.empty:
            continue
        c = D[t]
        gap = c.Open / c.Close.shift(1) - 1
        h = pd.concat([comp, gap], axis=1).dropna().iloc[-500:]
        if len(h) < 120:
            continue
        beta = np.polyfit(h.iloc[:, 0], h.iloc[:, 1], 1)
        corr120 = h.iloc[-120:].corr().iloc[0, 1]
        out[t] = {"asia_z": None if today_z is None else round(today_z, 2),
                  "expected_gap_pct": None if today_z is None else round(float(np.polyval(beta, today_z)) * 100, 2),
                  "corr_120d": round(float(corr120), 2), "last_close": round(float(c.Close.iloc[-1]), 2),
                  "source": "Asia ETFs on Alpaca (EWJ, EWA, FXI, EWY): pre-market or overnight move vs their close"}
    return out


def nowcast(tickers, D=None):
    """Before 9:30 ET: expected opening gap per ticker from Asia. After the switch: the Asia ETFs on Alpaca (official,
    live); until then Yahoo's index closes, with the ETF version computed beside it and compared (yfshim's side-by-side)."""
    import yfshim
    m = yfshim.mode("nowcast_asia")
    if m == "official":
        return nowcast_etf(tickers, D)
    out = _nowcast_indices(tickers, D)
    if m == "compare":
        try:
            new = nowcast_etf(tickers)
            pairs = [(v.get("expected_gap_pct"), (new.get(t) or {}).get("expected_gap_pct")) for t, v in out.items() if isinstance(v, dict)]
            pairs = [(a, b) for a, b in pairs if a is not None and b is not None]
            if pairs:
                agree = sum(1 for a, b in pairs if (a >= 0) == (b >= 0)) / len(pairs)
                yfshim._note("nowcast_asia", agree >= 0.7, f"index closes vs ETFs: same direction for {agree:.0%} of {len(pairs)} stocks; "
                             + ", ".join(f"{t} {out[t]['expected_gap_pct']:+.1f}/{new[t]['expected_gap_pct']:+.1f}" for t in list(new)[:4]
                                         if t in out and out[t].get("expected_gap_pct") is not None and new[t].get("expected_gap_pct") is not None))
                yfshim._flush()
        except Exception as e:
            yfshim._note("nowcast_asia", False, error=f"{type(e).__name__}: {str(e)[:120]}")
    return out


def _nowcast_indices(tickers, D=None):
    """Before 9:30 ET: expected opening gap per ticker from Asia's close, with its trailing hit-rate."""
    D = D or _closes(set(tickers) | set(ASIA) | {"SPY"})
    out = {}
    for t in tickers:
        if t not in D:
            continue
        c = D[t]
        gap = c.Open / c.Close.shift(1) - 1
        comp = asia_composite(D, t)
        hist = pd.concat([comp, gap], axis=1).dropna().iloc[-500:]
        if len(hist) < 120:
            continue
        beta = np.polyfit(hist.iloc[:, 0], hist.iloc[:, 1], 1)
        today_z = comp.iloc[-1] if comp.index[-1] > c.index[-1] else np.nan
        corr120 = hist.iloc[-120:].corr().iloc[0, 1]
        out[t] = {"asia_z": None if np.isnan(today_z) else round(float(today_z), 2),
                  "expected_gap_pct": None if np.isnan(today_z) else round(float(np.polyval(beta, today_z)) * 100, 2),
                  "corr_120d": round(float(corr120), 2), "last_close": round(float(c.Close.iloc[-1]), 2)}
    return out


def gap_risk(nc, armed):
    """Flag resting buys whose stop sits inside the expected opening gap (the open would break the level)."""
    flags = {}
    for t, a in armed.items():
        n = nc.get(t) or {}
        g = n.get("expected_gap_pct")
        if g is None:
            continue
        exp_open = n["last_close"] * (1 + g / 100)
        if exp_open <= a["stop"]:
            flags[t] = f"Asia points to an open near ${exp_open:.2f}, at or under the ${a['stop']:.2f} stop"
        elif exp_open <= a["entry"]:
            flags[t] = f"Asia points to an open near ${exp_open:.2f}: the ${a['entry']:.2f} buy likely fills at the open"
    return flags


# ------------------------------------------------------------------ weekly drift monitor
def _rolling_corr(sig, tgt, n):
    m = pd.concat([sig, tgt], axis=1).dropna().iloc[-n:]
    if len(m) < 30:
        return None, len(m)
    return float(m.corr().iloc[0, 1]), len(m)


def strategy_drift(trades, expect):
    """Live/paper trade results vs the backtest's per-trade expectation (one-sided, in R multiples)."""
    import learning
    r = np.array([learning.r_multiple(x) for x in trades if x.get("setup", "patient_level") == "patient_level" and "ret" in x], float)
    if len(r) < expect["min_trades"]:
        return {"status": "collecting", "n": int(len(r))}
    se = r.std(ddof=1) / np.sqrt(len(r))
    z = (r.mean() - expect["avg_R"]) / se if se > 0 else 0.0
    win = float((r > 0).mean())
    status = "broken" if z < -2.5 else "weakening" if z < -1.5 else "healthy"
    return {"status": status, "n": int(len(r)), "avg_R": round(float(r.mean()), 3), "expected_avg_R": expect["avg_R"],
            "z_vs_backtest": round(float(z), 2), "win_rate": round(win, 3), "expected_win_rate": expect["win_rate"]}


def weekly_drift(st, D=None):
    reg = registry()
    rep = {"date": str(dt.date.today()), "signals": {}}
    need = {"SPY", *ASIA, "BTC-USD", "ETH-USD"}
    for s in reg["signals"].values():
        need |= set(s.get("targets", []))
    D = D or _closes(need, period="2y")
    for name, s in reg["signals"].items():
        if s["kind"] == "gap_nowcast":
            res = {}
            for t in s["targets"]:
                if t not in D:
                    continue
                gap = D[t].Open / D[t].Close.shift(1) - 1
                c, n = _rolling_corr(asia_composite(D, t), gap, s["window_days"])
                res[t] = {"corr": None if c is None else round(c, 3), "n": n}
            vals = [v["corr"] for v in res.values() if v["corr"] is not None]
            avg = float(np.mean(vals)) if vals else None
            floor = s["confirmation_corr"] * s["decay_floor"]
            status = ("collecting" if avg is None else "broken" if avg <= 0 else "weakening" if avg < floor else "healthy")
            rep["signals"][name] = {"status": status, "avg_corr": None if avg is None else round(avg, 3),
                                    "floor": round(floor, 3), "per_ticker": res}
        elif s["kind"] == "strategy":
            rep["signals"][name] = strategy_drift(st.get("book", {}).get("trades", []), s["expect"])
    st.setdefault("drift", []).append(rep)
    del st["drift"][:-26]
    return rep
