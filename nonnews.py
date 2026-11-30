"""When no story explains a move, check what else could have (Faudel, Nov 29 2026, #7): "check what else could have moved
the stock: fund and ETF flows, options expiring, index changes, a big holder selling, or a whole group moving together.
Never make up a cause."

check(tickers, day) runs free checks and returns findings with their evidence; an empty list means none of them fit.
Each finding is a candidate, not a verdict: the Hunter and the team weigh it.
  group_move      the whole group (or the whole basket) moved the same way the same day
  etf_flows       heavy trading in the uranium/nuclear ETFs that hold the stock (URA, URNM, NLR, URNJ): volume 2x+ normal
  options_expiry  monthly options expiry (third Friday), quarterly "triple witching", or the session before or after
  index_change    a known index rebalance window (S&P quarterly, Russell, MSCI)
  holder_selling  insider sales, 13D/13G changes, share registrations or offerings filed around that day (SEC filings we saved)
  closing_block   an outsized burst of trading in one minute or in the closing auction (1-minute prices on the VM disk)
"""
import datetime as dt
import glob
import gzip
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
ETFS = ["URA", "URNM", "NLR", "URNJ"]


def _third_friday(y, m):
    d = dt.date(y, m, 15)
    return d + dt.timedelta(days=(4 - d.weekday()) % 7)


def _expiry(day):
    tf = _third_friday(day.year, day.month)
    if abs((day - tf).days) <= 1 or (day.weekday() == 0 and (day - tf).days == 3):
        quad = day.month in (3, 6, 9, 12)
        return {"kind": "options_expiry", "evidence": f"{'quarterly triple-witching' if quad else 'monthly'} options expiry on {tf}"
                + (" (also the S&P quarterly rebalance)" if quad else "")}
    return None


def _index(day):
    out = []
    tf = _third_friday(day.year, day.month)
    if day.month in (3, 6, 9, 12) and abs((day - tf).days) <= 1:
        out.append("S&P quarterly rebalance (third Friday)")
    if day.month == 6 and day.day >= 20:
        out.append("Russell reconstitution window (late June)")
    if day.month == 12 and day.day >= 8 and day.year >= 2026:
        out.append("Russell December reconstitution window (semi-annual from 2026)")
    if day.month in (5, 11) and day.day >= 24:
        out.append("MSCI semi-annual review window (end of May/November)")
    if day.month in (2, 8) and day.day >= 24:
        out.append("MSCI quarterly review window")
    return {"kind": "index_change", "evidence": "; ".join(out)} if out else None


def _group(tickers, day, px):
    import discovery
    out = []
    for t in tickers:
        grp = next((g for g in discovery.GROUPS.values() if t in g), None)
        if not grp or px is None or t not in px:
            continue
        r = px.pct_change() * 100
        if day not in r.index:
            continue
        mine = float(r.loc[day, t])
        mates = [float(r.loc[day, g]) for g in grp if g != t and g in r and r.loc[day, g] == r.loc[day, g]]
        if len(mates) >= 2:
            avg = sum(mates) / len(mates)
            if abs(mine) > 0 and (avg / mine) >= 0.6:
                out.append(f"{t} {mine:+.1f}% while its group averaged {avg:+.1f}% the same day")
    return {"kind": "group_move", "evidence": "; ".join(out)} if out else None


def _etf(day):
    try:
        import yfinance as yf
        v = yf.download(ETFS, start=str(day - dt.timedelta(days=45)), end=str(day + dt.timedelta(days=1)), progress=False)["Volume"]
        hits = []
        for e in ETFS:
            s = v[e].dropna() if e in v else None
            if s is None or len(s) < 21 or s.index[-1].date() != day:
                continue
            ratio = float(s.iloc[-1] / s.iloc[-21:-1].mean())
            if ratio >= 2:
                hits.append(f"{e} traded {ratio:.1f}x its normal volume")
        return {"kind": "etf_flows", "evidence": "; ".join(hits)} if hits else None
    except Exception as e:
        print("nonnews etf", e)
        return None


def _filings(tickers, day):
    """SEC filings we saved in the vault within a day of the move that hint at holders selling or new shares."""
    hits = []
    for d in (day - dt.timedelta(days=1), day):
        p = os.path.join(ROOT, "data", "vault", f"{d}.jsonl.gz")
        raw = os.path.join(ROOT, ".vault_raw", f"{d}.jsonl")
        for path, op in ((p, gzip.open), (raw, open)):
            if not os.path.exists(path):
                continue
            try:
                with op(path, "rt") as fh:
                    for line in fh:
                        x = json.loads(line)
                        if x.get("k") != "filing":
                            continue
                        tk = x.get("tk") or []
                        title = str(x.get("t", ""))
                        if any(t in tk for t in tickers) and any(w in title for w in ("Form 4", "SC 13D", "SC 13G", "S-3", "424B", "13D", "13G", "144")):
                            hits.append(f"{d}: {title[:90]}")
            except Exception:
                continue
    return {"kind": "holder_selling", "evidence": "; ".join(sorted(set(hits))[:5])} if hits else None


def _blocks(tickers, day):
    try:
        import bigdata
        import pandas as pd
        p = os.path.join(bigdata.BIG, "candles1", str(day.year), f"{day}.csv.gz")
        if not os.path.exists(p):
            return None
        d = pd.read_csv(p)
        out = []
        for t in tickers:
            g = d[d.t == t]
            if len(g) < 100:
                continue
            reg = g[(g.ts.str[11:] >= "09:30") & (g.ts.str[11:] < "16:00")]
            if reg.empty:
                continue
            top = reg.sort_values("volume").iloc[-1]
            share = top.volume / reg.volume.sum()
            close = reg[reg.ts.str[11:] >= "15:50"].volume.sum() / reg.volume.sum()
            if share >= 0.08:
                out.append(f"{t}: {share:.0%} of the day's volume traded in one minute ({top.ts[11:]})")
            if close >= 0.25:
                out.append(f"{t}: {close:.0%} of the day's volume in the last 10 minutes (closing auction/imbalance)")
        return {"kind": "closing_block", "evidence": "; ".join(out)} if out else None
    except Exception as e:
        print("nonnews blocks", e)
        return None


def check(tickers, day, px=None):
    """Free checks for non-news causes of a move on `day` (date or 'YYYY-MM-DD'). Returns a list of findings."""
    day = dt.date.fromisoformat(str(day)[:10])
    tickers = [t for t in tickers if t]
    found = []
    for f in (_expiry(day), _index(day), _filings(tickers, day), _blocks(tickers, day)):
        if f:
            found.append(f)
    if px is not None:
        import pandas as pd
        g = _group(tickers, pd.Timestamp(day), px)
        if g:
            found.append(g)
    e = _etf(day)
    if e:
        found.append(e)
    return found
