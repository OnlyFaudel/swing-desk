"""Builds the whole-account simulator's /tmp files from OFFICIAL prices (Hunter, req-sim-official, 2026-12-01).

Replaces research/round64_data.py (Yahoo). Faudel, Nov 30: "keep yfinance out of all new work, since we're moving off
Yahoo. Use Alpaca and the official sources." No network, no keys: everything comes from officialdaily.load(), i.e.
data/daily/ (Alpaca full-market SIP daily bars, 2016 on, plus Cboe ^VIX, Treasury DGS3MO/DGS10, EIA HENRYHUB/WTI).

Run once in a fresh environment:  python3 research/round64_data_official.py [--force]
Then:  WIDE=1 RES=0.1 SLOTSWAP=sharp GMIN=0.06 MUT=psize=0.75 python3 research/round64_darwin_sweep.py

Files (same names and column layout as the Yahoo builder: yfinance-style MultiIndex columns (field, ticker)):
  /tmp/sz/daily_max.pkl  DAILY list, Open/High/Low/Close/Volume, TOTAL-RETURN adjusted like Yahoo's auto_adjust:
                         Close = cumulative product of the official adjusted `ret`, anchored so the last close equals the
                         last traded close; Open/High/Low scaled by the same factor; Volume = traded dollar volume / the
                         adjusted close, so Close*Volume (the sweep's $5M liquidity test) is the real traded dollar volume.
  /tmp/sz/cross.pkl      'Close' for AMZN GOOGL META MSFT NVDA SMH URA XLU (adjusted as above) and, kept under the Yahoo
                         names so old scripts still run: ^VIX = Cboe's own VIX close; ^TNX = DGS10 (10-year Treasury yield,
                         %, same units as Yahoo's ^TNX); NG=F = HENRYHUB and CL=F = WTI (EIA SPOT prices, not the front
                         futures: close but not identical, and spot has no roll gaps). Left out, no official daily source
                         here: HG=F (copper futures), KAP.L (Kazatomprom London GDRs), SRUUF (Sprott trust, over the counter).
                         No live rule reads them; the only cross.pkl reader that does is research/round3_calendar_tests.py
                         (KAP.L, an old calendar study), which will stop with a KeyError.
  /tmp/wide/wide.pkl     WIDE list (tier-2 big stocks), Close/Low/Volume (+Open/High) like Yahoo's auto_adjust=False:
                         split-adjusted only (Yahoo's "unadjusted" Close is split-adjusted), dividends and spin-offs NOT
                         adjusted. A split is a day where the traded close and the adjusted return disagree by a clean
                         ratio (2:1, 3:2, 1:10 ...); anything else (spin-offs such as GE 2023/2024, DD, EXC-CEG 2022) stays
                         a raw price move, as on Yahoo. WIDEADJ=1 builds it total-return instead (a check).
  /tmp/wide/sso.pkl      'SPY', 'SSO' (adjusted) and '^IRX' = DGS3MO (3-month Treasury yield, %, the sweep divides by
                         100*252 as it did for Yahoo's 13-week T-bill rate). If DGS3MO is not in data/daily yet, ^IRX is
                         written as 0 and the script says so loudly (parking below the 200-day then earns nothing).

History starts 2016-01 (Alpaca's first month), so the S&P 200-day average exists from about 2016-10-20: the sweep starts
there and reports the halves 2016-20 and 2021-26 (no 2008-15 half until Faudel picks a source for older history).
Ticker renames: Block's SQ history in data/daily ends 2025-01-17 (renamed XYZ); XYZ was appended to
research/official_universe.json on 2026-12-01 and, once the bot has fetched it, is spliced onto SQ (RENAMES). X (US Steel,
bought by Nippon Steel, last day 2025-06-17) and MDC (bought 2024-04-18) end at their last trading day, as on Yahoo.
CEIX is not in the simulator's lists.
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import officialdaily as od  # noqa: E402

src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "round64_data.py")).read()
_ns = {}
exec(src[src.index("DAILY = "):src.index("def _get")], _ns)  # the same ticker lists as the Yahoo builder
DAILY, WIDE = _ns["DAILY"], _ns["WIDE"]
CROSS_STOCKS = [t for t in _ns["CROSS"] if not t.startswith("^") and "=" not in t and "." not in t and t != "SRUUF"]
MACRO = {"^VIX": "^VIX", "^TNX": "DGS10", "NG=F": "HENRYHUB", "CL=F": "WTI"}
LEFT_OUT = ["HG=F", "KAP.L", "SRUUF"]
FORCE = "--force" in sys.argv


RENAMES = {"SQ": "XYZ"}  # old ticker -> new ticker: the new one's rows continue the old column


def _raw(tickers):
    extra = [RENAMES[t] for t in tickers if t in RENAMES]
    f = {k: od.load(list(tickers) + extra, None, None, k) for k in ("open", "high", "low", "close", "volume", "ret")}
    for old, new in RENAMES.items():
        for k, v in f.items():
            if old in v.columns and new in v.columns:
                v[old] = v[old].combine_first(v[new])
            if new in v.columns and new not in tickers:
                f[k] = v = v.drop(columns=[new])
    idx = f["close"].index
    return {k: v.reindex(index=idx) for k, v in f.items()}


def _total_return(f):
    """Yahoo auto_adjust=True look-alike from the official adjusted returns."""
    c, r = f["close"], f["ret"]
    have = c.notna()
    g = (1 + r.where(have).fillna(0)).where(have).cumprod()  # NaN before listing / after delisting
    last_raw = c.ffill().iloc[-1]
    last_g = g.ffill().iloc[-1]
    adj = g * (last_raw / last_g)
    k = adj / c
    return {"Close": adj, "Open": f["open"] * k, "High": f["high"] * k, "Low": f["low"] * k,
            "Volume": (f["close"] * f["volume"]) / adj}


def _clean_ratio(x):
    if not np.isfinite(x) or x <= 0:
        return False
    r = x if x >= 1 else 1 / x
    if r < 1.3:
        return False
    return abs(r - round(r * 2) / 2) <= 0.005 * r


def _split_only(f):
    """Yahoo auto_adjust=False look-alike: split-adjusted, dividends and spin-offs left in."""
    c, r = f["close"], f["ret"]
    fac = (1 + r) * c.ffill().shift(1) / c
    s = fac.apply(lambda col: col.map(lambda x: x if _clean_ratio(x) else 1.0)).fillna(1.0)
    later = s[::-1].cumprod()[::-1].shift(-1).fillna(1.0)  # product of split factors after each day
    splits = [(t, d.date(), round(float(s.at[d, t]), 3)) for t in s.columns for d in s.index[(s[t] != 1).values]]
    out = {"Close": c / later, "Open": f["open"] / later, "High": f["high"] / later, "Low": f["low"] / later,
           "Volume": f["volume"] * later}
    return out, splits


def _mi(d):
    return pd.concat(d, axis=1)  # columns (field, ticker), like yf.download


def _save(path, df):
    if os.path.exists(path) and not FORCE:
        print("have", path, "(use --force to rebuild)")
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    df.to_pickle(path)
    print("wrote", path, df.shape, df.index[0].date(), "to", df.index[-1].date())


def main():
    allc = od.load(None, None, None, "close")
    have = set(allc.columns)
    # Dec 8 2026 (Hunter): outside series come late (CLAUDE.md, Dec 7). By default the macro columns (^VIX, DGS10,
    # DGS3MO, HENRYHUB, WTI) are read with od.known(), i.e. moved to the first evening each value was really public
    # (officialdaily.AVAILABLE: VIX 1 session, yields 0, EIA spot 6). LOADMACRO=1 keeps the old same-day load() values.
    if os.environ.get("LOADMACRO") != "1":
        mk = [c for c in list(MACRO.values()) + ["DGS3MO"] if c in have]
        km = od.known(["SPY"] + mk, None, None, "close")
        for c in mk:
            allc[c] = km[c].reindex(allc.index)
        print("macro columns read with officialdaily.known():", {c: od.AVAILABLE.get(c) for c in mk})
    else:
        print("LOADMACRO=1: macro columns read with load() (same-day values, the pre-Dec 7 way)")
    miss = sorted(set(DAILY + WIDE + CROSS_STOCKS + ["SPY", "SSO"]) - have)
    print("tickers missing from data/daily:", miss or "none")

    f = _raw([t for t in DAILY if t in have])
    _save("/tmp/sz/daily_max.pkl", _mi(_total_return(f)))

    fc = _raw([t for t in CROSS_STOCKS if t in have])
    cross = _total_return(fc)["Close"]
    for yname, oname in MACRO.items():
        s = allc[oname] if oname in allc.columns else None
        if s is None or s.dropna().empty:
            print(f"WARNING: {oname} (for {yname}) is not in data/daily yet; column left out")
            continue
        cross[yname] = s.reindex(cross.index.union(s.dropna().index))
    cross = cross.sort_index()
    print("cross.pkl left out (no official daily source here):", LEFT_OUT)
    _save("/tmp/sz/cross.pkl", _mi({"Close": cross}))

    fw = _raw([t for t in WIDE if t in have])
    if os.environ.get("WIDEADJ") == "1":
        w = _total_return(fw)
        print("wide.pkl: TOTAL-RETURN closes (WIDEADJ=1 check)")
    else:
        w, splits = _split_only(fw)
        print(f"wide.pkl: split-adjusted only, {len(splits)} splits found:", splits)
    _save("/tmp/wide/wide.pkl", _mi(w))

    fs = _raw(["SPY", "SSO"])
    z = _total_return(fs)["Close"]
    if "DGS3MO" in allc.columns and allc["DGS3MO"].notna().any():
        z["^IRX"] = allc["DGS3MO"].reindex(z.index).ffill()
        print("sso.pkl: ^IRX = DGS3MO (Treasury 3-month yield, %)")
    else:
        z["^IRX"] = 0.0
        print("WARNING: DGS3MO is not in data/daily yet: ^IRX written as 0, so T-bill parking earns nothing. "
              "Rebuild with --force once the bot's Treasury refill has run.")
    _save("/tmp/wide/sso.pkl", z)


if __name__ == "__main__":
    main()
