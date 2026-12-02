"""Official daily prices (Faudel, Nov 30: no yfinance in new work): monthly files, adjusted ret/ron from Alpaca's
adjusted bars, raw prices kept, resumable backfill, added tickers, evening top-up keeps rows it didn't refetch, load()."""
import os, sys, json, shutil, tempfile, datetime as dt
sys.path.insert(0, os.getcwd())
import pandas as pd, numpy as np
import officialdaily as O

tmp = tempfile.mkdtemp()
O.OUT = os.path.join(tmp, "data", "daily"); O.PROG = os.path.join(O.OUT, "_progress.json")
O.UNIVERSE = os.path.join(tmp, "universe.json")
json.dump({"tickers": ["AAA", "BBB"]}, open(O.UNIVERSE, "w"))
O.START = dt.date(2025, 12, 1)
O.PACE = 0
TODAY = dt.date(2026, 2, 10)

class D(dt.date):
    @classmethod
    def today(cls):
        return TODAY
O.dt = type("dtmod", (), {"date": D, "datetime": dt.datetime, "time": dt.time, "timedelta": dt.timedelta, "timezone": dt.timezone})
days = [d for d in pd.bdate_range("2025-11-20", "2026-02-10")]
# AAA: price 100 rising 1/day; a 2-for-1 split on 2026-01-05 (raw halves; adjusted is continuous); a $1 dividend ex 2026-01-20
def series(sym):
    raw, adj = {}, {}
    for i, d in enumerate(days):
        p = 100 + i
        rc = p / 2 if d >= pd.Timestamp("2026-01-05") else p
        ac = p / 2  # split-adjusted history
        if d < pd.Timestamp("2026-01-20"):
            ac = ac * (1 - 1 / (p / 2 + 1))  # dividend-adjusted before the ex-day (scaled like Alpaca's 'all')
        raw[d.date()] = (rc - 0.5, rc + 1, rc - 1, rc, 1000 + i)
        adj[d.date()] = (ac * (rc - 0.5) / rc, ac, )
    return raw, adj
calls = []
def fake_bars(cl, syms, start, end, adjusted):
    calls.append((tuple(syms), start.date(), end.date(), adjusted))
    out = {}
    for s in syms:
        raw, adj = series(s)
        rows = []
        for d, (o, h, l, c, v) in raw.items():
            if start.date() <= d <= end.date():
                if adjusted:
                    ao, ac = adj[d]
                    rows.append((d, ao, ac, ac, ac, v))
                else:
                    rows.append((d, o, h, l, c, v))
        if s == "BBB":  # BBB = AAA * 2 (different level, same returns)
            rows = [(d, o * 2, h * 2, l * 2, c * 2, v) for d, o, h, l, c, v in rows]
        f = pd.DataFrame(rows, columns=["date", "open", "high", "low", "close", "volume"]).set_index("date")
        out[s] = f
    return out
O._bars = fake_bars
O._client = lambda: None
O._MAC["s"] = {}  # no network in tests: macro series are tested below with fixed values

p = O.backfill()
assert p["_complete"] and p["tickers"] == ["AAA", "BBB"], p
files = sorted(os.listdir(O.OUT))
assert files == ["2025-12.csv.gz", "2026-01.csv.gz", "2026-02.csv.gz", "_progress.json"], files
jan = O._read(2026, 1)
a = jan[jan.t == "AAA"].set_index("date")
# raw close on the split day is halved, but ret is the true (adjusted) return, not -50%
assert abs(a.loc["2026-01-05", "close"] - a.loc["2026-01-02", "close"] / 2 * (1 + 1 / a.loc["2026-01-02", "close"])) < 1e-6 or a.loc["2026-01-05", "close"] < a.loc["2026-01-02", "close"]
assert -0.05 < a.loc["2026-01-05", "ret"] < 0.05, a.loc["2026-01-05", "ret"]
# first day of a month still has its ret (fetched with the days before)
assert not np.isnan(a.loc["2026-01-02", "ret"]), a.head()
b = jan[jan.t == "BBB"].set_index("date")
assert np.allclose(a["ret"].values, b["ret"].values, atol=1e-5)
# ron + day reconstruct ret
day = (1 + a["ret"]) / (1 + a["ron"]) - 1
assert np.allclose((1 + a["ron"]) * (1 + day) - 1, a["ret"])
# load(): wide closes and returns, date filter, 'day' field
w = O.load(["AAA", "BBB"], "2026-01-01", "2026-01-31", "ret")
assert list(w.columns) == ["AAA", "BBB"] and w.index.min() >= pd.Timestamp("2026-01-01") and w.index.max() <= pd.Timestamp("2026-01-31")
dd = O.load(["AAA"], "2026-01-01", "2026-01-31", "day")
assert len(dd) == len(w)
# resumable: a second backfill fetches nothing new
n = len(calls); O.backfill(); assert len(calls) == n, "complete backfill must not refetch"
# a researcher adds CCC: only CCC is fetched, other tickers' rows untouched
json.dump({"tickers": ["AAA", "BBB", "CCC"]}, open(O.UNIVERSE, "w"))
before = O._read(2026, 1)
O.backfill()
assert all(set(c[0]) == {"CCC"} for c in calls[n:]), calls[n:]
after = O._read(2026, 1)
assert set(after.t) == {"AAA", "BBB", "CCC"} and len(after[after.t == "AAA"]) == len(before[before.t == "AAA"])
# evening top-up (Feb 10): refetches Feb (and Jan, first week rule: day 10 > 7 so only Feb)
n2 = len(calls)
O.daily()
months = {c[1].month for c in calls[n2:]}
assert all(c[1] >= dt.date(2026, 1, 22) for c in calls[n2:]), calls[n2:]  # Feb with its 10-day lead-in
feb = O._read(2026, 2)
assert len(feb[feb.t == "AAA"]) == len([d for d in days if d >= pd.Timestamp("2026-02-01")])
assert json.load(open(O.PROG))["last_daily"] == "2026-02-10"
print("t28 officialdaily: all passed")

# ---------------------------------------------------------------- one bad symbol can't block a month
import importlib, types
O2 = importlib.reload(O)
O2.PACE = 0
class FakeReq:
    def __init__(self, **kw): self.kw = kw
fake_mods = {"alpaca.data.requests": types.SimpleNamespace(StockBarsRequest=FakeReq),
             "alpaca.data.timeframe": types.SimpleNamespace(TimeFrame=types.SimpleNamespace(Day="1Day")),
             "alpaca.data.enums": types.SimpleNamespace(Adjustment=types.SimpleNamespace(ALL="all", RAW="raw"),
                                                        DataFeed=types.SimpleNamespace(SIP="sip"))}
for k, v in fake_mods.items():
    sys.modules[k] = v
sys.modules.setdefault("alpaca", types.ModuleType("alpaca")); sys.modules.setdefault("alpaca.data", types.ModuleType("alpaca.data"))
O2.time.sleep = lambda s: None
class Cl:
    n = 0
    def get_stock_bars(self, req):
        Cl.n += 1
        syms = req.kw["symbol_or_symbols"]
        if "BAD" in syms:
            raise RuntimeError("422 invalid symbol BAD")
        idx = pd.MultiIndex.from_tuples([(s, pd.Timestamp("2026-01-05 05:00", tz="UTC")) for s in syms], names=["symbol", "timestamp"])
        return types.SimpleNamespace(df=pd.DataFrame({"open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0, "volume": 10.0}, index=idx))
got = O2._bars(Cl(), ["AAA", "BAD", "CCC", "DDD"], dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc), dt.datetime(2026, 1, 9, tzinfo=dt.timezone.utc), False)
assert sorted(got) == ["AAA", "CCC", "DDD"], got
print("t28 bad-symbol isolation: passed")

# ---------------------------------------------------------------- macro series ride along (VIX, yields, EIA)
import importlib
O3 = importlib.reload(O)
tmp3 = tempfile.mkdtemp()
O3.OUT = os.path.join(tmp3, "data", "daily"); O3.PROG = os.path.join(O3.OUT, "_progress.json")
O3.UNIVERSE = os.path.join(tmp3, "universe.json"); json.dump({"tickers": ["AAA"]}, open(O3.UNIVERSE, "w"))
O3.START = dt.date(2026, 1, 1); O3.PACE = 0
O3.dt = type("dtmod", (), {"date": D, "datetime": dt.datetime, "time": dt.time, "timedelta": dt.timedelta, "timezone": dt.timezone})
O3._bars = fake_bars; O3._client = lambda: None
idx = [d.date() for d in pd.bdate_range("2025-12-15", "2026-02-10")]
O3._MAC["s"] = {"^VIX": pd.Series([15 + i * 0.1 for i in range(len(idx))], index=idx),
                "DGS10": pd.Series([4.0] * len(idx), index=idx)}
O3.backfill()
jan = O3._read(2026, 1)
v = jan[jan.t == "^VIX"].set_index("date")
assert len(v) > 15 and abs(v["ret"].iloc[0] - (v["close"].iloc[0] / (v["close"].iloc[0] - 0.1) - 1)) < 1e-4, v.head()
y = jan[jan.t == "DGS10"]
assert len(y) and y["ret"].isna().all() and (y["close"] == 4.0).all()
vix = O3.load(["^VIX"], "2026-01-01", "2026-01-31", "close")
assert list(vix.columns) == ["^VIX"] and len(vix) == len(v)
# the top-up keeps them current and doesn't duplicate
O3.daily()
feb = O3._read(2026, 2)
assert feb.duplicated(["t", "date"]).sum() == 0 and (feb.t == "^VIX").sum() == len([d for d in idx if d >= dt.date(2026, 2, 1)])
print("t28 macro series: passed")

# ---------------------------------------------------------------- Treasury yields (the Treasury's own yearly files) and the one-time refill
import importlib, ratekeeper
O4 = importlib.reload(O)
tmp4 = tempfile.mkdtemp()
O4.OUT = os.path.join(tmp4, "data", "daily"); O4.PROG = os.path.join(O4.OUT, "_progress.json")
O4.UNIVERSE = os.path.join(tmp4, "universe.json"); json.dump({"tickers": ["AAA"]}, open(O4.UNIVERSE, "w"))
O4.START = dt.date(2026, 1, 1); O4.PACE = 0
O4.dt = type("dtmod", (), {"date": D, "datetime": dt.datetime, "time": dt.time, "timedelta": dt.timedelta, "timezone": dt.timezone})
O4._bars = fake_bars; O4._client = lambda: None
O4._MAC["s"] = {}  # first fill without any macro series (as on Nov 30 on the VM)
O4.backfill()
assert "DGS10" not in set(O4._read(2026, 1).t)
seen = []
def fake_fetch(url, headers=None, timeout=None, **k):
    seen.append(url)
    if "treasury.gov" in url:
        return (b'Date,"1 Mo","3 Mo","10 Yr"\n01/05/2026,4.1,4.05,4.21\n01/06/2026,4.1,4.04,4.19\n02/02/2026,4.0,3.98,4.3\n')
    raise RuntimeError("down")
ratekeeper.fetch = fake_fetch
O4._MAC.clear()
import keyed
keyed.series = lambda sid: None
ser = O4._macro_series()
assert set(ser) == {"DGS3MO", "DGS10"} and ser["DGS10"][dt.date(2026, 1, 6)] == 4.19, ser
assert any("daily-treasury-rates.csv/2026" in u for u in seen) and not any("fred" in u for u in seen)
n = O4.refill_macro()
jan = O4._read(2026, 1)
assert n == 6 and set(jan[jan.t == "DGS10"].date) == {"2026-01-05", "2026-01-06"} and len(jan[jan.t == "AAA"]) > 10, jan.t.value_counts()
assert O4.refill_macro() == 0, "once"
# the lock lives on the VM disk, not in data/
import bigdata
bigdata.BIG = tempfile.mkdtemp()
assert O4._lockpath().startswith(bigdata.BIG) and not O4._locked() and os.path.exists(O4._lockpath())
print("t28 Treasury yields + refill + lock: passed")
