import os, sys, json, time, datetime as dt, glob, shutil, subprocess
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import fakenet; fakenet.install()
subprocess.Popen = lambda *a, **k: None  # no child jobs in the test
import pandas as pd
import ratekeeper, vault
ratekeeper.PATH = "./.rk8.json"
vault.RAW, vault.OUT = "./.vr8", "./vout8"
import market, run, radar, feed, collector, archive
collector.time.sleep = lambda s: None
NY = radar.NY
fs = sorted(glob.glob("data/candles5/2026-*.csv.gz"))[-6:]
d = pd.concat([pd.read_csv(f) for f in fs]); d["day"] = d.ts.str[:10]
g = d.sort_values("ts").groupby(["t", "day"]).agg(Open=("open", "first"), High=("high", "max"), Low=("low", "min"), Close=("close", "last"), Volume=("volume", "sum")).reset_index()
full = {t: x.set_index(pd.to_datetime(x["day"]))[["Open", "High", "Low", "Close", "Volume"]] for t, x in g.groupby("t")}
def fake_fetch(tickers):
    data = {t: full[t] for t in tickers if t in full}
    return data, {t: float(df.Close.iloc[-1]) for t, df in data.items()}
market.fetch = fake_fetch
when = {"t": dt.datetime(2026, 11, 29, 22, 5, tzinfo=NY)}
market.now_et = lambda: when["t"]
st = run.load_state()
st["active"] = ["CCJ", "LEU", "BWXT", "CEG", "VST"]
st.pop("news_radar", None)  # first run: the 20-session look-back
desk = run.Desk(run.CFG, st); run.DESK["d"] = desk
br = run.brk.make(run.CFG, st); run.BROKER["b"] = br; ex = run.Exec(st, br)
t0 = time.time()
run.cycle(st, desk, br, ex)
print(f"Sunday-night cycle ran in {time.time()-t0:.1f}s")
nr = st.get("news_radar") or {}
print("radar backfilled:", nr.get("backfilled"), "| spots:", [(s["date"], s.get("tickers") or s["ticker"], s["status"]) for s in nr.get("spots", [])])
print("source_health sites:", len(st.get("source_health", {}).get("sites", {})), "| problems:", list(ratekeeper.problems())[:5])
print("vault lines today:", sum(1 for f in glob.glob(vault.RAW + "/*.jsonl") for _ in open(f)))
# a night news tick
t0 = time.time(); run.news_tick(st, desk, ex); print(f"night news tick {time.time()-t0:.1f}s")
run.save_state(st)
print("posts:", [(p["who"], p["text"][:90]) for p in st["feed"][-6:]])
print("cycle OK")
