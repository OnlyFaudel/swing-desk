"""Round 120 (Night Shift, 2026-12-02): basket-gate code audit + replay of every buy the bot placed.

Question (Questioner, Nov 28-Dec 1, several copies): which entry paths check the basket-below-10-day-average gate before
an order, did any buy go in while the basket sat below it, and does the gate stop a resting limit from filling?

Code audit is in the desk fact (read run.py by hand). This script rebuilds the gate the bot uses (run.py sync_state:
10 core names, hourly closes normalised to the first bar of a 60-day window, equal-weight basket, 70-hour rolling mean,
pulse_up = basket > mean) from OFFICIAL 15-minute bars (data/candles15, Alpaca) instead of the bot's Yahoo hourly feed,
and evaluates it at the time of every buy in state.json orders_log, plus 20 minutes earlier (the bot caches hourly bars
for up to 20 minutes, so its view can lag). It also counts, 2016-2026, how often the gate flips from up to down during
the trading day (when a resting level limit could fill before the next cancel cycle) vs overnight.

Reads state.json (local, never committed). Output: research/round120_gate_audit.json
"""
import gzip, json, os, glob
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORE = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]


def load15(months):
    out = []
    for m in months:
        p = os.path.join(ROOT, "data", "candles15", f"{m}.csv.gz")
        if os.path.exists(p):
            out.append(pd.read_csv(p))
    d = pd.concat(out)
    d = d[d.t.isin(CORE)]
    d["ts"] = pd.to_datetime(d.ts)
    return d.pivot_table(index="ts", columns="t", values="close").sort_index()


def load_low(months):
    out = []
    for m in months:
        p = os.path.join(ROOT, "data", "candles15", f"{m}.csv.gz")
        if os.path.exists(p):
            out.append(pd.read_csv(p))
    d = pd.concat(out)
    d = d[d.t.isin(CORE)]
    d["ts"] = pd.to_datetime(d.ts)
    return d.pivot_table(index="ts", columns="t", values="low").sort_index()


def hourly_upto(c15, when):
    """Hourly closes like Yahoo's 1h bars (9:30, 10:30 ... 15:30), using only 15-min bars completed by `when`
    (the last hourly bar may be partial, as Yahoo's in-progress bar is)."""
    done = c15[c15.index + pd.Timedelta(minutes=15) <= when]
    key = (done.index - pd.Timedelta(minutes=30)).floor("h") + pd.Timedelta(minutes=30)
    return done.groupby(key).last().ffill()


def pulse(c15, when, days=60, hours=70):
    h = hourly_upto(c15, when)
    h = h[h.index >= when - pd.Timedelta(days=days)].dropna(axis=1, how="all").ffill().dropna()
    b = (h / h.iloc[0]).mean(axis=1)
    avg = b.rolling(hours).mean()
    return bool(b.iloc[-1] > avg.iloc[-1]), round(float((b.iloc[-1] / avg.iloc[-1] - 1) * 100), 2)


def path_of(note):
    n = note.lower()
    for k, v in [("patient levels", "patient_level"), ("panic", "panic_rebound"), ("sharp-drop", "sharp_drop"),
                 ("thanksgiving", "thanksgiving"), ("parked", "parking"), ("comeback", "comeback"), ("year-end", "year_end"),
                 ("conviction", "conviction"), ("team pick", "team_idea"), ("discovery", "discovery")]:
        if k in n:
            return v
    return "other"


GATED = {"patient_level": "yes (scan + arm cancel)", "parking": "no (not a trade: idle cash into SPY)"}


def main():
    st = json.load(open(os.path.join(ROOT, "state.json")))
    c15 = load15(["2026-08", "2026-09", "2026-10", "2026-11", "2026-12"])
    trades = st["book"]["trades"]
    rows = []
    for o in st["orders_log"]:
        if o["side"] != "buy":
            continue
        when = pd.Timestamp(o["time"])
        up, pct = pulse(c15, when)
        up20, pct20 = pulse(c15, when - pd.Timedelta(minutes=20))
        p = path_of(o["note"])
        tr = [t for t in trades if t["ticker"] == o["symbol"] and t["entry_time"] == o["time"]]
        rows.append({"time": o["time"], "ticker": o["symbol"], "path": p, "gated_in_code": GATED.get(p, "no"),
                     "basket_vs_70h_pct": pct, "basket_up": up, "basket_vs_70h_pct_20min_earlier": pct20,
                     "result_pct": tr[0]["ret"] if tr else None, "dollars": tr[0]["dollars"] if tr else None,
                     "pnl": tr[0]["pnl"] if tr else None, "note": o["note"][:60]})
    df = pd.DataFrame(rows)
    print(df.to_string())
    below = df[~df.basket_up & (df.path != "parking")]
    summ = below.groupby("path").agg(n=("ticker", "size"), usd=("dollars", "sum"), pnl=("pnl", "sum"),
                                     avg_ret=("result_pct", "mean")).round(2)
    print("\nbuys placed while the basket was below its 70-hour average:\n", summ)

    # how often the gate turns from up to down during the session vs between sessions, 2016-2026 (official 15-min bars)
    files = sorted(glob.glob(os.path.join(ROOT, "data", "candles15", "*.csv.gz")))
    allc = load15([os.path.basename(f)[:7] for f in files])
    h = allc.copy()
    h.index = (h.index - pd.Timedelta(minutes=30)).floor("h") + pd.Timedelta(minutes=30)
    h = h.groupby(level=0).last().ffill()
    # rolling 60-day normalisation is a scale factor per window; use log-free equal-weight of each name's own 60-day-ago level
    base = h.shift(7 * 42)  # ~60 calendar days = ~42 sessions x 7 bars
    b = (h / base).mean(axis=1).dropna()
    avg = b.rolling(70).mean()
    up = (b > avg).dropna()
    flips = up[(up.shift(1) == True) & (up == False)]
    first_bar = flips.index.time == pd.Timestamp("09:30").time()
    by_year = pd.DataFrame({"intraday": ~first_bar, "at_open": first_bar}, index=flips.index).groupby(flips.index.year).sum()
    days = up.groupby(up.index.date).agg(["min", "max"])
    mixed = int(((days["min"] == False) & (days["max"] == True)).sum())
    # exposure window: after an intraday down-flip the bot may still see 'up' for up to ~20 min (hourly cache) + one 2-min cycle.
    # Proxy for a resting limit 0.5% / 1% below the price at the flip: does any core name's 15-min low reach it in the next 2 bars?
    lows = load_low([os.path.basename(f)[:7] for f in files])
    def hits(stamps):
        res = {0.5: [], 1.0: []}
        for ts in stamps:  # hourly bar labelled ts closes at ts+60min (last 15-min bar starts ts+45min)
            if ts.time() >= pd.Timestamp("15:30").time():
                continue
            px0 = allc[allc.index <= ts + pd.Timedelta(minutes=45)].iloc[-1]
            win = lows[(lows.index > ts + pd.Timedelta(minutes=45)) & (lows.index <= ts + pd.Timedelta(minutes=75))]
            if win.empty:
                continue
            drop = (win.min() / px0 - 1) * 100
            for k in res:
                res[k].append(float((drop <= -k).mean()))
        return {f"-{k}%": round(sum(v) / max(len(v), 1), 3) for k, v in res.items()} | {"n": len(res[0.5])}
    import random
    random.seed(7)
    intraday = [ts for ts in up.index if pd.Timestamp("09:30").time() < ts.time() < pd.Timestamp("15:30").time()]
    exposure = {"after_intraday_down_flip": hits(flips.index[~first_bar]),
                "random_intraday_hours": hits(random.sample(intraday, 2000)),
                "note": "share of core names whose 15-min low reaches 0.5% / 1% under the price at the flip within the next 30 min "
                        "(the window the 20-min hourly cache + 2-min cycle leaves a resting level limit live)"}
    print(exposure)
    out = {"buys": rows, "below_gate_by_path": summ.reset_index().to_dict("records"), "exposure_after_intraday_flip": exposure,
           "down_flips_2016_2026": {"total": int(len(flips)), "intraday": int((~first_bar).sum()), "at_open": int(first_bar.sum()),
                                    "per_year": {int(k): v for k, v in by_year.to_dict("index").items()},
                                    "sessions": int(len(days)), "sessions_with_both_states": mixed,
                                    "share_of_time_down": round(float(1 - up.mean()), 3)},
           "method": "gate rebuilt from official 15-min bars (Alpaca) like run.py sync_state; bot itself uses Yahoo hourly, so values "
                     "differ slightly. History count uses each name vs its level ~42 sessions earlier (rolling normalisation)."}
    print(json.dumps(out["down_flips_2016_2026"], indent=1))
    json.dump(out, open(os.path.join(ROOT, "research", "round120_gate_audit.json"), "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
