"""Official daily prices for research (Faudel, Nov 30 2026: "keep yfinance out of all new work, since we're moving off
Yahoo. Use Alpaca and the official sources").

data/daily/YYYY-MM.csv.gz: one row per ticker per trading day, from Alpaca's full-market (SIP) daily bars, 2016 on
(Alpaca's history starts in 2016). Columns:
  t, date                         ticker, trading day
  open, high, low, close, volume  as traded (not adjusted)
  ret                             close-to-close return including splits and dividends (Alpaca's adjusted bars)
  ron                             overnight return: previous close to this open, adjusted the same way
A past day's ret and ron never change (a new dividend only changes the day it goes ex), so finished months are written
once and the saves stay small. Day return = (1 + ret) / (1 + ron) - 1.

Also in the same files, official non-stock series as rows with only `close` (and `ret` for prices): ^VIX (Cboe's own
history file), DGS3MO and DGS10 (3-month and 10-year Treasury yields, %, from the Treasury's daily yield curve), HENRYHUB, WTI,
BRENT (EIA spot prices, the bot's keyed copy).

WHEN EACH OUTSIDE SERIES IS REALLY AVAILABLE (Faudel, Dec 3 2026: "record when each one is really available, and make
history tests and live rules use exactly that"). A row dated D says what the value WAS on D, not that we had it on D:
Cboe's history file gets a day's VIX close late, and EIA publishes its daily spot prices days later. data/daily/_arrivals.json
records the first time each series showed each day (and the source's own Last-Modified stamp when it sends one), from
every fetch: the evening top-up, and the light `macro` check before the open and in the evening. A test or a live rule
that uses one of these series must shift it by what that record shows (see AVAILABLE below and known()).

Which tickers: research/official_universe.json (researchers may append; new tickers get their history at the next run).
Futures, indices, foreign listings and over-the-counter names have no Alpaca data and are listed there as such.

Runs on the VM (it has the Alpaca keys), low priority:   python officialdaily.py backfill   (once, resumable)
                                                         python officialdaily.py daily      (each evening)
                                                         python officialdaily.py macro      (outside series only, no Alpaca)
Research scripts read it anywhere with load() (no keys, no network, no yfinance).
"""
import datetime as dt
import gzip
import io
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "data", "daily")
PROG = os.path.join(OUT, "_progress.json")
UNIVERSE = os.path.join(ROOT, "research", "official_universe.json")
COLS = ["t", "date", "open", "high", "low", "close", "volume", "ret", "ron"]
START = dt.date(2016, 1, 1)
PACE = 0.6  # seconds between requests (the free plan allows 200 a minute; the bot itself needs room too)


def universe():
    try:
        return sorted(set(json.load(open(UNIVERSE)).get("tickers") or []))
    except Exception:
        return []


def _months(a, b):
    y, m = a.year, a.month
    while (y, m) <= (b.year, b.month):
        yield y, m
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def _path(y, m):
    return os.path.join(OUT, f"{y:04d}-{m:02d}.csv.gz")


def _client():
    from alpaca.data.historical import StockHistoricalDataClient
    return StockHistoricalDataClient(os.environ["ALPACA_KEY"], os.environ["ALPACA_SECRET"])


def _get(cl, part, start, end, adjusted, depth=0):
    """DataFrames for these symbols. A request that keeps failing is split in halves, so one bad symbol (renamed,
    delisted) can't block the rest; a symbol that fails alone is skipped and named in the log."""
    from alpaca.data.requests import StockBarsRequest
    from alpaca.data.timeframe import TimeFrame
    from alpaca.data.enums import Adjustment, DataFeed
    err = None
    for attempt in range(3 if depth == 0 else 2):
        try:
            req = StockBarsRequest(symbol_or_symbols=list(part), timeframe=TimeFrame.Day, start=start, end=end, feed=DataFeed.SIP,
                                   adjustment=Adjustment.ALL if adjusted else Adjustment.RAW)
            df = cl.get_stock_bars(req).df
            time.sleep(PACE)
            return [df] if df is not None and not df.empty else []
        except Exception as e:
            err = e
            print("officialdaily", start.date(), len(part), "symbols, attempt", attempt + 1, repr(e)[:160], flush=True)
            time.sleep(min(30, 5 * (attempt + 1)))
    if len(part) > 1:
        mid = len(part) // 2
        return _get(cl, part[:mid], start, end, adjusted, depth + 1) + _get(cl, part[mid:], start, end, adjusted, depth + 1)
    print("officialdaily: skipped", part[0], repr(err)[:120], flush=True)
    return []


def _bars(cl, syms, start, end, adjusted):
    """{symbol: DataFrame indexed by date} for one adjustment."""
    import pandas as pd
    out = {}
    for i in range(0, len(syms), 300):
        for df in _get(cl, syms[i:i + 300], start, end, adjusted):
            df = df.reset_index()
            df["date"] = pd.to_datetime(df["timestamp"]).dt.tz_convert("America/New_York").dt.date
            for s, g in df.groupby("symbol"):
                out[s] = g.set_index("date").sort_index()
    return out


def _rows(raw, adj, keep_from, keep_to):
    """Rows for days keep_from..keep_to; ret/ron need the day before, so the fetch starts a week earlier."""
    import pandas as pd
    frames = []
    for s, r in raw.items():
        a = adj.get(s)
        f = pd.DataFrame({"t": s, "open": r["open"], "high": r["high"], "low": r["low"], "close": r["close"],
                          "volume": r["volume"].round().astype("int64")}, index=r.index)
        if a is not None and len(a):
            ac = a["close"].reindex(f.index)
            ao = a["open"].reindex(f.index)
            f["ret"] = ac / ac.shift(1) - 1
            f["ron"] = ao / ac.shift(1) - 1
        else:
            f["ret"] = f["ron"] = float("nan")
        f = f[(f.index >= keep_from) & (f.index <= keep_to)]
        if len(f):
            frames.append(f.rename_axis("date").reset_index())
    if not frames:
        return pd.DataFrame(columns=COLS)
    return pd.concat(frames, ignore_index=True)[COLS]


def _read(y, m):
    import pandas as pd
    p = _path(y, m)
    if not os.path.exists(p):
        return pd.DataFrame(columns=COLS)
    return pd.read_csv(p, dtype={"t": str, "date": str})


def _write(y, m, df):
    df = df.sort_values(["date", "t"])
    os.makedirs(OUT, exist_ok=True)
    buf = io.StringIO()
    df.to_csv(buf, index=False, float_format="%.6g")
    tmp = _path(y, m) + ".tmp"
    with gzip.open(tmp, "wt", compresslevel=9) as fh:
        fh.write(buf.getvalue())
    os.replace(tmp, _path(y, m))


def _merge(y, m, new, tickers):
    """Replace these tickers' rows for the month with the new ones (others untouched)."""
    import pandas as pd
    old = _read(y, m)
    new = new.copy()
    new["date"] = new["date"].astype(str)
    if len(old):
        keep = old[~old["t"].isin(set(tickers))]
        # a day the new fetch didn't return (e.g. the first day of a top-up window without its day-before) keeps the old row
        have = set(zip(new["t"], new["date"]))
        gone = old[old["t"].isin(set(tickers)) & ~pd.Series([(a, b) in have for a, b in zip(old["t"], old["date"])], index=old.index)]
        new = pd.concat([keep, gone, new], ignore_index=True)
    _write(y, m, new)
    return len(new)


def _load_prog():
    try:
        return json.load(open(PROG))
    except Exception:
        return {}


def _save_prog(p):
    os.makedirs(OUT, exist_ok=True)
    p["updated"] = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    json.dump(p, open(PROG + ".tmp", "w"), indent=1)
    os.replace(PROG + ".tmp", PROG)


MACRO = {"^VIX": "cboe", "DGS3MO": "fred", "DGS10": "fred", "HENRYHUB": "RNGWHHD", "WTI": "RWTC", "BRENT": "RBRTE"}
VIX_URL = "https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv"
YIELD_URL = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/"
             "{y}/all?type=daily_treasury_yield_curve&field_tdr_date_value={y}&page&_format=csv")
# What an evening decision (about 7 PM New York on day D) may count on, in sessions of delay. From what the sources
# publish and what data/daily/_arrivals.json has recorded; a number here only goes down when that record shows it.
#   ^VIX      1: Cboe's history file didn't have the day's close at 6 PM or after midnight (Dec 2 and Dec 7 2026). Cboe's
#                delayed-quote pages do have it by 4:30 PM, but their notice forbids automated downloads, so we don't.
#   DGS*      0: the Treasury posts the day's par yields that afternoon (Dec 7's were in the 5:50 PM fetch).
#   EIA spot  8: EIA publishes its daily spot prices in weekly batches. Dec 7's evening file ended Dec 1; the values for
#                Dec 2 to Dec 8 all arrived together between Dec 11 8:40 PM and Dec 12 9:15 AM, so the oldest of them was
#                7 sessions old and could first be used on the 8th. (Was 6 until Dec 12: one batch too optimistic.)
DARK_MAX = 5  # no-trade sessions after which the next return is not a move (load())
AVAILABLE = {"^VIX": 1, "DGS3MO": 0, "DGS10": 0, "HENRYHUB": 8, "WTI": 8, "BRENT": 8}
_MAC = {}


def _macro_series(years=None):
    """{name: pandas Series by date} from the official sources, fetched once per run. years: the Treasury years to read
    (default last year and this one, all the evening top-up needs; the history fill asks for every year). What failed is
    kept in _MAC["bad"] ({"^VIX": why, "DGS 2019": why, "EIA": why}), so a history fill knows what it didn't get."""
    today = dt.date.today()
    years = sorted(set(years or (today.year - 1, today.year)))
    if "s" in _MAC and ("years" not in _MAC or set(years) <= set(_MAC["years"])):
        return _MAC["s"]
    import pandas as pd
    import ratekeeper
    out, bad, stamps = {}, {}, {}
    ua = {"User-Agent": "SwingDesk personal research"}
    try:
        raw = ratekeeper.fetch(VIX_URL, ua, timeout=40)
        d = pd.read_csv(io.BytesIO(raw))
        d.columns = [c.strip().upper() for c in d.columns]
        out["^VIX"] = pd.Series(d["CLOSE"].values, index=pd.to_datetime(d["DATE"]).dt.date)
        stamps["^VIX"] = getattr(ratekeeper, "stamp", lambda u: None)(VIX_URL)
    except Exception as e:
        bad["^VIX"] = repr(e)[:120]
        print("officialdaily macro VIX", repr(e)[:120], flush=True)
    # Treasury yields from the Treasury itself (daily par yield curve, one file a year): FRED's DGS3MO and DGS10 are these
    # same numbers, but FRED's download didn't answer the VM on Nov 30
    ys = {"DGS3MO": {}, "DGS10": {}}
    for y in sorted(years, reverse=True):  # this year first: after one failed request the site cools off and the rest
        err = None                         # of that evening's years go unread (that is how the history went missing)
        try:
            raw = ratekeeper.fetch(YIELD_URL.format(y=y), ua, timeout=40)
            d = pd.read_csv(io.BytesIO(raw))
            days = pd.to_datetime(d["Date"], format="%m/%d/%Y").dt.date
            got = 0
            for col, name in (("3 Mo", "DGS3MO"), ("10 Yr", "DGS10")):
                if col in d:
                    rows = {k: float(v) for k, v in zip(days, d[col]) if v == v}
                    ys[name].update(rows)
                    got += len(rows)
            err = None if got or y == today.year else "no rows"
        except Exception as e:
            err = repr(e)[:120]
        if err:
            bad[f"DGS {y}"] = err
            print("officialdaily macro Treasury", y, err, flush=True)
    for name, v in ys.items():
        if v:
            out[name] = pd.Series(v)
    try:
        import keyed
        for name in ("HENRYHUB", "WTI", "BRENT"):
            ser = keyed.series(MACRO[name])
            if ser is not None and len(ser):
                out[name] = pd.Series(ser.values, index=[x.date() for x in ser.index])
            else:
                bad[name] = "no data in the bot's EIA copy"
    except Exception as e:
        bad["EIA"] = repr(e)[:120]
        print("officialdaily macro EIA", repr(e)[:120], flush=True)
    for k in list(out):
        out[k] = out[k][~pd.Index(out[k].index).duplicated(keep="last")].sort_index()
    _MAC.update(s=out, years=years, bad=bad)
    try:
        note_seen(out, stamps)
    except Exception as e:
        print("officialdaily seen", repr(e)[:120], flush=True)
    return out


def note_seen(ser, stamps=None, now=None):
    """The availability record (data/daily/_arrivals.json): for each outside series, the first time each day showed up as its
    latest value, with the source's own Last-Modified stamp when it sends one, and the last 60 checks (when we looked and
    what the latest day was), so "still not there at 8:40 PM" is on record too."""
    now = now or dt.datetime.now()
    path = os.path.join(OUT, "_arrivals.json")  # not "_seen.json": the price repo ignores that name (social.py's working
    try:                                        # file), so the Dec 7 evening's first record never left the VM
        d = json.load(open(path))
    except Exception:
        d = None
    if d is None:
        try:  # the record begun under the old name on Dec 7 carries over
            d = json.load(open(os.path.join(OUT, "_seen.json")))
            assert isinstance(d.get("series"), dict)
        except Exception:
            d = None
    if d is None:
        d = {"about": "When each outside series really showed each day: first = the first fetch in which that day was the "
                      "series' latest value (New York time); stamp = the source's own Last-Modified. A day marked "
                      "'start' was already there when this record began, so it says nothing about the delay.", "series": {}}
    at = now.strftime("%Y-%m-%d %H:%M")
    fresh = not d["series"]
    for name, s in ser.items():
        if not len(s):
            continue
        last = str(s.index[-1])
        rec = d["series"].setdefault(name, {"days": {}, "checks": []})
        st = (stamps or {}).get(name)
        if last not in rec["days"]:
            rec["days"][last] = {"first": at, **({"stamp": st} if st else {}), **({"start": True} if fresh or not rec["checks"] else {})}
        rec["checks"] = (rec["checks"] + [{"at": at, "latest": last, **({"stamp": st} if st else {})}])[-60:]
        for k in sorted(rec["days"])[:-400]:
            del rec["days"][k]
    os.makedirs(OUT, exist_ok=True)
    json.dump(d, open(path + ".tmp", "w"), indent=1)
    os.replace(path + ".tmp", path)
    return d


def _macro_rows(a, b, ser=None, names=None):
    import pandas as pd
    frames = []
    for name, ser_ in (ser if ser is not None else _macro_series()).items():
        if names is not None and name not in names:
            continue
        ser = ser_
        ret = (ser / ser.shift(1) - 1) if not name.startswith("DGS") else ser * float("nan")
        keep = [(d >= a) and (d <= b) for d in ser.index]
        if not any(keep):
            continue
        f = pd.DataFrame({"t": name, "date": [d for d, k in zip(ser.index, keep) if k], "open": float("nan"), "high": float("nan"),
                          "low": float("nan"), "close": ser.values[keep], "volume": 0, "ret": ret.values[keep], "ron": float("nan")})
        frames.append(f)
    return pd.concat(frames, ignore_index=True)[COLS] if frames else pd.DataFrame(columns=COLS)


def fetch(tickers, first, last, cl=None, macro=False):
    """Fetch tickers for whole months first..last (dates) and merge them in. Returns rows written."""
    cl = cl or _client()
    n = 0
    for y, m in _months(first, last):
        a = dt.date(y, m, 1)
        b = (dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1))
        lo = dt.datetime.combine(a - dt.timedelta(days=10), dt.time()).replace(tzinfo=dt.timezone.utc)
        hi = dt.datetime.combine(min(b, dt.date.today()), dt.time(23, 59)).replace(tzinfo=dt.timezone.utc)
        hi = min(hi, dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=20))  # SIP history must be 15+ minutes old
        raw = _bars(cl, tickers, lo, hi, False)
        adj = _bars(cl, tickers, lo, hi, True)
        rows = _rows(raw, adj, a, b)
        names = list(tickers)
        if macro:
            import pandas as pd
            mr = _macro_rows(a, b)
            if len(mr):
                rows = pd.concat([rows, mr], ignore_index=True) if len(rows) else mr
                names += sorted(set(mr["t"]))
        n += _merge(y, m, rows, names) if len(rows) else 0
        print("officialdaily", f"{y}-{m:02d}", len(rows), "rows", flush=True)
    return n


def _lockpath():
    """The lock lives on the VM's own disk, not in data/ (which is saved to GitHub)."""
    try:
        import bigdata
        return os.path.join(bigdata.BIG, "officialdaily.lock")
    except Exception:
        return os.path.join(OUT, "_lock")


def _locked():
    lk = _lockpath()
    if os.path.exists(lk):
        try:
            os.kill(int(open(lk).read().strip()), 0)
            return True
        except Exception:
            pass
    os.makedirs(os.path.dirname(lk), exist_ok=True)
    open(lk, "w").write(str(os.getpid()))
    return False


def backfill():
    """Whole history for every ticker in the universe, a month at a time, resumable; then any tickers added later."""
    p = _load_prog()
    want = universe()
    have = set(p.get("tickers") or [])
    today = dt.date.today()
    cl = None
    if not p.get("_complete"):
        cl = cl or _client()
        done = set(p.get("months_done") or [])
        first = p.setdefault("backfill_universe", want)  # the same list for every month; later additions come after
        for y, m in _months(START, today):
            k = f"{y}-{m:02d}"
            if k in done:
                continue
            fetch(first, dt.date(y, m, 1), dt.date(y, m, 1), cl, macro=True)
            done.add(k)
            p.update(months_done=sorted(done), last=k)
            _save_prog(p)
        p["_complete"] = True
        p["tickers"] = first
        p.pop("months_done", None)
        p.pop("backfill_universe", None)
        _save_prog(p)
        have = set(first)
    new = sorted(set(want) - have)
    if new:  # tickers a researcher added: their whole history once
        cl = cl or _client()
        fetch(new, START, today, cl)
        p["tickers"] = sorted(have | set(new))
        p.setdefault("added", []).append({"at": str(today), "tickers": new})
        _save_prog(p)
    return p


def daily():
    """The evening top-up: this month (and last month in the first week) for every ticker."""
    p = _load_prog()
    if not p.get("_complete"):
        return backfill()
    today = dt.date.today()
    first = dt.date(today.year, today.month, 1)
    if today.day <= 7:
        first = (first - dt.timedelta(days=1)).replace(day=1)
    fetch(sorted(set(p.get("tickers") or universe())), first, today, macro=True)
    p = _load_prog()
    p["last_daily"] = str(today)
    _save_prog(p)
    refill_macro()
    if set(universe()) - set(p.get("tickers") or []):
        backfill()
    return p


def refill_macro():
    """Write the outside series' whole history into every finished month, until each one is really there. A series is
    ticked off (progress "macro_done") only when its fetch covered every year; one that failed is tried again the next
    evening. (The first version ran once, on Dec 1 2026, and set its flag although the Treasury yields hadn't come that
    evening: on Dec 7 they were in 24 of 2,748 trading days, November and December only.)"""
    p = _load_prog()
    if not p.get("_complete"):
        return 0
    todo = [name for name in MACRO if name not in (p.get("macro_done") or [])]
    if not todo:
        return 0
    today = dt.date.today()
    ser = _macro_series(range(START.year, today.year + 1))
    bad = dict(_MAC.get("bad") or {})

    def came(name):  # its whole history really arrived this run
        if name not in ser or not len(ser[name]) or name in bad:
            return False
        if name.startswith("DGS") and any(k.startswith("DGS ") for k in bad):
            return False
        return not (name in ("HENRYHUB", "WTI", "BRENT") and "EIA" in bad)
    ok = [name for name in todo if came(name)]
    n = 0
    if ok:
        for y, m in _months(START, today):
            a = dt.date(y, m, 1)
            b = dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1)
            rows = _macro_rows(a, b, ser, ok)
            if len(rows) and os.path.exists(_path(y, m)):
                _merge(y, m, rows, sorted(set(rows["t"])))
                n += len(rows)
    p = _load_prog()
    p["macro_done"] = sorted(set(p.get("macro_done") or []) | set(ok))
    p["macro_tried"] = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    p["macro_bad"] = {k: str(v)[:120] for k, v in bad.items()}
    p["macro_rows"] = {name: {"rows": int(len(s_)), "first": str(s_.index[0]), "last": str(s_.index[-1])} for name, s_ in ser.items() if len(s_)}
    p.pop("macro_v2", None)
    _save_prog(p)
    return n


def macro():
    """The light check of the outside series (no Alpaca calls): fetch them, note what day each one reaches
    (note_seen), write this month's rows (and last month's in the first week), and go on with the history fill if a
    series still lacks it."""
    p = _load_prog()
    if not p.get("_complete"):
        return {"rows": 0, "why": "the first fill isn't finished"}
    today = dt.date.today()
    first = dt.date(today.year, today.month, 1)
    if today.day <= 7:
        first = (first - dt.timedelta(days=1)).replace(day=1)
    n = 0
    for y, m in _months(first, today):
        a = dt.date(y, m, 1)
        b = dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1)
        rows = _macro_rows(a, b)
        if len(rows) and os.path.exists(_path(y, m)):
            _merge(y, m, rows, sorted(set(rows["t"])))
            n += len(rows)
    filled = refill_macro()
    return {"rows": n, "history_rows": filled, "bad": dict(_MAC.get("bad") or {}),
            "latest": {k: str(v.index[-1]) for k, v in _macro_series().items() if len(v)}}


def known(names=None, start=None, end=None, field="close"):
    """load(), with every outside series moved to the day an evening decision could first have used it (AVAILABLE):
    the row for day D holds the latest value that was really public by about 7 PM New York on D. Stocks and funds are
    unchanged (Alpaca has the day's bar minutes after the close). Use this, not load(), whenever a test or a rule mixes
    an outside series with prices."""
    w = load(names, start, end, field)
    if w is None or not len(w):
        return w
    days = w.index[w[[c for c in w.columns if c not in MACRO]].notna().any(axis=1)] if any(c not in MACRO for c in w.columns) else w.index
    for c in w.columns:
        k = AVAILABLE.get(c)
        if k is None:
            continue
        s_ = w[c].reindex(days).ffill() if len(days) else w[c]
        w[c] = s_.shift(k).reindex(w.index) if k else s_.reindex(w.index)
    return w


def complete():
    return bool(_load_prog().get("_complete"))


# ---------------------------------------------------------------- reading (anywhere: no keys, no network)
_NOTED = []


def _missing_note():
    """The price files live in the private data repo since Dec 2 2026. A copy that hasn't linked them gets empty tables,
    so say so once, loudly, instead of letting a study run on nothing."""
    if _NOTED or os.path.isdir(OUT):
        return
    _NOTED.append(1)
    sys.stderr.write("officialdaily: data/daily is missing, so every price table comes back empty. The price files live in "
                     "the private repo OnlyFaudel/swing-desk-data (Alpaca's terms don't allow sharing them): attach it, "
                     "clone it next to this repo, then run: python3 datarepo.py link ../swing-desk-data (see CLAUDE.md)\n")


def load(tickers=None, start=None, end=None, field="close"):
    """Wide table (dates x tickers) of one field: close, open, high, low, volume, ret, ron, or 'day' (open-to-close
    return, adjusted). start/end: 'YYYY-MM-DD' strings or dates; default all of 2016 on."""
    import pandas as pd
    _missing_note()
    a = dt.date.fromisoformat(str(start)[:10]) if start else START
    b = dt.date.fromisoformat(str(end)[:10]) if end else dt.date.today()
    frames = []
    for y, m in _months(a, b):
        d = _read(y, m)
        if len(d):
            if tickers is not None:
                d = d[d["t"].isin(set(tickers))]
            frames.append(d)
    if not frames:
        return pd.DataFrame()
    d = pd.concat(frames, ignore_index=True)
    d["date"] = pd.to_datetime(d["date"])
    d = d[(d["date"] >= pd.Timestamp(a)) & (d["date"] <= pd.Timestamp(b))]
    if field != "volume":
        # A stock row with volume 0 is a day it didn't trade (TLN's $14 while private Dec 2016-July 2024, EXE through
        # Chesapeake's bankruptcy, OTC stretches, halts): its close is stale and its ret a fake 0%. Leave it out, like a
        # day before a listing. After a short halt the next traded day's ret carries the real move; after more than
        # DARK_MAX no-trade sessions it is chained to a stale price (EXE's new shares: +279% on 2021-02-10), so it goes
        # too. Outside series (MACRO) have volume 0 by design.
        d = d.sort_values(["t", "date"])
        z = (d["volume"] == 0) & ~d["t"].isin(set(MACRO))
        run = z.astype(int).groupby([d["t"], (~z).groupby(d["t"]).cumsum()]).cumsum()
        after = ~z & (run.groupby(d["t"]).shift(1).fillna(0) > DARK_MAX)
        d.loc[after, ["ret", "ron"]] = float("nan")
        d = d[~z]
    if field == "day":
        d = d.assign(day=(1 + d["ret"]) / (1 + d["ron"]) - 1)
    return d.pivot_table(index="date", columns="t", values=field, aggfunc="last").sort_index()


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "daily"
    if _locked():
        sys.exit(0)
    try:
        if mode == "macro":
            print("officialdaily macro:", json.dumps(macro(), default=str)[:600], flush=True)
        else:
            out = backfill() if mode == "backfill" else daily()
            print("officialdaily done:", {k: out.get(k) for k in ("_complete", "last", "last_daily")}, flush=True)
    finally:
        for lk in (_lockpath(), os.path.join(OUT, "_lock")):
            try:
                os.remove(lk)
            except Exception:
                pass
