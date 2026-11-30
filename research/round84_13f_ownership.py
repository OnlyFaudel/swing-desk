"""Round 84 (Creator, thread 1: big holders). Do changes in 13F institutional ownership predict our stocks?

Idea (Chen, Hong & Stein 2002 "breadth of ownership"; also the "smart money is adding" story the agents like to tell):
when MORE institutions hold a stock this quarter than last (breadth up), or institutions as a group add shares, the stock
does better over the next 1-3 months; when breadth falls (funds walking away), it lags. Our names had big Q3 2026 swings
(Fidelity cut CCJ ~29%, NRG ~45%, VST ~15%; ETF houses and brokers added OKLO/SMR), so the question is live.

Official source: SEC Form 13F Data Sets (structured from every 13F-HR, Jul 2013 onward), one zip per quarter / 3-month
filing window: https://www.sec.gov/data-research/sec-markets-data/form-13f-data-sets  (readme: sec.gov/files/form_13f_readme.pdf)
Tables used: SUBMISSION (ACCESSION_NUMBER, FILING_DATE, SUBMISSIONTYPE, CIK, PERIODOFREPORT) and INFOTABLE
(ACCESSION_NUMBER, NAMEOFISSUER, TITLEOFCLASS, CUSIP, VALUE, SSHPRNAMT, SSHPRNAMTTYPE, PUTCALL).

No look-ahead:
  * only ORIGINAL 13F-HR filings (amendments arrive late and restate) filed on or before the 45-day deadline;
  * the quarter's ownership picture is complete only at the deadline (quarter end + 45 days, rolled to the next
    weekday), so the signal day is the first session AFTER the deadline and we buy at that close.
Metrics per stock and quarter (long common shares only: SH, no PUT/CALL, no warrants/notes):
  breadth    = number of distinct 13F filers holding;            dB  = breadth_q / breadth_q-1 - 1
  inst shares = sum of split-adjusted shares held by filers;    dS  = shares_q / shares_q-1 - 1
  net buyers = (holders adding - holders cutting) / continuing holders (split-adjusted, +-2% dead band)
Tests (each quarter is one cluster, so t-stats are across signal days; 0.2% round-trip cost; vs SPY):
  A. cross-section: each signal day rank the names; top third minus bottom third over 20 and 60 sessions
  B. top third vs SPY (a long-only tilt the desk could use)
  C. extremes: dB >= +20% / <= -15% events vs all stock-quarters
Eras: 2013Q2-2018 (the data sets start in mid-2013, so era 1 is shorter than the house 2008 start) and 2019-2026.

Modes
  python3 research/round84_13f_ownership.py download   # VM only (sec.gov): ~70 zips x 30-100 MB into $SCR (default /tmp/r84)
  python3 research/round84_13f_ownership.py build      # zips -> $SCR/holdings.csv.gz (our names only)
  python3 research/round84_13f_ownership.py test       # price test -> research/round84_13f_ownership.json
  python3 research/round84_13f_ownership.py selftest   # synthetic holdings, checks the plumbing (no real result)
"""
import glob, io, json, os, re, sys, zipfile
import numpy as np, pandas as pd

SCR = os.environ.get("SCR", "/tmp/r84")
HERE = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "SwingDesk research swingdesk.bot@gmail.com"}
PAGE = "https://www.sec.gov/data-research/sec-markets-data/form-13f-data-sets"
COST = 0.002

# issuer-name patterns as 13F filers type them (upper case, abbreviations vary); 'since' guards against old namesakes
NAMES = {
    "CCJ": (r"^CAMECO", None), "NXE": (r"^NEXGEN ENERGY", None), "UEC": (r"^URANIUM ENERGY", None),
    "DNN": (r"^DENISON MIN", None), "UUUU": (r"^ENERGY FUELS", None), "LEU": (r"^(CENTRUS ENERGY|USEC INC)", None),
    "BWXT": (r"^BWX TECH", None), "CEG": (r"^CONSTELLATION ENERGY CORP", "2022-01-01"), "VST": (r"^VISTRA", None),
    "TLN": (r"^TALEN ENERGY", "2023-05-01"), "OKLO": (r"^OKLO", None), "SMR": (r"^NUSCALE", None),
    "NNE": (r"^NANO NUCLEAR", None), "LTBR": (r"^LIGHTBRIDGE", None), "URG": (r"^UR[- ]?ENERGY", None),
    "ASPI": (r"^ASP ISOTOPES", None), "GEV": (r"^GE VERNOVA", None), "NRG": (r"^NRG ENERGY", None),
    "EXC": (r"^EXELON", None), "PEG": (r"^PUBLIC (SERVICE|SVC) ENTERPRISE", None), "D": (r"^DOMINION (ENERGY|RES)", None),
    "SO": (r"^SOUTHERN CO\b", None), "DUK": (r"^DUKE ENERGY", None), "NEE": (r"^NEXTERA ENERGY INC", None),
    "ETR": (r"^ENTERGY CORP", None), "AEP": (r"^AMERICAN ELEC(TRIC)? P", None), "XEL": (r"^XCEL ENERGY", None),
    "PCG": (r"^PG ?& ?E CORP", None), "FCX": (r"^FREEPORT", None), "MP": (r"^MP MATERIALS", None),
}
BAD_CLASS = re.compile(r"WT|WARR|\*W|NOTE|RIGHT|DEBT|PFD|PREF|UNIT", re.I)


# ----------------------------------------------------------------------------------------------------------- download
def download():
    import requests
    os.makedirs(SCR, exist_ok=True)
    S = requests.Session(); S.headers.update(UA)
    page = S.get(PAGE, timeout=60).text
    links = sorted(set(re.findall(r'href="([^"]+_form13f\.zip)"', page)))
    print(len(links), "zip links")
    for href in links:
        url = href if href.startswith("http") else "https://www.sec.gov" + href
        path = os.path.join(SCR, os.path.basename(url))
        if os.path.exists(path) and os.path.getsize(path) > 1e6:
            continue
        for k in range(3):
            r = S.get(url, timeout=600)
            if r.status_code == 200:
                open(path, "wb").write(r.content); print("got", os.path.basename(path), len(r.content) // 1e6, "MB"); break
            print("retry", r.status_code, url)
            import time; time.sleep(5)


def _read(z, name, cols):
    member = [n for n in z.namelist() if n.upper().endswith(name)][0]
    with z.open(member) as f:
        return pd.read_csv(io.TextIOWrapper(f, "utf-8", errors="replace"), sep="\t", usecols=cols, dtype=str,
                           quoting=3, on_bad_lines="skip")


def build():
    pats = {t: re.compile(p) for t, (p, _) in NAMES.items()}
    out = []
    for path in sorted(glob.glob(os.path.join(SCR, "*_form13f.zip"))):
        z = zipfile.ZipFile(path)
        sub = _read(z, "SUBMISSION.TSV", ["ACCESSION_NUMBER", "FILING_DATE", "SUBMISSIONTYPE", "CIK", "PERIODOFREPORT"])
        sub = sub[sub.SUBMISSIONTYPE.eq("13F-HR")]
        inf = _read(z, "INFOTABLE.TSV", ["ACCESSION_NUMBER", "NAMEOFISSUER", "TITLEOFCLASS", "CUSIP", "VALUE",
                                         "SSHPRNAMT", "SSHPRNAMTTYPE", "PUTCALL"])
        nm = inf.NAMEOFISSUER.fillna("").str.upper().str.strip()
        tick = pd.Series(None, index=inf.index, dtype=object)
        for t, p in pats.items():
            tick[nm.str.contains(p) & tick.isna()] = t
        inf = inf.assign(ticker=tick).dropna(subset=["ticker"])
        df = inf.merge(sub, on="ACCESSION_NUMBER")
        out.append(df); print(os.path.basename(path), len(df))
    D = pd.concat(out, ignore_index=True)
    D.to_csv(os.path.join(SCR, "holdings.csv.gz"), index=False)
    print("wrote", len(D), "rows")


# ------------------------------------------------------------------------------------------------------------- panel
def deadline(q_end):
    d = q_end + pd.Timedelta(days=45)
    while d.weekday() >= 5:
        d += pd.Timedelta(days=1)
    return d


def panel(D, splits):
    """D: holdings rows. splits: {ticker: pd.Series(ratio, index=date)} -> stock-quarter metrics."""
    D = D.copy()
    D["filed"] = pd.to_datetime(D.FILING_DATE, format="%d-%b-%Y", errors="coerce")
    D["period"] = pd.to_datetime(D.PERIODOFREPORT, format="%d-%b-%Y", errors="coerce")
    D = D[D.SSHPRNAMTTYPE.eq("SH") & D.PUTCALL.isna() & ~D.TITLEOFCLASS.fillna("").str.contains(BAD_CLASS)]
    D = D[D.period.dt.month.isin([3, 6, 9, 12]) & D.period.dt.is_month_end]
    D["dl"] = D.period.map(deadline)
    D = D[D.filed <= D.dl]
    for t, (_, since) in NAMES.items():
        if since:
            D = D[(D.ticker != t) | (D.period >= since)]
    D["sh"] = pd.to_numeric(D.SSHPRNAMT, errors="coerce")
    # latest original filing per filer and period (some managers refile an original before the deadline)
    last = D.groupby(["CIK", "period"]).filed.transform("max")
    D = D[D.filed == last]
    H = D.groupby(["ticker", "period", "CIK"]).sh.sum().reset_index()
    rows = []
    for t, g in H.groupby("ticker"):
        sp = splits.get(t, pd.Series(dtype=float))
        per = sorted(g.period.unique())
        prev = None
        for p in per:
            cur = g[g.period == p].set_index("CIK").sh
            if prev is not None and (p - prev[0]).days < 100:
                pp, ps = prev
                f = float(sp[(sp.index > pp) & (sp.index <= p)].prod()) if len(sp) else 1.0  # shares at p per share at pp
                ps_adj = ps * f
                both = cur.index.intersection(ps_adj.index)
                chg = cur[both] / ps_adj[both] - 1
                rows.append(dict(t=t, period=p, dl=deadline(p), N=len(cur), N0=len(ps_adj),
                                 dB=len(cur) / len(ps_adj) - 1, dS=cur.sum() / ps_adj.sum() - 1,
                                 net=((chg > 0.02).sum() - (chg < -0.02).sum()) / max(len(both), 1)))
            prev = (p, cur)
    return pd.DataFrame(rows)


# -------------------------------------------------------------------------------------------------------------- test
def prices(tickers):
    pk = "/tmp/sz/daily_max.pkl"
    if os.path.exists(pk):
        px = pd.read_pickle(pk)["Close"]
    else:
        import yfinance as yf
        px = yf.download(sorted(set(tickers) | {"SPY"}), start="2013-01-01", auto_adjust=True, progress=False)["Close"]
    return px


def get_splits(tickers):
    import yfinance as yf
    out = {}
    for t in tickers:
        try:
            s = yf.Ticker(t).splits
            s.index = s.index.tz_localize(None)
            out[t] = s
        except Exception:
            out[t] = pd.Series(dtype=float)
    return out


def evaluate(P, px):
    spy = px["SPY"]; dates = px.index
    recs = []
    for _, r in P.iterrows():
        if r.t not in px or r.N0 < 20:
            continue
        i = dates.searchsorted(r.dl, side="right")  # first session strictly after the deadline
        c = px[r.t]
        if i >= len(dates) or pd.isna(c.iloc[i]):
            continue
        rec = dict(r); rec["i"] = i; rec["day"] = dates[i]
        for n in (20, 60):
            if i + n < len(dates) and not pd.isna(c.iloc[i + n]):
                rec[f"x{n}"] = c.iloc[i + n] / c.iloc[i] - spy.iloc[i + n] / spy.iloc[i] - COST
        recs.append(rec)
    E = pd.DataFrame(recs)
    res = {}

    def tstat(s):
        s = s.dropna()
        return (float(s.mean()), float(s.mean() / s.std() * np.sqrt(len(s))) if len(s) > 2 and s.std() > 0 else None, len(s))

    for era, m in (("2013-18", E.day.dt.year <= 2018), ("2019-26", E.day.dt.year >= 2019)):
        X = E[m]
        for metric in ("dB", "dS", "net"):
            for n in (20, 60):
                spread, top = [], []
                for d, g in X.dropna(subset=[f"x{n}", metric]).groupby("day"):
                    if len(g) < 6:
                        continue
                    q = g[metric].rank(pct=True)
                    hi, lo = g[q > 2 / 3][f"x{n}"].mean(), g[q <= 1 / 3][f"x{n}"].mean()
                    spread.append(hi - lo); top.append(hi)
                mu, t, k = tstat(pd.Series(spread, dtype=float)); mu2, t2, _ = tstat(pd.Series(top, dtype=float))
                res[f"{era} {metric} {n}d"] = dict(top_minus_bottom=round(mu * 100, 2) if k else None, t=round(t, 2) if t else None,
                                                   quarters=k, top_third_vs_spy=round(mu2 * 100, 2) if k else None,
                                                   t_top=round(t2, 2) if t2 else None)
        for lab, mm in (("breadth up >=20%", X.dB >= 0.20), ("breadth down <=-15%", X.dB <= -0.15), ("all", X.dB.notna())):
            for n in (20, 60):
                g = X[mm].dropna(subset=[f"x{n}"]).groupby("day")[f"x{n}"].mean()
                mu, t, k = tstat(g)
                res[f"{era} {lab} {n}d"] = dict(mean=round(mu * 100, 2) if k else None, t=round(t, 2) if t else None,
                                                days=k, events=int(mm.sum()),
                                                win=round(float((X[mm][f"x{n}"] > 0).mean()) * 100) if mm.sum() else None)
    return E, res


def test():
    D = pd.read_csv(os.path.join(SCR, "holdings.csv.gz"), dtype=str)
    tick = sorted(D.ticker.unique())
    P = panel(D, get_splits(tick))
    P.to_csv(os.path.join(SCR, "panel.csv"), index=False)
    E, res = evaluate(P, prices(tick))
    latest = P.sort_values("period").groupby("t").tail(1)[["t", "period", "N", "dB", "dS", "net"]]
    out = dict(run=pd.Timestamp.now().isoformat(), stock_quarters=len(E), results=res,
               latest=latest.assign(period=latest.period.astype(str)).round(3).to_dict("records"),
               variants="3 metrics x 2 horizons cross-section + 2 extreme cut-offs")
    json.dump(out, open(os.path.join(HERE, "round84_13f_ownership.json"), "w"), indent=1, default=str)
    for k, v in res.items():
        print(k, v)


def selftest():
    rng = np.random.default_rng(0)
    rows = []
    qs = pd.date_range("2014-03-31", "2026-06-30", freq="QE")
    for t in ["AAA", "BBB", "CCC", "DDD", "EEE", "FFF", "GGG"]:
        base = rng.integers(40, 200)
        for q in qs:
            n = int(base * (1 + 0.1 * np.sin(q.year + q.month)))
            for c in range(n):
                rows.append(dict(ACCESSION_NUMBER=f"{t}{q.date()}{c}", FILING_DATE=(q + pd.Timedelta(days=30)).strftime("%d-%b-%Y").upper(),
                                 SUBMISSIONTYPE="13F-HR", CIK=str(c), PERIODOFREPORT=q.strftime("%d-%b-%Y").upper(),
                                 NAMEOFISSUER=t, TITLEOFCLASS="COM", CUSIP="0", VALUE="1", SSHPRNAMT=str((1000 + c) * (2 if (t == "AAA" and q > pd.Timestamp("2020-05-01")) else 1)),
                                 SSHPRNAMTTYPE="SH", PUTCALL=None, ticker=t))
    D = pd.DataFrame(rows)
    P = panel(D, {"AAA": pd.Series([2.0], index=[pd.Timestamp("2020-05-01")])})
    a = P[(P.t == "AAA") & (P.period == pd.Timestamp("2020-06-30"))].iloc[0]
    assert abs(a.dS) < 0.2, a  # 2:1 split must not look like institutions doubling their shares
    idx = pd.bdate_range("2013-06-01", "2026-11-27")
    px = pd.DataFrame({t: 100 * np.exp(np.cumsum(rng.normal(0, 0.02, len(idx)))) for t in P.t.unique()}, index=idx)
    px["SPY"] = 100.0
    E, res = evaluate(P, px)
    assert (E.day > E.dl).all(), "signal must come after the deadline"
    print("selftest ok:", len(P), "stock-quarters;", {k: v for k, v in list(res.items())[:2]})


if __name__ == "__main__":
    {"download": download, "build": build, "test": test, "selftest": selftest}[sys.argv[1] if len(sys.argv) > 1 else "selftest"]()
