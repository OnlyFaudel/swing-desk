"""Round 127 (Creator thread 5, data scout, 2026-12-02): REAL monthly fund flows for the nuclear/uranium ETFs from SEC
Form N-PORT, to replace round 122's volume proxy and to see whether official flow data can time the ETF-held names.

Why: round 122 (rejected) used "ETF volume vs its 20-day average" as a stand-in for creations/redemptions because no
flow series was in our files. Global X (URA) and VanEck (NLR) each own 5-7% of OKLO, SMR, LTBR, NNE and LEU (13G), so
real creations/redemptions are forced buying/selling in those names.

Official source: SEC Form N-PORT Data Sets (one zip per quarter, 2019Q4 onward, 230-450 MB each, tab-delimited):
  https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets  (readme: https://sec.gov/files/nport_readme.pdf)
  zip names like 2026q3_nport.zip (the script takes the hrefs from the page; nothing is guessed)
Tables used (join on ACCESSION_NUMBER):
  SUBMISSION          ACCESSION_NUMBER, FILING_DATE, SUB_TYPE, REPORT_DATE
  FUND_REPORTED_INFO  ACCESSION_NUMBER, SERIES_NAME, SERIES_ID, NET_ASSETS,
                      SALES_FLOW_MON1..3, REINVESTMENT_FLOW_MON1..3, REDEMPTION_FLOW_MON1..3   (Form N-PORT Item B.6)
  net flow (month k) = sales + reinvestments - redemptions, in dollars; flow % = net flow / NET_ASSETS at the report date.
  MON3 = the month of REPORT_DATE, MON2 the month before, MON1 two before (checked: build prints any filing whose
  REPORT_DATE is not a month end).

No look-ahead: only the quarter-end (public) N-PORT reports are in the data sets, and under the rule in force until the
Nov 17 2027 / May 18 2028 compliance dates (SEC release 2025-64) they become public up to 60 days after the quarter ends.
The signal day is the first session on/after max(FILING_DATE, REPORT_DATE + 60 days); we buy at that close.

Tests (0.2% round trip; ETF-held basket = round 122's HELD, equal weight, minus SPY; each quarter is one signal day, so
t-stats are across signal days; eras 2019Q4-2020 (only ~5 quarters: era 1 cannot be judged, so any pass is practice-book
at best) and 2021-26):
  A. proxy check: monthly flow % vs (a) the ETF's same-month return (do flows chase returns?) and (b) round 122's proxy,
     the count of heavy-volume (2x) down days in the month. Low correlation = round 122 measured something else.
  B. contrarian/forced-trade: quarter's summed flow % across the funds (asset-weighted) top vs bottom third, and sign,
     -> basket vs SPY over the next 20 and 60 sessions from the signal day.
  C. timeliness: average days from quarter end to the signal day (how stale the flow is when we can use it).

Modes
  python3 research/round127_etf_flows_nport.py download   # VM only (sec.gov blocks the cloud Creator); ~29 zips, ~10 GB,
                                                          # $SCR (default /tmp/r127); each zip is reduced then deleted
  python3 research/round127_etf_flows_nport.py build      # (download calls this per zip) -> research/round127_etf_flows.csv
  python3 research/round127_etf_flows_nport.py test       # -> research/round127_etf_flows_nport.json
  python3 research/round127_etf_flows_nport.py selftest   # synthetic flows, plumbing only (no real result)
"""
import glob, io, json, os, re, sys, zipfile
import numpy as np, pandas as pd

SCR = os.environ.get("SCR", "/tmp/r127")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
UA = {"User-Agent": "SwingDesk research swingdesk.bot@gmail.com"}
PAGE = "https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets"
OUT_CSV = os.path.join(HERE, "round127_etf_flows.csv")
OUT_JSON = os.path.join(HERE, "round127_etf_flows_nport.json")
COST = 0.002
HELD = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "OKLO", "SMR", "NNE", "LTBR", "URG", "UROY", "EU"]

# series names as funds file them (old names included); anything else with uranium/nuclear in it is listed for review
FUNDS = {
    "URA": r"GLOBAL X URANIUM",
    "NLR": r"VANECK.*(URANIUM|NUCLEAR)",
    "URNM": r"(SPROTT URANIUM MINERS|NORTH SHORE GLOBAL URANIUM)",
    "URNJ": r"SPROTT JUNIOR URANIUM",
    "NUKZ": r"RANGE NUCLEAR",
}
FLOW_COLS = [f"{k}_FLOW_MON{i}" for k in ("SALES", "REINVESTMENT", "REDEMPTION") for i in (1, 2, 3)]


def _read(z, name, cols):
    member = [n for n in z.namelist() if n.upper().endswith(name)][0]
    with z.open(member) as f:
        return pd.read_csv(io.TextIOWrapper(f, "utf-8", errors="replace"), sep="\t", usecols=cols, dtype=str,
                           quoting=3, on_bad_lines="skip")


def reduce_zip(path):
    """One quarter's zip -> rows for uranium/nuclear series (all flow columns), plus the unmatched names seen."""
    z = zipfile.ZipFile(path)
    fri = _read(z, "FUND_REPORTED_INFO.TSV", ["ACCESSION_NUMBER", "SERIES_NAME", "SERIES_ID", "NET_ASSETS"] + FLOW_COLS)
    fri = fri[fri["SERIES_NAME"].fillna("").str.upper().str.contains(r"URANIUM|NUCLEAR")]
    sub = _read(z, "SUBMISSION.TSV", ["ACCESSION_NUMBER", "FILING_DATE", "SUB_TYPE", "REPORT_DATE"])
    return fri.merge(sub, on="ACCESSION_NUMBER", how="left")


def download():
    import requests
    os.makedirs(SCR, exist_ok=True)
    S = requests.Session(); S.headers.update(UA)
    page = S.get(PAGE, timeout=60).text
    links = sorted(set(re.findall(r'href="([^"]+_nport\.zip)"', page)))
    print(len(links), "zip links")
    for href in links:
        url = href if href.startswith("http") else "https://www.sec.gov" + href
        part = os.path.join(SCR, os.path.basename(url).replace(".zip", ".csv"))
        if os.path.exists(part):
            continue
        path = os.path.join(SCR, os.path.basename(url))
        for k in range(3):
            with S.get(url, timeout=1800, stream=True) as r:
                if r.status_code == 200:
                    with open(path, "wb") as f:
                        for ch in r.iter_content(1 << 20):
                            f.write(ch)
                    break
                print("retry", r.status_code, url)
            import time; time.sleep(10)
        reduce_zip(path).to_csv(part, index=False)
        os.remove(path)  # keep only our rows (disk)
        print("reduced", os.path.basename(url))
    build()


def build():
    parts = sorted(glob.glob(os.path.join(SCR, "*_nport.csv")))
    d = pd.concat([pd.read_csv(p, dtype=str) for p in parts], ignore_index=True)
    up = d["SERIES_NAME"].str.upper()
    d["etf"] = None
    for t, pat in FUNDS.items():
        d.loc[d["etf"].isna() & up.str.contains(pat, regex=True), "etf"] = t
    print("unmatched uranium/nuclear series:", sorted(set(d.loc[d["etf"].isna(), "SERIES_NAME"])))
    d = d[d["etf"].notna()].copy()
    d["REPORT_DATE"] = pd.to_datetime(d["REPORT_DATE"], errors="coerce")
    d["FILING_DATE"] = pd.to_datetime(d["FILING_DATE"], format="mixed", errors="coerce")
    bad = d[d["REPORT_DATE"] != d["REPORT_DATE"] + pd.offsets.MonthEnd(0)]
    if len(bad):
        print("report dates not at month end:", bad[["etf", "REPORT_DATE"]].drop_duplicates().to_string())
    # latest filing (amendments win) per fund and report date
    d = d.sort_values("FILING_DATE").groupby(["etf", "REPORT_DATE"], as_index=False).last()
    rows = []
    for _, r in d.iterrows():
        na = float(r["NET_ASSETS"] or "nan")
        for i in (1, 2, 3):
            f = lambda k: float(r[f"{k}_FLOW_MON{i}"]) if pd.notna(r[f"{k}_FLOW_MON{i}"]) else 0.0
            month = (r["REPORT_DATE"] - pd.offsets.MonthEnd(3 - i)) if i < 3 else r["REPORT_DATE"]
            rows.append({"etf": r["etf"], "month": month.strftime("%Y-%m"), "report_date": r["REPORT_DATE"].date(),
                         "filing_date": r["FILING_DATE"].date() if pd.notna(r["FILING_DATE"]) else None,
                         "net_assets": na, "sales": f("SALES"), "reinvest": f("REINVESTMENT"),
                         "redemptions": f("REDEMPTION")})
    out = pd.DataFrame(rows)
    out["net_flow"] = out["sales"] + out["reinvest"] - out["redemptions"]
    out.to_csv(OUT_CSV, index=False)
    print(len(out), "fund-months ->", OUT_CSV)


def _t(x):
    x = np.asarray(x, float); x = x[~np.isnan(x)]
    return round(float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))), 2) if len(x) > 2 and x.std() > 0 else None


def test(flows=None, ret=None, vol=None):
    import officialdaily
    f = pd.read_csv(OUT_CSV) if flows is None else flows
    etfs = sorted(f["etf"].unique())
    if ret is None:
        tick = HELD + etfs + ["SPY"]
        ret = officialdaily.load(tick, "2016-01-01", None, "ret").sort_index()
        vol = officialdaily.load(tick, "2016-01-01", None, "volume").reindex(ret.index)
        ret = ret.where(vol > 0)
    idx = ret.index
    bask = ret[[c for c in HELD if c in ret]].mean(axis=1) - ret["SPY"]
    cumb = (1 + bask.fillna(0)).cumprod()
    res = {"source": "SEC Form N-PORT Data Sets, Item B.6 flows", "funds": etfs, "months": int(f["month"].nunique())}

    # A. proxy check (monthly)
    f["flow_pct"] = f["net_flow"] / f["net_assets"] * 100
    mret = (1 + ret).groupby(ret.index.to_period("M")).prod() - 1
    A = {}
    for e in etfs:
        if e not in ret:
            continue
        g = f[f["etf"] == e].set_index("month")["flow_pct"]
        base = vol[e].shift(1).rolling(20, min_periods=15).mean()
        heavy_down = ((vol[e] / base >= 2) & (ret[e] < 0)).groupby(ret.index.to_period("M")).sum()
        m = pd.DataFrame({"flow": g, "ret_same": mret[e].rename(lambda p: str(p)),
                          "ret_prev": mret[e].shift(1).rename(lambda p: str(p)),
                          "heavy_down": heavy_down.rename(lambda p: str(p))}).dropna()
        if len(m) > 6:
            A[e] = {"n_months": len(m), "corr_flow_vs_same_month_ret": round(m["flow"].corr(m["ret_same"]), 2),
                    "corr_flow_vs_prev_month_ret": round(m["flow"].corr(m["ret_prev"]), 2),
                    "corr_flow_vs_heavy_down_days": round(m["flow"].corr(m["heavy_down"]), 2),
                    "median_abs_flow_pct": round(float(m["flow"].abs().median()), 2)}
    res["A_proxy_check"] = A

    # B. quarter-level signal, public date = max(filing, report + 60d)
    q = f.groupby(["etf", "report_date"]).agg(flow=("net_flow", "sum"), na=("net_assets", "last"),
                                              filing=("filing_date", "max")).reset_index()
    q["report_date"] = pd.to_datetime(q["report_date"]); q["filing"] = pd.to_datetime(q["filing"])
    agg = q.groupby("report_date").agg(flow=("flow", "sum"), na=("na", "sum"), filing=("filing", "max")).reset_index()
    agg["flow_pct"] = agg["flow"] / agg["na"] * 100
    agg["public"] = np.maximum(agg["filing"].fillna(agg["report_date"]), agg["report_date"] + pd.Timedelta(days=60))
    ev = []
    for _, r in agg.iterrows():
        i = idx.searchsorted(r["public"])
        if i >= len(idx):
            continue
        row = {"quarter_end": str(r["report_date"].date()), "signal_day": str(idx[i].date()),
               "lag_days": int((idx[i] - r["report_date"]).days), "flow_pct": round(float(r["flow_pct"]), 2)}
        for h in (20, 60):
            if i + h < len(idx):
                row[f"r{h}"] = float(cumb.iloc[i + h] / cumb.iloc[i] - 1 - COST)
        ev.append(row)
    E = pd.DataFrame(ev)
    res["C_avg_lag_days"] = round(float(E["lag_days"].mean()), 1) if len(E) else None
    B = {}
    if len(E) >= 6:
        lo, hi = E["flow_pct"].quantile([1 / 3, 2 / 3])
        for era, a, b in (("2019-20", "2019", "2020-12-31"), ("2021-26", "2021", "2026-12-31"), ("all", "2019", "2026-12-31")):
            e = E[(E["signal_day"] >= a) & (E["signal_day"] <= b)]
            for h in (20, 60):
                k = f"r{h}"
                if k not in e:
                    continue
                B[f"{era}_{h}d"] = {
                    "outflow_third": {"n": int((e["flow_pct"] <= lo).sum()), "avg": round(float(e.loc[e["flow_pct"] <= lo, k].mean() * 100), 2), "t": _t(e.loc[e["flow_pct"] <= lo, k])},
                    "inflow_third": {"n": int((e["flow_pct"] >= hi).sum()), "avg": round(float(e.loc[e["flow_pct"] >= hi, k].mean() * 100), 2), "t": _t(e.loc[e["flow_pct"] >= hi, k])},
                    "net_out_quarters": {"n": int((e["flow_pct"] < 0).sum()), "avg": round(float(e.loc[e["flow_pct"] < 0, k].mean() * 100), 2), "t": _t(e.loc[e["flow_pct"] < 0, k])},
                    "all": {"n": int(e[k].notna().sum()), "avg": round(float(e[k].mean() * 100), 2)}}
    res["B_quarter_signal"] = B
    res["events"] = ev
    res["variants"] = 2 * 3 * 3 + 3 * len(A)
    res["note"] = ("era 1 has ~5 quarters (data sets start 2019Q4): nothing here can pass the house two-era bar; use the flow "
                   "series as context (who is leaving the theme) and as the check on round 122's proxy")
    if flows is None:
        json.dump(res, open(OUT_JSON, "w"), indent=1, default=str)
        print(json.dumps({k: v for k, v in res.items() if k != "events"}, indent=1, default=str))
    return res


def selftest():
    rng = np.random.default_rng(0)
    days = pd.bdate_range("2019-01-01", "2026-11-30")
    tick = HELD + ["URA", "NLR", "SPY"]
    ret = pd.DataFrame(rng.normal(0, 0.02, (len(days), len(tick))), index=days, columns=tick)
    vol = pd.DataFrame(rng.integers(1e5, 3e5, (len(days), len(tick))), index=days, columns=tick).astype(float)
    rows = []
    for e in ("URA", "NLR"):
        for m in pd.period_range("2019-10", "2026-09", freq="M"):
            rd = (m.asfreq("Q").end_time.normalize())
            rows.append({"etf": e, "month": str(m), "report_date": rd.date(), "filing_date": (rd + pd.Timedelta(days=55)).date(),
                         "net_assets": 1e9, "sales": rng.uniform(0, 5e7), "reinvest": 0, "redemptions": rng.uniform(0, 5e7)})
    fl = pd.DataFrame(rows); fl["net_flow"] = fl["sales"] - fl["redemptions"]
    r = test(fl, ret, vol)
    assert r["A_proxy_check"] and r["B_quarter_signal"] and 59 <= r["C_avg_lag_days"] <= 66, r["C_avg_lag_days"]
    print("selftest ok (plumbing only):", r["C_avg_lag_days"], "days lag;", len(r["events"]), "quarters")


if __name__ == "__main__":
    {"download": download, "build": build, "test": test, "selftest": selftest}[sys.argv[1] if len(sys.argv) > 1 else "selftest"]()
