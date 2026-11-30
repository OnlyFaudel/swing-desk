"""The way off Yahoo (Faudel, Nov 29 2026: "Yahoo: move off it now. Start the side-by-side this week and switch only
after a clean week."). Every module imports this instead of yfinance: `import yfshim as yf`.

Modes (config data_source; memory/data_source.json overrides it once the side-by-side switches):
  yahoo     exactly yfinance, as before
  compare   yfinance still answers, so nothing in trading changes; a sample of the same calls is repeated on the official
            sources in the background and every difference is logged (memory/sidebyside.json). The week of side-by-side.
  official  prices, extended hours and option chains from Alpaca's official API (our broker; the free plan: real-time
            IEX prices, full-market SIP data 15+ minutes old), the VIX from Cboe's own file, crypto from Alpaca. Calls with
            no official source yet (company info, earnings calendar, holders, analyst actions, financials, Asian indices)
            still go to Yahoo and are counted in the report, until their replacements (SEC filings, news) are built.

A trading day is clean when, on every core call (daily prices, intraday prices, last price, option chains), 95%+ of the
comparisons agree within tolerance and the official side raised no errors. Five clean trading days in a row switch the
core calls to official at 8 PM; any later day that is not clean is reported."""
import datetime as dt
import json
import os
import random
import threading
import time
from collections import namedtuple

import yfinance as _yf

ROOT = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(ROOT, "memory", "sidebyside.json")
OVERRIDE = os.path.join(ROOT, "memory", "data_source.json")
CORE = ("daily_bars", "intraday_bars", "last_price", "options")
# measured on the VM's first night (Nov 29): Alpaca's close is the last regular-session print, Yahoo's sometimes the closing
# auction; a 0.3% gap on CCJ and a cent on $2 stocks are not errors. A cent (or 0.5%) is the bar for the latest close.
TOL = {"daily_bars": 0.005, "intraday_bars": 0.005, "last_price": 0.005, "options_oi": 0.05, "options_mid": 0.10}
CENT = 0.011
_L = threading.Lock()
_AGG = {}
_LAST = {}
_MODE = {"at": 0, "mode": "yahoo"}
_CACHE = {}
Chain = namedtuple("Options", ["calls", "puts", "underlying"])


def mode():
    if time.time() - _MODE["at"] > 60:
        m = "yahoo"
        try:
            m = json.load(open(os.path.join(ROOT, "config.json"))).get("data_source", "yahoo")
        except Exception:
            pass
        try:
            o = json.load(open(OVERRIDE))
            if o.get("mode") in ("yahoo", "compare", "official"):
                m = o["mode"]
        except Exception:
            pass
        _MODE.update(at=time.time(), mode=m)
    return _MODE["mode"]


def __getattr__(name):  # anything else (yf.Tickers, yf.__version__ ...) is plain yfinance
    return getattr(_yf, name)


# ---------------------------------------------------------------- official sources
OTC = {"SRUUF", "YLLXF", "NATKY", "DYLLF", "PALAF", "BQSSF", "FSURF"}  # over-the-counter: not in Alpaca's free SIP/IEX feeds


def _officially(sym):
    """Symbols the official sources cover: U.S. stocks and ETFs, crypto (-USD), the VIX. Not foreign listings (.TO),
    indices (^N225), futures or currencies (NG=F, CADUSD=X), or over-the-counter names (SRUUF): those stay on Yahoo
    until the Hunter finds official ones (Sprott's own page already gives the trust's price, sput.py)."""
    s = str(sym)
    if s in OTC or (len(s) == 5 and s.isalpha() and s.endswith("F")):
        return False
    return s == "^VIX" or not (s.startswith("^") or "." in s or "=" in s)


def _alpaca(url):
    import ratekeeper
    k, s = os.environ.get("ALPACA_KEY"), os.environ.get("ALPACA_SECRET")
    if not k or not s:
        raise RuntimeError("no Alpaca keys")
    return json.loads(ratekeeper.fetch(url, {"APCA-API-KEY-ID": k, "APCA-API-SECRET-KEY": s, "Accept": "application/json"}, timeout=30))


_TF = {"1d": "1Day", "5d": "1Day", "1wk": "1Week", "1mo": "1Month", "1h": "1Hour", "60m": "1Hour", "30m": "30Min",
       "15m": "15Min", "5m": "5Min", "2m": "2Min", "1m": "1Min"}
_PER = {"1d": 1, "5d": 7, "7d": 9, "15d": 21, "1mo": 32, "2mo": 63, "3mo": 95, "4mo": 125, "6mo": 185, "1y": 370, "14mo": 430,
        "2y": 735, "729d": 729, "5y": 1830, "10y": 3660, "max": 3990, "ytd": None}


def _span(start, end, period):
    now = dt.datetime.now(dt.timezone.utc)
    end_ = now - dt.timedelta(minutes=16) if end is None else dt.datetime.fromisoformat(str(end)[:10]).replace(tzinfo=dt.timezone.utc)
    end_ = min(end_, now - dt.timedelta(minutes=16))
    if start is not None:
        st = dt.datetime.fromisoformat(str(start)[:10]).replace(tzinfo=dt.timezone.utc)
    elif period == "ytd":
        st = dt.datetime(now.year, 1, 1, tzinfo=dt.timezone.utc)
    else:
        st = end_ - dt.timedelta(days=_PER.get(period or "1mo", 32))
    return max(st, dt.datetime(2016, 1, 1, tzinfo=dt.timezone.utc)), end_


def _vix(start, end):
    import io
    import pandas as pd
    import ratekeeper
    raw = ratekeeper.fetch("https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv",
                           {"User-Agent": "SwingDesk personal research"}, timeout=30)
    d = pd.read_csv(io.BytesIO(raw))
    d.columns = [c.strip().upper() for c in d.columns]
    d["DATE"] = pd.to_datetime(d["DATE"])
    d = d[(d.DATE >= pd.Timestamp(start.date())) & (d.DATE <= pd.Timestamp(end.date()))].set_index("DATE")
    out = pd.DataFrame({"Open": d.OPEN, "High": d.HIGH, "Low": d.LOW, "Close": d.CLOSE, "Volume": 0.0})
    return out


def _bars(symbols, start, end, interval="1d", auto_adjust=True, prepost=False):
    """{symbol: DataFrame(Open, High, Low, Close, Volume)} from Alpaca (stocks, ETFs, crypto), Cboe (^VIX)."""
    import pandas as pd
    import urllib.parse
    out = {}
    tf = _TF.get(interval, "1Day")
    stocks = [s for s in symbols if not s.startswith("^") and "-USD" not in s and "." not in s and "=" not in s]
    crypto = [s for s in symbols if s.endswith("-USD")]
    for s in symbols:
        if s == "^VIX":
            out[s] = _vix(start, end)
    groups = [("stocks", stocks[i:i + 50]) for i in range(0, len(stocks), 50)] + ([("crypto", crypto)] if crypto else [])
    for kind, syms in groups:
        if not syms:
            continue
        tok = None
        rows = {}
        while True:
            if kind == "stocks":
                q = {"symbols": ",".join(syms), "timeframe": tf, "start": start.isoformat().replace("+00:00", "Z"),
                     "end": end.isoformat().replace("+00:00", "Z"), "adjustment": "all" if auto_adjust else "raw",
                     "feed": "sip", "limit": 10000}
                url = "https://data.alpaca.markets/v2/stocks/bars?" + urllib.parse.urlencode(q)
            else:
                q = {"symbols": ",".join(x.replace("-USD", "/USD") for x in syms), "timeframe": tf,
                     "start": start.isoformat().replace("+00:00", "Z"), "end": end.isoformat().replace("+00:00", "Z"), "limit": 10000}
                url = "https://data.alpaca.markets/v1beta3/crypto/us/bars?" + urllib.parse.urlencode(q)
            if tok:
                url += "&page_token=" + urllib.parse.quote(tok)
            d = _alpaca(url)
            for sym, bs in (d.get("bars") or {}).items():
                rows.setdefault(sym.replace("/USD", "-USD"), []).extend(bs)
            tok = d.get("next_page_token")
            if not tok:
                break
        for sym, bs in rows.items():
            if not bs:
                continue
            f = pd.DataFrame(bs)
            ts = pd.to_datetime(f["t"], utc=True).dt.tz_convert("America/New_York")
            df = pd.DataFrame({"Open": f["o"].values, "High": f["h"].values, "Low": f["l"].values, "Close": f["c"].values,
                               "Volume": f["v"].astype(float).values}, index=ts)
            if tf in ("1Day", "1Week", "1Month"):
                df.index = pd.DatetimeIndex(df.index.tz_localize(None).normalize().astype("datetime64[s]"), name="Date")
            else:
                if not prepost:
                    t = df.index.time
                    df = df[(t >= dt.time(9, 30)) & (t < dt.time(16, 0))]
                df.index = pd.DatetimeIndex(df.index.astype("datetime64[s, America/New_York]"), name="Datetime")
            out[sym] = df
    return out


def _official_download(tickers, start=None, end=None, period=None, interval="1d", auto_adjust=True, prepost=False, **kw):
    import pandas as pd
    syms = [tickers] if isinstance(tickers, str) else list(tickers)
    sessions = None
    if not start and period in ("1d", "2d", "5d") and _TF.get(interval, "1Day") not in ("1Day", "1Week", "1Month"):
        sessions = int(period[0])  # Yahoo's '1d' at 15-minute bars = the last session, also on a Sunday
        a, b = _span(None, end, {1: "7d", 2: "7d", 5: "15d"}[sessions])
    else:
        a, b = _span(start, end, period if period else (None if start else "1mo"))
    got = _bars(syms, a, b, interval, auto_adjust, prepost)
    if not got:
        return pd.DataFrame()
    if sessions:
        for s_ in list(got):
            df_ = got[s_]
            if len(df_):
                days_ = sorted({ix.date() for ix in df_.index})[-sessions:]
                got[s_] = df_[[ix.date() in days_ for ix in df_.index]]
    fields = ["Close", "High", "Low", "Open", "Volume"]
    cols = {(f, s): got[s][f] for f in fields for s in syms if s in got}
    df = pd.DataFrame(cols)
    df.columns = pd.MultiIndex.from_tuples(df.columns, names=["Price", "Ticker"])
    return df.sort_index()


def _snapshots(symbols):
    import urllib.parse
    d = _alpaca("https://data.alpaca.markets/v2/stocks/snapshots?" + urllib.parse.urlencode({"symbols": ",".join(symbols), "feed": "iex"}))
    return d if isinstance(d, dict) else {}


def _chain_all(t):
    """Every listed contract of an underlying: open interest from Alpaca's contracts list, quotes and implied volatility
    from its option snapshots (free 'indicative' feed). Cached 10 minutes."""
    import urllib.parse
    hit = _CACHE.get(("chain", t))
    if hit and time.time() - hit[0] < 600:
        return hit[1]
    base = "https://paper-api.alpaca.markets" if os.environ.get("ALPACA_PAPER", "true").lower() != "false" else "https://api.alpaca.markets"
    contracts, tok = [], None
    while True:
        q = {"underlying_symbols": t, "status": "active", "expiration_date_gte": str(dt.date.today()), "limit": 10000}
        if tok:
            q["page_token"] = tok
        d = _alpaca(f"{base}/v2/options/contracts?" + urllib.parse.urlencode(q))
        contracts += d.get("option_contracts") or []
        tok = d.get("next_page_token")
        if not tok:
            break
    snaps, tok = {}, None
    while True:
        q = {"feed": "indicative", "limit": 1000}
        if tok:
            q["page_token"] = tok
        d = _alpaca(f"https://data.alpaca.markets/v1beta1/options/snapshots/{t}?" + urllib.parse.urlencode(q))
        snaps.update(d.get("snapshots") or {})
        tok = d.get("next_page_token")
        if not tok:
            break
    _CACHE[("chain", t)] = (time.time(), (contracts, snaps))
    return contracts, snaps


def _official_chain(t, expiry):
    import pandas as pd
    contracts, snaps = _chain_all(t)
    spot = None
    try:
        s = _snapshots([t]).get(t) or {}
        spot = (s.get("latestTrade") or {}).get("p") or (s.get("dailyBar") or {}).get("c")
    except Exception:
        pass
    rows = {"call": [], "put": []}
    for c in contracts:
        if c.get("expiration_date") != expiry:
            continue
        sn = snaps.get(c["symbol"]) or {}
        q, tr, bar = sn.get("latestQuote") or {}, sn.get("latestTrade") or {}, sn.get("dailyBar") or {}
        k = float(c.get("strike_price") or 0)
        kind = c.get("type")
        rows.setdefault(kind, []).append({
            "contractSymbol": c["symbol"], "lastTradeDate": tr.get("t"), "strike": k,
            "lastPrice": tr.get("p") if tr.get("p") is not None else (float(c["close_price"]) if c.get("close_price") else None),
            "bid": q.get("bp"), "ask": q.get("ap"), "change": None, "percentChange": None, "volume": bar.get("v"),
            "openInterest": float(c["open_interest"]) if c.get("open_interest") not in (None, "") else None,
            "impliedVolatility": sn.get("impliedVolatility"),
            "inTheMoney": (spot is not None and ((kind == "call" and k < spot) or (kind == "put" and k > spot))),
            "contractSize": "REGULAR", "currency": "USD"})
    cols = ["contractSymbol", "lastTradeDate", "strike", "lastPrice", "bid", "ask", "change", "percentChange", "volume",
            "openInterest", "impliedVolatility", "inTheMoney", "contractSize", "currency"]
    mk = lambda r: pd.DataFrame(sorted(r, key=lambda x: x["strike"]), columns=cols)
    return Chain(mk(rows.get("call", [])), mk(rows.get("put", [])), {"regularMarketPrice": spot})


def _official_expiries(t):
    contracts, _ = _chain_all(t)
    return tuple(sorted({c["expiration_date"] for c in contracts if c.get("expiration_date")}))


class _FastInfo(dict):
    def __getattr__(self, k):
        return self.get(k)


def _official_fast_info(t):
    s = (_snapshots([t]) or {}).get(t) or {}
    last = (s.get("latestTrade") or {}).get("p")
    prev = (s.get("prevDailyBar") or {}).get("c")
    day = s.get("dailyBar") or {}
    fi = _FastInfo(last_price=last, lastPrice=last, previous_close=prev, previousClose=prev, regularMarketPreviousClose=prev,
                   open=day.get("o"), day_high=day.get("h"), day_low=day.get("l"), dayHigh=day.get("h"), dayLow=day.get("l"),
                   last_volume=day.get("v"), lastVolume=day.get("v"), currency="USD")
    return fi


# ---------------------------------------------------------------- the side-by-side log
def _note(kind, ok, detail=None, error=None):
    day = str(dt.date.today())
    with _L:
        a = _AGG.setdefault(day, {}).setdefault(kind, {"n": 0, "ok": 0, "errors": 0, "examples": []})
        a["n"] += 1
        a["ok"] += bool(ok)
        if error:
            a["errors"] += 1
        if (not ok or error) and len(a["examples"]) < 12:
            a["examples"].append(str(error or detail)[:200])
        if time.time() - _LAST.get("_flush", 0) > 120:
            _LAST["_flush"] = time.time()
            _flush()


def _flush():
    try:
        try:
            old = json.load(open(LOG))
        except Exception:
            old = {}
        days = old.setdefault("days", {})
        for day, kinds in _AGG.items():
            d = days.setdefault(day, {})
            for k, v in kinds.items():
                cur = d.setdefault(k, {"n": 0, "ok": 0, "errors": 0, "examples": []})
                for f in ("n", "ok", "errors"):
                    cur[f] += v[f]; v[f] = 0
                cur["examples"] = (cur["examples"] + v["examples"])[-12:]; v["examples"] = []
        old["days"] = dict(sorted(days.items())[-40:])
        old["mode"] = mode()
        json.dump(old, open(LOG + ".tmp", "w"), indent=1)
        os.replace(LOG + ".tmp", LOG)
    except Exception as e:
        print("side-by-side log", e)


def _sample(key, per_hour=6):
    """At most per_hour official repeats of the same kind of call, so the free API limits are never near."""
    now = time.time()
    with _L:
        lst = [t for t in _LAST.get(key, []) if now - t < 3600]
        if len(lst) >= per_hour:
            _LAST[key] = lst
            return False
        _LAST[key] = lst + [now]
    return True


def _bg(fn, *a):
    threading.Thread(target=fn, args=a, daemon=True).start()


def _cmp_frames(kind, yres, tickers, kw):
    try:
        ores = _official_download(tickers, **kw)
        if ores is None or ores.empty:
            _note(kind, False, f"official returned nothing for {tickers if isinstance(tickers, str) else len(tickers)}"); return
        yc, oc = yres["Close"], ores["Close"]
        tol = TOL["intraday_bars" if kind == "intraday_bars" else "daily_bars"]
        for t in (yc.columns if hasattr(yc, "columns") else []):
            if not _officially(t):
                _note("still_yahoo", True, f"no official source for {t}")
                continue
            if t not in oc.columns:
                _note(kind, False, f"{t}: missing in official"); continue
            a, b = yc[t].dropna(), oc[t].dropna()
            if not len(b):
                _note(kind, False, f"{t}: missing in official"); continue
            a = a[a.index >= b.index[0]]  # the official history starts in 2016: compare where both exist
            common = a.index.intersection(b.index)
            if len(common) < max(1, int(0.95 * len(a)) - 1):
                _note(kind, False, f"{t}: official has {len(common)} of {len(a)} bars"); continue
            if not len(common):
                continue
            px_ = abs(float(a.loc[common[-1]])) or 1.0
            last_gap = abs(b.loc[common[-1]] - a.loc[common[-1]]) / px_
            ra, rb = a.loc[common].pct_change().dropna(), b.loc[common].pct_change().dropna()
            lvl = a.loc[common].abs().shift(1).reindex(ra.index)  # a cent on each of two closes, in return terms
            rtol = (2 * CENT / lvl).clip(lower=0.003).fillna(0.003)
            ret_ok = float(((ra - rb).abs() <= rtol).mean()) if len(ra) else 1.0
            need = 0.90 if kind == "intraday_bars" else 0.98  # 15-minute bars of thin names differ by a print now and then (Nov 30: NNE 38 of 41)
            _note(kind, last_gap <= max(tol, CENT / px_) and ret_ok >= need,
                  f"{t}: latest close gap {last_gap:.2%}, daily moves within 0.3 points (or 2 cents) {ret_ok:.0%} of {len(ra)}")
    except Exception as e:
        _note(kind, False, error=f"{type(e).__name__}: {str(e)[:160]}")


def download(tickers, *args, **kw):
    m = mode()
    interval = kw.get("interval", "1d")
    kind = "daily_bars" if _TF.get(interval, "1Day") in ("1Day", "1Week", "1Month") else "intraday_bars"
    if m == "official":
        syms = [tickers] if isinstance(tickers, str) else list(tickers)
        if all(_officially(s) for s in syms):
            try:
                return _official_download(tickers, **{k: v for k, v in kw.items() if k in ("start", "end", "period", "interval", "auto_adjust", "prepost")})
            except Exception as e:
                _note(kind, False, error=f"official failed, used Yahoo: {type(e).__name__}: {str(e)[:120]}")
        else:
            _note("still_yahoo", True, f"no official source: {[s for s in syms if not _officially(s)][:5]}")
    res = _yf.download(tickers, *args, **kw)
    if m == "compare" and res is not None and not getattr(res, "empty", True) and _sample(kind):
        _bg(_cmp_frames, kind, res, tickers, {k: v for k, v in kw.items() if k in ("start", "end", "period", "interval", "auto_adjust", "prepost")})
    return res


class Ticker:
    """yfinance's Ticker, with history, options, option_chain and fast_info answered officially (or compared)."""

    def __init__(self, t, *a, **kw):
        self._t = t
        self._y = _yf.Ticker(t, *a, **kw)

    def __getattr__(self, k):  # calendar, holders, analyst actions, financials: still Yahoo (counted); info: see below
        if k == "info":
            return self._info()
        if k in ("calendar", "institutional_holders", "major_holders", "mutualfund_holders", "upgrades_downgrades",
                 "financials", "balance_sheet", "cashflow", "insider_transactions", "earnings_dates", "recommendations"):
            _note("still_yahoo", True, f"{k}")
        return getattr(self._y, k)

    def _info(self):
        """After the switch: fundamentals.py (SEC XBRL, Alpaca prices, Benzinga analysts, 13F, the kept profile). During
        the side-by-side: Yahoo's answer; its static part is kept for later, and its numbers are compared with ours."""
        m = mode()
        if m == "official" and _officially(self._t):
            try:
                import fundamentals
                return fundamentals.info(self._t)
            except Exception as e:
                _note("company_info", False, error=f"official failed, used Yahoo: {type(e).__name__}: {str(e)[:120]}")
        _note("still_yahoo", True, "info")
        y = self._y.info
        if m == "compare" and isinstance(y, dict) and y:
            try:
                import fundamentals
                fundamentals.keep_profile(self._t, y)
                o = fundamentals.info(self._t)
                try:
                    import shortint
                    c_ = shortint.compare_yahoo(self._t, y)
                    if c_:
                        _note("short_interest", *c_)
                except Exception as e_:
                    _note("short_interest", False, error=f"{type(e_).__name__}: {str(e_)[:120]}")
                for k_, tol_ in (("marketCap", 0.15), ("totalRevenue", 0.15)):
                    a_, b_ = y.get(k_), o.get(k_)
                    if a_ and b_ and (k_ != "totalRevenue" or (o.get("financialCurrency") or "USD") == (y.get("financialCurrency") or "USD")):
                        _note("company_info", abs(b_ / a_ - 1) <= tol_, f"{self._t} {k_}: Yahoo {a_:,.0f}, ours {b_:,.0f}")
            except Exception as e:
                _note("company_info", False, error=f"{type(e).__name__}: {str(e)[:120]}")
        return y

    def history(self, *a, **kw):
        m = mode()
        if m == "official" and _officially(self._t):
            try:
                d = _official_download(self._t, **{k: v for k, v in kw.items() if k in ("start", "end", "period", "interval", "auto_adjust", "prepost")})
                if d is not None and not d.empty:
                    import pandas as pd
                    h = pd.DataFrame({f: d[f][self._t] for f in ("Open", "High", "Low", "Close", "Volume")})
                    if h.index.tz is None:
                        h.index = h.index.tz_localize("America/New_York")
                    h["Dividends"], h["Stock Splits"] = 0.0, 0.0
                    return h
            except Exception as e:
                _note("daily_bars", False, error=f"history official failed, used Yahoo: {str(e)[:120]}")
        res = self._y.history(*a, **kw)
        if m == "compare" and not self._t.startswith("^") and res is not None and len(res) and _sample("history"):
            kind = "daily_bars" if _TF.get(kw.get("interval", "1d"), "1Day") in ("1Day", "1Week", "1Month") else "intraday_bars"
            import pandas as pd
            yres = pd.concat({"Close": pd.DataFrame({self._t: res["Close"]})}, axis=1)
            if kind == "daily_bars":
                yres.index = pd.DatetimeIndex(yres.index.tz_localize(None).normalize().astype("datetime64[s]"))
            _bg(_cmp_frames, kind, yres, [self._t], {k: v for k, v in kw.items() if k in ("start", "end", "period", "interval", "auto_adjust", "prepost")})
        return res

    @property
    def options(self):
        if mode() == "official":
            try:
                return _official_expiries(self._t)
            except Exception as e:
                _note("options", False, error=f"expiries official failed, used Yahoo: {str(e)[:120]}")
        return self._y.options

    def option_chain(self, date=None, *a, **kw):
        m = mode()
        if m == "official":
            try:
                return _official_chain(self._t, date)
            except Exception as e:
                _note("options", False, error=f"chain official failed, used Yahoo: {str(e)[:120]}")
        res = self._y.option_chain(date, *a, **kw)
        if m == "compare" and _sample(f"options", per_hour=12):
            _bg(self._cmp_chain, date, res)
        return res

    def _cmp_chain(self, date, yres):
        try:
            o = _official_chain(self._t, date)
            for side in ("calls", "puts"):
                y, f = getattr(yres, side), getattr(o, side)
                if y is None or not len(y):
                    continue
                if f is None or not len(f):
                    _note("options", False, f"{self._t} {date} {side}: none in official"); continue
                j = y.merge(f, on="strike", suffixes=("_y", "_o"))
                cover = len(j) / len(y)
                oi = j[(j.openInterest_y > 50)]
                oi_ok = ((oi.openInterest_o - oi.openInterest_y).abs() / oi.openInterest_y <= TOL["options_oi"]).mean() if len(oi) else 1.0
                mid_y, mid_o = (j.bid_y + j.ask_y) / 2, (j.bid_o + j.ask_o) / 2
                live = j[(j.bid_y > 0) & (j.ask_y > 0)]
                mid_ok = (((mid_o - mid_y).abs() / mid_y.where(mid_y > 0)).loc[live.index] <= TOL["options_mid"]).mean() if len(live) else 1.0
                ok = cover >= 0.9 and oi_ok >= 0.9 and mid_ok >= 0.8
                _note("options", ok, f"{self._t} {date} {side}: strikes matched {cover:.0%}, open interest within 5% {oi_ok:.0%}, "
                                     f"mid price within 10% {mid_ok:.0%}")
        except Exception as e:
            _note("options", False, error=f"{type(e).__name__}: {str(e)[:160]}")

    @property
    def fast_info(self):
        m = mode()
        if m == "official":
            try:
                fi = _official_fast_info(self._t)
                if fi.get("last_price"):
                    return fi
            except Exception as e:
                _note("last_price", False, error=f"official failed, used Yahoo: {str(e)[:120]}")
        res = self._y.fast_info
        if m == "compare" and not self._t.startswith("^") and _sample("last_price", per_hour=20):
            try:
                y = float(res["last_price"])
                _bg(self._cmp_last, y)
            except Exception:
                pass
        return res

    def _cmp_last(self, y):
        try:
            o = _official_fast_info(self._t).get("last_price")
            if not o:
                _note("last_price", False, f"{self._t}: no official last price"); return
            gap = abs(o - y) / y
            _note("last_price", gap <= TOL["last_price"], f"{self._t}: Yahoo {y:.2f} vs official {o:.2f} ({gap:.2%})")
        except Exception as e:
            _note("last_price", False, error=f"{type(e).__name__}: {str(e)[:160]}")


# ---------------------------------------------------------------- the daily verdict and the switch
def close_day(day=None):
    """After the close on a trading day: was it clean? Five clean days in a row switch the core calls to official."""
    with _L:
        _flush()
    day = str(day or dt.date.today())
    try:
        log = json.load(open(LOG))
    except Exception:
        return None
    d = (log.get("days") or {}).get(day) or {}
    why = []
    for k in CORE:
        v = d.get(k)
        if not v or v["n"] < 3:
            why.append(f"{k}: too few comparisons ({(v or {}).get('n', 0)})"); continue
        if v["errors"]:
            why.append(f"{k}: {v['errors']} official errors")
        if v["ok"] / v["n"] < 0.95:
            why.append(f"{k}: only {v['ok']}/{v['n']} agreed")
    verdicts = log.setdefault("verdicts", {})
    verdicts[day] = {"clean": not why, "why": why, "still_yahoo_calls": (d.get("still_yahoo") or {}).get("n", 0)}
    streak = 0
    for k2 in sorted(verdicts, reverse=True):
        if verdicts[k2]["clean"]:
            streak += 1
        else:
            break
    log["clean_streak"] = streak
    json.dump(log, open(LOG + ".tmp", "w"), indent=1)
    os.replace(LOG + ".tmp", LOG)
    return {"day": day, **verdicts[day], "streak": streak}


def switch(why):
    json.dump({"mode": "official", "since": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "why": why}, open(OVERRIDE, "w"), indent=1)
    _MODE["at"] = 0
