"""The way off Yahoo (Faudel, Nov 29 2026: "Yahoo: move off it now. Start the side-by-side this week and switch only
after a clean week."). Every module imports this instead of yfinance: `import yfshim as yf`.

Modes (config data_source):
  yahoo     exactly yfinance, as before (the way back: set it and everything is on Yahoo again)
  compare   yfinance still answers, so nothing in trading changes; a sample of the same calls is repeated on the official
            sources in the background and every difference is logged (memory/sidebyside.json).

EACH KIND OF CALL MOVES ON ITS OWN TEST (Faudel, Dec 3 2026: "Fix the comparisons so each source is judged on what it
can actually have at that moment, decide by test which calls move, and tell me the date."). GROUPS below: stock and ETF
prices, option chains, Bitcoin and Ether, the VIX's history. A group is clean on a trading day when each of its kinds
has enough comparisons, no official errors and 95%+ agreement (90% for freshness). Five clean trading days in a row,
counted from FAIR_SINCE (the first day under these comparisons), move that group at 8 PM (memory/data_source.json
"moved"); the others stay on Yahoo with their own count. The side sources (earnings dates, analyst actions, insider
trades, holders, company numbers, the Asia nowcast, macro events) never move by themselves: a 95% bar can hide one wrong
earnings date, so each is moved by hand (move()) after a look at its misses. mode(kind) answers for one kind.

What the official side can have, and what the comparisons therefore judge:
  - Alpaca's free plan has full-market (SIP) bars up to 15 minutes ago and one exchange (IEX) in real time. Official
    intraday bars are the full-market ones up to 16 minutes back, then IEX's for the newest minutes; a daily frame's row
    for today is rebuilt from those while the session is on. Bars that ended 16+ minutes ago are compared bar for bar
    (intraday_bars, daily_bars on whole days); the newest price is compared apart (last_price) and how far behind
    Yahoo's newest bar it is (fresh_price, 9:40-4:00). Before 8 AM and after 5 PM IEX is closed, so official
    extended-hours prices are 16 minutes old then (late_hours: recorded, not judged).
  - Hourly bars are built from 30-minute ones so they start on the half hour like Yahoo's. Crypto daily bars are built
    from hourly ones on UTC days like Yahoo's.
  - Alpaca's history starts in 2016: a call that asks for earlier days stays on Yahoo (long_history: recorded).
  - The VIX: Cboe's history file has a day's close late and never the VIX during the day, and Cboe's quote pages forbid
    automated downloads. Until there is a same-day source we may use, the days Cboe's file lacks come from Yahoo, counted
    as still on Yahoo: the panic-day rule must never size on yesterday's VIX.
  - Option chains are judged on what the bot reads from them (strikes, where the open interest sits, prices and implied
    volatility near the money), not strike-by-strike open interest: the two sources can show different days' counts.
Nothing written to the log carries a price or a count from Alpaca: percentages, dates and bar counts only (the log is
in the public repo)."""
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
GROUPS = {"prices": ("daily_bars", "intraday_bars", "last_price", "fresh_price"), "options": ("options",),
          "crypto": ("crypto_bars",), "vix": ("vix_bars",)}
LABEL = {"prices": "stock and ETF prices", "options": "option chains", "crypto": "Bitcoin and Ether prices",
         "vix": "the VIX's history"}
SIDE = ("company_info", "short_interest", "earnings_dates", "analyst_actions", "insider_trades", "holders", "nowcast_asia",
        "macro_events", "eia_macro")
_GROUP_OF = {k: g for g, ks in GROUPS.items() for k in ks}
FAIR_SINCE = "2026-12-08"   # the first trading day judged by the comparisons above; earlier verdicts don't count
BAR = {"fresh_price": 0.90}  # share of comparisons that must agree (0.95 unless listed)
MIN_N = {"crypto_bars": 1, "vix_bars": 1}  # comparisons a kind needs in a day (3 unless listed)
DELAY_MIN = 16               # the free plan's full-market data is 15 minutes behind; we ask 16 back
_MIN = {"1m": 1, "2m": 2, "5m": 5, "15m": 15, "30m": 30, "60m": 60, "1h": 60}
# measured on the VM's first night (Nov 29): Alpaca's close is the last regular-session print, Yahoo's sometimes the closing
# auction; a 0.3% gap on CCJ and a cent on $2 stocks are not errors. A cent (or 0.5%) is the bar for the latest close.
TOL = {"daily_bars": 0.005, "intraday_bars": 0.005, "last_price": 0.005, "options_oi": 0.05, "options_mid": 0.10}
CENT = 0.011
_L = threading.Lock()
_AGG = {}
_LAST = {}
_MODE = {"at": 0, "mode": "yahoo", "moved": {}}
_CACHE = {}
Chain = namedtuple("Options", ["calls", "puts", "underlying"])


def _read_mode():
    if time.time() - _MODE["at"] > 60:
        m, moved = "yahoo", {}
        try:
            m = json.load(open(os.path.join(ROOT, "config.json"))).get("data_source", "yahoo")
        except Exception:
            pass
        try:
            o = json.load(open(OVERRIDE))
            if o.get("mode") in ("yahoo", "compare", "official"):
                m = o["mode"]
            if isinstance(o.get("moved"), dict):
                moved = o["moved"]
        except Exception:
            pass
        _MODE.update(at=time.time(), mode=m, moved=moved)
    return _MODE


def mode(kind=None):
    """Without a kind: the bot's mode (yahoo or compare; 'official' only if set by hand for everything). With one
    (daily_bars, options, earnings_dates ...): 'official' once that kind's group has moved, else the bot's mode."""
    s = _read_mode()
    if kind is None or s["mode"] != "compare":
        return s["mode"]
    return "official" if _GROUP_OF.get(kind, kind) in s["moved"] else "compare"


def __getattr__(name):  # anything else (yf.Tickers, yf.__version__ ...) is plain yfinance
    return getattr(_yf, name)


# ---------------------------------------------------------------- official sources
OTC = {"SRUUF", "YLLXF", "NATKY", "DYLLF", "PALAF", "BQSSF", "FSURF"}  # over-the-counter: not in Alpaca's free SIP/IEX feeds
OLD = dt.datetime(2016, 1, 1, tzinfo=dt.timezone.utc)                  # Alpaca's history starts here


def _officially(sym):
    """Symbols the official sources cover: U.S. stocks and ETFs, crypto (-USD), the VIX. Not foreign listings (.TO),
    indices (^N225), futures or currencies (NG=F, CADUSD=X), or over-the-counter names (SRUUF): those stay on Yahoo
    until the Hunter finds official ones (Sprott's own page already gives the trust's price, sput.py)."""
    s = str(sym)
    if s in OTC or (len(s) == 5 and s.isalpha() and s.endswith("F")):
        return False
    return s == "^VIX" or not (s.startswith("^") or "." in s or "=" in s)


def _kind(sym, daily=True):
    """Which comparison (and which move) a symbol's bars belong to; None when there is no official source for it."""
    s = str(sym)
    if s == "^VIX":
        return "vix_bars" if daily else None  # Cboe's file is daily
    if not _officially(s):
        return None
    if s.endswith("-USD"):
        return "crypto_bars"
    return "daily_bars" if daily else "intraday_bars"


def _too_old(kw):
    """Does the call ask for days before 2016? Alpaca can't have them, so the whole call stays on Yahoo."""
    try:
        if kw.get("start") is not None:
            return dt.datetime.fromisoformat(str(kw["start"])[:10]).replace(tzinfo=dt.timezone.utc) < OLD
    except Exception:
        return True
    return kw.get("period") == "max"


def _ny(now=None):
    import zoneinfo
    return (now or dt.datetime.now(dt.timezone.utc)).astimezone(zoneinfo.ZoneInfo("America/New_York"))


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
_COLS = ["Open", "High", "Low", "Close", "Volume"]


def _span(start, end, period):
    """(start, end, live). The end is never closer than 16 minutes to now (the free plan's full-market data); live says
    the caller asked for bars up to now, so the newest minutes are wanted too."""
    now = dt.datetime.now(dt.timezone.utc)
    edge = now - dt.timedelta(minutes=DELAY_MIN)
    end_ = edge if end is None else dt.datetime.fromisoformat(str(end)[:10]).replace(tzinfo=dt.timezone.utc)
    live = end_ >= edge
    end_ = min(end_, edge)
    if start is not None:
        st = dt.datetime.fromisoformat(str(start)[:10]).replace(tzinfo=dt.timezone.utc)
    elif period == "ytd":
        st = dt.datetime(now.year, 1, 1, tzinfo=dt.timezone.utc)
    else:
        st = end_ - dt.timedelta(days=_PER.get(period or "1mo", 32))
    return max(st, OLD), end_, live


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


def _col(df, field, sym):
    """One ticker's field out of a yfinance-style frame, however its columns are grouped. None when it isn't there."""
    import pandas as pd
    try:
        if isinstance(df.columns, pd.MultiIndex):
            for a, b in ((field, sym), (sym, field)):
                if (a, b) in df.columns:
                    return df[(a, b)]
            return None
        return df[field] if field in df.columns else None
    except Exception:
        return None


def _field(df, field, syms=None):
    """One field of a yfinance-style frame as a DataFrame with a column per ticker (None when the field isn't there)."""
    import pandas as pd
    if df is None or getattr(df, "empty", True):
        return None
    if isinstance(df.columns, pd.MultiIndex):
        for lvl in (0, 1):
            if field in df.columns.get_level_values(lvl):
                return df.xs(field, axis=1, level=lvl)
        return None
    if field in df.columns and syms and len(syms) == 1:
        return df[[field]].rename(columns={field: syms[0]})
    return None


def _vix_topup(got):
    """Cboe's history file gets a day's close late (measured: officialdaily.AVAILABLE, data/daily/_arrivals.json) and never
    has the VIX during the day. Until there is a same-day official source we may use, the days Cboe's file doesn't have
    yet come from Yahoo, counted as still on Yahoo: a rule that reads today's VIX (the panic-day sizing, the fear-fade
    buy) must not get yesterday's."""
    import pandas as pd
    ny = _ny()
    want = ny.date() if ny.time() >= dt.time(9, 30) else ny.date() - dt.timedelta(days=1)
    while want.weekday() >= 5:
        want -= dt.timedelta(days=1)
    v = got.get("^VIX")
    have = v.index[-1] if v is not None and len(v) else None
    if have is not None and have.date() >= want:
        return
    y = _yf.download("^VIX", period="5d", auto_adjust=True, progress=False)
    if y is None or getattr(y, "empty", True):
        return
    cols = {f: _col(y, f, "^VIX") for f in ("Open", "High", "Low", "Close")}
    if cols["Close"] is None:
        return
    add = pd.DataFrame({f: (c if c is not None else cols["Close"]) for f, c in cols.items()}).dropna(subset=["Close"])
    ix = pd.DatetimeIndex(add.index)
    add.index = (ix.tz_localize(None) if ix.tz is not None else ix).normalize()
    add["Volume"] = 0.0
    if have is not None:
        add = add[add.index > have]
    if len(add):
        got["^VIX"] = pd.concat([v, add]) if have is not None else add
        _note("still_yahoo", True, "the VIX's newest day (Cboe's file has it late)")


def _alpaca_bars(kind, syms, tf, start, end, feed="sip", auto_adjust=True):
    """{symbol: [bars]} from Alpaca's bars endpoint (stocks or crypto), every page."""
    import urllib.parse
    iso = lambda x: x.isoformat().replace("+00:00", "Z")
    rows, tok = {}, None
    while True:
        if kind == "stocks":
            q = {"symbols": ",".join(syms), "timeframe": tf, "start": iso(start), "end": iso(end),
                 "adjustment": "all" if auto_adjust else "raw", "feed": feed, "limit": 10000}
            url = "https://data.alpaca.markets/v2/stocks/bars?" + urllib.parse.urlencode(q)
        else:
            q = {"symbols": ",".join(x.replace("-USD", "/USD") for x in syms), "timeframe": tf, "start": iso(start),
                 "end": iso(end), "limit": 10000}
            url = "https://data.alpaca.markets/v1beta3/crypto/us/bars?" + urllib.parse.urlencode(q)
        if tok:
            url += "&page_token=" + urllib.parse.quote(tok)
        d = _alpaca(url)
        for sym, bs in (d.get("bars") or {}).items():
            rows.setdefault(sym.replace("/USD", "-USD"), []).extend(bs)
        tok = d.get("next_page_token")
        if not tok:
            break
    return rows


def _frame(bs):
    import pandas as pd
    f = pd.DataFrame(bs)
    ts = pd.to_datetime(f["t"], utc=True).dt.tz_convert("America/New_York")
    return pd.DataFrame({"Open": f["o"].values, "High": f["h"].values, "Low": f["l"].values, "Close": f["c"].values,
                         "Volume": f["v"].astype(float).values}, index=pd.DatetimeIndex(ts))


def _group(df, key):
    import pandas as pd
    g = df.groupby(key)
    return pd.DataFrame({"Open": g.Open.first(), "High": g.High.max(), "Low": g.Low.min(), "Close": g.Close.last(),
                         "Volume": g.Volume.sum()})


def _bars(symbols, start, end, interval="1d", auto_adjust=True, prepost=False, live=False):
    """{symbol: DataFrame(Open, High, Low, Close, Volume)} from Alpaca (stocks, ETFs, crypto), Cboe (^VIX).
    Stocks: full-market (SIP) bars, which the free plan has up to 16 minutes ago. With live=True the newest intraday
    bars come from Alpaca's real-time IEX feed: one exchange, so real prices but a fraction of the volume; the volume of
    those few bars is scaled by today's full-market/IEX ratio for that stock (an estimate, replaced by the real bars 16
    minutes later). A full-market bar that hadn't ended 16 minutes ago comes back cut short, so it is taken from IEX too.
    Hourly bars are built from 30-minute ones, so they start on the half hour like Yahoo's (9:30, 10:30 ... 15:30).
    Crypto has no delay; its daily bars are built from hourly ones on UTC days like Yahoo's (Alpaca's own end elsewhere)."""
    import pandas as pd
    out = {}
    tf = _TF.get(interval, "1Day")
    daily = tf in ("1Day", "1Week", "1Month")
    stocks = [s for s in symbols if not s.startswith("^") and "-USD" not in s and "." not in s and "=" not in s]
    crypto = [s for s in symbols if s.endswith("-USD")]
    now = dt.datetime.now(dt.timezone.utc)
    for s in symbols:
        if s == "^VIX":
            out[s] = _vix(start, end)
    half = tf == "1Hour" and not prepost
    atf = "30Min" if half else tf
    step = dt.timedelta(minutes=30 if half else _MIN.get(interval, 5))
    for i in range(0, len(stocks), 50):
        syms = stocks[i:i + 50]
        rows = _alpaca_bars("stocks", syms, atf, start, end, "sip", auto_adjust) if end > start else {}
        tail = {}
        ny = _ny(now)
        day0 = ny.replace(hour=4, minute=0, second=0, microsecond=0).astimezone(dt.timezone.utc)
        if (live and not daily and ny.weekday() < 5 and dt.time(8, 0) <= ny.time() < dt.time(17, 15)  # IEX's hours: 8 AM to 5 PM
                and time.time() - _CACHE.get(("iex_refused",), 0) > 6 * 3600):
            try:
                tail = _alpaca_bars("stocks", syms, atf, max(start, day0), now, "iex", auto_adjust)
            except Exception as e:
                if type(e).__name__ != "Cooling":  # a refused request cools the whole Alpaca data host for every other job
                    _CACHE[("iex_refused",)] = time.time()  # (ratekeeper): after one refusal, not asked again for six hours
                _note("intraday_bars", False, error=f"the real-time bars failed: {type(e).__name__}: {str(e)[:120]}")
        for sym in syms:
            bs, tl = rows.get(sym) or [], tail.get(sym) or []
            if not bs and not tl:
                continue
            df = _frame(bs) if bs else pd.DataFrame(columns=_COLS, dtype=float, index=pd.DatetimeIndex([], tz="America/New_York"))
            if daily:
                df.index = pd.DatetimeIndex(df.index.tz_localize(None).normalize().astype("datetime64[s]"), name="Date")
                out[sym] = df
                continue
            if live:
                df = df[df.index <= pd.Timestamp(end - step)]  # whole bars only: the one at the edge is cut short
                if tl:
                    t_ = _frame(tl)
                    new = t_[t_.index > df.index[-1]] if len(df) else t_
                    if len(new):
                        both = t_.index.intersection(df.index)
                        both = both[[x.time() >= dt.time(9, 30) and x >= pd.Timestamp(day0) for x in both]]
                        vi, vs = float(t_.loc[both, "Volume"].sum()), float(df.loc[both, "Volume"].sum())
                        if vi > 0 and vs > vi:
                            new = new.copy()
                            new["Volume"] = new["Volume"] * min(vs / vi, 500.0)
                        df = pd.concat([df, new])
            if not prepost:
                t = df.index.time
                df = df[(t >= dt.time(9, 30)) & (t < dt.time(16, 0))]
            if half and len(df):
                df = _group(df, (df.index - pd.Timedelta(minutes=30)).floor("60min") + pd.Timedelta(minutes=30))
            df.index = pd.DatetimeIndex(df.index.astype("datetime64[s, America/New_York]"), name="Datetime")
            out[sym] = df
    if crypto:
        cend = now if live else end
        rows = _alpaca_bars("crypto", crypto, "1Hour" if daily else tf, start, cend)
        for sym, bs in rows.items():
            if not bs:
                continue
            df = _frame(bs)
            if daily:
                u = df.index.tz_convert("UTC")
                df = _group(df, u.tz_localize(None).normalize())
                df.index = pd.DatetimeIndex(df.index.astype("datetime64[s]"), name="Date")
            else:
                df.index = pd.DatetimeIndex(df.index.astype("datetime64[s, America/New_York]"), name="Datetime")
            out[sym] = df
    return out


def _today_rows(got, stocks, auto_adjust):
    """A daily frame's row for today while the session is on: rebuilt from today's 5-minute bars (full-market up to 16
    minutes ago, IEX after that), the way market.fetch rebuilds Yahoo's. The delayed feed's own bar for today is 16
    minutes old or missing. Before 9:30 there is no row for today, like Yahoo's; from 4:20 PM the day's own bar is whole."""
    import pandas as pd
    now = dt.datetime.now(dt.timezone.utc)
    ny = _ny(now)
    today = pd.Timestamp(ny.date())
    if ny.weekday() >= 5 or ny.time() >= dt.time(16, 20) or not stocks:
        return
    if ny.time() < dt.time(9, 30):
        for s in stocks:
            d = got.get(s)
            if d is not None and len(d) and d.index[-1] >= today:
                got[s] = d[d.index < today]
        return
    key = ("today", tuple(sorted(stocks)), bool(auto_adjust))
    hit = _CACHE.get(key)
    if hit and time.time() - hit[0] < 45:
        rows = hit[1]
    else:
        opened = ny.replace(hour=9, minute=30, second=0, microsecond=0).astimezone(dt.timezone.utc)
        intr = _bars(stocks, opened, now - dt.timedelta(minutes=DELAY_MIN), "5m", auto_adjust, False, live=True)
        rows = {s: [float(b.Open.iloc[0]), float(b.High.max()), float(b.Low.min()), float(b.Close.iloc[-1]), float(b.Volume.sum())]
                for s, b in intr.items() if len(b)}
        for k in [k for k, v in _CACHE.items() if k[0] == "today" and time.time() - v[0] > 600]:
            _CACHE.pop(k, None)
        _CACHE[key] = (time.time(), rows)
    for s, row in rows.items():
        d = got.get(s)
        add = pd.DataFrame([row], columns=_COLS, index=pd.DatetimeIndex([today]).astype("datetime64[s]"))
        d = add if d is None or not len(d) else pd.concat([d[d.index < today], add])
        d.index = pd.DatetimeIndex(d.index, name="Date")
        got[s] = d


def _official_download(tickers, start=None, end=None, period=None, interval="1d", auto_adjust=True, prepost=False, topup=True, **kw):
    import pandas as pd
    syms = [tickers] if isinstance(tickers, str) else list(tickers)
    daily = _TF.get(interval, "1Day") in ("1Day", "1Week", "1Month")
    sessions = None
    if not start and period in ("1d", "2d", "5d") and not daily:
        sessions = int(period[0])  # Yahoo's '1d' at 15-minute bars = the last session, also on a Sunday
        a, b, live = _span(None, end, {1: "7d", 2: "7d", 5: "15d"}[sessions])
    else:
        a, b, live = _span(start, end, period if period else (None if start else "1mo"))
    got = _bars(syms, a, b, interval, auto_adjust, prepost, live=live)
    if live and _TF.get(interval, "1Day") == "1Day":
        _today_rows(got, [s for s in syms if _kind(s) == "daily_bars"], auto_adjust)
        if topup and "^VIX" in syms:
            _vix_topup(got)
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
    oi_days = set()
    for c in contracts:
        if c.get("expiration_date") != expiry:
            continue
        sn = snaps.get(c["symbol"]) or {}
        q, tr, bar = sn.get("latestQuote") or {}, sn.get("latestTrade") or {}, sn.get("dailyBar") or {}
        k = float(c.get("strike_price") or 0)
        kind = c.get("type")
        if c.get("open_interest_date"):
            oi_days.add(str(c["open_interest_date"])[:10])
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
    return Chain(mk(rows.get("call", [])), mk(rows.get("put", [])),
                 {"regularMarketPrice": spot, "openInterestDate": max(oi_days) if oi_days else None})


def _official_expiries(t):
    contracts, _ = _chain_all(t)
    return tuple(sorted({c["expiration_date"] for c in contracts if c.get("expiration_date")}))


class _FastInfo(dict):
    def __getattr__(self, k):
        return self.get(k)


def _stamp(ts):
    try:
        return dt.datetime.fromisoformat(str(ts)[:19]).replace(tzinfo=dt.timezone.utc).timestamp()
    except Exception:
        return 0.0


def _official_fast_info(t):
    """The newest price we may have: IEX's last trade (real time), or the full-market bars 16 minutes back when IEX
    hasn't traded the stock since then."""
    s = (_snapshots([t]) or {}).get(t) or {}
    tr = s.get("latestTrade") or {}
    last = tr.get("p")
    if time.time() - _stamp(tr.get("t")) > (DELAY_MIN + 2) * 60:
        try:
            end = dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=DELAY_MIN)
            bs = _alpaca_bars("stocks", [t], "1Min", end - dt.timedelta(minutes=60), end, "sip", False).get(t) or []
            if bs and _stamp(bs[-1].get("t")) + 60 > _stamp(tr.get("t")):
                last = bs[-1]["c"]
        except Exception:
            pass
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
        a = _AGG.setdefault(day, {}).setdefault(kind, {"n": 0, "ok": 0, "errors": 0, "examples": [], "good": []})
        a["n"] += 1
        a["ok"] += bool(ok)
        if error:
            a["errors"] += 1
        if (not ok or error) and len(a["examples"]) < 12:
            a["examples"].append(str(error or detail)[:300])
        elif ok and detail and kind != "still_yahoo":  # the last few that agreed, to read what "agreed" looked like
            a["good"] = (a["good"] + [str(detail)[:300]])[-3:]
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
                if v.get("good"):
                    cur["good"] = (cur.get("good", []) + v["good"])[-3:]; v["good"] = []
        old["days"] = dict(sorted(days.items())[-40:])
        old["mode"] = mode()
        json.dump(old, open(LOG + ".tmp", "w"), indent=1)
        os.replace(LOG + ".tmp", LOG)
    except Exception as e:
        print("side-by-side log", e)


def _sample(key, per_hour=6, spread=False):
    """At most per_hour official repeats of the same kind of call, so the free API limits are never near. spread=True
    also keeps them 60/per_hour minutes apart: the main loop asks for prices every minute, and the first six calls of
    each hour are not a fair picture of a day (freshness least of all)."""
    now = time.time()
    with _L:
        lst = [t for t in _LAST.get(key, []) if now - t < 3600]
        if len(lst) >= per_hour or (spread and lst and now - lst[-1] < 3600 / per_hour):
            _LAST[key] = lst
            return False
        _LAST[key] = lst + [now]
    return True


def _bg(fn, *a):
    threading.Thread(target=fn, args=a, daemon=True).start()


def _cmp_frames(kind, yres, tickers, kw):
    """Yahoo's answer against the official one for the same call, each symbol under its own kind (_kind)."""
    try:
        syms = [tickers] if isinstance(tickers, str) else list(tickers)
        daily = kind == "daily_bars"
        mine = [s for s in syms if _kind(s, daily) and mode(_kind(s, daily)) == "compare"]  # a moved kind isn't compared any more
        for s in syms:
            if not _kind(s, daily):
                _note("still_yahoo", True, f"no official source for {s}")
        yc = _field(yres, "Close", syms)
        if not mine or yc is None:
            return
        old = _too_old(kw)
        if old:  # these calls stay on Yahoo; what Alpaca has of them from 2016 is recorded on a few names an hour, no more:
            _note("still_yahoo", True, "history before 2016")  # ten years of days for a whole universe is 40 pages and tens of MB
            if not _sample("long_history", per_hour=1):
                return
            mine = sorted(mine, key=lambda s_: _kind(s_, daily) == "daily_bars")[:8]
        now = dt.datetime.now(dt.timezone.utc)
        ores = _official_download(mine, topup=False, **kw)
        oc = _field(ores, "Close", mine)
        hl = {f: (_field(yres, f, syms), _field(ores, f, mine)) for f in ("High", "Low")} if daily and not old else {}
        for t in mine:
            if t not in yc.columns:
                continue
            k = _kind(t, daily)
            if old and k == "daily_bars":
                k = "long_history"  # recorded, not judged: these calls stay on Yahoo
            a = yc[t].dropna()
            if not len(a):
                continue
            b = oc[t].dropna() if oc is not None and t in oc.columns else a.iloc[:0]
            if not len(b):
                _note(k, False, f"{t}: missing in official"); continue
            a = a[a.index >= b.index[0]]  # the official history starts in 2016: compare where both exist
            if not len(a):
                continue
            if daily:
                _cmp_daily(k, t, a, b, _ny(now), {f: (y_[t].dropna(), o_[t].dropna()) for f, (y_, o_) in hl.items()
                                                   if y_ is not None and o_ is not None and t in y_.columns and t in o_.columns})
            else:
                _cmp_intraday(k, t, a, b, now, kw.get("interval", "5m"))
    except Exception as e:
        _note(kind, False, error=f"{type(e).__name__}: {str(e)[:160]}")


def _cmp_daily(k, t, a, b, ny, hl=None):
    """Whole days only: today's bar is still moving in both sources while the session is on (and the official one is 16
    minutes behind by rule), so today's price is judged as a latest price instead."""
    today = ny.date()
    if k == "crypto_bars":
        utc_day = dt.datetime.now(dt.timezone.utc).date()
        whole = lambda x: x.date() < utc_day  # crypto days are UTC days and today's never stops moving
    else:
        over = ny.weekday() >= 5 or ny.time() >= dt.time(16, 20)
        whole = lambda x: x.date() < today or over
    af, bf = a[[whole(x) for x in a.index]], b[[whole(x) for x in b.index]]
    if k == "daily_bars" and ny.weekday() < 5 and dt.time(9, 40) <= ny.time() < dt.time(16, 0) and a.index[-1].date() == today:
        if b.index[-1].date() == today:
            y0, o0 = float(a.iloc[-1]), float(b.iloc[-1])
            gap = abs(o0 - y0) / (abs(y0) or 1.0)
            _note("last_price", gap <= max(TOL["last_price"], CENT / (abs(y0) or 1.0)), f"{t}: today's price in the daily bars, gap {gap:.2%}")
        else:
            _note("last_price", False, f"{t}: no row for today in the official daily bars")
    if not len(af):
        return
    common = af.index.intersection(bf.index)
    if len(common) < max(1, int(0.95 * len(af)) - 1):
        _note(k, False, f"{t}: official has {len(common)} of {len(af)} days"); return
    x, y = af.loc[common], bf.loc[common]
    px_ = abs(float(x.iloc[-1])) or 1.0
    last_gap = abs(float(y.iloc[-1]) - float(x.iloc[-1])) / px_
    if k == "vix_bars":  # an index level: what matters is where it stands against the rules' lines (25, 30)
        lvl_ok = float(((y - x).abs() / x.abs() <= 0.01).mean())
        _note(k, last_gap <= 0.01 and lvl_ok >= 0.95, f"{t}: latest whole day's gap {last_gap:.2%}, level within 1% on {lvl_ok:.0%} of {len(common)} days")
        return
    crypto = k == "crypto_bars"
    ra, rb = x.pct_change().dropna(), y.pct_change().dropna()
    lvl = x.abs().shift(1).reindex(ra.index)  # a cent on each of two closes, in return terms
    base = 0.005 if crypto else 0.003          # two crypto venues are never the same print
    rtol = (2 * CENT / lvl).clip(lower=base).fillna(base)
    diff = (ra - rb).abs()
    miss, worst = int((diff > rtol).sum()), (float(diff.max()) if len(diff) else 0.0)
    # One odd closing print (an auction against a last trade) puts two daily moves off, and in a 20-day window that used
    # to fail the stock. Allowed: two moves, or 2% of a long window (10% for crypto: two venues). Never allowed: one move
    # off by 3 points or more, which is a split or a special dividend one side missed.
    allow = max(2, int((0.10 if crypto else 0.02) * len(ra)))
    ok = last_gap <= max(0.01 if crypto else TOL["daily_bars"], CENT / px_) and miss <= allow and worst < 0.03
    _note(k, ok, f"{t}: latest whole day's close gap {last_gap:.2%}; {miss} of {len(ra)} daily moves differ by more than "
                 f"{base * 100:.1f} points (or 2 cents), the largest by {worst * 100:.1f} points")
    if hl and k == "daily_bars":  # the highs and lows the stops and the 20-day high read: recorded, not judged
        try:
            oks = []
            for f in ("High", "Low"):
                ya, ob = hl[f]
                c2 = ya.index.intersection(ob.index).intersection(common)[-20:]
                if len(c2):
                    oks.append(float(((ob.loc[c2] - ya.loc[c2]).abs() / ya.loc[c2].abs() <= 0.005).mean()))
            if oks:
                _note("highs_lows", min(oks) >= 0.9, f"{t}: highs and lows within 0.5% on {min(oks):.0%} of the last 20 whole days")
        except Exception:
            pass


def _cmp_intraday(k, t, a, b, now, interval):
    """Bars that ended 16+ minutes ago: bar for bar against the full-market feed. The newest ones: is the official
    newest price (IEX, or the 16-minute-old bars when IEX is closed) the price Yahoo had at that same bar, and how far
    behind Yahoo's newest bar is it?"""
    import pandas as pd
    step = _MIN.get(interval, 5)
    ny = _ny(now)
    if a.index.tz is None:
        a = a.tz_localize("America/New_York")
    crypto = k == "crypto_bars"
    cut = pd.Timestamp(now - dt.timedelta(minutes=DELAY_MIN + step))
    af, bf = (a, b) if crypto else (a[a.index <= cut], b[b.index <= cut])
    if not crypto and a.index[-1] > cut:  # a call for the bars up to now
        to = b.index[-1]
        ya = a[a.index <= to]
        if len(ya):
            y0, o0 = float(ya.iloc[-1]), float(b.iloc[-1])
            gap = abs(o0 - y0) / (abs(y0) or 1.0)
            _note("last_price", gap <= max(TOL["last_price"], CENT / (abs(y0) or 1.0)),
                  f"{t}: official's newest {interval} bar against Yahoo's same bar, gap {gap:.2%}")
            lag = max(0.0, (a.index[-1] - to).total_seconds() / 60)
            if ny.weekday() < 5 and dt.time(9, 40) <= ny.time() < dt.time(16, 0):
                _note("fresh_price", lag <= max(10, step), f"{t}: official's newest {interval} bar is {lag:.0f} minutes behind Yahoo's")
            else:
                _note("late_hours", lag <= DELAY_MIN + 2 * step, f"{t}: outside 9:30-4:00 official's newest bar is {lag:.0f} minutes behind Yahoo's")
    if not len(af):
        return
    common = af.index.intersection(bf.index)
    if len(common) < max(1, int(0.95 * len(af)) - 1):
        _note(k, False, f"{t}: official has {len(common)} of the {len(af)} bars that ended 16+ minutes ago"); return
    x, y = af.loc[common], bf.loc[common]
    px_ = abs(float(x.iloc[-1])) or 1.0
    last_gap = abs(float(y.iloc[-1]) - float(x.iloc[-1])) / px_
    ra, rb = x.pct_change().dropna(), y.pct_change().dropna()
    lvl = x.abs().shift(1).reindex(ra.index)
    base = 0.005 if crypto else 0.003
    rtol = (2 * CENT / lvl).clip(lower=base).fillna(base)
    ret_ok = float(((ra - rb).abs() <= rtol).mean()) if len(ra) else 1.0
    # 15-minute bars of thin names differ by a print now and then (Nov 30: NNE 38 of 41)
    _note(k, last_gap <= max(0.01 if crypto else TOL["intraday_bars"], CENT / px_) and ret_ok >= 0.90,
          f"{t}: newest whole {interval} bar's gap {last_gap:.2%}, bar-to-bar moves within {base * 100:.1f} points (or 2 cents) {ret_ok:.0%} of {len(ra)}")


def _merge(o, mine, y, rest, syms, by_ticker=False):
    """The official answer for some symbols and Yahoo's for the rest as one frame, columns in the caller's order."""
    import pandas as pd
    parts = {}
    for frame, names in ((o, mine), (y, rest)):
        for f in ("Close", "High", "Low", "Open", "Volume"):
            d = _field(frame, f, names) if names else None
            for s in (d.columns if d is not None else []):
                if s in names:
                    parts[(f, s)] = d[s]
    cols = {(f, s): parts[(f, s)] for f in ("Close", "High", "Low", "Open", "Volume") for s in syms if (f, s) in parts}
    if not cols:
        return pd.DataFrame()
    df = pd.DataFrame(cols)
    df.columns = pd.MultiIndex.from_tuples(df.columns, names=["Price", "Ticker"])
    df = df.sort_index()
    return df.swaplevel(axis=1).sort_index(axis=1) if by_ticker else df


def download(tickers, *args, **kw):
    m = mode()
    interval = kw.get("interval", "1d")
    daily = _TF.get(interval, "1Day") in ("1Day", "1Week", "1Month")
    kind = "daily_bars" if daily else "intraday_bars"
    okw = {k: v for k, v in kw.items() if k in ("start", "end", "period", "interval", "auto_adjust", "prepost")}
    syms = [tickers] if isinstance(tickers, str) else list(tickers)
    if m != "yahoo" and not args:
        try:
            mine = [s for s in syms if _kind(s, daily) and mode(_kind(s, daily)) == "official"
                    and time.time() - _CACHE.get(("absent", s), 0) > 86400]
        except Exception:
            mine = []
        if mine and _too_old(okw):
            _note("still_yahoo", True, "history before 2016")
            mine = []
        if mine:  # the symbols whose kind has moved come from the official side, the rest from Yahoo, in one frame
            try:
                o = _official_download(mine, **okw)
                oc = _field(o, "Close", mine)
                lost = [s for s in mine if oc is None or s not in oc.columns or not oc[s].notna().any()]
                if lost:  # a symbol Alpaca doesn't have (delisted, a share class it names differently): Yahoo keeps answering
                    _note("still_yahoo", True, f"not on Alpaca: {lost[:5]}")
                    if daily:
                        for s in lost:
                            _CACHE[("absent", s)] = time.time()  # asked again tomorrow
                    mine = [s for s in mine if s not in lost]
                rest = [s for s in syms if s not in mine]
                y = _yf.download(rest, **kw) if rest else None
                got = _merge(o, mine, y, rest, syms, kw.get("group_by") == "ticker")
                if not got.empty:
                    if rest:
                        _note("still_yahoo", True, f"not moved or no official source: {rest[:5]}")
                        if m == "compare" and y is not None and not getattr(y, "empty", True) and _sample(kind, spread=True):
                            _bg(_cmp_frames, kind, y, rest, okw)  # the kinds that haven't moved keep being compared
                    return got
                _note(kind, False, error=f"official returned nothing for {len(mine)} symbols, used Yahoo")
            except Exception as e:
                _note(kind, False, error=f"official failed, used Yahoo: {type(e).__name__}: {str(e)[:120]}")
    res = _yf.download(tickers, *args, **kw)
    if m == "compare" and res is not None and not getattr(res, "empty", True) and _sample(kind, spread=True):
        _bg(_cmp_frames, kind, res, tickers, okw)
    return res


def _chain_verdict(y, f, spot):
    """Does the bot read the same things from both chains (intel.options_positioning, memory.options_radar, optspec)?
    The strikes; where the open interest sits (its total, and each source's biggest strike among the other's top three:
    the walls); the prices and the implied volatility at the five strikes nearest the stock's price. Strike-by-strike
    open interest within 5% is reported but not judged: the two sources can show different days' counts, and Yahoo gives
    no date. Returns (ok, text); the text has shares and percentages only."""
    import pandas as pd
    j = y.merge(f, on="strike", suffixes=("_y", "_o"))
    cover = len(j) / max(1, len(y))
    if not len(j):
        return False, "no strike in common"
    num = lambda s: pd.to_numeric(s, errors="coerce").fillna(0.0)
    oy, oo = num(j.openInterest_y), num(j.openInterest_o)
    ty, to = float(oy.sum()), float(oo.sum())
    big = ty >= 200
    tot_gap = abs(to - ty) / ty if ty else 0.0
    tot_ok = (not big) or tot_gap <= 0.10
    wall_ok = True
    if big and len(j) >= 3:
        top = lambda s: set(j.strike[s.nlargest(3).index])
        wall_ok = j.strike[oy.idxmax()] in top(oo) and j.strike[oo.idxmax()] in top(oy)
    each = oy[oy > 50]
    each_ok = float(((oo[each.index] - each).abs() / each <= TOL["options_oi"]).mean()) if len(each) else 1.0
    near = j.loc[(j.strike - spot).abs().sort_values().index[:5]] if spot else j
    by, ay, bo, ao = (num(near[c]) for c in ("bid_y", "ask_y", "bid_o", "ask_o"))
    q = near.index[(by > 0) & (ay > 0)]
    mid_ok = 1.0
    if len(q):
        my, mo = (by[q] + ay[q]) / 2, (bo[q] + ao[q]) / 2
        mid_ok = float(((bo[q] > 0) & (ao[q] > 0) & ((mo - my).abs() <= (TOL["options_mid"] * my).clip(lower=0.05))).mean())
    ivy, ivo = num(near.impliedVolatility_y), num(near.impliedVolatility_o)
    s_ = near.index[(ivy > 0.05) & (ivy < 3)]
    iv_has = float(((ivo[s_] > 0.05) & (ivo[s_] < 3)).mean()) if len(s_) else 1.0
    iv_near = float(((ivo[s_] - ivy[s_]).abs() <= 0.30 * ivy[s_]).mean()) if len(s_) else 1.0
    ok = cover >= 0.9 and tot_ok and wall_ok and mid_ok >= 0.8 and iv_has >= 0.8 and iv_near >= 0.6
    text = (f"strikes matched {cover:.0%}; total open interest differs by {tot_gap:.0%}" + ("" if big else " (a thin chain: not judged)")
            + f"; biggest strikes {'agree' if wall_ok else 'DIFFER'}; near the money: prices within 10% (or 5 cents) {mid_ok:.0%}, "
              f"implied volatility present {iv_has:.0%} and within 30% {iv_near:.0%}; strike by strike, open interest within 5%: {each_ok:.0%}")
    return ok, text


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
        m = mode("company_info")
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
                        _note("company_info", abs(b_ / a_ - 1) <= tol_, f"{self._t} {k_}: ours is {b_ / a_ - 1:+.0%} against Yahoo's")
            except Exception as e:
                _note("company_info", False, error=f"{type(e).__name__}: {str(e)[:120]}")
        return y

    def history(self, *a, **kw):
        m = mode()
        okw = {k: v for k, v in kw.items() if k in ("start", "end", "period", "interval", "auto_adjust", "prepost")}
        daily = _TF.get(kw.get("interval", "1d"), "1Day") in ("1Day", "1Week", "1Month")
        k = _kind(self._t, daily)
        if m != "yahoo" and not a and k and mode(k) == "official" and not _too_old(okw):
            try:
                d = _official_download(self._t, **okw)
                if d is not None and not d.empty:
                    import pandas as pd
                    h = pd.DataFrame({f: d[f][self._t] for f in ("Open", "High", "Low", "Close", "Volume")})
                    if h.index.tz is None:
                        h.index = h.index.tz_localize("America/New_York")
                    h["Dividends"], h["Stock Splits"] = 0.0, 0.0
                    return h
            except Exception as e:
                _note(k, False, error=f"history official failed, used Yahoo: {str(e)[:120]}")
        res = self._y.history(*a, **kw)
        if m == "compare" and not k:
            _note("still_yahoo", True, f"no official source for {self._t}")
        if m == "compare" and k and res is not None and len(res) and _sample("history", spread=True):
            kind = "daily_bars" if daily else "intraday_bars"
            import pandas as pd
            yres = pd.concat({"Close": pd.DataFrame({self._t: res["Close"]})}, axis=1)
            if daily:
                yres.index = pd.DatetimeIndex(yres.index.tz_localize(None).normalize().astype("datetime64[s]"))
            _bg(_cmp_frames, kind, yres, [self._t], okw)
        return res

    @property
    def options(self):
        if mode("options") == "official":
            try:
                return _official_expiries(self._t)
            except Exception as e:
                _note("options", False, error=f"expiries official failed, used Yahoo: {str(e)[:120]}")
        return self._y.options

    def option_chain(self, date=None, *a, **kw):
        m = mode("options")
        if m == "official":
            try:
                return _official_chain(self._t, date)
            except Exception as e:
                _note("options", False, error=f"chain official failed, used Yahoo: {str(e)[:120]}")
        res = self._y.option_chain(date, *a, **kw)
        if m == "compare" and random.random() < 0.34 and _sample("options", per_hour=12):  # one call in three, so the
            _bg(self._cmp_chain, date, res)                                                 # sample isn't always the first stocks
        return res

    def _cmp_chain(self, date, yres):
        try:
            o = _official_chain(self._t, date)
            und = o.underlying or {}
            spot = und.get("regularMarketPrice") or (getattr(yres, "underlying", None) or {}).get("regularMarketPrice")
            for side in ("calls", "puts"):
                y, f = getattr(yres, side), getattr(o, side)
                if y is None or not len(y):
                    continue
                if f is None or not len(f):
                    _note("options", False, f"{self._t} {date} {side}: none in official"); continue
                ok, text = _chain_verdict(y, f, spot)
                _note("options", ok, f"{self._t} {date} {side}: {text}"
                      + (f"; official open interest is as of {und['openInterestDate']}" if und.get("openInterestDate") else ""))
        except Exception as e:
            _note("options", False, error=f"{type(e).__name__}: {str(e)[:160]}")

    @property
    def fast_info(self):
        m = mode("last_price")
        stock = _kind(self._t) == "daily_bars"
        if m == "official" and stock:
            try:
                fi = _official_fast_info(self._t)
                if fi.get("last_price"):
                    return fi
            except Exception as e:
                _note("last_price", False, error=f"official failed, used Yahoo: {str(e)[:120]}")
        res = self._y.fast_info
        if m == "compare" and stock and _sample("last_price", per_hour=20):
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
            _note("last_price", gap <= max(TOL["last_price"], CENT / y), f"{self._t}: the last price, gap {gap:.2%}")  # no prices in the log
        except Exception as e:
            _note("last_price", False, error=f"{type(e).__name__}: {str(e)[:160]}")


# ---------------------------------------------------------------- the daily verdict and the moves
def _judge(d, kinds, moved=False):
    """Why a group's day isn't clean ([] when it is). After a move nothing is compared any more: only official errors
    (calls Yahoo had to answer instead) count."""
    why = []
    for k in kinds:
        v = d.get(k) or {"n": 0, "ok": 0, "errors": 0}
        if v.get("errors"):
            why.append(f"{k}: {v['errors']} official errors")
        if moved:
            continue
        if v["n"] < MIN_N.get(k, 3):
            why.append(f"{k}: too few comparisons ({v['n']})"); continue
        if v["ok"] / v["n"] < BAR.get(k, 0.95):
            why.append(f"{k}: only {v['ok']}/{v['n']} agreed")
    return why


def close_day(day=None):
    """After the close on a trading day: was each group's day clean? Five clean trading days in a row (from FAIR_SINCE)
    make a group due to move (due(), run.py moves it at 8 PM)."""
    with _L:
        _flush()
    day = str(day or dt.date.today())
    try:
        log = json.load(open(LOG))
    except Exception:
        return None
    d = (log.get("days") or {}).get(day) or {}
    _MODE["at"] = 0
    moved = dict(_read_mode()["moved"])
    groups = {}
    for g, ks in GROUPS.items():
        w = _judge(d, ks, g in moved)
        groups[g] = {"clean": not w, "why": w}
    why = [w for g in ("prices", "options") for w in groups[g]["why"]]
    verdicts = log.setdefault("verdicts", {})
    verdicts[day] = {"clean": not why, "why": why, "groups": groups,
                     "side": {k: [v["ok"], v["n"]] for k, v in sorted(d.items()) if k in SIDE or k in ("long_history", "highs_lows", "late_hours")},
                     "still_yahoo_calls": (d.get("still_yahoo") or {}).get("n", 0)}
    streaks = {}
    for g in GROUPS:
        n = 0
        for k2 in sorted(verdicts, reverse=True):
            if k2 < FAIR_SINCE or not ((verdicts[k2].get("groups") or {}).get(g) or {}).get("clean"):
                break
            n += 1
        streaks[g] = n
    log["streaks"], log["fair_since"], log["moved"] = streaks, FAIR_SINCE, moved
    log["clean_streak"] = min(streaks["prices"], streaks["options"])
    json.dump(log, open(LOG + ".tmp", "w"), indent=1)
    os.replace(LOG + ".tmp", LOG)
    return {"day": day, **verdicts[day], "streak": log["clean_streak"], "streaks": streaks, "moved": sorted(moved)}


def day_line(v):
    """One line for the feed: each group's day and its count."""
    parts = []
    for g in GROUPS:
        x = (v.get("groups") or {}).get(g) or {}
        if g in (v.get("moved") or []):
            parts.append(f"{LABEL[g]}: moved" + ("" if x.get("clean") else f", but today {'; '.join(x.get('why', [])[:2])} (Yahoo answered those calls)"))
        elif x.get("clean"):
            parts.append(f"{LABEL[g]}: clean, day {(v.get('streaks') or {}).get(g, 0)} of 5")
        else:
            parts.append(f"{LABEL[g]}: not clean ({'; '.join(x.get('why', [])[:3])})")
    text = ". ".join(parts)
    return f"Off Yahoo, {v.get('day')}. " + text[:1].upper() + text[1:] + "."


def due():
    """Groups with five clean trading days in a row that haven't moved yet."""
    try:
        log = json.load(open(LOG))
    except Exception:
        return []
    _MODE["at"] = 0
    moved = _read_mode()["moved"]
    return [g for g in GROUPS if (log.get("streaks") or {}).get(g, 0) >= 5 and g not in moved]


def move(group, why):
    """One group (or one side source, by hand) to the official side from now on. config data_source 'yahoo' undoes
    every move at once; deleting the group from memory/data_source.json undoes one."""
    try:
        o = json.load(open(OVERRIDE))
    except Exception:
        o = {}
    if not isinstance(o.get("moved"), dict):
        o["moved"] = {}
    o["moved"][group] = {"since": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "why": why}
    json.dump(o, open(OVERRIDE + ".tmp", "w"), indent=1)
    os.replace(OVERRIDE + ".tmp", OVERRIDE)
    _MODE["at"] = 0


MOVED_TEXT = {
    "prices": "Five clean trading days in a row: stock and ETF prices (daily, intraday, the latest price) now come from Alpaca's "
              "official API: full-market bars up to 16 minutes ago, the newest minutes from IEX in real time. Before 8 AM and "
              "after 5 PM the extended-hours prices are 16 minutes old (IEX is closed). History before 2016, foreign and "
              "over-the-counter names stay on Yahoo.",
    "options": "Five clean trading days in a row: option chains now come from Alpaca's official API (open interest from its "
               "contracts list, quotes and implied volatility from its option snapshots).",
    "crypto": "Five clean trading days in a row: Bitcoin and Ether prices now come from Alpaca's official API.",
    "vix": "Five clean trading days in a row: the VIX's history now comes from Cboe's own file. The newest day still comes "
           "from Yahoo until Cboe's file has it, so no rule ever reads yesterday's VIX as today's.",
}


def switch(why):
    """Everything official at once, by hand only (run.py no longer calls this: each group moves on its own test)."""
    json.dump({"mode": "official", "since": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "why": why}, open(OVERRIDE, "w"), indent=1)
    _MODE["at"] = 0
