"""Options Recorder: every trading day before the close, save the option chains for the trio.
Historical option prices cost money to buy; recording our own from today builds the dataset for later option ideas
(e.g. buying puts/calls when the bot has a measured record of calling moves). One gzip CSV per day in data/options/.

Full chains (Nov 29 2026, Faudel: "the full options chain every day, every strike, not just the walls and gamma, so the
options desk starts with months of history"): `python options_rec.py full` saves EVERY expiry and EVERY strike for the
sector list (config options_recorder.full_tickers) to data/options_full/YYYY-MM-DD.csv.gz, run as its own process at
15:45 so the close routine never waits for it."""
import os, sys, json, time, datetime as dt
import pandas as pd

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "data", "options")
COLS = ["contractSymbol", "strike", "lastPrice", "bid", "ask", "volume", "openInterest", "impliedVolatility", "inTheMoney"]


def record(tickers, max_days=70, today=None, out=None):
    import yfinance as yf
    today = today or dt.date.today()
    out = out or OUT
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, f"{today}.csv.gz")
    frames, stats = [], {}
    stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    for t in tickers:
        tk = yf.Ticker(t)
        try:
            spot = float(tk.history(period="1d", interval="5m").Close.iloc[-1])
        except Exception:
            spot = None
        n = 0
        for e in tk.options:
            if (dt.date.fromisoformat(e) - today).days > max_days:
                break
            try:
                ch = tk.option_chain(e)
            except Exception:
                continue
            for kind, df in (("call", ch.calls), ("put", ch.puts)):
                d = df[[c for c in COLS if c in df.columns]].copy()
                d.insert(0, "type", kind); d.insert(0, "expiry", e); d.insert(0, "underlying", t)
                d["spot"], d["recorded"] = spot, stamp
                frames.append(d); n += len(d)
        stats[t] = n
    if frames:
        pd.concat(frames).to_csv(path + ".tmp", index=False, compression="gzip")
        os.replace(path + ".tmp", path)
    return {"path": os.path.relpath(path, ROOT), "contracts": stats, "files": len(os.listdir(out))}


def put_call_snapshot(path):
    """Quick read of one day's file: put/call volume and open-interest ratios per stock."""
    d = pd.read_csv(path)
    out = {}
    for t, g in d.groupby("underlying"):
        v = g.groupby("type").volume.sum(); oi = g.groupby("type").openInterest.sum()
        out[t] = {"pc_volume": round(v.get("put", 0) / max(v.get("call", 0), 1), 2),
                  "pc_open_interest": round(oi.get("put", 0) / max(oi.get("call", 0), 1), 2)}
    return out


FULL = os.path.join(ROOT, "data", "options_full")

if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "full":
    cfg = json.load(open(os.path.join(ROOT, "config.json"))).get("options_recorder") or {}
    tk = cfg.get("full_tickers") or ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
    t0 = time.time()
    rec = record(tk, max_days=cfg.get("full_max_days", 1200), out=FULL)
    rec["seconds"] = round(time.time() - t0)
    json.dump({**rec, "date": str(dt.date.today())}, open(os.path.join(FULL, "_last.json"), "w"))
    print("full chains", rec, flush=True)
