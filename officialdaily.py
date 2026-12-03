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

Which tickers: research/official_universe.json (researchers may append; new tickers get their history at the next run).
Futures, indices, foreign listings and over-the-counter names have no Alpaca data and are listed there as such.

Runs on the VM (it has the Alpaca keys), low priority:   python officialdaily.py backfill   (once, resumable)
                                                         python officialdaily.py daily      (each evening)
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
_MAC = {}


def _macro_series():
    """{name: pandas Series by date} from the official sources, fetched once per run."""
    if "s" in _MAC:
        return _MAC["s"]
    import pandas as pd
    import ratekeeper
    out = {}
    ua = {"User-Agent": "SwingDesk personal research"}
    try:
        raw = ratekeeper.fetch("https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv", ua, timeout=40)
        d = pd.read_csv(io.BytesIO(raw))
        d.columns = [c.strip().upper() for c in d.columns]
        out["^VIX"] = pd.Series(d["CLOSE"].values, index=pd.to_datetime(d["DATE"]).dt.date)
    except Exception as e:
        print("officialdaily macro VIX", repr(e)[:120], flush=True)
    # Treasury yields from the Treasury itself (daily par yield curve, one file a year): FRED's DGS3MO and DGS10 are these
    # same numbers, but FRED's download didn't answer the VM on Nov 30
    ys = {"DGS3MO": {}, "DGS10": {}}
    for y in range(START.year, dt.date.today().year + 1):
        try:
            raw = ratekeeper.fetch("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/"
                                   f"{y}/all?type=daily_treasury_yield_curve&field_tdr_date_value={y}&page&_format=csv", ua, timeout=40)
            d = pd.read_csv(io.BytesIO(raw))
            days = pd.to_datetime(d["Date"], format="%m/%d/%Y").dt.date
            for col, name in (("3 Mo", "DGS3MO"), ("10 Yr", "DGS10")):
                if col in d:
                    ys[name].update({k: float(v) for k, v in zip(days, d[col]) if v == v})
        except Exception as e:
            print("officialdaily macro Treasury", y, repr(e)[:120], flush=True)
    for name, v in ys.items():
        if v:
            out[name] = pd.Series(v)
    try:
        import keyed
        for name in ("HENRYHUB", "WTI", "BRENT"):
            ser = keyed.series(MACRO[name])
            if ser is not None and len(ser):
                out[name] = pd.Series(ser.values, index=[x.date() for x in ser.index])
    except Exception as e:
        print("officialdaily macro EIA", repr(e)[:120], flush=True)
    for k in list(out):
        out[k] = out[k][~pd.Index(out[k].index).duplicated(keep="last")].sort_index()
    _MAC["s"] = out
    return out


def _macro_rows(a, b):
    import pandas as pd
    frames = []
    for name, ser in _macro_series().items():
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
    """Once: write the macro rows into every finished month (the first fill ran without the Treasury yields)."""
    p = _load_prog()
    if p.get("macro_v2") or not p.get("_complete"):
        return 0
    n = 0
    today = dt.date.today()
    for y, m in _months(START, today):
        a = dt.date(y, m, 1)
        b = dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1)
        rows = _macro_rows(a, b)
        if len(rows) and os.path.exists(_path(y, m)):
            _merge(y, m, rows, sorted(set(rows["t"])))
            n += len(rows)
    p["macro_v2"] = str(today)
    _save_prog(p)
    return n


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
    if field == "day":
        d = d.assign(day=(1 + d["ret"]) / (1 + d["ron"]) - 1)
    return d.pivot_table(index="date", columns="t", values=field, aggfunc="last").sort_index()


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "daily"
    if _locked():
        sys.exit(0)
    try:
        out = backfill() if mode == "backfill" else daily()
        print("officialdaily done:", {k: out.get(k) for k in ("_complete", "last", "last_daily")}, flush=True)
    finally:
        for lk in (_lockpath(), os.path.join(OUT, "_lock")):
            try:
                os.remove(lk)
            except Exception:
                pass
