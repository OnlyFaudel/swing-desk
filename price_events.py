"""Price action as events: what each stock's own trading did (spikes, gaps, new highs/lows, volume surges, losing
streaks, panic days), rebuilt daily from prices since 2019, so the discovery engine tests them with the same strict rules
as the news. memory/price_events.json"""
import json, os

import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(ROOT, "memory", "price_events.json")


def build(tickers, start="2006-01-01"):
    import yfshim as yf
    px = yf.download(list(tickers) + ["SPY"], start=start, auto_adjust=True, progress=False)
    C, O, V = px["Close"], px["Open"], px["Volume"]
    R = C.pct_change()
    ev = []
    for t in tickers:
        c, r, o, v = C[t], R[t], O[t], V[t]
        peer = R[[x for x in tickers if x != t]].median(axis=1)
        sig = r.rolling(60).std().shift(1)
        hi52, lo52 = c.rolling(252).max().shift(1), c.rolling(252).min().shift(1)
        gap = o / c.shift(1) - 1
        vr = v / v.rolling(20).mean().shift(1)
        down3 = (r < 0) & (r.shift(1) < 0) & (r.shift(2) < 0)
        rules = {
            "price_spike_up_alone": (r >= 2.5 * sig) & (peer.abs() < sig) & (R.SPY.abs() < 0.01),
            "price_drop_alone": (r <= -2.5 * sig) & (peer.abs() < sig) & (R.SPY.abs() < 0.01),
            "price_sector_selloff": (peer <= -0.04) & (R.SPY > -0.015),
            "price_market_panic": R.SPY <= -0.02,
            "price_new_52w_high": c > hi52,
            "price_new_52w_low": c < lo52,
            "price_gap_down_5": gap <= -0.05,
            "price_gap_up_5": gap >= 0.05,
            "price_volume_3x": vr >= 3,
            "price_3_down_days": down3 & (c / c.shift(3) - 1 <= -0.06),
        }
        for typ, m in rules.items():
            m = m.fillna(False)
            for d in m.index[m.values]:
                if str(d.date()) < "2007-01-01":
                    continue
                ev.append({"ticker": t, "date": str(d.date()), "title": f"{t}: {typ.replace('price_', '').replace('_', ' ')} ({r[d] * 100:+.1f}% that day)",
                           "type": typ, "source": "prices", "r0": None, "r1": None, "r5": None, "r20": None, "r60": None, "x5": None, "x20": None})
    ev += _macro(tickers, start)
    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    json.dump(ev, open(PATH, "w"), separators=(",", ":"))
    return len(ev)


MACRO = {"NG=F": ("natural gas", 0.05), "CL=F": ("oil", 0.04), "DX-Y.NYB": ("the dollar", 0.008), "^TNX": ("the 10-year yield", None), "^VIX": ("the VIX fear gauge", None)}
# official stand-ins on Alpaca (Faudel, Nov 29 2026): same event names, same size of move. IEF (7-10 year Treasuries,
# about 7.5 years of duration) falls about 0.75% when the 10-year yield rises 10 basis points, so its sign is flipped.
ETF_MACRO = {"UNG": ("natural gas", 0.05, 1), "USO": ("oil", 0.04, 1), "UUP": ("the dollar", 0.008, 1), "IEF": ("the 10-year yield", 0.0075, -1)}
OFFICIAL_FROM = "2016-01-01"  # Alpaca's history starts here; the futures-based events before it are kept as they were


def _macro_etf(tickers, start):
    """The same macro events from the ETF stand-ins (and the VIX from Cboe), 2016 on."""
    import yfshim as yf
    px = yf.download(list(ETF_MACRO) + ["^VIX"], start=max(start, OFFICIAL_FROM), auto_adjust=True, progress=False)["Close"]
    out = []
    for sym, (name, thr, sign) in list(ETF_MACRO.items()) + [("^VIX", ("the VIX fear gauge", None, 1))]:
        if sym not in px:
            continue
        s_ = px[sym].dropna()
        ch = s_.pct_change()
        if sym == "^VIX":
            moves = {"up": ch >= 0.20, "down": ch <= -0.15}
        elif sign < 0:
            moves = {"up": ch <= -thr, "down": ch >= thr}  # IEF down = yields up
        else:
            moves = {"up": ch >= thr, "down": ch <= -thr}
        key = name.split()[-1].replace("-", "")
        for way, m in moves.items():
            for d in m.index[m.fillna(False).values]:
                title = (f"Big day for {name}: {way} ({sym} {ch[d] * 100:+.2f}%"
                         + (f", about {-ch[d] / 0.075 * 100:+.0f} bp" if sym == "IEF" else "") + ")")
                for t in list(tickers) + ["_basket"]:
                    out.append({"ticker": t, "date": str(d.date()), "title": title, "type": f"macro_{key}_{way}", "source": f"markets ({sym}, Alpaca)",
                                "r0": None, "r1": None, "r5": None, "r20": None, "r60": None, "x5": None, "x20": None})
    return out


EIA_EVENTS = {"gas": ("natural gas", 0.05, "Henry Hub spot"), "oil": ("oil", 0.04, "WTI spot")}


def _eia_events(tickers, start):
    """Gas and oil from EIA's official daily prices (keyed.py; Faudel, Nov 30 2026: "switch gas and oil to EIA's official
    prices"): Henry Hub and WTI spot (EIA's NYMEX futures series stop in April 2024), same event names and sizes. Returns
    (events, last EIA day per key), or (None, {}) while the EIA history isn't there."""
    try:
        import keyed
    except Exception:
        return None, {}
    out, last = [], {}
    for key, (name, thr, label) in EIA_EVENTS.items():
        s = keyed.series(keyed.EVENT_SERIES[key])
        if s is None or len(s) < 500:
            return None, {}
        prev = s.shift(1)
        ch = s / prev - 1
        ch[(s <= 0) | (prev <= 0)] = float("nan")  # WTI traded below zero on Apr 20, 2020: no % move from or to a negative price
        ch = ch[ch.index >= max(start, "2006-01-01")]
        last[key] = str(s.index[-1].date())
        for way, m in (("up", ch >= thr), ("down", ch <= -thr)):
            for d in m.index[m.fillna(False).values]:
                if str(d.date()) < "2007-01-01":
                    continue
                title = f"Big day for {name}: {way} ({label} {ch[d] * 100:+.1f}%, EIA)"
                for t in list(tickers) + ["_basket"]:
                    out.append({"ticker": t, "date": str(d.date()), "title": title, "type": f"macro_{key}_{way}", "source": "EIA (official)",
                                "r0": None, "r1": None, "r5": None, "r20": None, "r60": None, "x5": None, "x20": None})
    return out, last


ALPACA_FILL = {"gas": "UNG", "oil": "USO"}


def _alpaca_fill(tickers, last):
    """The days after EIA's last published day: the UNG and USO stand-ins from Alpaca, whatever the data mode (Faudel, Nov 30
    2026: "For the recent days EIA hasn't published yet, use the USO and UNG stand-ins from Alpaca, not Yahoo. EIA fills
    in the history once it catches up."). Same event names and sizes; replaced by EIA's own days at the next rebuild after
    EIA posts them."""
    import datetime as dt
    import yfshim
    try:
        since = dt.date.fromisoformat(min(last.values())) - dt.timedelta(days=10)
        px = yfshim._official_download(list(ALPACA_FILL.values()), start=str(since), auto_adjust=True)["Close"]
    except Exception as e:
        print("alpaca fill", type(e).__name__, str(e)[:120])
        return []
    out = []
    for key, sym in ALPACA_FILL.items():
        if sym not in px:
            continue
        name, thr, _ = EIA_EVENTS[key]
        s_ = px[sym].dropna()
        ch = s_.pct_change()
        for way, m in (("up", ch >= thr), ("down", ch <= -thr)):
            for d in m.index[m.fillna(False).values]:
                if str(d.date()) <= last[key]:
                    continue
                title = f"Big day for {name}: {way} ({sym} {ch[d] * 100:+.1f}%, Alpaca, until EIA posts the day)"
                for t in list(tickers) + ["_basket"]:
                    out.append({"ticker": t, "date": str(d.date()), "title": title, "type": f"macro_{key}_{way}",
                                "source": f"markets ({sym}, Alpaca)", "r0": None, "r1": None, "r5": None, "r20": None, "r60": None,
                                "x5": None, "x20": None})
    return out


def _with_eia(out, tickers, start, mode):
    """Gas and oil: EIA's official prices up to EIA's last published day; the days after it (EIA posts about weekly) from
    the UNG and USO stand-ins on Alpaca until EIA catches up. The other source's gas and oil events are dropped."""
    eia, last = _eia_events(tickers, start)
    if eia is None:
        return out, False
    keep = [e for e in out if not e.get("type", "").startswith(tuple(f"macro_{k}_" for k in EIA_EVENTS))]
    if mode == "compare":  # side by side: does EIA flag the same big days as the futures (Yahoo)?
        try:
            import yfshim as yf
            for k in EIA_EVENTS:
                a = {(e["date"], e["type"]) for e in out if e["ticker"] == "_basket" and e["type"].startswith(f"macro_{k}_")
                     and OFFICIAL_FROM <= e["date"] <= last[k]}
                b = {(e["date"], e["type"]) for e in eia if e["ticker"] == "_basket" and e["type"].startswith(f"macro_{k}_")
                     and e["date"] >= OFFICIAL_FROM}
                j = len(a & b) / max(1, len(a | b))
                yf._note("eia_macro", True, f"{k}: Yahoo futures {len(a)} big days since 2016, EIA {len(b)}, same day {len(a & b)} ({j:.0%})")
            yf._flush()
        except Exception as e:
            print("eia compare", e)
    return keep + eia + _alpaca_fill(tickers, last), True


def _macro(tickers, start):
    """The economy's big daily moves, attached to every stock (so the engine can see which group they help or hurt) and
    to the basket: gas sets power prices (CEG/VST/TLN), rates hit builders and miners raising money, the dollar and oil move commodities.
    Gas and oil come from EIA's official daily prices once its history is in (keyed.py), whatever the data source mode,
    and from UNG and USO on Alpaca for the days EIA hasn't posted yet.
    After the switch off Yahoo: the ETF stand-ins from 2016 for the dollar and the 10-year, the futures-based events
    before 2016 kept as they were; until then the futures (Yahoo), with the ETF version compared day by day."""
    import yfshim as yf
    if yf.mode("macro_events") == "official":
        try:
            old = [e for e in json.load(open(PATH)) if e.get("type", "").startswith("macro_") and e["date"] < OFFICIAL_FROM]
        except Exception:
            old = []
        return _with_eia(old + _macro_etf(tickers, start), tickers, start, "official")[0]
    return _with_eia(_macro_futures(tickers, start), tickers, start, yf.mode("macro_events"))[0]


def _macro_futures(tickers, start):
    import yfshim as yf
    px = yf.download(list(MACRO), start=start, auto_adjust=True, progress=False)["Close"]
    out = []
    for sym, (name, thr) in MACRO.items():
        s = px[sym].dropna()
        if sym == "^TNX":
            ch = s.diff()  # in yield points: 0.10 = 10 basis points
            moves = {"up": ch >= 0.10, "down": ch <= -0.10}
        elif sym == "^VIX":
            ch = s.pct_change()
            moves = {"up": ch >= 0.20, "down": ch <= -0.15}
        else:
            ch = s.pct_change()
            moves = {"up": ch >= thr, "down": ch <= -thr}
        key = name.split()[-1].replace("-", "")
        for way, m in moves.items():
            for d in m.index[m.fillna(False).values]:
                if str(d.date()) < "2007-01-01":
                    continue
                title = f"Big day for {name}: {way} ({ch[d] * (1 if sym == '^TNX' else 100):+.2f}{'' if sym == '^TNX' else '%'})"
                for t in list(tickers) + ["_basket"]:
                    out.append({"ticker": t, "date": str(d.date()), "title": title, "type": f"macro_{key}_{way}", "source": "markets",
                                "r0": None, "r1": None, "r5": None, "r20": None, "r60": None, "x5": None, "x20": None})
    if yf.mode("macro_events") == "compare":  # side by side: do the ETFs flag the same big days as the futures (2016 on)?
        try:
            a = {(e["date"], e["type"]) for e in out if e["ticker"] == "_basket" and e["date"] >= OFFICIAL_FROM}
            b = {(e["date"], e["type"]) for e in _macro_etf(tickers, start) if e["ticker"] == "_basket" and not e["type"].startswith("macro_gauge")}
            a = {x for x in a if not x[1].startswith("macro_gauge")}
            for kind in sorted({k for _, k in a | b}):
                aa, bb = {d for d, k in a if k == kind}, {d for d, k in b if k == kind}
                j = len(aa & bb) / max(1, len(aa | bb))
                yf._note("macro_events", j >= 0.6, f"{kind}: futures {len(aa)} days, ETF {len(bb)}, same day {len(aa & bb)} ({j:.0%})")
            yf._flush()
        except Exception as e:
            yf._note("macro_events", False, error=f"{type(e).__name__}: {str(e)[:120]}")
    return out


if __name__ == "__main__":
    print(build(["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]))


def today(data, tickers):
    """Today's price events from the live daily bars (the bot's own data), with the same rules as build()."""
    import pandas as pd
    if "SPY" not in data:
        return []
    C = pd.DataFrame({t: data[t].Close for t in list(tickers) + ["SPY"] if t in data}).dropna(how="all")
    O = pd.DataFrame({t: data[t].Open for t in tickers if t in data}); V = pd.DataFrame({t: data[t].Volume for t in tickers if t in data})
    R = C.pct_change(); d = C.index[-1]; out = []
    for t in tickers:
        if t not in C or len(C[t].dropna()) < 260:
            continue
        c, r = C[t], R[t]
        peer = R[[x for x in tickers if x != t and x in R]].median(axis=1)
        sig = r.iloc[-61:-1].std()
        flags = {
            "price_spike_up_alone": r[d] >= 2.5 * sig and abs(peer[d]) < sig and abs(R.SPY[d]) < 0.01,
            "price_drop_alone": r[d] <= -2.5 * sig and abs(peer[d]) < sig and abs(R.SPY[d]) < 0.01,
            "price_sector_selloff": peer[d] <= -0.04 and R.SPY[d] > -0.015,
            "price_market_panic": R.SPY[d] <= -0.02,
            "price_new_52w_high": c[d] > c.iloc[-253:-1].max(),
            "price_new_52w_low": c[d] < c.iloc[-253:-1].min(),
            "price_gap_down_5": O[t][d] / c.iloc[-2] - 1 <= -0.05,
            "price_gap_up_5": O[t][d] / c.iloc[-2] - 1 >= 0.05,
            "price_volume_3x": V[t][d] >= 3 * V[t].iloc[-21:-1].mean(),
            "price_3_down_days": (r.iloc[-3:] < 0).all() and c[d] / c.iloc[-4] - 1 <= -0.06,
        }
        out += [{"ticker": t, "date": str(d.date()), "title": f"{t}: {k.replace('price_', '').replace('_', ' ')} ({r[d] * 100:+.1f}% today)", "type": k}
                for k, ok in flags.items() if bool(ok)]
    return out
