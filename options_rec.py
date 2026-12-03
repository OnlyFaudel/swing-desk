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


def record(tickers, max_days=70, today=None, out=None, name=None, pace=0.0):
    import yfshim as yf
    today = today or dt.date.today()
    out = out or OUT
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, name or f"{today}.csv.gz")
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
            if pace:
                time.sleep(pace)
            for kind, df in (("call", ch.calls), ("put", ch.puts)):
                d = df[[c for c in COLS if c in df.columns]].copy()
                d.insert(0, "type", kind); d.insert(0, "expiry", e); d.insert(0, "underlying", t)
                d["spot"], d["recorded"] = spot, stamp
                frames.append(d); n += len(d)
        stats[t] = n
    if frames:
        pd.concat(frames).to_csv(path + ".tmp", index=False, compression="gzip")
        os.replace(path + ".tmp", path)
    return {"path": path, "contracts": stats, "files": sum(1 for f in os.listdir(out) if f.endswith(".csv.gz")),
            "mb": round(os.path.getsize(path) / 1e6, 2) if os.path.exists(path) else 0}


def put_call_snapshot(path):
    """Quick read of one day's file: put/call volume and open-interest ratios per stock."""
    d = pd.read_csv(path)
    out = {}
    for t, g in d.groupby("underlying"):
        v = g.groupby("type").volume.sum(); oi = g.groupby("type").openInterest.sum()
        out[t] = {"pc_volume": round(v.get("put", 0) / max(v.get("call", 0), 1), 2),
                  "pc_open_interest": round(oi.get("put", 0) / max(oi.get("call", 0), 1), 2)}
    return out


import bigdata

FULL = os.path.join(bigdata.BIG, "options_full")   # on the VM's disk, not in the GitHub saves (bigdata.py)
SUMMARY = os.path.join(ROOT, "data", "options_summary")  # one small file a day that IS saved: walls, totals, IV, gamma


def _gamma(spot, k, iv, days):
    """Black-Scholes gamma per share (rate 0): enough to see where dealers' hedging pins or pushes a stock."""
    import math
    if not spot or not k or not iv or iv <= 0.01 or days <= 0:
        return 0.0
    t = days / 365.0
    d1 = (math.log(spot / k) + 0.5 * iv * iv * t) / (iv * math.sqrt(t))
    return math.exp(-0.5 * d1 * d1) / math.sqrt(2 * math.pi) / (spot * iv * math.sqrt(t))


def summarize(path, today=None):
    """Per stock: open interest and volume by side, the biggest call and put walls (next 60 days), at-the-money IV for
    the next three expiries, and net dealer gamma ($ per 1% move, calls +, puts -: the usual dealer-short-puts view)."""
    today = today or dt.date.today()
    d = pd.read_csv(path)
    out = {}
    for t, g in d.groupby("underlying"):
        spot = float(g.spot.dropna().iloc[0]) if g.spot.notna().any() else None
        g = g.assign(days=(pd.to_datetime(g.expiry) - pd.Timestamp(today)).dt.days)
        near = g[g.days <= 60]
        walls = {}
        for kind in ("call", "put"):
            k = near[near.type == kind].groupby("strike").openInterest.sum().sort_values(ascending=False).head(3)
            walls[kind] = [[float(a), int(b)] for a, b in k.items() if b > 0]
        iv = []
        if spot:
            for e, ge in sorted(g[g.days > 0].groupby("expiry"), key=lambda kv: kv[0])[:3]:
                row = ge.iloc[(ge.strike - spot).abs().argsort()[:2]]
                v = row.impliedVolatility.mean()
                if v == v:
                    iv.append([e, round(float(v), 3)])
        gex = 0.0
        if spot:
            for r in g[(g.days > 0) & (g.days <= 120)].itertuples():
                oi = r.openInterest if r.openInterest == r.openInterest else 0
                gm = _gamma(spot, r.strike, r.impliedVolatility, r.days) * oi * 100 * spot * spot * 0.01
                gex += gm if r.type == "call" else -gm
        oi = g.groupby("type").openInterest.sum(); vol = g.groupby("type").volume.sum()
        out[t] = {"spot": spot, "contracts": int(len(g)), "expiries": int(g.expiry.nunique()),
                  "call_oi": int(oi.get("call", 0) or 0), "put_oi": int(oi.get("put", 0) or 0),
                  "call_volume": int(vol.get("call", 0) or 0), "put_volume": int(vol.get("put", 0) or 0),
                  "walls_60d": walls, "atm_iv": iv, "net_gamma_usd_per_1pct": round(gex)}
    return out


def _save_summary(path, today):
    os.makedirs(SUMMARY, exist_ok=True)
    sp = os.path.join(SUMMARY, f"{today}.json")
    try:
        old = json.load(open(sp))
    except Exception:
        old = {}
    old.update(summarize(path, today))
    json.dump(old, open(sp + ".tmp", "w"), indent=0, sort_keys=True)
    os.replace(sp + ".tmp", sp)
    return len(old)


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "full":
    # full [sector|rest]: the sector list at 15:45 while bids and asks are live; every other practice-field stock right
    # after the close (16:10), paced so Yahoo is not hammered while the bot still needs it (Faudel, Nov 29: "save full
    # chains for all 53").
    cfg = json.load(open(os.path.join(ROOT, "config.json"))).get("options_recorder") or {}
    part = sys.argv[2] if len(sys.argv) > 2 else "sector"
    sector = cfg.get("full_tickers") or ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
    if part == "rest":
        import shadow
        tk = [t for t in sorted(set(shadow.GROUP)) if t not in sector and t != "SPY"]
    else:
        tk = sector
    os.makedirs(FULL, exist_ok=True)
    bigdata.migrate(os.path.join(ROOT, "data", "options_full"), FULL)
    today = dt.date.today()
    if not bigdata.room(0.05):
        print("full chains skipped: disk nearly full", flush=True); sys.exit(0)
    t0 = time.time()
    rec = record(tk, max_days=cfg.get("full_max_days", 1200), out=FULL, today=today,
                 name=f"{today}.csv.gz" if part != "rest" else f"{today}_rest.csv.gz", pace=0.8 if part == "rest" else 0.0)
    rec["seconds"] = round(time.time() - t0)
    try:
        rec["summarized"] = _save_summary(os.path.join(ROOT, rec["path"]) if not os.path.isabs(rec["path"]) else rec["path"], today)
    except Exception as e:
        rec["summary_error"] = repr(e)[:200]
    try:
        last = json.load(open(os.path.join(FULL, "_last.json")))
    except Exception:
        last = {}
    if last.get("date") != str(today):
        last = {"date": str(today)}
    last[part] = rec
    last["contracts_total"] = sum(sum((last.get(p) or {}).get("contracts", {}).values()) for p in ("sector", "rest"))
    last["stocks"] = sum(len((last.get(p) or {}).get("contracts", {})) for p in ("sector", "rest"))
    json.dump(last, open(os.path.join(FULL, "_last.json"), "w"))
    print("full chains", part, {k: v for k, v in rec.items() if k != "contracts"}, flush=True)
