"""15-minute candles for day-trading research (owner's idea, 2026-11-26).

intraday.py keeps one summary row per stock per day; testing opening-range breakouts or VWAP bounces needs the candles
themselves. 1-minute bars for 10 years are far too big for the repo, so this saves 15-minute candles (26 per day) for a
focused list, regular session only, built from Alpaca minute bars.

Run on the server (it has the Alpaca keys):  python candles.py backfill   (once, ~30-60 min, resumable)
                                            python candles.py daily      (after each close)
Output: data/candles15/YYYY-MM.csv.gz  columns t, ts (bar start, New York time), open, high, low, close, volume, vwap
"""
import os, sys, json, time, datetime as dt
import pandas as pd
import intraday
import bigdata

FREQ = int(os.environ.get("CANDLE_MIN", "15"))
OUT = "data/candles15" if FREQ == 15 else f"data/candles{FREQ}"
if FREQ == 1:  # 1-minute history is big: it lives on the VM's disk (bigdata/), not in the GitHub saves
    OUT = os.path.join(bigdata.BIG, "candles1")
PROG = os.path.join(OUT, "_progress.json")
COLS = ["t", "ts", "open", "high", "low", "close", "volume", "vwap"]
LIST = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN", "OKLO", "SMR", "NNE", "SPY"]
SECTOR = list(LIST)
if FREQ == 1:
    # 1-minute prices (Nov 29 2026, Faudel: "start saving 1-minute prices for every stock on the practice field so the
    # day-trading desk starts with months of history"). Every practice-field stock, 4:00-20:00 ET, one file per trading day
    # (bigdata/candles1/YYYY/YYYY-MM-DD.csv.gz, on the VM's disk). Faudel, later that evening: "Backfill 1-minute history
    # for all 53 stocks back to 2016, or as far back as each one goes, slowly at night. One year is mostly one kind of
    # market." backfill_back() walks back a week at a time from today to 2016 (Alpaca's free SIP history), only at night
    # and on weekends, and stops while the disk is near full.
    import shadow
    LIST = sorted(set(shadow.GROUP) | set(SECTOR))
    COLS = ["t", "ts", "open", "high", "low", "close", "volume", "vwap", "trades"]
elif FREQ != 15:  # finer candles are big: only the most-traded names (tight spreads, where day trading has a chance)
    LIST = ["CCJ", "VST", "CEG", "BWXT", "LEU", "OKLO", "SPY"]


def to1(df, t):
    """Alpaca minute bars as they come, 4:00-20:00 ET (pre-market, session, after hours)."""
    if df is None or df.empty or "ts" not in df:
        return pd.DataFrame(columns=COLS)
    tt = df.ts.dt.time
    df = df[(tt >= dt.time(4, 0)) & (tt < dt.time(20, 0))].copy()
    if df.empty:
        return pd.DataFrame(columns=COLS)
    df["t"] = t
    df["ts"] = df.ts.dt.strftime("%Y-%m-%d %H:%M")
    df["vwap"] = df["vwap"].round(4) if "vwap" in df else None
    df["trades"] = df["trade_count"] if "trade_count" in df else None
    return df[COLS]


def to15(df, t):
    if df is None or df.empty or "ts" not in df:
        return pd.DataFrame(columns=COLS)
    tt = df.ts.dt.time
    df = df[(tt >= dt.time(9, 30)) & (tt < dt.time(16, 0))].copy()
    if df.empty:
        return pd.DataFrame(columns=COLS)
    df["pv"] = df.close * df.volume
    g = df.set_index("ts").resample(f"{FREQ}min", origin="start_day", offset="30min", label="left", closed="left")
    c = pd.DataFrame({"open": g.open.first(), "high": g.high.max(), "low": g.low.min(), "close": g.close.last(),
                      "volume": g.volume.sum(), "pv": g.pv.sum()}).dropna(subset=["open"])
    c["vwap"] = (c.pv / c.volume.where(c.volume > 0)).round(4)
    c = c.drop(columns="pv").reset_index()
    c["t"] = t
    c["ts"] = c.ts.dt.strftime("%Y-%m-%d %H:%M")
    return c[COLS]


def _write(frames):
    if not frames:
        return
    new = pd.concat(frames)
    if new.empty:
        return
    os.makedirs(OUT, exist_ok=True)
    if FREQ == 1:  # one file per trading day
        for day, part in new.groupby(new.ts.str[:10]):
            d = os.path.join(OUT, day[:4])
            os.makedirs(d, exist_ok=True)
            p = os.path.join(d, f"{day}.csv.gz")
            old = pd.read_csv(p) if os.path.exists(p) else pd.DataFrame(columns=COLS)
            allr = pd.concat([x for x in (old, part) if len(x)]).drop_duplicates(["t", "ts"], keep="last").sort_values(["ts", "t"])
            for c in ("open", "high", "low", "close", "vwap"):  # one number format, so the same rows always give the same text
                allr[c] = pd.to_numeric(allr[c], errors="coerce").round(4)
            for c in ("volume", "trades"):
                allr[c] = pd.to_numeric(allr[c], errors="coerce").round().astype("Int64")
            # mtime 0: the same rows give the same bytes, so re-saving an unchanged day is not a new file for git
            allr[COLS].to_csv(p + ".tmp", index=False, compression={"method": "gzip", "mtime": 0})
            os.replace(p + ".tmp", p)
        return
    for month, part in new.groupby(new.ts.str[:7]):
        p = os.path.join(OUT, f"{month}.csv.gz")
        old = pd.read_csv(p) if os.path.exists(p) else pd.DataFrame(columns=COLS)
        allr = pd.concat([old, part]).drop_duplicates(["t", "ts"], keep="last").sort_values(["ts", "t"])
        allr.to_csv(p + ".tmp", index=False, compression="gzip")
        os.replace(p + ".tmp", p)


def _prog():
    try:
        return json.load(open(PROG))
    except Exception:
        return {}


def pull(tickers, start, end, resume=True):
    cl = intraday._client()
    prog = _prog() if resume else {}
    for t in tickers:
        if resume and (prog.get(t) or {}).get("done"):
            continue
        frames, feed, fails, err, y = [], "sip", 0, "", start
        while y < end:
            y2 = min(end, y + dt.timedelta(days=60))
            for attempt in range(3):
                try:
                    try:
                        df = intraday._bars(cl, t, y, y2, feed)
                    except Exception as e:
                        if feed == "sip" and ("subscription" in str(e).lower() or "403" in str(e) or "forbidden" in str(e).lower()):
                            feed = "iex"
                            df = intraday._bars(cl, t, y, y2, feed)
                        else:
                            raise
                    frames.append(to1(df, t) if FREQ == 1 else to15(df, t))
                    break
                except Exception as e:
                    err = repr(e)[:200]
                    print("candles", t, y, err, flush=True)
                    if attempt == 2:
                        fails += 1
                    time.sleep(5 * (attempt + 1))
            y = y2
            time.sleep(0.35)
            if len(frames) >= (1 if FREQ == 1 else 12):  # write every ~2 years (every chunk for 1-minute bars) to keep memory small
                _write(frames); frames = []
        _write(frames)
        if resume:
            prog[t] = {"done": fails <= 2, "failed_chunks": fails, "feed": feed, "err": err}
            json.dump(prog, open(PROG + ".tmp", "w")); os.replace(PROG + ".tmp", PROG)
        print(f"candles {t}: done ({feed}), {fails} failed chunks {err}", flush=True)
    if resume:
        prog["_complete"] = all((prog.get(t) or {}).get("done") for t in tickers)
        json.dump(prog, open(PROG + ".tmp", "w")); os.replace(PROG + ".tmp", PROG)


def backfill1(tickers, start, end):
    """1-minute backfill a week at a time, all tickers per week, so each day's file is written once, complete."""
    cl = intraday._client()
    prog = _prog()
    y = dt.datetime.fromisoformat(prog["next"]) if prog.get("next") else start
    feed = prog.get("feed", "sip")
    while y < end:
        y2 = min(end, y + dt.timedelta(days=7))
        frames = []
        for t in tickers:
            for attempt in range(3):
                try:
                    try:
                        df = intraday._bars(cl, t, y, y2, feed)
                    except Exception as e:
                        if feed == "sip" and ("subscription" in str(e).lower() or "403" in str(e) or "forbidden" in str(e).lower()):
                            feed = "iex"
                            df = intraday._bars(cl, t, y, y2, feed)
                        else:
                            raise
                    frames.append(to1(df, t))
                    break
                except Exception as e:
                    print("candles1", t, y, repr(e)[:160], flush=True)
                    time.sleep(5 * (attempt + 1))
            time.sleep(0.3)
        _write(frames)
        prog.update(next=y2.isoformat(), feed=feed)
        json.dump(prog, open(PROG + ".tmp", "w")); os.replace(PROG + ".tmp", PROG)
        print("candles1 backfill through", y2.date(), flush=True)
        y = y2
    prog["_complete"] = True
    json.dump(prog, open(PROG + ".tmp", "w")); os.replace(PROG + ".tmp", PROG)


NIGHT_STOP = dt.time(6, 30)
NIGHT_START = dt.time(20, 0)
PROG_BACK = os.path.join(OUT, "_progress_back.json")


def night(now_ny=None):
    """Weekday nights (8 PM-6:30 AM New York) and weekends: when the slow backfill may run."""
    import market
    now_ny = now_ny or market.now_et()
    if now_ny.weekday() >= 5:
        return True
    return now_ny.time() >= NIGHT_START or now_ny.time() < NIGHT_STOP


def _have(week_start, week_end):
    """Tickers already saved for every trading day of this week that has a file (so a re-run fetches only the missing ones)."""
    have = None
    d = week_start.date()
    while d < week_end.date():
        p = os.path.join(OUT, str(d.year), f"{d}.csv.gz")
        if os.path.exists(p):
            try:
                t = set(pd.read_csv(p, usecols=["t"]).t.unique())
            except Exception:
                t = set()
            have = t if have is None else have & t
        d += dt.timedelta(days=1)
    return have or set()


def backfill_back(tickers, oldest, newest, pace=0.6):
    """1-minute history walking BACK a week at a time (newest first, so recent years land first), all tickers per week,
    each day's file written once. Resumable; exits in the daytime (weekdays 6:30 AM-8 PM New York) and when the disk is
    near full. A stock that did not trade yet (listed later) just returns nothing for those weeks."""
    cl = intraday._client()
    try:
        prog = json.load(open(PROG_BACK))
    except Exception:
        prog = {}
    if prog.get("_complete"):
        return prog
    cur = dt.datetime.fromisoformat(prog["cursor"]) if prog.get("cursor") else newest
    feed = prog.get("feed", "sip")
    prog.setdefault("started", dt.datetime.now().strftime("%Y-%m-%d %H:%M"))
    prog["oldest"] = str(oldest.date())
    while cur > oldest:
        if not night():
            prog["paused"] = "daytime"; break
        if not bigdata.room(0.2):
            prog["paused"] = f"disk nearly full ({bigdata.free_gb():.1f} GB free)"; break
        y = max(oldest, cur - dt.timedelta(days=7))
        have = _have(y, cur)
        frames, rows = [], 0
        for t in tickers:
            if t in have:
                continue
            for attempt in range(3):
                try:
                    try:
                        df = intraday._bars(cl, t, y, cur, feed)
                    except Exception as e:
                        if feed == "sip" and ("subscription" in str(e).lower() or "403" in str(e) or "forbidden" in str(e).lower()):
                            feed = "iex"
                            df = intraday._bars(cl, t, y, cur, feed)
                        else:
                            raise
                    f1 = to1(df, t); frames.append(f1); rows += len(f1)
                    break
                except Exception as e:
                    print("candles1 back", t, y.date(), repr(e)[:160], flush=True)
                    time.sleep(5 * (attempt + 1))
            time.sleep(pace)
        _write(frames)
        prog.update(cursor=y.isoformat(), feed=feed, weeks_done=prog.get("weeks_done", 0) + 1,
                    rows=prog.get("rows", 0) + rows, last=dt.datetime.now().strftime("%Y-%m-%d %H:%M"), paused="")
        json.dump(prog, open(PROG_BACK + ".tmp", "w")); os.replace(PROG_BACK + ".tmp", PROG_BACK)
        print("candles1 back to", y.date(), rows, "rows", flush=True)
        cur = y
    if cur <= oldest:
        prog["_complete"] = True
    json.dump(prog, open(PROG_BACK + ".tmp", "w")); os.replace(PROG_BACK + ".tmp", PROG_BACK)
    return prog


def _locked():
    lk = os.path.join(OUT, "_lock")
    if os.path.exists(lk):
        try:
            os.kill(int(open(lk).read().strip()), 0)
            return True
        except Exception:
            pass
    os.makedirs(OUT, exist_ok=True)
    open(lk, "w").write(str(os.getpid()))
    return False


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "daily"
    if FREQ == 1:
        moved = bigdata.migrate("data/candles1", OUT)
        if moved:
            print("moved", moved, "1-minute files from data/candles1 to", OUT, flush=True)
    if _locked():
        sys.exit(0)
    now = dt.datetime.now(dt.timezone.utc)
    end = (now - dt.timedelta(minutes=20)).replace(second=0, microsecond=0)  # SIP history needs to be 15+ min old
    if mode == "backfill" and FREQ == 1:  # every practice-field stock back to 2016, at night (Faudel, Nov 29)
        backfill_back(LIST, dt.datetime(2016, 1, 1, tzinfo=dt.timezone.utc), end)
    elif FREQ == 1:  # the daily top-up: the last 5 days for the whole practice field (a skipped day is caught up)
        pull(LIST, end - dt.timedelta(days=5), end, resume=False)
    elif mode == "backfill":
        pull(LIST, dt.datetime(2016, 1, 1, tzinfo=dt.timezone.utc), end, resume=True)
    else:
        pull(LIST, end - dt.timedelta(days=4), end, resume=False)
