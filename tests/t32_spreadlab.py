"""Real spreads (spreadlab.py): minute measures per stock-day from 1-minute files, Abdi-Ranaldo estimate, resumable
quote sample with a deadline, summary per stock and year."""
import os, sys, json, gzip, tempfile, time, datetime as dt, types
sys.path.insert(0, os.getcwd())
import pandas as pd, numpy as np
import spreadlab as S, bigdata
big = tempfile.mkdtemp(); bigdata.BIG = big
S.OUT = os.path.join(tempfile.mkdtemp(), "labs")
rng = np.random.default_rng(0)
def write_day(day, tickers=("CCJ", "UEC", "AAPL")):
    rows = []
    for t in tickers:
        p = 50.0
        for m in range(4 * 60, 20 * 60):
            hh, mm = divmod(m, 60)
            p *= 1 + rng.normal(0, 0.0008)
            half = p * 0.0005  # a 0.1% spread: prints bounce between bid and ask
            c = p + (half if rng.random() < 0.5 else -half)
            rows.append((t, f"{day} {hh:02d}:{mm:02d}", p, p + half, p - half, c, 100.0, p, 3))
    df = pd.DataFrame(rows, columns=["t", "ts", "open", "high", "low", "close", "volume", "vwap", "trades"])
    os.makedirs(os.path.join(big, "candles1", day[:4]), exist_ok=True)
    df.to_csv(os.path.join(big, "candles1", day[:4], f"{day}.csv.gz"), index=False)
for d in ("2016-01-04", "2016-01-05", "2017-03-01", f"{dt.date.today().year}-01-05"):
    write_day(d)
rows = S.day_measures(os.path.join(big, "candles1", "2016", "2016-01-04.csv.gz"))
r = {x["t"]: x for x in rows}
assert set(r) == {"CCJ", "UEC"}, "only lab tickers"
assert r["CCJ"]["date"] == "2016-01-04" and r["CCJ"]["vo"] and r["CCJ"]["vc"] and r["CCJ"]["cx"]
assert 0.0002 < r["CCJ"]["ar_open"] < 0.003, r["CCJ"]["ar_open"]  # recovers a ~0.1% spread from bounce
n = S.minutes()
assert n == 8 and sorted(os.listdir(S.OUT)) == ["minute_exec_2016.csv.gz", "minute_exec_2017.csv.gz", f"minute_exec_{dt.date.today().year}.csv.gz"]
# past years are not redone; the current year only adds new days
write_day("2016-01-06"); write_day(f"{dt.date.today().year}-01-06")
assert S.minutes() == 2
# the quote sample: resumable, stops at the deadline
calls = []
class FakeCl:
    def get_stock_trades(self, req):
        calls.append(req)
        st = req.kw["start"]
        if st.hour == 16:
            return types.SimpleNamespace(df=pd.DataFrame({"price": [50.2, 50.0, 50.05], "conditions": [["@"], ["6"], ["M"]]}))
        return types.SimpleNamespace(df=pd.DataFrame({"price": [50.6, 50.5], "conditions": [["O", "@"], ["Q"]]}))
    def get_stock_quotes(self, req):
        calls.append(req)
        if req.kw["symbol_or_symbols"] == "UEC":
            return types.SimpleNamespace(df=pd.DataFrame())
        return types.SimpleNamespace(df=pd.DataFrame({"bid_price": [49.95, 49.9, 0], "ask_price": [50.05, 50.1, 50.0]}))
class Req:
    def __init__(self, **kw): self.kw = kw
sys.modules["alpaca.data.requests"] = types.SimpleNamespace(StockQuotesRequest=Req, StockTradesRequest=Req)
sys.modules["alpaca.data.enums"] = types.SimpleNamespace(DataFeed=types.SimpleNamespace(SIP="sip"))
sys.modules.setdefault("alpaca", types.ModuleType("alpaca")); sys.modules.setdefault("alpaca.data", types.ModuleType("alpaca.data"))
import intraday; intraday._client = lambda: FakeCl()
S.PACE = 0; S.EVERY = 1; S.LAB = ["CCJ", "UEC"]
assert S.quote_sample(time.time() - 1) == 0, "past the deadline: nothing"
got = S.quote_sample(time.time() + 60)
p = S._load_prog()
assert got == 10 and p["quotes_complete"], (got, p["quotes"])
assert p["quotes"]["CCJ|2016-01-04"] == [0.003, 0.003, 50.025, 50.55, "2016-01-05"], p["quotes"]["CCJ|2016-01-04"]  # official close M, official open Q
assert p["quotes"]["UEC|2016-01-04"][:2] == [None, None]
assert S.quote_sample(time.time() + 60) == 0, "resumable: nothing left"
s = S.summary()
assert s["sample"]["CCJ"]["2016"] == {"open": 0.003, "close": 0.003, "n": 3} and "UEC" not in s["sample"], s["sample"]
assert s["auction_nights"]["CCJ"][0] == ["2016-01-04", "2016-01-05", 50.025, 50.55] and len(s["auction_nights"]["CCJ"]) == 5
assert s["ar"]["CCJ"]["2016"]["days"] == 2 and 0.0008 < s["ar"]["CCJ"]["2016"]["open"] < 0.0012 and s["quotes_complete"]
assert S.complete()
print("t32 spreadlab: all passed")
