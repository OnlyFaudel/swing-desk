import os, sys, json, time, glob, shutil, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import fakenet; fakenet.install()
import ratekeeper, vault
ratekeeper.PATH = "./.rk6.json"
vault.RAW, vault.OUT = "./.vr6", "./vout6"
shutil.rmtree(vault.RAW, ignore_errors=True); shutil.rmtree(vault.OUT, ignore_errors=True)
import run, market, radar, feed, news, collector
collector.time.sleep = lambda s: None
st = run.load_state()
run.T[:] = st.get("active") or run.CFG["tickers"]
desk = run.Desk(run.CFG, st); run.DESK["d"] = desk
br = run.brk.make(run.CFG, st); ex = run.Exec(st, br)
NY = radar.NY
# 1) handle_news with fresh items: latency + seen
now_ts = time.time()
fake = [{"id": "aaaaaaaaaaaaaaaa", "ticker": "VST", "source": "Google News: Texas data center moratorium", "title": "Texas governor-elect vows data center pause",
         "summary": "", "link": "https://ex.com/1", "ts": now_ts - 1500, "dated": True},
        {"id": "bbbbbbbbbbbbbbbb", "ticker": "CCJ", "source": "Yahoo Finance", "title": "Cameco something minor", "summary": "", "link": "https://ex.com/2", "ts": now_ts - 60, "dated": True}]
news.new_items = lambda cfg, state, max_age_hours=36: list(fake)
st["news_batch_at"] = 0; st["news_pending"] = []
n0 = len(st.get("news_latency", []))
run.handle_news(st, desk, ex, {}, st.get("last_prices") or {}, dt.date.today(), st.get("brakes") or {})
lat = st["news_latency"][n0:]
print("latency added:", lat)
assert lat and lat[0]["ticker"] == "VST" and 24 <= lat[0]["lag_min"] <= 26
assert st["news_feed"][-1].get("seen")
# 2) overnight pack (pretend it's Monday 9:05 and the item came in Sunday)
for f in st["news_feed"][-2:]:
    f["ts"] = dt.datetime(2026, 11, 29, 20, 0, tzinfo=NY).timestamp()
ov = run.overnight_pack(st, dt.datetime(2026, 11, 30, 9, 5, tzinfo=NY))
print("overnight pack:", json.dumps(ov)[:600])
assert ov["since"].startswith("Fri Nov 27") and ov["stories"]
# 3) keep_records
st["flags"].pop(f"vault:{dt.date.today()}", None)
run.keep_records(st, dt.date.today(), market.now_et().replace(hour=21))
print("source_health sites:", len(st["source_health"]["sites"]), "| vault_stats:", st.get("vault_stats"))
# 4) money_week on a Saturday
sat = dt.datetime(2026, 12, 5, 11, 30, tzinfo=NY)
run.money_week(st, sat.date(), sat)
print("ledger post:", [p.get("text", p.get("body", ""))[:300] for p in st["feed"][-3:] if p.get("who") == "gate" or p.get("by") == "gate"][-1:])
print("ledger report parts:", list((st.get("ledger_report") or {}).get("parts", {}).keys()))
# 5) radar_live in the session with candle data (Nov 4) and pre-market with stubbed prices
import pandas as pd
fs = ["data/candles5/2026-06.csv.gz", "data/candles5/2026-07.csv.gz", "data/candles5/2026-08.csv.gz", "data/candles5/2026-09.csv.gz", "data/candles5/2026-10.csv.gz", "data/candles5/2026-11.csv.gz"]
d = pd.concat([pd.read_csv(f) for f in fs]); d["day"] = d.ts.str[:10]
g = d.sort_values("ts").groupby(["t", "day"]).agg(Open=("open", "first"), High=("high", "max"), Low=("low", "min"), Close=("close", "last"), Volume=("volume", "sum")).reset_index()
full = {t: x.set_index(pd.to_datetime(x["day"]))[["Open", "High", "Low", "Close", "Volume"]] for t, x in g.groupby("t")}
data = {t: df[df.index <= "2026-11-03"] for t, df in full.items()}
run.T[:] = ["CCJ", "LEU", "BWXT", "CEG", "VST"]
st.pop("radar_live_at", None); (st.get("news_radar") or {}).pop("live", None)
run._ext_prices = lambda tickers: {"VST": 126.19, "CEG": 248.58, "BWXT": 126.71, "SPY": float(full["SPY"].loc["2026-11-03", "Close"]), "CCJ": 80.0}
pm = dt.datetime(2026, 11, 4, 7, 10, tzinfo=NY)
market.market_open = lambda t=None: False
run.radar_live(st, desk, data, pm.date(), pm)                 # first sight
st["radar_live_at"] = 0
st["news_radar"]["live"]["seen"] = {k: time.time() - 700 for k in st["news_radar"]["live"]["seen"]}
run.radar_live(st, desk, data, pm.date(), pm.replace(minute=25))  # after the grace: looked up
sp = [s for s in st["news_radar"]["spots"] if s.get("session")]
print("pre-market live spots:", [(s.get("tickers") or s["ticker"], s["vs_spy_pct"], s["status"], s["session"]) for s in sp])
assert sp
# weekend / night: radar_live does nothing
st["radar_live_at"] = 0
run.radar_live(st, desk, data, dt.date(2026, 11, 28), dt.datetime(2026, 11, 28, 10, 0, tzinfo=NY))
# 6) news_tick (night)
news.new_items = lambda cfg, state, max_age_hours=36: []
st["social"]["last_run"] = 0; st["intel_at"] = 0
t0 = time.time(); run.news_tick(st, desk, ex); print(f"news_tick ran in {time.time()-t0:.1f}s; social at", st["social"].get("at"), "| intel_health at", st["intel_health"]["at"])
# 7) the page still builds
import dashboard
s = dashboard.slim(st); assert "news_latency" not in s and "speed" in (s.get("news_radar") or {})
print("dashboard slim OK; source_health in page:", "source_health" in s)
print("run OK")
print("feed keys:", list(st["feed"][-1].keys()))
gp = [p for p in st["feed"] if "money rule" in json.dumps(p)]
print("money post:", json.dumps(gp[-1])[:900] if gp else None)
