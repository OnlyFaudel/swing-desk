"""Round 99 (Nov 30 2026, Faudel's project 2): pairs inside nuclear (long-only) and day vs night splits, on official data.

Faudel: "Use the 1-minute history to test: Pairs inside nuclear (like CCJ vs NXE, CEG vs VST): buy the one that fell
behind and sell when the gap closes. Long-only, since we can't short under $2,000. Day vs night: which of our stocks and
ETFs earn their gains overnight (close to open) versus during the day? Test holding one name for the day and another for
the night, like the Coke and Pepsi idea. Count every trial, use real spreads and fees, apply settled-cash rules, and
check both halves of the history. Anything that only works before costs goes on the bench."

Data (all official, Alpaca since 2016; no yfinance): data/candles15 (15-minute bars built from Alpaca 1-minute bars, our
core names + SPY), data/daily (officialdaily.py: daily open/close and adjusted returns, incl. URA, URNM, NLR), and the
real costs from data/labs (spreadlab.py: SIP quoted spreads at 9:31 AM and 3:59 PM sampled every 10th trading day, and
the 1-minute execution measures). Until data/labs/spreads.json exists the script runs with PROVISIONAL spreads and says so.

Costs: a market order pays half the quoted spread (the open's spread at the open, the close's at the close); an auction
order (Alpaca's opening/closing auction orders) pays no spread but trades at the auction print; sells pay the SEC fee
($20.60 per million since Apr 4 2026), FINRA's TAF ($0.000195 a share, max $9.79; 2027 $0.000232) and CAT
($0.000001 a share, both sides), each rounded up to the cent. Account: $1,000.
Settled cash (cash account, T+1): a dollar can only buy with settled cash, so a night trade (buy at the close, sell at
the next open) can use the same dollar only every other night; a day trade (buy at the open, sell at the close) settles
by the next morning and can run every day. The margin-account alternative under $25k (pattern-day-trader rule: at most 3
day trades in 5 sessions) is shown beside it.
Halves: 2016-20 and 2021-26. t-stats on days (trades entered the same day averaged first). Luck bars from the ledger:
relative_value (16 before + this round's pairs variants), overnight_vs_day (3 before + this round's variants).

Run: python3 research/round99_pairs_daynight.py        writes research/labs/round99_results.json and round99_report.md
"""
import datetime as dt
import glob
import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
OUTDIR = os.path.join(HERE, "labs")
HALVES = {"2016-20": ("2016-01-01", "2020-12-31"), "2021-26": ("2021-01-01", "2026-12-31")}
EQUITY = 1000.0
SEC_PER_DOLLAR, TAF_PER_SHARE, TAF_MAX, CAT_PER_SHARE = 20.60e-6, 0.000195, 9.79, 0.000001
# trading starts (SPAC shells and the old Talen are not the companies we trade)
FIRST = {"OKLO": "2024-05-10", "SMR": "2022-05-03", "NNE": "2024-05-08", "TLN": "2023-07-12", "CEG": "2022-02-02"}
CORE15 = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN", "OKLO", "SMR", "NNE", "SPY"]
ETFS = ["URA", "URNM", "NLR"]
PAIRS = [("CCJ", "NXE"), ("CCJ", "UEC"), ("UEC", "DNN"), ("UEC", "UUUU"), ("NXE", "DNN"), ("CEG", "VST"), ("VST", "TLN"),
         ("CEG", "TLN"), ("OKLO", "SMR"), ("BWXT", "LEU")]
PAIR_VARIANTS = {"daily_z2": ("daily", 2.0), "daily_z1.5": ("daily", 1.5), "intraday_z2": ("15min", 2.0), "intraday_z1.5": ("15min", 1.5)}
PROVISIONAL_HALF = {"SPY": 0.0001, "CCJ": 0.0004, "CEG": 0.0005, "VST": 0.0005, "BWXT": 0.0006, "URA": 0.0005, "LEU": 0.0010,
                    "NXE": 0.0010, "UEC": 0.0010, "TLN": 0.0010, "OKLO": 0.0008, "SMR": 0.0008, "DNN": 0.0030, "UUUU": 0.0015,
                    "NNE": 0.0015, "URNM": 0.0012, "NLR": 0.0012}


# ---------------------------------------------------------------- data
def candles15():
    fs = sorted(glob.glob(os.path.join(ROOT, "data", "candles15", "*.csv.gz")))
    df = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)
    df["date"] = pd.to_datetime(df["ts"].str[:10])
    df["hm"] = df["ts"].str[11:16]
    for t, d0 in FIRST.items():
        df = df[~((df["t"] == t) & (df["date"] < d0))]
    return df


def day_table(c15):
    """Per ticker and day from the 15-minute bars: open (first bar's open), close (last bar's close), the first and last
    bars' average prices."""
    g = c15.sort_values(["t", "ts"]).groupby(["t", "date"])
    out = pd.DataFrame({"o": g["open"].first(), "c": g["close"].last(), "vo": g["vwap"].first(), "vc": g["vwap"].last()})
    sig = c15[c15["hm"] == "15:30"].set_index(["t", "date"])["close"]  # the 3:45 PM price: decide, then a close order
    out["c345"] = sig.reindex(out.index)
    return out.reset_index()


def official_daily():
    try:
        import officialdaily
        if not officialdaily.complete():
            return None
        return {f: officialdaily.load(CORE15 + ETFS, "2016-01-01", None, f) for f in ("ret", "ron", "close", "open")}
    except Exception as e:
        print("data/daily not available yet:", e)
        return None


def spreads():
    """{ticker: {year: (open half-spread, close half-spread)}} and where they came from."""
    p = os.path.join(ROOT, "data", "labs", "spreads.json")
    try:
        s = json.load(open(p))
    except Exception:
        return None, "PROVISIONAL (data/labs/spreads.json not built yet)"
    out = {}
    for t, ys in (s.get("sample") or {}).items():
        for y, v in ys.items():
            if v.get("open") is not None and v.get("close") is not None:
                out.setdefault(t, {})[int(y)] = (v["open"] / 2, v["close"] / 2)
    return out, ("real: SIP quotes sampled every 10th trading day" + ("" if s.get("quotes_complete") else " (sample still filling)"))


def half_spread(sp, t, day, when):
    if sp and t in sp:
        ys = sp[t]
        y = min(ys, key=lambda k: abs(k - day.year))
        return ys[y][0 if when == "open" else 1]
    return PROVISIONAL_HALF.get(t, 0.0015)


def sell_fees(value, shares, year):
    taf = min(shares * (TAF_PER_SHARE if year < 2027 else 0.000232), TAF_MAX)
    up = lambda x: math.ceil(x * 100 - 1e-9) / 100
    return up(value * SEC_PER_DOLLAR) + up(taf) + up(shares * CAT_PER_SHARE)


def buy_fees(shares):
    return math.ceil(shares * CAT_PER_SHARE * 100 - 1e-9) / 100


# ---------------------------------------------------------------- stats
def tstat(x):
    x = pd.Series(x).dropna()
    if len(x) < 3 or x.std(ddof=1) == 0:
        return None
    return float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x))))


def per_half(series, f):
    out = {}
    for h, (a, b) in HALVES.items():
        s = series[(series.index >= a) & (series.index <= b)]
        out[h] = f(s) if len(s) else None
    out["all"] = f(series) if len(series) else None
    return out


def summ(r):
    r = pd.Series(r).dropna()
    if not len(r):
        return None
    eq = float((1 + r).prod())
    yrs = len(r) / 252
    return {"days": int(len(r)), "avg_bp": round(float(r.mean()) * 1e4, 2), "t": None if tstat(r) is None else round(tstat(r), 2),
            "per_year_pct": round((eq ** (1 / yrs) - 1) * 100, 1) if yrs > 0.25 and eq > 0 else None,
            "worst_drop_pct": round(float(((1 + r).cumprod() / (1 + r).cumprod().cummax() - 1).min()) * 100, 1)}


# ---------------------------------------------------------------- day vs night
def minute_exec():
    """spreadlab's per-day execution prices from the 1-minute history (data/labs/minute_exec_YYYY.csv.gz), or None."""
    fs = sorted(glob.glob(os.path.join(ROOT, "data", "labs", "minute_exec_*.csv.gz")))
    if not fs:
        return None
    d = pd.concat([pd.read_csv(f, dtype={"t": str, "date": str}) for f in fs], ignore_index=True)
    d["date"] = pd.to_datetime(d["date"])
    return d


def split_exec(me):
    """{ticker: DataFrame(night, day, night_mkt, day_mkt)} from the 1-minute measures: auction legs trade at the closing
    auction print (the 4:00 PM bar's first print; the last regular print if missing) and the first print of the day;
    market legs at the last and first 5 minutes' average prices (half the quoted spread is charged on top)."""
    out = {}
    for t, g in me.groupby("t"):
        g = g.set_index("date").sort_index()
        if t in FIRST:
            g = g[g.index >= FIRST[t]]
        cx = g["cx"].where(g["cx"].notna(), g["c1"])
        out[t] = pd.DataFrame({"night": g["o1"] / cx.shift(1) - 1, "day": cx / g["o1"] - 1,
                               "night_mkt": g["vo"] / g["vc"].shift(1) - 1, "day_mkt": g["vc"] / g["vo"] - 1}).dropna()
    return out


def split_returns(dt_, off):
    """{ticker: DataFrame(night, day)}: official daily ron/day when data/daily is there, else the 15-minute bars."""
    out = {}
    if off is not None:
        for t in off["ret"].columns:
            r, n = off["ret"][t], off["ron"][t]
            d = pd.DataFrame({"night": n, "day": (1 + r) / (1 + n) - 1}).dropna()
            if t in FIRST:
                d = d[d.index >= FIRST[t]]
            out[t] = d
    for t, g in dt_.groupby("t"):
        if t in out:
            continue
        g = g.set_index("date").sort_index()
        out[t] = pd.DataFrame({"night": g["o"] / g["c"].shift(1) - 1, "day": g["c"] / g["o"] - 1}).dropna()
    return out


def leg_costs(t, day, price, value, how, leg):
    """Cost of one round trip as a fraction of value. leg 'night': buy at close, sell at open; 'day': buy open, sell close."""
    shares = max(1, int(value // price)) if price else 1
    fees = (buy_fees(shares) + sell_fees(value, shares, day.year)) / value
    if how == "auction":
        return fees
    sp = SP[0]
    if leg == "night":
        return fees + half_spread(sp, t, day, "close") + half_spread(sp, t, day, "open")
    return fees + half_spread(sp, t, day, "open") + half_spread(sp, t, day, "close")


def account_night(s, t, prices, how, regime):
    """Daily account returns of night-only in t. cash: half the money trades each night (the halves alternate, so each
    dollar waits a night for its money to settle); margin (PDT): all of it every night (no day trades)."""
    out = []
    for day, row in s.iterrows():
        px = prices.get(day, np.nan)
        exposure = 0.5 if regime == "cash" else 1.0
        value = EQUITY * exposure
        c = leg_costs(t, day, px if px == px else 50.0, value, how, "night")
        r = row["night_mkt"] if how == "market" and "night_mkt" in row else row["night"]
        out.append(exposure * (r - c))
    return pd.Series(out, index=s.index)


def account_day(s, t, prices, how, regime):
    """Day-only in t. cash: every day (bought with settled cash, settles by the next morning); margin under $25k: at most
    3 day trades in any 5 sessions (the first three of each run of five)."""
    out, recent = [], []
    for i, (day, row) in enumerate(s.iterrows()):
        recent = [j for j in recent if i - j < 5]
        if regime == "margin_pdt" and len(recent) >= 3:
            out.append(0.0)
            continue
        recent.append(i)
        px = prices.get(day, np.nan)
        c = leg_costs(t, day, px if px == px else 50.0, EQUITY, how, "day")
        out.append((row["day_mkt"] if how == "market" and "day_mkt" in row else row["day"]) - c)
    return pd.Series(out, index=s.index)


def account_rotation(sa, sb, a, b, pa, pb, how, regime):
    """Coke/Pepsi: A during the day, B overnight. cash: one dollar can't do both legs (the night sale settles a day later),
    so the money splits: half runs A's day leg every day, half runs B's night leg on alternate nights (25% exposure each
    night). margin (PDT): B every night with all the money; on 3 of every 5 days it is sold at the open, A is held for
    the day and B bought back at the close; on the other days B is simply held through the day."""
    idx = sa.index.intersection(sb.index)
    out, recent = [], []
    for i, day in enumerate(idx):
        ra, rb = sa.loc[day], sb.loc[day]
        if regime == "cash":
            ca = leg_costs(a, day, pa.get(day, 50.0), EQUITY * 0.5, how, "day")
            cb = leg_costs(b, day, pb.get(day, 50.0), EQUITY * 0.5, how, "night")
            out.append(0.5 * (ra["day"] - ca) + 0.25 * (rb["night"] - cb))
        else:
            recent = [j for j in recent if i - j < 5]
            cb = leg_costs(b, day, pb.get(day, 50.0), EQUITY, how, "night")
            if len(recent) < 3:
                recent.append(i)
                ca = leg_costs(a, day, pa.get(day, 50.0), EQUITY, how, "day")
                out.append((rb["night"] - cb) + (ra["day"] - ca))
            else:
                out.append(rb["night"] + rb["day"] - (cb / 2))  # held through the day: no round trip that day
    return pd.Series(out, index=idx)


# ---------------------------------------------------------------- pairs
def pair_trades(c15, dtab, a, b, freq, k, lookback_days=20, max_days=10):
    """Long-only laggard trades. daily: z of log(A/B) over 20 days at each close; when |z| >= k buy the laggard at that
    close, sell at the first close with the gap closed (z back past 0) or after 10 days. 15min: z over the last 130
    fifteen-minute bars (~5 days); buy the laggard at the next bar's average price; sell at the first bar after the next
    open where the gap has closed, or after 5 days. Returns trades with gross return, the pair's own return over the
    same time, and costs."""
    trades = []
    if freq == "daily":
        px = dtab[dtab["t"].isin([a, b])].pivot(index="date", columns="t", values="c").dropna()
        sg = dtab[dtab["t"].isin([a, b])].pivot(index="date", columns="t", values="c345").reindex(px.index)
        if len(px) < lookback_days + 30:
            return trades
        # z at 3:45 PM: today's 3:45 price against the last 20 closes (no look-ahead: the order goes in before the close)
        lr_close = np.log(px[a] / px[b])
        lr_sig = np.log(sg[a] / sg[b])
        mu, sd = lr_close.shift(1).rolling(lookback_days).mean(), lr_close.shift(1).rolling(lookback_days).std()
        z = (lr_sig - mu) / sd
        i, dates = lookback_days, px.index
        while i < len(dates) - 1:
            zi = z.iloc[i]
            if zi == zi and abs(zi) >= k:
                lag = a if zi < 0 else b
                j = i + 1
                while j < len(dates) - 1 and j - i < max_days and not ((zi < 0 and z.iloc[j] >= 0) or (zi > 0 and z.iloc[j] <= 0)):
                    j += 1
                e, x = px[lag].iloc[i], px[lag].iloc[j]
                pair = 0.5 * (px[a].iloc[j] / px[a].iloc[i] + px[b].iloc[j] / px[b].iloc[i]) - 1
                trades.append({"entry": dates[i], "exit": dates[j], "ticker": lag, "gross": x / e - 1, "pair": pair,
                               "in_px": e, "cost_in": "close", "cost_out": "close"})
                i = j + 1
            else:
                i += 1
        return trades
    bars = c15[c15["t"].isin([a, b])].pivot_table(index="ts", columns="t", values="close").dropna()
    vw = c15[c15["t"].isin([a, b])].pivot_table(index="ts", columns="t", values="vwap").reindex(bars.index)
    if len(bars) < 200:
        return trades
    lr = np.log(bars[a] / bars[b])
    win = 130
    z = (lr - lr.rolling(win).mean()) / lr.rolling(win).std()
    ts = list(bars.index)
    days = [s[:10] for s in ts]
    i = win
    while i < len(ts) - 2:
        zi = z.iloc[i]
        if zi == zi and abs(zi) >= k and ts[i][11:16] < "15:45":
            lag = a if zi < 0 else b
            e = vw[lag].iloc[i + 1] if vw[lag].iloc[i + 1] == vw[lag].iloc[i + 1] else bars[lag].iloc[i + 1]
            j = i + 2
            start_day = days[i + 1]
            while j < len(ts) - 1:
                same_day = days[j] == start_day
                closed = (zi < 0 and z.iloc[j] >= 0) or (zi > 0 and z.iloc[j] <= 0)
                held_days = len(set(days[i + 1:j + 1]))
                if not same_day and (closed or held_days > 5):
                    break
                j += 1
            j = min(j + 1, len(ts) - 1)  # the gap shows closed at bar j's close: sell during the next bar
            x = vw[lag].iloc[j] if vw[lag].iloc[j] == vw[lag].iloc[j] else bars[lag].iloc[j]
            ea = vw[a].iloc[i + 1] if vw[a].iloc[i + 1] == vw[a].iloc[i + 1] else bars[a].iloc[i + 1]
            eb = vw[b].iloc[i + 1] if vw[b].iloc[i + 1] == vw[b].iloc[i + 1] else bars[b].iloc[i + 1]
            xa = vw[a].iloc[j] if vw[a].iloc[j] == vw[a].iloc[j] else bars[a].iloc[j]
            xb = vw[b].iloc[j] if vw[b].iloc[j] == vw[b].iloc[j] else bars[b].iloc[j]
            pair = 0.5 * (xa / ea + xb / eb) - 1
            trades.append({"entry": pd.Timestamp(days[i + 1]), "exit": pd.Timestamp(days[j]), "ticker": lag, "gross": x / e - 1,
                           "pair": pair, "in_px": e, "cost_in": "mid", "cost_out": "mid"})
            i = j + 1
        else:
            i += 1
    return trades


def trade_net(tr, how="market"):
    """Net return after real costs (one round trip at the account size)."""
    sp = SP[0]
    day = tr["entry"]
    t = tr["ticker"]
    shares = max(1, int(EQUITY // tr["in_px"])) if tr["in_px"] else 1
    fees = (buy_fees(shares) + sell_fees(EQUITY, shares, day.year)) / EQUITY
    if how == "auction" and tr["cost_in"] == "close":
        spread = 0.0
    else:
        h = lambda w: half_spread(sp, t, day, "close" if w in ("close", "mid") else "open")
        spread = h(tr["cost_in"]) + h(tr["cost_out"])
    return tr["gross"] - spread - fees


def pair_stats(trades, how="market"):
    if not trades:
        return None
    df = pd.DataFrame(trades)
    df["net"] = [trade_net(r, how) for r in df.to_dict("records")]
    df["excess"] = df["net"] - df["pair"]
    out = {}
    for h, (a, b) in list(HALVES.items()) + [("all", ("2016-01-01", "2026-12-31"))]:
        d = df[(df["entry"] >= a) & (df["entry"] <= b)]
        if not len(d):
            out[h] = None
            continue
        byday = d.groupby("entry")[["net", "excess", "gross"]].mean()
        out[h] = {"trades": int(len(d)), "avg_gross_pct": round(float(d["gross"].mean()) * 100, 2),
                  "avg_net_pct": round(float(d["net"].mean()) * 100, 2), "avg_excess_pct": round(float(d["excess"].mean()) * 100, 2),
                  "win_share": round(float((d["net"] > 0).mean()), 2), "t_net": None if tstat(byday["net"]) is None else round(tstat(byday["net"]), 2),
                  "t_excess": None if tstat(byday["excess"]) is None else round(tstat(byday["excess"]), 2),
                  "t_gross": None if tstat(byday["gross"]) is None else round(tstat(byday["gross"]), 2)}
    return out


SP = [None, ""]


def passes(stats_by_half, key_t, key_avg, bar, bench=None):
    """Clears the luck bar overall and makes money in both halves after costs; with a benchmark (holding the same stock),
    it must also earn more per unit of worst drop than holding, in both halves."""
    if not stats_by_half or not stats_by_half.get("all"):
        return False
    al = stats_by_half["all"]
    halves = [stats_by_half.get(h) for h in HALVES]
    ok = bool(al.get(key_t) is not None and al[key_t] >= bar and all(h and (h.get(key_avg) or 0) > 0 for h in halves))
    if ok and bench is not None:
        for h in HALVES:
            s_, b_ = stats_by_half.get(h) or {}, bench.get(h) or {}
            rs = (s_.get("per_year_pct") or 0) / abs(s_.get("worst_drop_pct") or -1e-9)
            rb = (b_.get("per_year_pct") or 0) / abs(b_.get("worst_drop_pct") or -1e-9)
            if not (rs > rb):
                return False
    return ok


def main():
    import trialbox
    SP[0], SP[1] = spreads()
    c15 = candles15()
    dtab = day_table(c15)
    off = official_daily()
    me = minute_exec()
    split = split_returns(dtab, off)
    if me is not None:  # the 1-minute history's auction and 5-minute prices replace the daily ones where they exist
        split.update(split_exec(me))
    close_px = {t: g.set_index("date")["c"].to_dict() for t, g in dtab.groupby("t")}
    if off is not None:
        for t in off["close"].columns:
            close_px.setdefault(t, off["close"][t].dropna().to_dict())
    names = [t for t in CORE15 + ETFS if t in split and len(split[t]) > 250]
    res = {"built": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "costs": SP[1],
           "data": ("1-minute execution prices (data/labs/minute_exec) for " + ", ".join(sorted(set(me["t"]))) + "; " if me is not None else "")
                   + ("data/daily (Alpaca daily, adjusted)" if off is not None else "data/candles15 only (URA, URNM, NLR wait for data/daily)"),
           "halves": HALVES}
    # 1) where the gains come from
    where = {}
    for t in names:
        s = split[t]
        where[t] = {"night": per_half(s["night"], summ), "day": per_half(s["day"], summ),
                    "hold": per_half((1 + s["night"]) * (1 + s["day"]) - 1, summ),
                    "night_share_of_total": round(float(s["night"].sum() / (s["night"].sum() + s["day"].sum())), 2)
                    if (s["night"].sum() + s["day"].sum()) != 0 else None}
    res["where_gains_come_from"] = where
    # 2) strategies (trials)
    n_dn = 0
    strat = {}
    bar_dn = trialbox.bar(n=3 + 2 * 2 * len(names) + 6)
    for t in names:
        s = split[t]
        for how in ("auction", "market"):
            for regime in ("cash", "margin_pdt"):
                key = f"night_{t}_{how}_{regime}"
                strat[key] = per_half(account_night(s, t, close_px.get(t, {}), how, regime), summ)
                key = f"day_{t}_{how}_{regime}"
                strat[key] = per_half(account_day(s, t, close_px.get(t, {}), how, regime), summ)
            n_dn += 2  # night and day count once per execution style; the account regime is a constraint, not a choice
    # rotation: pick B (best night) and A (best day) on 2016-20 only, judge on 2021-26
    first = {t: ((where[t]["night"].get("2016-20") or {}).get("avg_bp"), (where[t]["day"].get("2016-20") or {}).get("avg_bp")) for t in names}
    nb = sorted([t for t in names if first[t][0] is not None], key=lambda t: -first[t][0])[:3]
    da = sorted([t for t in names if first[t][1] is not None], key=lambda t: -first[t][1])[:2]
    rot = {}
    for b in nb:
        for a in da:
            if a == b:
                continue
            for how in ("auction", "market"):
                for regime in ("cash", "margin_pdt"):
                    rot[f"day_{a}_night_{b}_{how}_{regime}"] = per_half(account_rotation(split[a], split[b], a, b, close_px.get(a, {}),
                                                                                         close_px.get(b, {}), how, regime), summ)
            n_dn += 1
    res["day_night_strategies"] = strat
    res["rotation"] = {"picked_on": "2016-20", "night_candidates": nb, "day_candidates": da, "results": rot}
    # 3) pairs (trials)
    pres = {}
    n_pairs = 0
    for a, b in PAIRS:
        for v, (freq, k) in PAIR_VARIANTS.items():
            tr = pair_trades(c15, dtab, a, b, freq, k)
            pres[f"{a}/{b} {v}"] = {"market": pair_stats(tr, "market"), "auction": pair_stats(tr, "auction") if freq == "daily" else None}
            n_pairs += 1
    res["pairs"] = pres
    bar_rv = trialbox.bar(n=16 + n_pairs)
    bar_dn = trialbox.bar(n=3 + n_dn)
    res["trials"] = {"overnight_vs_day": n_dn, "relative_value": n_pairs}
    res["luck_bars"] = {"overnight_vs_day": bar_dn, "relative_value": bar_rv}
    # verdicts: after costs, both halves, over the bar; before-cost-only winners go to the bench
    keep, bench_only = [], []
    for k_, v in strat.items():
        t_ = k_.split("_")[1]
        if passes(v, "t", "avg_bp", bar_dn, where[t_]["hold"]):
            keep.append(k_)
    for k_, v in rot.items():
        b_ = k_.split("_night_")[1].split("_")[0]
        if passes(v, "t", "avg_bp", bar_dn, where[b_]["hold"]):
            keep.append(k_)
    for k_, v in pres.items():
        st_ = v["market"]
        if passes(st_, "t_excess", "avg_net_pct", bar_rv):
            keep.append(k_)
        elif st_ and st_.get("all") and (st_["all"].get("t_gross") or 0) >= bar_rv and (st_["all"].get("avg_net_pct") or 0) <= 0:
            bench_only.append(k_)
    res["passed"] = keep
    res["before_costs_only"] = bench_only
    os.makedirs(OUTDIR, exist_ok=True)
    json.dump(res, open(os.path.join(OUTDIR, "round99_results.json"), "w"), indent=1, default=str)
    report(res)
    return res


def report(res):
    L = [f"# Round 99: pairs and day vs night on official data ({res['built']})", "",
         f"Costs: {res['costs']}. Data: {res['data']}. Halves 2016-20 and 2021-26. Luck bars: day/night t >= "
         f"{res['luck_bars']['overnight_vs_day']}, pairs t >= {res['luck_bars']['relative_value']}.", "",
         "## Where the gains come from (average per session, basis points)", "",
         "| Stock | night 16-20 | night 21-26 | day 16-20 | day 21-26 | share overnight |", "|---|---|---|---|---|---|"]
    for t, w in res["where_gains_come_from"].items():
        g = lambda side, h: (w[side].get(h) or {}).get("avg_bp")
        L.append(f"| {t} | {g('night', '2016-20')} | {g('night', '2021-26')} | {g('day', '2016-20')} | {g('day', '2021-26')} | {w['night_share_of_total']} |")
    L += ["", f"Passed (after costs, both halves, over the luck bar; day/night also had to beat holding the stock on return per "
              f"worst drop): {', '.join(res['passed']) or 'none'}.",
          f"Worked only before costs (to the bench): {', '.join(res['before_costs_only']) or 'none'}.", ""]
    open(os.path.join(OUTDIR, "round99_report.md"), "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    r = main()
    print(json.dumps({k: r[k] for k in ("costs", "data", "trials", "luck_bars", "passed", "before_costs_only")}, indent=1, default=str))
