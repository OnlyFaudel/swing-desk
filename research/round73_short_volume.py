"""Round 73b (Explorer, short-interest beat): does FINRA DAILY short-sale volume predict our stocks, and does it sort
our live sharp-drop rebounds into better and worse trades?

Data: FINRA Reg SHO daily short-sale volume files (official, public, cdn.finra.org/equity/regsho/daily/). From
2018-08-01 the consolidated file CNMSshvolYYYYMMDD.txt; before that the per-facility files FNSQ, FNQC, FNYX, FORF, FNRA
(summed). Both cover off-exchange (FINRA TRF/ADF/ORF) volume only, so the ratio is the same definition throughout:
svr = short volume / total volume reported to FINRA. Covers 2009-08 onward -> both house eras (2009-18, 2019-26).

Caveat that matters: most 'short volume' here is market makers selling short to fill retail BUY orders, not bearish
bets, so a high ratio is closer to 'retail buying' than 'shorts piling in'. We test both signs.

No look-ahead: FINRA posts each day's file the same evening; the signal is known at that close, we buy at the NEXT
session's close (LAG=1), hold h sessions, return minus SPY, 0.2% round-trip cost, averaged per signal day first.

Fetch: python3 research/round73_short_volume.py --fetch  (about 2 GB streamed, only our tickers kept, ~45 min)
Run:   python3 research/round73_short_volume.py
"""
import glob, json, os, subprocess, sys, concurrent.futures as cf
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = "/tmp/shv"
NUC = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
COST, LAG = 0.2, 1


def universe():
    cfg = json.load(open(os.path.join(ROOT, "config.json")))
    rel = [t for t in cfg["panic_rebound"]["related_universe"] if t not in NUC]
    return NUC, rel


def fetch():
    import yfinance as yf
    nuc, rel = universe()
    U = set(nuc + rel + ["URG", "URA", "URNM", "NLR", "SPY"])
    days = [d.strftime("%Y%m%d") for d in yf.download("SPY", start="2009-08-01", progress=False, threads=False).index]
    os.makedirs(RAW, exist_ok=True)

    def get(d):
        out = f"{RAW}/{d}.txt"
        if os.path.exists(out):
            return
        rows, got = [], False
        for v in (["CNMS"] if d >= "20180801" else ["FNSQ", "FNQC", "FNYX", "FORF", "FNRA"]):
            r = subprocess.run(["curl", "-s", "-m", "60", "--retry", "2",
                                f"https://cdn.finra.org/equity/regsho/daily/{v}shvol{d}.txt"], capture_output=True, text=True)
            if r.stdout.startswith("Date|"):
                got = True
                rows += [f"{v}|{ln}" for ln in r.stdout.splitlines()[1:] if ln.split("|")[1:2] and ln.split("|")[1] in U]
        if got:
            open(out, "w").write("\n".join(rows))

    with cf.ThreadPoolExecutor(16) as ex:
        list(ex.map(get, days))


def load_svr():
    recs = []
    for f in sorted(glob.glob(f"{RAW}/*.txt")):
        d = os.path.basename(f)[:8]
        for ln in open(f).read().splitlines():
            p = ln.split("|")
            if len(p) < 6:
                continue
            try:
                recs.append((d, p[2], float(p[3]), float(p[5])))
            except ValueError:
                pass
    df = pd.DataFrame(recs, columns=["d", "t", "sv", "tv"])
    g = df.groupby(["d", "t"])[["sv", "tv"]].sum().reset_index()
    g["d"] = pd.to_datetime(g.d)
    sv = g.pivot(index="d", columns="t", values="sv")
    tv = g.pivot(index="d", columns="t", values="tv")
    return sv, tv


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / (x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 2 and x.std() > 0 else np.nan


def main():
    if "--fetch" in sys.argv:
        fetch()
    nuc, rel = universe()
    sv, tv = load_svr()
    px = pd.read_pickle("/tmp/sz/daily_max.pkl")
    C, V = px["Close"], px["Volume"]
    idx = C["SPY"].dropna().index
    idx = idx[(idx >= sv.index[0]) & (idx <= sv.index[-1])]
    sv, tv = sv.reindex(idx), tv.reindex(idx)
    names = [t for t in nuc + rel if t in C and t in sv]
    C, V = C[names + ["SPY"]].reindex(idx), V[names].reindex(idx)
    # 5-day short-volume ratio vs the stock's own trailing 60-day ratio (sums, so big days weigh more)
    svr5 = sv[names].rolling(5, min_periods=4).sum() / tv[names].rolling(5, min_periods=4).sum()
    svr60 = sv[names].rolling(60, min_periods=40).sum() / tv[names].rolling(60, min_periods=40).sum()
    rel_svr = (svr5 - svr60) * 100                     # percentage points above its own norm
    pct_svr = rel_svr.rolling(252, min_periods=120).rank(pct=True)   # trailing 1-year percentile, no look-ahead
    ret5 = (C[names] / C[names].shift(5) - 1) * 100
    dollar = (C[names] * V).rolling(20).mean()
    ok = (C[names] >= 3) & (dollar >= 5e6)
    out = []
    for h in (5, 10, 20):
        fwd = (C[names].shift(-LAG - h) / C[names].shift(-LAG) - 1) * 100
        spyf = (C["SPY"].shift(-LAG - h) / C["SPY"].shift(-LAG) - 1) * 100
        ex = fwd.sub(spyf, axis=0) - COST
        peer = ex.where(ok).mean(axis=1)
        exp = ex.sub(peer, axis=0)  # vs all eligible names that day
        sets = {
            "svr high (top 10% of own year)": pct_svr >= 0.9,
            "svr low (bottom 10%)": pct_svr <= 0.1,
            "sharp drop (5d <= -15%), any svr": ret5 <= -15,
            "sharp drop + svr high (top 30%)": (ret5 <= -15) & (pct_svr >= 0.7),
            "sharp drop + svr low (bottom 30%)": (ret5 <= -15) & (pct_svr <= 0.3),
            "sharp drop + svr rising 5+ pts": (ret5 <= -15) & (rel_svr >= 5),
            "sharp drop + svr falling 5+ pts": (ret5 <= -15) & (rel_svr <= -5),
        }
        for name, m in sets.items():
            for grp, cols in (("nuclear", [t for t in names if t in nuc]), ("all", names)):
                mm = (m & ok)[cols]
                for metric, R in (("vs SPY", ex), ("vs peers", exp)):
                    vals = R[cols].where(mm).stack().dropna()
                    if len(vals) < 20:
                        continue
                    per = vals.groupby(level=0).mean()
                    a, b = per[per.index < "2019-01-01"], per[per.index >= "2019-01-01"]
                    out.append(dict(test=name, grp=grp, h=h, metric=metric, n=len(vals), days=len(per), mean=per.mean(),
                                    t=tstat(per), m_09_18=a.mean(), t_09_18=tstat(a), m_19_26=b.mean(), t_19_26=tstat(b),
                                    hit=(vals > 0).mean()))
    res = pd.DataFrame(out)
    pd.set_option("display.width", 250)
    print(res.round(2).to_string(index=False))
    print("\nvariants tried:", len(res))
    print("latest svr percentile (nuclear + spec):")
    last = pct_svr.iloc[-1]
    print(pd.DataFrame({"svr5": svr5.iloc[-1] * 100, "vs60_pts": rel_svr.iloc[-1], "pct1y": last}).loc[
        [t for t in nuc + ["OKLO", "SMR", "NNE", "LTBR", "ASPI"] if t in last.index]].round(2).to_string())
    return res


if __name__ == "__main__":
    main()
