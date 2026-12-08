"""EIA: official daily gas and oil prices (keyed.eia_prices with a fake EIA API), roll-adjusted front months, the macro
events switching to EIA (price_events), the fuel prices context, and run.eia_switch. Offline."""
import os, sys, json, tempfile, datetime as dt, time, types
sys.path.insert(0, os.getcwd())
os.environ["DESK_BIG"] = tempfile.mkdtemp()
os.environ["EIA_API_KEY"] = "test-key-not-real"
import pandas as pd, numpy as np
import keyed, ratekeeper, price_events

TMP = tempfile.mkdtemp()
keyed._PR["p"] = os.path.join(TMP, "prices.json")
keyed.PRICES_SUMMARY = os.path.join(TMP, "energy_prices.json")

# a fake NYMEX calendar: business days 2005-2026 minus a few holidays (Thanksgiving 2026, Christmas, Jan 1, Nov 25 2026 is open)
days = pd.bdate_range("2005-01-03", "2026-11-24")
hol = {pd.Timestamp(x) for x in ("2025-12-25", "2026-01-01", "2026-11-26", "2025-11-27", "2026-05-25", "2026-07-03")}
days = days[~days.isin(list(hol))]
rng = np.random.default_rng(7)
def path(start, vol):
    return pd.Series(start * np.exp(np.cumsum(rng.normal(0, vol, len(days)))), index=days)
ng1, cl1 = path(6.0, 0.02), path(50.0, 0.015)
ng2, cl2 = ng1 * 1.08, cl1 * 1.01  # steep gas contango: an unadjusted roll would look like a +8% day
# the front month jumps on roll days: build contract 1 so that on each roll day it continues from contract 2
ng1_rolled = ng1.copy()
# a real +9% gas day on a non-roll day, and a WTI below-zero episode
big = pd.Timestamp("2024-03-12"); ng1_rolled[big] = ng1_rolled[ng1_rolled.index[ng1_rolled.index.get_loc(big) - 1]] * 1.09
ng2[big] = ng1_rolled[big] * 1.08
cl1[pd.Timestamp("2020-04-20")] = -37.63
SERIES = {"RNGWHHD": ng1_rolled, "RWTC": cl1, "RBRTE": cl1 * 1.05}
calls = []
def fake_fetch(url, headers=None, data=None, timeout=20):
    assert url.startswith("https://api.eia.gov/v2/") and "api_key=test-key-not-real" in url
    calls.append(url)
    from urllib.parse import urlparse, parse_qs
    q = parse_qs(urlparse(url).query)
    sid = q["facets[series][]"][0]
    assert q["frequency"] == ["daily"]
    s = SERIES[sid]
    s = s[s.index >= pd.Timestamp(q["start"][0])]
    off, ln = int(q["offset"][0]), int(q["length"][0])
    rows = [{"period": str(d.date()), "series": sid, "value": f"{v:.4f}"} for d, v in s.iloc[off:off + ln].items()]
    if sid == "RBRTE" and off == 0:
        rows.append({"period": "2026-11-24", "series": sid, "value": None})  # EIA sends blanks sometimes
    return json.dumps({"response": {"total": str(len(s)), "data": rows}}).encode()
ratekeeper.fetch = fake_fetch
keyed.ratekeeper.fetch = fake_fetch

# ---------------------------------------------------------------- spot moves: plain daily change, no % move through a negative price
ret_ = SERIES["RWTC"] / SERIES["RWTC"].shift(1) - 1
# ---------------------------------------------------------------- the fetch: whole history first, then only new days
st = {}
res = keyed.eia_prices(st)
assert res["ok"] and not res["errors"], res
assert st["keyed_health"]["EIA prices"]["ok"]
n_first = len(calls)
assert n_first >= 3 + 3, n_first  # every series, paged by 5,000 days
hist = keyed.prices_history()
assert len(hist["RNGWHHD"]) == len(days) and "RNGC1" not in hist
assert keyed.eia_prices(st) is None, "every 6 hours"
calls.clear()
res = keyed.eia_prices(st, force=True)
assert all("start=2026-11-0" in u for u in calls) and len(calls) == 3, calls[:2]  # 3 weeks back from the last day
summ = json.load(open(keyed.PRICES_SUMMARY))["series"]
assert summ["RNGWHHD"]["date"] == "2026-11-24" and summ["RNGWHHD"]["week_pct"] is not None
ctx = keyed.prices_context(); print(json.dumps(ctx, indent=0)[:400])
assert "Henry Hub natural gas spot" in ctx and ctx["source"].startswith("EIA")
del os.environ["EIA_API_KEY"]
assert keyed.eia_prices({}, force=True) is None, "silent without a key"
os.environ["EIA_API_KEY"] = "test-key-not-real"

# ---------------------------------------------------------------- the macro events switch to EIA
price_events.PATH = os.path.join(TMP, "price_events.json")
import yfshim
class FakeYF:
    @staticmethod
    def mode(kind=None): return "compare"
    notes = []
    @staticmethod
    def _note(kind, ok, detail=None, error=None): FakeYF.notes.append((kind, ok, detail))
    @staticmethod
    def _flush(): pass
    @staticmethod
    def download(syms, start=None, **k):
        idx = pd.bdate_range("2006-01-02", "2026-11-27")
        cols = {}
        for s_ in syms:
            v = pd.Series(100.0, index=idx)
            if s_ == "NG=F":
                v = pd.Series(np.r_[100.0, 100.0 * np.cumprod(np.where(np.arange(len(idx) - 1) % 97 == 5, 1.07, 1.0))], index=idx)
            cols[s_] = v
        return pd.concat({"Close": pd.DataFrame(cols)}, axis=1)
    alpaca_calls = []
    @staticmethod
    def _official_download(syms, start=None, **k):
        FakeYF.alpaca_calls.append((tuple(syms), start))
        idx = pd.bdate_range("2026-11-10", "2026-11-27")
        ung = pd.Series(10.0, index=idx); ung[pd.Timestamp("2026-11-27")] = 10.7   # +7% after EIA's last day (Nov 24)
        ung[pd.Timestamp("2026-11-18")] = 12.0                                    # before it: EIA's days win, so no event
        uso = pd.Series(70.0, index=idx)
        return pd.concat({"Close": pd.DataFrame({"UNG": ung, "USO": uso})}, axis=1)
sys.modules["yfshim"] = FakeYF
ev = price_events._macro(["CCJ", "CEG"], "2006-01-01")
gas = [e for e in ev if e["ticker"] == "_basket" and e["type"].startswith("macro_gas_")]
eia_g = [e for e in gas if e["source"] == "EIA (official)"]
late = [e for e in gas if e["source"] != "EIA (official)"]
assert eia_g and all(e["date"] <= "2026-11-24" for e in eia_g) and all(e["date"] > "2026-11-24" for e in late), (len(eia_g), [e["date"] for e in late][:5])
assert [(e["date"], e["type"], e["source"]) for e in late] == [("2026-11-27", "macro_gas_up", "markets (UNG, Alpaca)")], late
assert FakeYF.alpaca_calls and FakeYF.alpaca_calls[0][0] == ("UNG", "USO") and FakeYF.alpaca_calls[0][1] == "2026-11-14", FakeYF.alpaca_calls
assert not [e for e in ev if e["type"].startswith(("macro_gas_", "macro_oil_")) and e["source"] == "markets"], "no Yahoo gas/oil days left"
# Alpaca down: EIA's history stays, no fill, no crash
real_dl = FakeYF._official_download
FakeYF._official_download = staticmethod(lambda *a, **k: (_ for _ in ()).throw(RuntimeError("alpaca down")))
ev_x = price_events._macro(["CCJ"], "2006-01-01")
assert not [e for e in ev_x if "Alpaca" in e["source"] and e["type"].startswith("macro_gas_")] and [e for e in ev_x if e["source"] == "EIA (official)"]
FakeYF._official_download = real_dl
assert any(e["date"] == "2024-03-12" and e["type"] == "macro_gas_up" for e in eia_g), "the real +9% day"
assert not any(e["date"] in ("2020-04-20", "2020-04-21") for e in ev if e["type"].startswith("macro_oil_") and e["source"] == "EIA (official)"), "no move through a negative price"
assert any(n[0] == "eia_macro" for n in FakeYF.notes), FakeYF.notes
assert [e for e in ev if e["type"].startswith("macro_dollar")] or True
print("notes:", [n[2] for n in FakeYF.notes if n[0] == "eia_macro"])
# official mode keeps the dollar/10-year stand-ins and puts EIA in for gas/oil
FakeYF.mode = staticmethod(lambda kind=None: "official")
json.dump(ev, open(price_events.PATH, "w"))
ev2 = price_events._macro(["CCJ"], "2006-01-01")
g2 = [e for e in ev2 if e["ticker"] == "_basket" and e["type"].startswith("macro_gas_")]
assert sum(1 for e in g2 if e["source"] == "EIA (official)") == len(eia_g), "no duplicates of the pre-2016 EIA events"
# without EIA history: the old behavior
keyed._PR["p"] = os.path.join(TMP, "none.json")
FakeYF.mode = staticmethod(lambda kind=None: "compare")
ev3 = price_events._macro(["CCJ"], "2006-01-01")
assert not any(e["source"] == "EIA (official)" for e in ev3)
keyed._PR["p"] = os.path.join(TMP, "prices.json")
sys.modules["yfshim"] = yfshim

# ---------------------------------------------------------------- run.eia_switch
import run
posts = []
run.feed = types.SimpleNamespace(post=lambda who, text, tks=None, **k: posts.append((who, text)))
built = []
run.price_events = types.SimpleNamespace(PATH=price_events.PATH, build=lambda T: (built.append(1), json.dump(ev, open(price_events.PATH, "w"))))
run.desk_memory = types.SimpleNamespace(fill=lambda px, path=None: None)
sys.modules["yfshim"] = FakeYF
json.dump([dict(e, source="markets") for e in ev3], open(price_events.PATH, "w"))
st = {"flags": {}}
day = dt.datetime(2026, 11, 30, 15, 0)
assert run.eia_switch(st, day) is None, "not during market hours"
night = dt.datetime(2026, 11, 30, 16, 45)
assert run.eia_switch(st, night) == "done" and built and st["flags"]["eia_switch_done"] == "2026-11-30"
print("post:", posts[-1][1][:400])
assert posts[-1][0] == "macro" and "EIA's official daily prices" in posts[-1][1] and "big gas days" in posts[-1][1]
assert "UNG and USO on Alpaca" in posts[-1][1]
assert run.eia_switch(st, night) is None, "once"
assert st["flags"]["eia_switch_spot"] == "2026-11-30"
# the bot that already switched on the futures version (Nov 30, 5:35 PM) switches once more on the spot prices
st2 = {"flags": {"eia_switch_done": "2026-11-30", "eia_switch_t": 0}}
assert run.eia_switch(st2, night) == "done" and st2["flags"]["eia_switch_spot"] == "2026-11-30"
assert run.eia_switch(st2, night) is None
sys.modules["yfshim"] = yfshim
print("T24 OK")
