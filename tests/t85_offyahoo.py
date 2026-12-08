# t85: the move off Yahoo, judged fairly and moved call by call (after-reset item 8, Dec 7 2026).
#
# Faudel, Dec 3: "The move off Yahoo is stuck ... the same 3 failures every day: intraday bars (the free official feed is
# 15+ minutes behind, so it always misses the latest bars), last_price (0 comparisons, so it can never pass) and options
# (4 to 16 of 48 agree). ... And after a switch, the panic-day rule would size on yesterday's VIX from Cboe's file instead
# of today's. Fix the comparisons so each source is judged on what it can actually have at that moment, decide by test
# which calls move, and tell me the date."
#
# The fake Alpaca below behaves like the free plan: full-market bars only up to the `end` it is asked (never the last 15
# minutes), the bar at that edge cut short, IEX bars in real time 8:00-17:00 with a fraction of the volume, hourly bars on
# the clock hour, daily crypto bars that don't end at midnight UTC. The fake Yahoo is real-time and consolidated.
import datetime as dt, json, math, os, sys, tempfile, types, urllib.parse, zoneinfo
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import pandas as pd
import yfshim as Y, ratekeeper

ok = lambda c, m: (_ for _ in ()).throw(AssertionError(m)) if not c else print("PASS", m)
NY, UTC = zoneinfo.ZoneInfo("America/New_York"), dt.timezone.utc
tmp = tempfile.mkdtemp()
os.makedirs(os.path.join(tmp, "memory"))
Y.ROOT, Y.LOG, Y.OVERRIDE = tmp, os.path.join(tmp, "memory", "sidebyside.json"), os.path.join(tmp, "memory", "data_source.json")
json.dump({"data_source": "compare"}, open(os.path.join(tmp, "config.json"), "w"))


class Clock:
    now = dt.datetime(2026, 12, 8, 12, 11, 30, tzinfo=NY).astimezone(UTC)  # Tuesday, mid-session


def at(day, hh, mm, ss=0):
    Clock.now = dt.datetime.combine(dt.date.fromisoformat(day), dt.time(hh, mm, ss), NY).astimezone(UTC)
    Y._MODE["at"] = 0; Y._CACHE.clear(); Y._LAST.clear()


class DT(dt.datetime):
    @classmethod
    def now(cls, tz=None):
        n = Clock.now.astimezone(tz) if tz else Clock.now.astimezone(NY).replace(tzinfo=None)  # the VM's clock is New York
        return cls(n.year, n.month, n.day, n.hour, n.minute, n.second, tzinfo=n.tzinfo)


class D(dt.date):
    @classmethod
    def today(cls):
        return Clock.now.astimezone(NY).date()


Y.dt = types.SimpleNamespace(datetime=DT, date=D, time=dt.time, timedelta=dt.timedelta, timezone=dt.timezone)
Y.time = types.SimpleNamespace(time=lambda: Clock.now.timestamp(), sleep=lambda s: None)
Y._bg = lambda fn, *a: fn(*a)  # comparisons run at once, not in a thread
notes = []
_real_note = Y._note


def _rec(kind, ok_, detail=None, error=None):
    notes.append((kind, bool(ok_), str(error or detail or "")))
    _real_note(kind, ok_, detail, error)


Y._note = _rec
said = lambda kind: [n for n in notes if n[0] == kind]

# ------------------------------------------------------------------ one truth, two sources
BASE = {"CCJ": 90.0, "LEU": 250.0, "THIN": 12.0, "SPY": 680.0, "BTC-USD": 95000.0, "ETH-USD": 3300.0}
YAHOO_ONLY = {"CCO.TO": 70.0}  # a Toronto listing: Alpaca doesn't have it
iso = lambda t: t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
when = lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00")[:19] + "+00:00")


def P(sym, t):
    """The price of sym at moment t: one smooth path, the same whoever asks."""
    m = t.astimezone(NY)
    x = m.hour * 60 + m.minute + m.second / 60
    return round((BASE.get(sym) or YAHOO_ONLY[sym]) * (1 + 0.004 * math.sin(x / 37.0) + 0.02 * math.sin(m.toordinal() / 9.0)), 4)


def close_of(sym, day):
    return P(sym, dt.datetime.combine(day, dt.time(16, 0), NY))


def starts(a, b, minutes, lo, hi, anchor=dt.time(0, 0)):
    """Bar starts in [a, b] on a `minutes` grid counted from `anchor`, weekdays, between lo and hi New York time."""
    out, day = [], a.astimezone(NY).date()
    while day <= b.astimezone(NY).date():
        if day.weekday() < 5:
            t = dt.datetime.combine(day, anchor, NY)
            while t.date() == day:
                if lo <= t.time() < hi and a <= t <= b:
                    out.append(t)
                t += dt.timedelta(minutes=minutes)
        day += dt.timedelta(days=1)
    return out


IEX_QUIET = {}   # symbol -> New York time after which IEX has no trades in it today
SIP_WRONG = {}   # symbol -> {day: factor} a daily close one source has differently
calls = []


def fake_alpaca(url):
    calls.append(url)
    q = {k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlparse(url).query).items()}
    now = Clock.now
    if "/v2/stocks/bars" in url:
        a, b, feed, tf = when(q["start"]), when(q["end"]), q["feed"], q["timeframe"]
        assert b > a, "the end is after the start"
        if feed == "sip":
            assert b <= now - dt.timedelta(minutes=15), "the free plan refuses the last 15 minutes of full-market data"
        out = {}
        for s in q["symbols"].split(","):
            if s not in BASE:
                continue
            if tf == "1Day":
                rows = []
                d = a.astimezone(NY).date()
                while d <= b.astimezone(NY).date():
                    o_ = dt.datetime.combine(d, dt.time(9, 30), NY)
                    if d.weekday() < 5 and o_ <= b:
                        c_ = dt.datetime.combine(d, dt.time(16, 0), NY)
                        px = P(s, min(c_, b)) * (SIP_WRONG.get(s, {}).get(str(d), 1.0))  # today's bar: only what the delayed feed has
                        rows.append({"t": iso(dt.datetime.combine(d, dt.time(0, 0), NY)), "o": P(s, o_), "h": px * 1.01, "l": px * 0.99, "c": px, "v": 5e6})
                    d += dt.timedelta(days=1)
            else:
                mins = {"1Min": 1, "5Min": 5, "15Min": 15, "30Min": 30, "1Hour": 60}[tf]
                lo, hi = (dt.time(4, 0), dt.time(20, 0)) if feed == "sip" else (dt.time(8, 0), dt.time(17, 0))
                rows = []
                for t in starts(a, b, mins, lo, hi):
                    if feed == "iex" and s in IEX_QUIET and t.time() >= IEX_QUIET[s]:
                        continue
                    e = min(t + dt.timedelta(minutes=mins), b if feed == "sip" else now)  # the bar at the edge is cut short
                    o_, c_ = P(s, t), P(s, e)
                    rows.append({"t": iso(t), "o": o_, "h": max(o_, c_) + 0.01, "l": min(o_, c_) - 0.01, "c": c_,
                                 "v": 10000.0 if feed == "sip" else 250.0})
            out[s] = rows
        return {"bars": out, "next_page_token": None}
    if "/crypto/us/bars" in url:
        a, b = when(q["start"]), when(q["end"])
        assert q["timeframe"] == "1Hour", "crypto days are built from hours (Alpaca's own day ends at another hour)"
        out = {}
        for s in q["symbols"].split(","):
            y = s.replace("/USD", "-USD")
            t = a.replace(minute=0, second=0, microsecond=0)
            rows = []
            while t <= b:
                if t >= a:
                    rows.append({"t": iso(t), "o": P(y, t), "h": P(y, t) * 1.001, "l": P(y, t) * 0.999,
                                 "c": P(y, min(t + dt.timedelta(hours=1), now)) * 1.0004, "v": 3.0})  # another venue: 4 hundredths of a percent off
                t += dt.timedelta(hours=1)
            out[s] = rows
        return {"bars": out, "next_page_token": None}
    if "/v2/stocks/snapshots" in url:
        return {s: {"latestTrade": {"p": P(s, now), "t": iso(now - dt.timedelta(seconds=IEX_AGE.get(s, 4)))},
                    "dailyBar": {"o": P(s, now), "h": P(s, now), "l": P(s, now), "c": P(s, now), "v": 9000},
                    "prevDailyBar": {"c": close_of(s, now.astimezone(NY).date() - dt.timedelta(days=1))}}
                for s in q["symbols"].split(",") if s in BASE}
    if "/v2/options/contracts" in url:
        return {"option_contracts": [{"symbol": f"CCJ261218{k[0].upper()}{int(K * 1000):08d}", "expiration_date": "2026-12-18",
                                      "strike_price": str(K), "type": k, "open_interest": str(OI_OFFICIAL[k][K]) if OI_OFFICIAL[k][K] is not None else None,
                                      "open_interest_date": "2026-12-07", "close_price": "1.5"} for k in ("call", "put") for K in STRIKES]}
    if "/options/snapshots/" in url:
        return {"snapshots": {f"CCJ261218{k[0].upper()}{int(K * 1000):08d}": {
            "latestQuote": {"bp": round(mid(k, K) * 0.97, 2), "ap": round(mid(k, K) * 1.05, 2)}, "latestTrade": {"p": mid(k, K), "t": iso(now)},
            "dailyBar": {"v": 40}, **({"impliedVolatility": 0.62} if IV_OFFICIAL else {})} for k in ("call", "put") for K in STRIKES}}
    raise AssertionError("unexpected Alpaca call " + url)


IEX_AGE = {}
Y._alpaca = fake_alpaca
VIX_FILE_LAST = "2026-12-04"  # Cboe's history file is a day or more behind
VIX = lambda d: 16.0 + (d.toordinal() % 5) * 0.7
VIX_NOW = 31.5


def fake_fetch(url, headers=None, timeout=None, **k):
    assert "VIX_History" in url, url
    return ("DATE,OPEN,HIGH,LOW,CLOSE\n" + "".join(f"{d.strftime('%m/%d/%Y')},1,1,1,{VIX(d):.2f}\n" for d in pd.bdate_range("2026-10-01", VIX_FILE_LAST))).encode()


ratekeeper.fetch = fake_fetch
ycalls = []


class FakeYahoo:
    """Real-time and consolidated, in yfinance's shapes."""

    @staticmethod
    def download(tickers, start=None, end=None, period=None, interval="1d", prepost=False, group_by=None, **k):
        syms = [tickers] if isinstance(tickers, str) else list(tickers)
        ycalls.append((tuple(syms), interval, period, start))
        now, ny = Clock.now, Clock.now.astimezone(NY)
        cols = {}
        for s in syms:
            if interval in ("5m", "15m", "1h"):
                mins = {"5m": 5, "15m": 15, "1h": 60}[interval]
                back = {"1d": 0, "5d": 7, "1mo": 31, "60d": 60}.get(period or "1d", 0)
                lo, hi = (dt.time(4, 0), dt.time(20, 0)) if prepost else (dt.time(9, 30), dt.time(16, 0))
                ts = starts(now - dt.timedelta(days=back, hours=ny.hour, minutes=ny.minute), now, mins, lo, hi, anchor=dt.time(9, 30) if interval == "1h" else dt.time(0, 0))
                if period in ("1d", "5d"):  # Yahoo's '5d' is the last five sessions
                    keep_ = sorted({t.date() for t in ts})[-int(period[0]):]
                    ts = [t for t in ts if t.date() in keep_]
                c = [P(s, min(t + dt.timedelta(minutes=mins), now)) for t in ts]
                ix = pd.DatetimeIndex(ts).tz_convert("America/New_York")
            elif s.endswith("-USD"):
                days = pd.date_range(end=now.date(), periods={"10d": 10, "1mo": 31}.get(period or "1mo", 31))
                c = [P(s, min(dt.datetime.combine(d.date() + dt.timedelta(days=1), dt.time(0, 0), UTC), now)) for d in days]
                ix = pd.DatetimeIndex(days)
            else:
                first = pd.Timestamp(start) if start else pd.Timestamp(ny.date()) - pd.Timedelta(days={"5d": 7, "15d": 21, "1mo": 31, "4mo": 124, "2y": 730}.get(period or "1mo", 31))
                days = [d for d in pd.bdate_range(first, ny.date()) if d.date() < ny.date() or ny.time() >= dt.time(9, 30)]
                if s == "^VIX":
                    c = [VIX_NOW if d.date() == ny.date() else VIX(d) for d in days]
                else:
                    c = [P(s, min(dt.datetime.combine(d.date(), dt.time(16, 0), NY), now)) for d in days]
                ix = pd.DatetimeIndex(days)
            for f in ("Close", "High", "Low", "Open", "Volume"):
                v = pd.Series(c, index=ix, dtype=float)
                cols[(f, s)] = v * {"High": 1.01, "Low": 0.99}.get(f, 1.0) if f != "Volume" else v * 0 + 1e6
        df = pd.DataFrame(cols)
        df.columns = pd.MultiIndex.from_tuples(df.columns, names=["Price", "Ticker"])
        return df.swaplevel(axis=1).sort_index(axis=1) if group_by == "ticker" else df

    class Ticker:
        def __init__(self, t, *a, **k):
            self.t = t

        def history(self, *a, **k):
            d = FakeYahoo.download(self.t, **k)
            h = pd.DataFrame({f: d[f][self.t] for f in ("Open", "High", "Low", "Close", "Volume")})
            if h.index.tz is None:
                h.index = h.index.tz_localize("America/New_York")
            return h

        @property
        def options(self):
            return ("2026-12-18",)

        def option_chain(self, date=None):
            mk = lambda k: pd.DataFrame([{"contractSymbol": f"Y{k}{K}", "strike": K, "lastPrice": mid(k, K), "bid": round(mid(k, K) * 0.96, 2),
                                          "ask": round(mid(k, K) * 1.04, 2), "volume": 30, "openInterest": OI_YAHOO[k][K],
                                          "impliedVolatility": 0.60} for K in STRIKES])
            return Y.Chain(mk("call"), mk("put"), {"regularMarketPrice": P("CCJ", Clock.now)})

        @property
        def fast_info(self):
            return {"last_price": P(self.t, Clock.now) if self.t in BASE else VIX_NOW}


Y._yf = FakeYahoo
STRIKES = [80.0, 82.5, 85.0, 87.5, 90.0, 92.5, 95.0, 97.5, 100.0]
mid = lambda k, K: round(max(0.15, (90 - K if k == "put" else K - 90) * -1 + 3.0) if abs(K - 90) < 6 else 0.4, 2)
OI_YAHOO = {"call": dict(zip(STRIKES, [120, 80, 300, 260, 900, 700, 2400, 600, 1500])),
            "put": dict(zip(STRIKES, [1800, 400, 2100, 500, 950, 300, 150, 90, 60]))}
# the official counts are another day's: every strike moved 6 to 12%, the big strikes are still the big strikes
OI_OFFICIAL = {k: {K: int(v * (1.06 + 0.06 * (i % 2))) for i, (K, v) in enumerate(d.items())} for k, d in OI_YAHOO.items()}
IV_OFFICIAL = True

# ------------------------------------------------------------------ 1. each kind answers for itself
at("2026-12-08", 12, 11, 30)
ok(Y.mode() == "compare" and Y.mode("daily_bars") == "compare" and Y.mode("earnings_dates") == "compare", "nothing has moved: everything is compared, Yahoo answers")
ok(Y._kind("CCJ") == "daily_bars" and Y._kind("CCJ", False) == "intraday_bars" and Y._kind("BTC-USD") == "crypto_bars"
   and Y._kind("^VIX") == "vix_bars" and Y._kind("^VIX", False) is None and Y._kind("CCO.TO") is None and Y._kind("NG=F") is None,
   "a symbol's kind: stocks, crypto, the VIX (daily only); foreign listings and futures have no official source")
ok(Y._too_old({"start": "2006-01-01"}) and not Y._too_old({"start": "2016-01-04"}) and not Y._too_old({"period": "2y"}) and Y._too_old({"period": "max"}),
   "a call for days before 2016 is one Alpaca can't answer")

# ------------------------------------------------------------------ 2. what the official side returns
calls.clear()
o = Y._official_download(["CCJ", "LEU"], period="1d", interval="5m")
c = o["Close"]["CCJ"].dropna()
sip_end = Clock.now - dt.timedelta(minutes=16)
ok(any("feed=sip" in u for u in calls) and any("feed=iex" in u for u in calls), "intraday bars up to now: the full-market feed, then IEX for the newest minutes")
ok(c.index[0].time() == dt.time(9, 30) and c.index[-1].time() == dt.time(12, 10), f"from the open to the bar in progress ({c.index[0].time()} to {c.index[-1].time()})")
cut_bar = [t for t in c.index if t <= sip_end < t + pd.Timedelta(minutes=5)][0]
ok(abs(c[cut_bar] - P("CCJ", (cut_bar + pd.Timedelta(minutes=5)).to_pydatetime())) < 1e-9,
   f"the full-market bar cut short at the 16-minute edge ({cut_bar.time()}) is not used: that bar's real close comes from IEX")
ok(abs(c.iloc[-1] - P("CCJ", Clock.now)) < 1e-9, "the newest bar's close is the price now")
v = o["Volume"]["CCJ"].dropna()
ok(abs(v.iloc[-1] - 10000.0) < 1e-6 and abs(v.iloc[0] - 10000.0) < 1e-6, "the newest bars' volume is scaled from IEX's share to the full market's (an estimate until the real bars come)")
before = Y._bars(["CCJ"], Clock.now - dt.timedelta(hours=6), sip_end, "15m", True, True)["CCJ"]
ok(before.index[-1] <= pd.Timestamp(sip_end) and not any("feed=iex" in u for u in calls[-1:]), "a caller that asks for bars up to its own end (signals.py) gets what it got before: no tail")

h = Y._official_download("CCJ", period="5d", interval="1h")["Close"]["CCJ"].dropna()
ok({t.time() for t in h.index} <= {dt.time(9 + i, 30) for i in range(7)} and h.index[0].time() == dt.time(9, 30),
   "hourly bars start on the half hour like Yahoo's (9:30, 10:30 ... 15:30), built from 30-minute bars")
yh = FakeYahoo.download("CCJ", period="5d", interval="1h")["Close"]["CCJ"]
both = h.index.intersection(yh.index)
ok(len(both) >= len(yh) - 1 and abs(h[both[-3]] - yh[both[-3]]) < 1e-9, f"so they line up with Yahoo's ({len(both)} of {len(yh)} bars in common; it was 0 of 142)")

d = Y._official_download(["CCJ", "SPY"], period="1mo")
today = pd.Timestamp("2026-12-08")
ok(d.index[-1] == today and abs(d["Close"]["CCJ"][today] - P("CCJ", Clock.now)) < 1e-9,
   "a daily frame's row for today is rebuilt from today's bars: its close is the price now, not the delayed feed's 16-minute-old one")
ok(abs(d["Close"]["CCJ"].iloc[-2] - close_of("CCJ", dt.date(2026, 12, 7))) < 1e-9 and d["Volume"]["CCJ"][today] > 100000, "yesterday's row is the day's own bar; today's volume is the day so far")
at("2026-12-08", 9, 10)
d0 = Y._official_download(["CCJ"], period="1mo")
ok(d0.index[-1] == pd.Timestamp("2026-12-07"), "before 9:30 there is no row for today, like Yahoo's")
at("2026-12-08", 9, 38)
d1 = Y._official_download(["CCJ"], period="1mo")
ok(d1.index[-1] == today and abs(d1["Close"]["CCJ"][today] - P("CCJ", Clock.now)) < 1e-9, "in the first 16 minutes of the session there are no full-market bars yet: today's row is IEX's alone")

at("2026-12-08", 12, 11, 30)
cr = Y._official_download(["BTC-USD"], period="10d")["Close"]["BTC-USD"].dropna()
yc = FakeYahoo.download(["BTC-USD"], period="10d")["Close"]["BTC-USD"]
k_ = cr.index.intersection(yc.index)[-4]
ok(abs(cr[k_] / yc[k_] - 1) < 0.001 and cr.index[-1] == pd.Timestamp(Clock.now.date()), "crypto days are UTC days like Yahoo's, up to now (no 16-minute wait for crypto)")

# Alpaca refuses the real-time bars (it never has; this code was written without being able to ask it): the bars still
# come, 16 minutes old, the error is counted, and IEX isn't asked again for six hours, because a refused request puts
# the whole Alpaca data host on cooldown for every other job (ratekeeper).
_ok_alpaca = Y._alpaca
refused = []
def _no_iex(url):
    if "feed=iex" in url and "/stocks/bars" in url:
        refused.append(url)
        raise RuntimeError("HTTP 403")
    return _ok_alpaca(url)
Y._alpaca = _no_iex; Y._CACHE.clear(); notes.clear(); calls.clear()
o403 = Y._official_download(["CCJ"], period="1d", interval="5m")["Close"]["CCJ"].dropna()
o403b = Y._official_download(["CCJ"], period="1d", interval="5m")["Close"]["CCJ"].dropna()
ok(o403.index[-1].time() == dt.time(11, 50) and any("real-time bars failed" in n[2] for n in said("intraday_bars")) and len(said("intraday_bars")) == 1
   and len(refused) == 1 and len(o403b) == len(o403),
   "if Alpaca refuses the real-time bars: the 16-minute-old ones still come, the error is counted once, and IEX isn't asked again for six hours")
Y._alpaca = _ok_alpaca; Y._CACHE.clear(); notes.clear(); calls.clear()

# ------------------------------------------------------------------ 3. the VIX: Cboe's history, today's from Yahoo
notes.clear(); ycalls.clear()
vx = Y._official_download("^VIX", period="5d")["Close"]["^VIX"].dropna()
ok(vx.index[-1] == today and vx.iloc[-1] == VIX_NOW, f"the VIX frame ends with today's {VIX_NOW}, not Cboe's last day ({VIX_FILE_LAST}): the panic-day rule reads `.iloc[-1]`")
ok(vx[pd.Timestamp("2026-12-04")] == VIX(pd.Timestamp("2026-12-04")) and pd.Timestamp("2026-12-07") in vx.index, "the history is Cboe's; the days its file doesn't have yet (Monday, today) are Yahoo's")
ok(any("VIX's newest day" in n[2] for n in said("still_yahoo")) and ycalls and ycalls[0][0] == ("^VIX",), "and that is counted as still on Yahoo")
VIX_FILE_LAST = "2026-12-08"; notes.clear(); ycalls.clear()
vx2 = Y._official_download("^VIX", period="5d")["Close"]["^VIX"].dropna()
ok(not ycalls and vx2.index[-1] == today, "once Cboe's file has the day, Yahoo isn't asked")
VIX_FILE_LAST = "2026-12-04"

# ------------------------------------------------------------------ 4. the comparisons judge each side on what it can have
notes.clear()
y5 = FakeYahoo.download(["CCJ", "LEU", "CCO.TO"], period="1d", interval="5m")
n_yahoo = len(y5["Close"]["CCJ"].dropna())
Y._cmp_frames("intraday_bars", y5, ["CCJ", "LEU", "CCO.TO"], {"period": "1d", "interval": "5m"})
ok(n_yahoo == 33 and [n[1] for n in said("intraday_bars")] == [True, True],
   f"12:11 PM, {n_yahoo} Yahoo bars: the bars that ended 16+ minutes ago agree bar for bar (the old test failed here: 'official has 28 of 32 bars')")
ok(len(said("last_price")) == 2 and all(n[1] for n in said("last_price")), "the newest price is compared too, so last_price finally has comparisons: " + said("last_price")[0][2])
ok(len(said("fresh_price")) == 2 and all(n[1] for n in said("fresh_price")), "and how far behind Yahoo's newest bar it is: " + said("fresh_price")[0][2])
ok(any("CCO.TO" in n[2] for n in said("still_yahoo")), "a Toronto listing has no official source: counted as still on Yahoo")
ok(not any("$" in n[2] or " vs " in n[2] for n in notes) and not any(str(round(P("CCJ", Clock.now), 2)) in n[2] for n in notes), "no price is written into the log (it is public)")

notes.clear(); IEX_QUIET["THIN"] = dt.time(11, 30)
yt = FakeYahoo.download(["THIN"], period="1d", interval="5m")
Y._cmp_frames("intraday_bars", yt, ["THIN"], {"period": "1d", "interval": "5m"})
ok(said("intraday_bars")[0][1] and said("last_price")[0][1] and not said("fresh_price")[0][1],
   "a stock IEX hasn't traded for 40 minutes: its bars agree and its price is right for its bar, but it is not fresh: " + said("fresh_price")[0][2])
IEX_QUIET.clear()

notes.clear()
yh = FakeYahoo.download(["CCJ"], period="1mo", interval="1h")
Y._cmp_frames("intraday_bars", yh, ["CCJ"], {"period": "1mo", "interval": "1h"})
ok(said("intraday_bars") and said("intraday_bars")[0][1], "a month of hourly bars agrees: " + said("intraday_bars")[0][2])

notes.clear()
yd = FakeYahoo.download(["CCJ", "SPY", "BTC-USD", "^VIX"], period="1mo")
Y._cmp_frames("daily_bars", yd, ["CCJ", "SPY", "BTC-USD", "^VIX"], {"period": "1mo"})
ok([n[1] for n in said("daily_bars")] == [True, True] and "whole day" in said("daily_bars")[0][2], "daily bars: whole days only (today's is still moving): " + said("daily_bars")[0][2])
ok(len(said("last_price")) == 2 and all(n[1] for n in said("last_price")) and "today's price" in said("last_price")[0][2], "today's moving price is judged as a latest price: " + said("last_price")[0][2])
ok(said("crypto_bars") and said("crypto_bars")[0][1], "Bitcoin under its own kind, another venue's prices allowed for: " + said("crypto_bars")[0][2])
ok(said("vix_bars") and said("vix_bars")[0][1], "the VIX's history under its own kind, Cboe's days only: " + said("vix_bars")[0][2])
ok(said("highs_lows"), "highs and lows are recorded (not judged)")

notes.clear(); SIP_WRONG["CCJ"] = {"2026-11-24": 1.006}  # one odd closing print in a month
Y._cmp_frames("daily_bars", FakeYahoo.download(["CCJ"], period="1mo"), ["CCJ"], {"period": "1mo"})
ok(said("daily_bars")[0][1], "one odd closing print in a month is not an error (a 20-day window used to fail on it): " + said("daily_bars")[0][2])
notes.clear(); SIP_WRONG["CCJ"] = {"2026-11-24": 0.5}     # a split one side missed
Y._cmp_frames("daily_bars", FakeYahoo.download(["CCJ"], period="1mo"), ["CCJ"], {"period": "1mo"})
ok(not said("daily_bars")[0][1], "a move that is 3 points or more off is (a split one side missed): " + said("daily_bars")[0][2])
notes.clear(); SIP_WRONG["CCJ"] = {"2026-11-12": 1.006, "2026-11-19": 0.994, "2026-11-24": 1.006}
Y._cmp_frames("daily_bars", FakeYahoo.download(["CCJ"], period="1mo"), ["CCJ"], {"period": "1mo"})
ok(not said("daily_bars")[0][1], "and three odd closes in a month are too many: " + said("daily_bars")[0][2])
SIP_WRONG.clear()

notes.clear()
Y._cmp_frames("daily_bars", FakeYahoo.download(["CCJ"], start="2006-01-01"), ["CCJ"], {"start": "2006-01-01"})
ok(not said("daily_bars") and said("long_history") and any("before 2016" in n[2] for n in said("still_yahoo")), "a call for history from 2006 is recorded apart (long_history) and counted as still on Yahoo")

at("2026-12-08", 18, 30)
notes.clear()
ya = FakeYahoo.download(["CCJ"], period="1d", interval="5m", prepost=True)
Y._cmp_frames("intraday_bars", ya, ["CCJ"], {"period": "1d", "interval": "5m", "prepost": True})
ok(said("late_hours") and not said("fresh_price") and said("intraday_bars")[0][1],
   "6:30 PM: IEX is closed, so official extended-hours prices are 16 minutes old; recorded, not judged: " + said("late_hours")[0][2])

# ------------------------------------------------------------------ 5. option chains: what the bot reads from them
at("2026-12-08", 12, 11, 30)
notes.clear()
tk = Y.Ticker("CCJ")
tk._cmp_chain("2026-12-18", FakeYahoo.Ticker("CCJ").option_chain("2026-12-18"))
ok(len(said("options")) == 2 and all(n[1] for n in said("options")), "every strike's open interest is 6-12% off (another day's counts), the walls and the prices agree: the chain agrees")
ok("within 5%: 0%" in said("options")[0][2] and "as of 2026-12-07" in said("options")[0][2], "strike by strike is still reported, with the official counts' date: " + said("options")[0][2])
ok(not any(str(v) in n[2] for n in said("options") for v in list(OI_OFFICIAL["call"].values()) + list(OI_OFFICIAL["put"].values()) if v > 999), "no open-interest count in the log")
keep = dict(OI_OFFICIAL["call"])
OI_OFFICIAL["call"][95.0], OI_OFFICIAL["call"][82.5] = 90, 4000  # the call wall somewhere else
Y._CACHE.clear(); notes.clear()
tk._cmp_chain("2026-12-18", FakeYahoo.Ticker("CCJ").option_chain("2026-12-18"))
ok([n[1] for n in said("options")] == [False, True] and "DIFFER" in said("options")[0][2], "a call wall at another strike fails the calls: " + said("options")[0][2][:90])
OI_OFFICIAL["call"] = keep
IV_OFFICIAL = False; Y._CACHE.clear(); notes.clear()
tk._cmp_chain("2026-12-18", FakeYahoo.Ticker("CCJ").option_chain("2026-12-18"))
ok(not any(n[1] for n in said("options")) and "present 0%" in said("options")[0][2], "no implied volatility on the official side fails it (the bot drops strikes without one)")
IV_OFFICIAL = True; Y._CACHE.clear()

# ------------------------------------------------------------------ 6. the day's verdict, group by group, and the moves
import shutil
log0 = {"days": {}, "verdicts": {d_: {"clean": False, "why": ["intraday_bars: only 909/1162 agreed", "last_price: too few comparisons (0)", "options: only 16/48 agreed"]}
                                 for d_ in ("2026-12-03", "2026-12-04", "2026-12-07")}, "clean_streak": 0}
Y._AGG.clear()


def day(dayname, kinds):
    log = json.load(open(Y.LOG)) if os.path.exists(Y.LOG) else json.loads(json.dumps(log0))
    log.setdefault("days", {})[dayname] = {k: {"n": n, "ok": g, "errors": e, "examples": []} for k, (g, n, e) in kinds.items()}
    json.dump(log, open(Y.LOG, "w"))
    return Y.close_day(dayname)


good = {"daily_bars": (780, 790, 0), "intraday_bars": (1300, 1320, 0), "last_price": (900, 910, 0), "fresh_price": (560, 600, 0),
        "options": (46, 48, 0), "crypto_bars": (4, 4, 0), "vix_bars": (3, 3, 0), "still_yahoo": (70, 70, 0), "earnings_dates": (9, 9, 0)}
json.dump(log0, open(Y.LOG, "w"))
v = day("2026-12-08", {**good, "options": (30, 48, 0)})
ok(v["groups"]["prices"]["clean"] and not v["groups"]["options"]["clean"] and v["streaks"] == {"prices": 1, "options": 0, "crypto": 1, "vix": 1},
   "Dec 8: prices clean (day 1), option chains not; each group has its own count, and the days before the fair comparisons don't count")
ok(not v["clean"] and v["streak"] == 0 and v["side"]["earnings_dates"] == [9, 9], "the side sources are recorded beside them (they never move by themselves)")
line = Y.day_line(v)
ok("Stock and ETF prices: clean, day 1 of 5" in line and "option chains: not clean (options: only 30/48 agreed)" in line, "the feed's line: " + line)
v = day("2026-12-09", {**good, "fresh_price": (500, 600, 0)})
ok(not v["groups"]["prices"]["clean"] and v["streaks"]["prices"] == 0 and v["streaks"]["options"] == 1 and "fresh_price: only 500/600 agreed" in v["why"],
   "Dec 9: the newest price was stale on 17% of looks (the bar is 90% fresh): prices start over, options count 1")
for d_ in ("2026-12-10", "2026-12-11"):
    v = day(d_, good)
    ok(Y.due() == [], f"{d_}: {v['streaks']}: nothing has five clean days yet")
v = day("2026-12-14", good)
ok(v["streaks"] == {"prices": 3, "options": 4, "crypto": 5, "vix": 5} and Y.due() == ["crypto", "vix"],
   f"Mon Dec 14: the first day anything can move (five trading days from Dec 8): crypto and the VIX's history are due: {v['streaks']}")
for g in Y.due():
    Y.move(g, "5 clean trading days in a row through 2026-12-14")
ok(Y.mode("crypto_bars") == "official" and Y.mode("vix_bars") == "official" and Y.mode("options") == "compare" and Y.due() == [], "they move; the others keep counting")
v = day("2026-12-15", good)
ok(v["streaks"]["options"] == 5 and v["streaks"]["prices"] == 4 and Y.due() == ["options"], f"Dec 15: option chains are due; prices are at 4: {v['streaks']}")
Y.move("options", "5 clean trading days in a row through 2026-12-15")
ok(Y.mode("options") == "official" and Y.mode("crypto_bars") == "official" and Y.mode("vix_bars") == "official" and Y.mode("daily_bars") == "compare"
   and Y.mode("earnings_dates") == "compare" and Y.mode() == "compare" and Y.due() == [],
   "they move; prices, and every side source, stay on Yahoo with their own counts")
v = day("2026-12-16", {**good, "options": (0, 0, 0)})
ok(v["streaks"]["prices"] == 5 and v["groups"]["options"]["clean"] and Y.due() == ["prices"] and "option chains: moved" in Y.day_line(v),
   "Dec 16: prices reach five and are due; a moved group isn't compared any more and stays clean without comparisons")
Y.move("prices", "5 clean trading days in a row through 2026-12-16")
moved = json.load(open(Y.OVERRIDE))["moved"]
ok(set(moved) == {"prices", "options", "crypto", "vix"} and moved["prices"]["why"].endswith("2026-12-16"), "memory/data_source.json keeps what moved, when and why")

# ------------------------------------------------------------------ 7. after the moves: who answers what
at("2026-12-17", 12, 11, 30)
VIX_FILE_LAST = "2026-12-16"; notes.clear(); ycalls.clear(); calls.clear()
r = Y.download(["CCJ", "CCO.TO", "SPY"], period="1mo", auto_adjust=True, progress=False)
ok(list(r["Close"].columns) == ["CCJ", "CCO.TO", "SPY"] and [c_[0] for c_ in ycalls] == [("CCO.TO",)] and any("stocks/bars" in u for u in calls),
   "one call, two sources: CCJ and SPY from Alpaca, the Toronto listing from Yahoo, in the caller's order")
ok(abs(r["Close"]["CCJ"].iloc[-1] - P("CCJ", Clock.now)) < 1e-9 and r["Close"]["CCO.TO"].notna().sum() > 15, "and both are filled")
YAHOO_ONLY["GONE"] = 30.0  # a delisted name some list still carries: Yahoo has rows, Alpaca none
ycalls.clear(); notes.clear()
rg = Y.download(["CCJ", "GONE"], period="1mo", progress=False)
ok(rg["Close"]["GONE"].notna().sum() > 15 and [c_[0] for c_ in ycalls] == [("GONE",)] and any("not on Alpaca" in n[2] for n in said("still_yahoo")),
   "a symbol Alpaca doesn't have keeps coming from Yahoo, counted, instead of leaving a hole in the frame")
ycalls.clear(); calls.clear()
Y.download(["GONE"], period="1mo", progress=False)
ok(not calls and ycalls, "and Alpaca isn't asked for it again today")
rt = Y.download(["CCJ", "LEU"], period="5d", interval="1h", group_by="ticker", progress=False)
ok(rt["CCJ"]["Close"].notna().sum() > 5 and rt.columns.names[0] == "Ticker", "a caller that groups by ticker (shadow.py) gets its shape")
ycalls.clear(); notes.clear()
vix = float(Y.download("^VIX", period="5d", auto_adjust=True, progress=False)["Close"].dropna().iloc[-1].squeeze())  # run.py's panic-day line
ok(vix == VIX_NOW and ycalls and any("VIX's newest day" in n[2] for n in said("still_yahoo")), f"the panic-day rule's VIX read still gets today's VIX ({vix}), from Yahoo, counted")
ycalls.clear(); notes.clear()
old = Y.download(["CCJ", "SPY"], start="2006-01-01", auto_adjust=True, progress=False)
ok([c_[0] for c_ in ycalls] == [("CCJ", "SPY")] and any("before 2016" in n[2] for n in said("still_yahoo")), "history from 2006 stays on Yahoo whole (Alpaca's starts in 2016), counted")
ycalls.clear()
hist = Y.Ticker("CCJ").history(period="1d", interval="5m")
ok(not ycalls and abs(float(hist.Close.iloc[-1]) - P("CCJ", Clock.now)) < 1e-9 and "Dividends" in hist.columns, "Ticker.history (the option recorder's spot price) is official and current")
ch = Y.Ticker("CCJ").option_chain("2026-12-18")
ok(len(ch.calls) == len(STRIKES) and ch.underlying["openInterestDate"] == "2026-12-07" and Y.Ticker("CCJ").options == ("2026-12-18",), "option chains and expiries are official")
IEX_AGE["THIN"] = 40 * 60
fi = Y.Ticker("THIN").fast_info
ok(abs(fi["last_price"] - P("THIN", Clock.now - dt.timedelta(minutes=16))) < 1e-9, "the last price of a stock IEX hasn't traded for 40 minutes is the full-market one from 16 minutes ago (the newest we may have)")
ok(abs(Y.Ticker("CCJ").fast_info["last_price"] - P("CCJ", Clock.now)) < 1e-9 and Y.Ticker("^VIX").fast_info["last_price"] == VIX_NOW, "CCJ's is IEX's, now; the VIX's last price stays Yahoo's")
notes.clear(); ycalls.clear()
real = Y._official_download
Y._official_download = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("alpaca down"))
r2 = Y.download(["CCJ"], period="1mo", progress=False)
Y._official_download = real
ok(not r2.empty and ycalls and said("daily_bars") and not said("daily_bars")[0][1] and "used Yahoo" in said("daily_bars")[0][2], "Alpaca down after the move: Yahoo answers that call and the error is counted")
v = day("2026-12-17", {"daily_bars": (0, 1, 1)})
ok(not v["groups"]["prices"]["clean"] and "Yahoo answered those calls" in Y.day_line(v), "and the day's line says so: " + Y.day_line(v)[:150])
json.dump({"data_source": "yahoo"}, open(os.path.join(tmp, "config.json"), "w")); Y._MODE["at"] = 0
ycalls.clear(); calls.clear()
Y.download(["CCJ"], period="1mo", progress=False)
ok(Y.mode("daily_bars") == "yahoo" and ycalls and not calls, "the way back: data_source 'yahoo' in config puts everything on Yahoo again, whatever has moved")
json.dump({"data_source": "compare"}, open(os.path.join(tmp, "config.json"), "w")); Y._MODE["at"] = 0

# ------------------------------------------------------------------ 8. the callers
src = open("run.py").read()
blk = src[src.index("    try:  # off Yahoo (yfshim.py)"):src.index('    if time.time() - st.get("keyed_at", 0) >= 3600:')]
ok("yfshim.switch(" not in src and "yfshim.due()" in blk and "yfshim.move(" in blk and "day_line" in blk, "run.py moves each group that is due at 8 PM and no longer switches everything at once")
for f, kinds in (("market.py", ["earnings_dates"]), ("people.py", ["analyst_actions", "holders", "insider_trades"]), ("signals.py", ["nowcast_asia"]), ("price_events.py", ["macro_events"])):
    s = open(f).read()
    ok(all(f'mode("{k}")' in s for k in kinds) and ".mode() ==" not in s, f"{f} asks for its own kind ({', '.join(kinds)}): the core calls moving no longer flips it")
ok(Y.FAIR_SINCE == "2026-12-08" and set(Y.GROUPS) == {"prices", "options", "crypto", "vix"}, "the count starts Dec 8; four groups move by themselves")
shutil.rmtree(tmp, ignore_errors=True)
print("T85 OK")
