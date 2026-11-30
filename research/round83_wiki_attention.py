"""Round 83 (Creator, thread 5: data scout -> testable feed). Wikipedia page views as a free, official attention gauge.

Why: our live rules buy sharp falls and panics. Whether a fall comes with a crowd rushing to read about the company
(an attention spike) may separate "hype unwinding" falls from "quiet" falls, and attention spikes on their own may be
followed by giving the gains back. Wikipedia daily page views are public, CC0, no key, per article since mid-2015.

Official source: Wikimedia Analytics API (AQS), documented at
  https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/examples/page-metrics.html
  pattern  https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/{project}/{access}/{agent}/{article}/daily/{start}/{end}
  policy   https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/documentation/access-policy.html
           (a descriptive User-Agent with contact is required; no fixed rate limit, send one request at a time)
Titles are resolved first through the MediaWiki action API (redirects followed), so a renamed article is still found.

No look-ahead: a UTC day ends at 7-8 pm New York time, after the close, and the day's counts are published later.
So views for UTC day D are only used from the close of the first session AFTER D.
  spike test : day D views >= 3x the median of the 60 days before and >= 300 views. Buy at the close of the first session
               after D; stock minus SPY after 5 and 20 sessions, minus 0.2% cost. One event per stock per 20 sessions.
               Split by the stock's move on D (spike on a rise vs on a fall). Baseline: same stocks, any day.
  drop filter: the live sharp-drop entry (5-session fall <= -15%, price > $3, 20-day dollar volume > $5M, buy at the
               close, sell at +10% or after 10 sessions, 0.2% cost). "Hot" = any day in the 5 UTC days before the signal
               day with views >= 2x their 60-day median. Hot vs quiet, trades averaged per signal day (clustered by day).
  sector     : sum of views of the sector articles (Uranium, Nuclear power, Small modular reactor, ...) >= 2x its 60-day
               median -> equal-weight nuclear basket minus SPY over the next 20 sessions.
Eras: 2015-07..2018 (the house's first era is cut short: no per-article data before July 2015) and 2019-26.

Modes
  python3 research/round83_wiki_attention.py download   # VM: needs wikimedia.org + en.wikipedia.org (cloud runs are refused)
  python3 research/round83_wiki_attention.py test       # price test from $SCR/views.csv (prices from Yahoo via yfinance)
  python3 research/round83_wiki_attention.py selftest   # runs the test on synthetic views (plumbing check only, no evidence)
Output: $SCR/views.csv, $SCR/titles.json and research/round83_wiki_attention.json (the next Creator run turns it into a fact).
"""
import json, os, sys, time, urllib.parse
import numpy as np, pandas as pd

SCR = os.environ.get("SCR", "/tmp/r83")
os.makedirs(SCR, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "SwingDeskResearch/1.0 (swingdesk.bot@gmail.com) python-requests"}
START, END = "20150701", pd.Timestamp.now("UTC").strftime("%Y%m%d")

# candidate English Wikipedia titles per ticker; the first one that resolves (after redirects) wins
TITLES = {
    "CCJ": ["Cameco"], "NXE": ["NexGen Energy"], "UEC": ["Uranium Energy Corp", "Uranium Energy"],
    "DNN": ["Denison Mines"], "UUUU": ["Energy Fuels"], "LEU": ["Centrus Energy"], "BWXT": ["BWX Technologies"],
    "CEG": ["Constellation Energy"], "VST": ["Vistra Corp", "Vistra Energy"], "TLN": ["Talen Energy"],
    "OKLO": ["Oklo Inc.", "Oklo (company)"], "SMR": ["NuScale Power"], "NNE": ["Nano Nuclear Energy", "NANO Nuclear Energy"],
    "LTBR": ["Lightbridge Corporation", "Lightbridge (company)"], "URG": ["Ur-Energy"], "NRG": ["NRG Energy"],
}
SECTOR = ["Uranium", "Nuclear power", "Small modular reactor", "Nuclear power in the United States", "Uranium market"]
NUC = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]


def _session():
    import requests
    s = requests.Session(); s.headers.update(UA); return s


def resolve(S, cands):
    for c in cands:
        try:
            j = S.get("https://en.wikipedia.org/w/api.php", params=dict(action="query", titles=c, redirects=1, format="json"),
                      timeout=30).json()
            pages = j.get("query", {}).get("pages", {})
            for p in pages.values():
                if "missing" not in p and "invalid" not in p:
                    return p["title"]
        except Exception as e:
            print("resolve", c, e)
        time.sleep(0.5)
    return None


def views(S, title, agent="user"):
    art = urllib.parse.quote(title.replace(" ", "_"), safe="")
    url = (f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia.org/all-access/{agent}/"
           f"{art}/daily/{START}/{END}")
    for k in range(4):
        r = S.get(url, timeout=60, headers={"accept": "application/json"})
        if r.status_code == 200:
            return {it["timestamp"][:8]: it["views"] for it in r.json().get("items", [])}
        if r.status_code == 404:
            return {}
        time.sleep(3 + 5 * k)
    return {}


def download():
    S = _session()
    res, cols = {}, {}
    for key, cands in list(TITLES.items()) + [(f"SECTOR:{t}", [t]) for t in SECTOR]:
        t = resolve(S, cands)
        res[key] = t
        if not t:
            print(key, "no article"); continue
        v = views(S, t)
        print(f"{key:28s} {t:40s} days {len(v)}")
        if v: cols[key] = pd.Series(v)
        time.sleep(1.0)
    json.dump(res, open(f"{SCR}/titles.json", "w"), indent=1)
    df = pd.DataFrame(cols); df.index = pd.to_datetime(df.index, format="%Y%m%d"); df = df.sort_index()
    df.to_csv(f"{SCR}/views.csv")
    print("saved", df.shape, f"{SCR}/views.csv")


def _prices(tick):
    import yfinance as yf
    pk = f"{SCR}/px83.pkl"
    if os.path.exists(pk):
        d = pd.read_pickle(pk)
        if set(tick + ["SPY"]) <= set(d["Close"].columns): return d
    d = yf.download(tick + ["SPY"], start="2015-01-01", auto_adjust=True, progress=False)[["Close", "Volume"]]
    d.to_pickle(pk); return d


def _tday(x):
    """t-stat with returns averaged per day first (clustered by day)."""
    m = x.groupby(level=0).mean() if isinstance(x, pd.Series) else x
    return float(m.mean() / (m.std() / np.sqrt(len(m)))) if len(m) > 2 and m.std() > 0 else float("nan")


def test(vcsv=None):
    V = pd.read_csv(vcsv or f"{SCR}/views.csv", index_col=0, parse_dates=True).sort_index()
    tick = [t for t in TITLES if t in V.columns]
    D = _prices(tick); C, VOL = D["Close"], D["Volume"]
    idx = C.index
    spy = C["SPY"]
    out = {"tickers_with_views": tick, "first_view_day": str(V.index.min().date()), "last_view_day": str(V.index.max().date())}

    med = V.rolling(60, min_periods=40).median().shift(1)
    ratio = V / med
    # first session strictly after UTC day D
    nxt = pd.Series(idx.searchsorted(V.index, side="right"), index=V.index)

    def fwd(s, i, h, cost=0.002):
        if i + h >= len(idx) or not (np.isfinite(s.iat[i]) and np.isfinite(s.iat[i + h])): return np.nan
        return (s.iat[i + h] / s.iat[i] - 1) - (spy.iat[i + h] / spy.iat[i] - 1) - cost

    # ---- A: spikes
    rows = []
    for t in tick:
        last = -99
        hit = V.index[(ratio[t] >= 3) & (V[t] >= 300)]
        for d in hit:
            i = int(nxt[d])
            if i >= len(idx) or i - last < 20: continue
            last = i
            s = C[t]
            j = idx.searchsorted(d)  # session on/after D (the day the attention happened, for the "move on D")
            mv = s.iat[j] / s.iat[j - 1] - 1 if 0 < j < len(idx) and idx[j] == d else np.nan
            rows.append(dict(t=t, d=idx[i], vday=d, ratio=float(ratio[t][d]), move=mv,
                             d5=fwd(s, i, 5), d20=fwd(s, i, 20)))
    A = pd.DataFrame(rows)
    r20 = (C[tick].shift(-20) / C[tick] - 1).sub(spy.shift(-20) / spy - 1, axis=0) - .002
    res = {}
    for era, a, b in [("2015-18", "2015-07-01", "2019-01-01"), ("2019-26", "2019-01-01", "2027-01-01")]:
        X = A[(A.d >= a) & (A.d < b)] if len(A) else A
        e = {"n": int(len(X)), "baseline_hold20": round(float(r20.loc[a:b].stack().mean() * 100), 2)}
        for lab, Y in [("all", X), ("spike_on_rise", X[X.move > 0.02] if len(X) else X), ("spike_on_fall", X[X.move < -0.02] if len(X) else X)]:
            if len(Y) < 3: e[lab] = {"n": int(len(Y))}; continue
            e[lab] = {"n": int(len(Y))}
            for c in ("d5", "d20"):
                v = Y.set_index("d")[c].dropna()
                e[lab][c] = dict(mean=round(v.mean() * 100, 2), median=round(v.median() * 100, 2),
                                 win=round(float((v > 0).mean() * 100)), t=round(_tday(v), 1))
        res[era] = e
    out["spikes"] = res

    # ---- B: sharp-drop filter (live entry and exit)
    r5 = C[tick].pct_change(5); dv = (C[tick] * VOL[tick]).rolling(20).mean()
    hot_v = (ratio[tick] >= 2).astype(float).where(ratio[tick].notna())  # no article yet -> unknown, trade skipped
    trades = []
    for t in tick:
        s = C[t]
        sig = idx[(r5[t] <= -0.15) & (s > 3) & (dv[t] > 5e6)]
        for d in sig:
            i = idx.get_loc(d)
            # views known at the close of d: UTC days up to d-1 (UTC day d ends after the close)
            w = hot_v[t].loc[d - pd.Timedelta(days=5): d - pd.Timedelta(days=1)]
            if w.notna().sum() == 0: continue
            hot = bool(w.max() >= 1)
            e0 = s.iat[i]; ret = np.nan
            for h in range(1, 11):
                if i + h >= len(idx): break
                px = s.iat[i + h]
                if not np.isfinite(px): continue
                ret = px / e0 - 1
                if ret >= 0.10: break
            if np.isfinite(ret): trades.append(dict(t=t, d=d, hot=hot, ret=ret - 0.002))
    B = pd.DataFrame(trades)
    rb = {}
    for era, a, b in [("2015-18", "2015-07-01", "2019-01-01"), ("2019-26", "2019-01-01", "2027-01-01")]:
        X = B[(B.d >= a) & (B.d < b)] if len(B) else B
        e = {}
        for lab, Y in [("all", X), ("hot", X[X.hot] if len(X) else X), ("quiet", X[~X.hot] if len(X) else X)]:
            if len(Y) < 3: e[lab] = {"trades": int(len(Y))}; continue
            per_day = Y.groupby("d").ret.mean()
            e[lab] = dict(trades=int(len(Y)), buy_days=int(len(per_day)), per_day=round(per_day.mean() * 100, 2),
                          win=round(float((per_day > 0).mean() * 100)), t=round(_tday(per_day), 1))
        if len(X) and X.hot.any() and (~X.hot).any():
            h = X[X.hot].groupby("d").ret.mean(); q = X[~X.hot].groupby("d").ret.mean()
            e["hot_minus_quiet"] = round((h.mean() - q.mean()) * 100, 2)
            e["t_diff"] = round(float((h.mean() - q.mean()) / np.sqrt(h.var() / len(h) + q.var() / len(q))), 1) if len(h) > 2 and len(q) > 2 else None
        rb[era] = e
    out["sharp_drop_filter"] = rb

    # ---- C: sector attention -> nuclear basket
    sc = [c for c in V.columns if c.startswith("SECTOR:")]
    if sc:
        sv = V[sc].sum(axis=1); sr = sv / sv.rolling(60, min_periods=40).median().shift(1)
        nb = [t for t in NUC if t in C]
        bask = C[nb].pct_change().mean(axis=1).fillna(0).add(1).cumprod()
        rc = {}
        for era, a, b in [("2015-18", "2015-07-01", "2019-01-01"), ("2019-26", "2019-01-01", "2027-01-01")]:
            ev, last = [], -99
            for d in sr.loc[a:b].index[sr.loc[a:b] >= 2]:
                i = int(idx.searchsorted(d, side="right"))
                if i + 20 >= len(idx) or i - last < 20: continue
                last = i
                ev.append((bask.iat[i + 20] / bask.iat[i] - 1) - (spy.iat[i + 20] / spy.iat[i] - 1) - .002)
            ev = pd.Series(ev, dtype=float)
            rc[era] = dict(n=int(len(ev)), mean20=round(ev.mean() * 100, 2) if len(ev) else None,
                           win=round(float((ev > 0).mean() * 100)) if len(ev) else None)
        out["sector"] = rc
    out["variants"] = "3 families: spike (>=3x, all / on rise / on fall), sharp-drop hot vs quiet (>=2x in 5 prior days), sector >=2x"
    print(json.dumps(out, indent=1, default=str))
    if vcsv is None:
        json.dump(out, open(os.path.join(HERE, "round83_wiki_attention.json"), "w"), indent=1, default=str)
    return out


def selftest():
    """Synthetic views (random walk + random spikes) only to check the plumbing; prints results that mean nothing."""
    rng = np.random.default_rng(0)
    days = pd.date_range("2015-07-01", pd.Timestamp.today().normalize())
    cols = {}
    for t in list(TITLES) + [f"SECTOR:{s}" for s in SECTOR]:
        base = np.exp(np.cumsum(rng.normal(0, 0.05, len(days)))) * 800
        spikes = rng.random(len(days)) < 0.01
        cols[t] = (base * np.where(spikes, rng.uniform(3, 10, len(days)), 1)).round()
    p = f"{SCR}/views_synthetic.csv"
    pd.DataFrame(cols, index=days).to_csv(p)
    test(p)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "test"
    {"download": download, "test": test, "selftest": selftest}[mode]()
