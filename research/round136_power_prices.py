"""Round 136 (Creator thread 5, data scout, 2026-12-03): daily WHOLESALE POWER PRICES from official free sources, and a
first test of whether they help time the power stocks (CEG, TLN, VST, NRG, PEG; EXC before the Feb 2022 spin).

Why: econ.py and round 85 had to use Henry Hub gas as a stand-in because "no wholesale power price history is collected
yet"; round 85 found gas no longer moves these stocks. What the generators actually sell is power, and PJM West on-peak
has run far above its history in 2026 while gas has not, so the power price itself is the missing series.

Sources (both official, free):
  1. EIA "Wholesale Electricity and Natural Gas Market Data" https://www.eia.gov/electricity/wholesale/ : ICE next-day
     on-peak physical power, republished by EIA with ICE's permission, one Excel file per year (links are read from
     that page; nothing is guessed): price hub, trade date, delivery start/end, high, low, weighted average $/MWh,
     change, volume, number of trades and counterparties. Hubs: PJM West (PJM WH Real Time Peak), Mass Hub, Indiana Hub,
     Mid-C, Palo Verde, SP15, NP15, ERCOT North. 2014-2026 checked Dec 3 2026: PJM West, Mass Hub, Mid-C, Palo Verde and
     SP15 trade ~200-256 days a year every year; ERCOT North stops after Nov 7 2019 (7 days in 2019, none since), Indiana
     Hub is thin (~30-50 days a year since 2019). EIA says it updates the file biweekly (Dec 3 2026 file ended at trade
     date Nov 24, i.e. 9 days stale). It is ICE's data: keep the raw rows off the public repo and pages (only aggregates
     go in research JSON).
  2. ERCOT (for VST's Texas fleet, since the ICE/EIA ERCOT series is dead): Historical DAM Load Zone and Hub Prices,
     EMIL NP4-180-ER (public, weekly, zip/xlsx, first run Oct 2011), and live through the ERCOT Public API that keyed.py
     already logs into: GET https://api.ercot.com/api/public-reports/np4-190-cd/dam_stlmnt_pnt_prices (DAM settlement
     point prices, deliveryDateFrom/deliveryDateTo, settlementPoint e.g. HB_NORTH / HB_HOUSTON / HB_WEST / HB_BUSAVG) and
     np6-905-cd/spp_node_zone_hub (real-time 15-min). Not wired in this script: it needs the VM's ERCOT keys. TODO VM.

No look-ahead: a day-ahead price is public in the market on its trade date (ICE settles by ~11:00 CT), but through EIA
we only see it when the biweekly file posts. Two timings are tested:
  live  = buy at the close of the first session AFTER the trade date (what a same-day feed, e.g. PJM/ERCOT DA LMPs,
          would give the bot)
  eia   = buy at the close of the first session on/after trade date + 14 calendar days (EIA's posting lag, worst case)
Signals (each ranked against its own trailing 500 trading observations, so only the past is used):
  jump  = log(5-obs average / the 5-obs average 20 obs earlier) of PJM West  (power rally / slump)
  prem  = log(PJM West 10-obs average / Mass Hub 10-obs average)            (PJM's own premium: data-center tightness)
  extremes = top 10% / bottom 10% of the trailing distribution.
Outcome: PJM generator group (equal weight of what traded that day) minus SPY, hold 5/10/20 sessions, non-overlapping
events per variant, 0.2% round trip, t across events; eras 2016-20 and 2021-26 (official prices start 2016; nothing
before that is tested). Check group: the uranium miners (CCJ, UEC, DNN) on the same days, which have no reason to care
about PJM power: an edge they share is a risk-on day, not power economics (round 85's trap).
Variants: 2 signals x 2 sides x 3 holds x 2 timings = 24 (family power_prices). Hurdle as house: |t| >= 3 overall and
the same sign with t >= 1.5 in both eras; then the whole-account simulator before any win is claimed.

Modes
  python3 research/round136_power_prices.py download   # EIA files -> $SCR (default /tmp/r136); takes links from EIA page
  python3 research/round136_power_prices.py build      # -> $SCR/ice_power.csv (raw, stays off the repo)
  python3 research/round136_power_prices.py summary    # yearly/monthly hub averages + event counts (no stock prices)
  python3 research/round136_power_prices.py test       # needs data/daily linked -> research/round136_power_prices.json
  python3 research/round136_power_prices.py selftest   # synthetic, plumbing only
"""
import glob, json, os, re, sys, zipfile
import numpy as np, pandas as pd

SCR = os.environ.get("SCR", "/tmp/r136")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
UA = {"User-Agent": "SwingDesk research swingdesk.bot@gmail.com"}
PAGE = "https://www.eia.gov/electricity/wholesale/"
RAW = os.path.join(SCR, "ice_power.csv")
OUT_JSON = os.path.join(HERE, "round136_power_prices.json")
COST = 0.002
HUBS = {"PJMW": r"^PJM.?W[Hh] Real Time Peak", "MASS": r"^Nepool MH D[Aa] LMP Peak", "MIDC": r"^Mid C(olumbia)? Peak",
        "INDY": r"^Indiana (Hub )?R[Tt] Peak", "ERCN": r"^ERCOT North", "PV": r"^Palo Verde", "SP15": r"^SP.?15",
        "NP15": r"^NP ?15"}
POWER = ["CEG", "TLN", "VST", "NRG", "PEG", "EXC"]
EXC_END = "2022-01-31"   # Exelon owned the nuclear fleet until the Constellation spin (Feb 1 2022)
CHECK = ["CCJ", "UEC", "DNN"]
WIN, Q = 500, 0.10


def download():
    import urllib.request
    os.makedirs(SCR, exist_ok=True)
    html = urllib.request.urlopen(urllib.request.Request(PAGE, headers=UA), timeout=60).read().decode("utf-8", "replace")
    links = sorted(set(re.findall(r'href="([^"]*ice_electric[^"]*\.(?:xlsx?|zip))"', html)))
    for h in links:
        url = h if h.startswith("http") else "https://www.eia.gov" + (h if h.startswith("/") else "/electricity/wholesale/" + h)
        dst = os.path.join(SCR, os.path.basename(url))
        data = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()
        open(dst, "wb").write(data)
        print("got", os.path.basename(url), len(data))
    build()


def _hub(name):
    for k, rx in HUBS.items():
        if re.search(rx, str(name).strip()):
            return k
    return None


def build():
    fr = []
    for f in sorted(glob.glob(os.path.join(SCR, "ice_electric-*"))):
        if f.endswith(".zip"):
            continue   # 2001-2013: before our price history
        d = pd.read_excel(f)
        d.columns = [re.sub(r"\s+", " ", str(c)).strip() for c in d.columns]
        fr.append(d)
    a = pd.concat(fr, ignore_index=True)
    a["hub"] = a["Price hub"].map(_hub)
    a = a.dropna(subset=["hub"])
    out = pd.DataFrame({"hub": a["hub"], "trade_date": pd.to_datetime(a["Trade date"], errors="coerce").dt.date,
                        "delivery_start": pd.to_datetime(a["Delivery start date"], errors="coerce").dt.date,
                        "price": pd.to_numeric(a["Wtd avg price $/MWh"], errors="coerce"),
                        "volume": pd.to_numeric(a["Daily volume MWh"], errors="coerce")}).dropna(subset=["trade_date", "price"])
    out = out.drop_duplicates(["hub", "trade_date"], keep="last").sort_values(["hub", "trade_date"])
    out.to_csv(RAW, index=False)
    print("built", RAW, len(out), "rows", out.groupby("hub")["trade_date"].agg(["min", "max", "count"]).to_dict("index"))
    return out


def _series(p, hub):
    s = p[p["hub"] == hub].set_index("trade_date")["price"]
    s.index = pd.to_datetime(s.index)
    return s.sort_index()


def _pct_rank(x):
    """trailing percentile of the last value among the previous WIN values (past only)."""
    return x.rolling(WIN + 1, min_periods=250).apply(lambda v: (v[:-1] < v[-1]).mean(), raw=True)


def signals(p):
    pj = _series(p, "PJMW")
    ma = pj.clip(lower=1).rolling(5).mean()
    jump = np.log(ma / ma.shift(20))
    ms = _series(p, "MASS").reindex(pj.index)
    prem = np.log(pj.clip(lower=1).rolling(10, min_periods=7).mean() / ms.clip(lower=1).rolling(10, min_periods=7).mean())
    return {"jump": _pct_rank(jump.dropna()), "prem": _pct_rank(prem.dropna())}


def summary(p=None):
    p = pd.read_csv(RAW) if p is None else p
    p["trade_date"] = pd.to_datetime(p["trade_date"])
    res = {"source": "EIA wholesale (ICE next-day on-peak), weighted average $/MWh; aggregates only"}
    res["coverage_days_per_year"] = {h: g.groupby(g["trade_date"].dt.year).size().to_dict() for h, g in p.groupby("hub")}
    res["last_trade_date"] = {h: str(g["trade_date"].max().date()) for h, g in p.groupby("hub")}
    for h in ("PJMW", "MASS", "MIDC"):
        s = _series(p, h)
        res[f"{h}_yearly_avg"] = {int(k.year): round(float(v), 1) for k, v in s.resample("YE").mean().dropna().items()}
        res[f"{h}_monthly_avg_since_2025"] = {k.strftime("%Y-%m"): round(float(v), 1) for k, v in s["2025":].resample("ME").mean().dropna().items()}
    sig = signals(p)
    res["extreme_days"] = {k: {"top": {int(y): int(n) for y, n in (v >= 1 - Q).groupby(v.index.year).sum().items()},
                               "bottom": {int(y): int(n) for y, n in (v <= Q).groupby(v.index.year).sum().items()}} for k, v in sig.items()}
    res["latest_rank"] = {k: {"date": str(v.dropna().index[-1].date()), "pct": round(float(v.dropna().iloc[-1]), 2)} for k, v in sig.items()}
    print(json.dumps(res, indent=1, default=str))
    return res


def _t(x):
    x = np.asarray(x, float); x = x[~np.isnan(x)]
    return round(float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))), 2) if len(x) > 2 and x.std() > 0 else None


def test(p=None, ret=None):
    if p is None:
        p = pd.read_csv(RAW)
    p["trade_date"] = pd.to_datetime(p["trade_date"])
    if ret is None:
        import officialdaily
        tick = POWER + CHECK + ["SPY"]
        ret = officialdaily.load(tick, "2016-01-01", None, "ret").sort_index()
        vol = officialdaily.load(tick, "2016-01-01", None, "volume").reindex(ret.index)
        ret = ret.where(vol > 0)
    if "EXC" in ret:
        ret.loc[ret.index > pd.Timestamp(EXC_END), "EXC"] = np.nan
    idx = ret.index
    groups = {"power": ret[[c for c in POWER if c in ret]].mean(axis=1) - ret["SPY"],
              "miners_check": ret[[c for c in CHECK if c in ret]].mean(axis=1) - ret["SPY"]}
    cum = {g: (1 + s.fillna(0)).cumprod() for g, s in groups.items()}
    sig = signals(p)
    res = {"source": "EIA/ICE PJM West + Mass Hub next-day on-peak; official daily stock prices 2016-26",
           "variants": 0, "results": {}}
    for sname, rank in sig.items():
        rank = rank.dropna()
        for side, mask in (("top10", rank >= 1 - Q), ("bottom10", rank <= Q)):
            days = rank.index[mask]
            for timing, lag in (("live", 1), ("eia", 14)):
                for h in (5, 10, 20):
                    res["variants"] += 1
                    rows, last = [], -10 ** 9
                    for d in days:
                        when = d + pd.Timedelta(days=lag)
                        i = idx.searchsorted(when) if timing == "eia" else idx.searchsorted(d, side="right")
                        if i >= len(idx) - h or i - last < h:
                            continue
                        last = i
                        r = {"day": idx[i]}
                        for g, c in cum.items():
                            r[g] = float(c.iloc[i + h] / c.iloc[i] - 1 - COST)
                        rows.append(r)
                    E = pd.DataFrame(rows)
                    key = f"{sname}_{side}_{timing}_{h}d"
                    out = {}
                    for era, a, b in (("2016-20", "2016", "2020-12-31"), ("2021-26", "2021", "2026-12-31"), ("all", "2016", "2026-12-31")):
                        e = E[(E["day"] >= a) & (E["day"] <= b)] if len(E) else E
                        out[era] = {g: {"n": int(len(e)), "avg_pct": round(float(e[g].mean() * 100), 2) if len(e) else None,
                                        "t": _t(e[g]) if len(e) else None} for g in groups}
                    pw = [out[e]["power"] for e in ("2016-20", "2021-26")]
                    ok = (out["all"]["power"]["t"] is not None and abs(out["all"]["power"]["t"]) >= 3
                          and all(x["t"] is not None and x["t"] * np.sign(out["all"]["power"]["t"]) >= 1.5 for x in pw))
                    out["passes_house_bar"] = bool(ok)
                    res["results"][key] = out
    res["passing"] = [k for k, v in res["results"].items() if v["passes_house_bar"]]
    res["note"] = ("a pass must ALSO beat the miners_check group on the same days and then survive the whole-account "
                   "simulator (round64) before it is called a win")
    if ret is not None and p is not None and os.environ.get("R136_NOSAVE") != "1":
        json.dump(res, open(OUT_JSON, "w"), indent=1, default=str)
    print(json.dumps({"variants": res["variants"], "passing": res["passing"]}, indent=1))
    return res


def selftest():
    rng = np.random.default_rng(1)
    tdays = pd.bdate_range("2014-01-02", "2026-11-24")
    p = pd.concat([pd.DataFrame({"hub": h, "trade_date": tdays, "price": np.exp(3.7 + np.cumsum(rng.normal(0, 0.03, len(tdays))) * 0.3)})
                   for h in ("PJMW", "MASS")])
    days = pd.bdate_range("2016-01-04", "2026-12-02")
    tick = POWER + CHECK + ["SPY"]
    ret = pd.DataFrame(rng.normal(0, 0.02, (len(days), len(tick))), index=days, columns=tick)
    os.environ["R136_NOSAVE"] = "1"
    r = test(p, ret)
    assert r["variants"] == 24 and len(r["results"]) == 24
    s = summary(p.copy())
    assert s["extreme_days"]["jump"]["top"]
    print("selftest ok (plumbing only)")


if __name__ == "__main__":
    {"download": download, "build": build, "summary": summary, "test": test, "selftest": selftest}[sys.argv[1] if len(sys.argv) > 1 else "selftest"]()
