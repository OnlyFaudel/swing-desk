"""Real trading costs at the open and the close, from official data (Faudel, Nov 30 2026: "Count every trial, use real
spreads and fees, apply settled-cash rules, and check both halves of the history" for the pairs and day/night tests).

Runs on the VM (Alpaca keys, the 1-minute history on its disk), at night, resumable:
  quotes   on every 10th trading day since 2016, for the lab's stocks and funds (Alpaca's historical SIP data, free once
           15+ minutes old): the real quoted spread (national best bid and offer) in the first 30 seconds of 3:59 PM that
           day and of 9:31 AM the next trading day (what a market order pays at the close and the open), and the real
           auction prints: that day's official closing auction price and the next day's official opening auction price
           (trades marked as the listing market's official close/open), so a night held through the auctions is
           measured exactly
  minutes  from bigdata/candles1 (Alpaca 1-minute bars, 2016 on), per stock and day: the first 5 minutes' average price
           (VWAP 9:30-9:34), the last 5 minutes' (15:55-15:59), the first and last minute's prints, the 4:00 PM bar's
           opening print (where the closing auction lands), and the Abdi-Ranaldo spread estimate from the high/low/close
           of the first and last 30 minutes (a check on the quote sample, available for every day)
Outputs (saved to GitHub, small): data/labs/spreads.json (medians per stock and year) and data/labs/minute_exec_YYYY.csv.gz.
Research scripts read them anywhere; no yfinance.
"""
import datetime as dt
import gzip
import io
import json
import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "data", "labs")
LAB = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN", "OKLO", "SMR", "NNE", "URNM", "URA", "NLR", "SPY", "SMH"]
EVERY = 10  # every 10th trading day for the quote sample
WINDOWS = {"open": (dt.time(9, 31, 0), dt.time(9, 31, 30)), "close": (dt.time(15, 59, 0), dt.time(15, 59, 30))}
PACE = 0.45  # about 100 requests a minute: the free plan allows 200 and the bot needs room too
COLS = ["t", "date", "o1", "c1", "vo", "vc", "cx", "ar_open", "ar_close", "dvol"]


def _big():
    import bigdata
    return bigdata.BIG


def _prog_path():
    return os.path.join(_big(), "spreadlab", "_progress.json")


def _load_prog():
    try:
        return json.load(open(_prog_path()))
    except Exception:
        return {}


def _save_prog(p):
    os.makedirs(os.path.dirname(_prog_path()), exist_ok=True)
    p["updated"] = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    json.dump(p, open(_prog_path() + ".tmp", "w"))
    os.replace(_prog_path() + ".tmp", _prog_path())


def trading_days():
    """Trading days with 1-minute files (the VM's calendar of record)."""
    base = os.path.join(_big(), "candles1")
    out = []
    for y in sorted(os.listdir(base)) if os.path.exists(base) else []:
        if y.isdigit():
            out += [f[:10] for f in sorted(os.listdir(os.path.join(base, y))) if f.endswith(".csv.gz")]
    return out


# ---------------------------------------------------------------- the quote sample
def _quotes(cl, t, day, a, b):
    from alpaca.data.requests import StockQuotesRequest
    from alpaca.data.enums import DataFeed
    from zoneinfo import ZoneInfo
    et = ZoneInfo("America/New_York")
    d = dt.date.fromisoformat(day)
    req = StockQuotesRequest(symbol_or_symbols=t, start=dt.datetime.combine(d, a, et), end=dt.datetime.combine(d, b, et),
                             feed=DataFeed.SIP, limit=2000)
    df = cl.get_stock_quotes(req).df
    if df is None or df.empty:
        return None
    bid, ask = df["bid_price"].astype(float), df["ask_price"].astype(float)
    ok = (bid > 0) & (ask > bid)
    if not ok.any():
        return None
    mid = (bid[ok] + ask[ok]) / 2
    return round(float(((ask[ok] - bid[ok]) / mid).median()), 6)


OPEN_CODES, CLOSE_CODES = ("Q", "O"), ("M", "6")  # official open / opening prints; official close / closing prints


def _auction(cl, t, day, which):
    """The listing market's official auction price that day: 'close' (4:00-4:01 PM prints) or 'open' (9:30-9:31 AM)."""
    from alpaca.data.requests import StockTradesRequest
    from alpaca.data.enums import DataFeed
    from zoneinfo import ZoneInfo
    et = ZoneInfo("America/New_York")
    d = dt.date.fromisoformat(day)
    a, b = (dt.time(16, 0), dt.time(16, 1)) if which == "close" else (dt.time(9, 30), dt.time(9, 31))
    req = StockTradesRequest(symbol_or_symbols=t, start=dt.datetime.combine(d, a, et), end=dt.datetime.combine(d, b, et),
                             feed=DataFeed.SIP, limit=5000)
    df = cl.get_stock_trades(req).df
    if df is None or df.empty or "conditions" not in df:
        return None
    codes = set(CLOSE_CODES if which == "close" else OPEN_CODES)
    # every market center reports its own official print; the auction's is the one they cluster on: take the median
    hit = df[[bool(codes & set(c or [])) for c in df["conditions"]]]
    if not len(hit):
        return None
    return round(float(hit["price"].median()), 4)


def _try(fn, *a):
    for attempt in range(3):
        try:
            return fn(*a)
        except Exception as e:
            print("spreadlab", fn.__name__, a[1:], repr(e)[:120], flush=True)
            time.sleep(5 * (attempt + 1))
    return None


def quote_sample(deadline=None):
    """Resumable. For every 10th trading day d and each stock: [9:31 spread on the next day, 3:59 spread on d, closing
    auction on d, opening auction on the next day]. Stops at the deadline (a timestamp)."""
    import intraday
    p = _load_prog()
    done = p.setdefault("quotes", {})
    all_days = trading_days()
    cl = intraday._client()
    n = 0
    for i in range(0, len(all_days) - 1, EVERY):
        day, nxt = all_days[i], all_days[i + 1]
        for t in LAB:
            key = f"{t}|{day}"
            if key in done:
                continue
            if deadline and time.time() > deadline:
                _save_prog(p)
                return n
            row = [_try(_quotes, cl, t, nxt, *WINDOWS["open"])]
            time.sleep(PACE)
            row.append(_try(_quotes, cl, t, day, *WINDOWS["close"]))
            time.sleep(PACE)
            row.append(_try(_auction, cl, t, day, "close"))
            time.sleep(PACE)
            row.append(_try(_auction, cl, t, nxt, "open"))
            time.sleep(PACE)
            done[key] = row + [nxt]
            n += 1
            if n % 50 == 0:
                _save_prog(p)
    p["quotes_complete"] = True
    _save_prog(p)
    return n


# ---------------------------------------------------------------- the minute measures
def _ar(g):
    """Abdi-Ranaldo (2017) spread estimate from 1-minute high/low/close: S^2 = 4 E[(c_t - eta_t)(c_t - eta_t+1)]."""
    if len(g) < 5:
        return None
    lc = [math.log(x) for x in g["close"]]
    eta = [(math.log(h) + math.log(l)) / 2 for h, l in zip(g["high"], g["low"])]
    prods = [(lc[i] - eta[i]) * (lc[i] - eta[i + 1]) for i in range(len(lc) - 1)]
    s2 = 4 * sum(prods) / len(prods)
    return round(math.sqrt(s2), 6) if s2 > 0 else 0.0


def _vwap(g):
    v = g["volume"].sum()
    if not v:
        return None
    px = g["vwap"].where(g["vwap"].notna(), g["close"])
    return round(float((px * g["volume"]).sum() / v), 4)


def day_measures(path):
    import pandas as pd
    df = pd.read_csv(path, dtype={"t": str, "ts": str})
    df = df[df["t"].isin(LAB)]
    if df.empty:
        return []
    hm = df["ts"].str[11:16]
    out = []
    for t, g in df.groupby("t"):
        h = hm[g.index]
        reg = g[(h >= "09:30") & (h < "16:00")]
        if reg.empty:
            continue
        hr = h[reg.index]
        first5 = reg[hr <= "09:34"]
        last = reg[hr >= "15:55"]
        o30 = reg[hr < "10:00"]
        c30 = reg[hr >= "15:30"]
        x16 = g[h == "16:00"]
        out.append({"t": t, "date": g["ts"].iloc[0][:10], "o1": round(float(reg["open"].iloc[0]), 4),
                    "c1": round(float(reg["close"].iloc[-1]), 4), "vo": _vwap(first5), "vc": _vwap(last),
                    "cx": round(float(x16["open"].iloc[0]), 4) if len(x16) else None,
                    "ar_open": _ar(o30), "ar_close": _ar(c30), "dvol": round(float((reg["close"] * reg["volume"]).sum()))})
    return out


def minutes():
    """Per year, resumable: finished years are written once; the current year is topped up each night."""
    import pandas as pd
    os.makedirs(OUT, exist_ok=True)
    base = os.path.join(_big(), "candles1")
    this_year = dt.date.today().year
    n = 0
    for y in sorted(os.listdir(base)) if os.path.exists(base) else []:
        if not y.isdigit():
            continue
        path = os.path.join(OUT, f"minute_exec_{y}.csv.gz")
        have = set()
        if os.path.exists(path):
            if int(y) < this_year:
                continue
            have = set(pd.read_csv(path, usecols=["date"])["date"].astype(str))
        rows = []
        for f in sorted(os.listdir(os.path.join(base, y))):
            if f.endswith(".csv.gz") and f[:10] not in have:
                try:
                    rows += day_measures(os.path.join(base, y, f))
                except Exception as e:
                    print("spreadlab minutes", f, repr(e)[:120], flush=True)
        if not rows:
            continue
        new = pd.DataFrame(rows, columns=COLS)
        if have:
            new = pd.concat([pd.read_csv(path, dtype={"t": str, "date": str}), new], ignore_index=True)
        new = new.sort_values(["date", "t"])
        buf = io.StringIO()
        new.to_csv(buf, index=False, float_format="%.6g")
        with gzip.open(path + ".tmp", "wt", compresslevel=9) as fh:
            fh.write(buf.getvalue())
        os.replace(path + ".tmp", path)
        n += len(rows)
        print("spreadlab minutes", y, len(rows), "rows", flush=True)
    return n


# ---------------------------------------------------------------- the summary
def summary():
    """data/labs/spreads.json: median quoted spread at the open and close per stock and year (the sample), the minute
    estimate beside it, and how many samples."""
    import pandas as pd
    p = _load_prog()
    by = {}
    nights = {}
    for key, row in (p.get("quotes") or {}).items():
        t, day = key.split("|")
        y = day[:4]
        for w, v in zip(WINDOWS, row[:2]):
            if v is not None:
                by.setdefault(t, {}).setdefault(y, {}).setdefault(w, []).append(v)
        if len(row) >= 5 and row[2] and row[3]:
            nights.setdefault(t, []).append([day, row[4], row[2], row[3]])
    import statistics
    med = lambda xs: round(statistics.median(xs), 6) if xs else None
    out = {"about": "Median quoted spread as a fraction of the price (0.002 = 0.2%), at 9:31 AM (open) and 3:59 PM (close), "
                    "from Alpaca's SIP quotes on every 10th trading day; 'ar' is the Abdi-Ranaldo estimate from 1-minute bars "
                    "(every day). Half of the spread is what a market order pays on each side. spreadlab.py.",
           "built": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "quotes_complete": bool(p.get("quotes_complete")),
           "sample": {t: {y: {w: med(v.get(w, [])) for w in WINDOWS} | {"n": len(v.get("open", []))} for y, v in ys.items()}
                      for t, ys in by.items()}, "ar": {},
           "auction_nights": {t: sorted(v) for t, v in nights.items()},
           "auction_nights_about": "[day, next day, closing auction price that day, opening auction price the next day] for the "
                                   "sampled nights (raw prices: adjust nothing; a split or dividend night shows as a jump)"}
    for f in sorted(os.listdir(OUT)) if os.path.exists(OUT) else []:
        if f.startswith("minute_exec_") and f.endswith(".csv.gz"):
            d = pd.read_csv(os.path.join(OUT, f), dtype={"t": str, "date": str})
            for t, g in d.groupby("t"):
                out["ar"].setdefault(t, {})[f[12:16]] = {"open": med(sorted(g["ar_open"].dropna().tolist())),
                                                         "close": med(sorted(g["ar_close"].dropna().tolist())), "days": int(len(g))}
    os.makedirs(OUT, exist_ok=True)
    json.dump(out, open(os.path.join(OUT, "spreads.json.tmp"), "w"), indent=1)
    os.replace(os.path.join(OUT, "spreads.json.tmp"), os.path.join(OUT, "spreads.json"))
    return out


def complete():
    return bool(_load_prog().get("quotes_complete"))


def _locked():
    lk = os.path.join(_big(), "spreadlab", "_lock")
    os.makedirs(os.path.dirname(lk), exist_ok=True)
    if os.path.exists(lk):
        try:
            os.kill(int(open(lk).read().strip()), 0)
            return True
        except Exception:
            pass
    open(lk, "w").write(str(os.getpid()))
    return False


if __name__ == "__main__":
    if _locked():
        sys.exit(0)
    try:
        hours = float(sys.argv[1]) if len(sys.argv) > 1 else 3.0
        m = minutes()
        q = quote_sample(time.time() + hours * 3600)
        s = summary()
        print("spreadlab done:", m, "minute rows,", q, "quote samples, complete:", s["quotes_complete"], flush=True)
    finally:
        try:
            os.remove(os.path.join(_big(), "spreadlab", "_lock"))
        except Exception:
            pass
