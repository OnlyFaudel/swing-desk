"""Round 78 (Creator, thread 4: idea lab). "Funding window": when a cash-hungry name in our universe sells new shares
(ATM program launch, underwritten offering, registered direct, convertible), what does the stock do next?

Two possible rules come out of this:
  AVOID : don't open (or trim) a speculative name for N sessions after it files an equity offering (supply overhang).
  DIP   : buy the offering-day drop (deal discount) and hold 5-20 sessions (the "discount gets bought back" idea).

Official source: SEC EDGAR. data.sec.gov/submissions/CIK##########.json lists every filing with its form type and exact
acceptance time (the public moment; no look-ahead). Equity-raise forms: 424B5 / 424B4 / 424B1 / 424B2 (shelf takedowns,
ATM supplements, follow-ons), SUPPL / F-10 (Canadian MJDS issuers: CCJ, NXE, DNN), and 8-Ks carrying an underwriting /
sales agreement. Resale forms (424B3, 424B7) are excluded. Each prospectus's first 60 kB is read to drop debt-only deals
(senior notes / debentures with no common stock) and to tag ATM vs underwritten vs convertible.

Day 0 = first session whose 4 pm ET close comes after acceptance. Measures (stock minus SPY):
  react : close before -> day-0 close (the deal-news move, not tradeable)
  d0_5 / d0_20 / d0_40 : buy at the day-0 close, hold, minus 0.2% round-trip cost
  pre20 : the 20 sessions before day 0 (do they sell into strength?)
Baseline = the same stocks on all days (so AVOID is judged against simply holding the name).
One event per stock per 20 sessions (preliminary + final supplements merge). Eras 2008-18 / 2019-26. t-stats cluster by month.

Modes
  python3 research/round78_funding_window.py download   # VM only: needs sec.gov (cloud Creator runs are refused)
  python3 research/round78_funding_window.py test [csv]  # price test from $SCR/offerings.csv (or the csv given)
Output: $SCR/offerings.csv and research/round78_funding_window.json (summary the Creator turns into a desk fact).
"""
import json, os, re, sys, time, html
import numpy as np, pandas as pd

SCR = os.environ.get("SCR", "/tmp/r78")
os.makedirs(f"{SCR}/docs", exist_ok=True)
UA = {"User-Agent": "SwingDesk research swingdesk.bot@gmail.com"}
HERE = os.path.dirname(os.path.abspath(__file__))
# speculative / cash-hungry names first; the rest are context (mostly debt issuers, kept so the classifier is exercised)
SPEC = ["OKLO", "SMR", "NNE", "LTBR", "UEC", "UUUU", "URG", "LEU", "ASPI", "MP", "DNN", "NXE"]
OTHER = ["CCJ", "BWXT", "CEG", "VST", "TLN", "NRG", "GEV", "VRT", "MOD", "POWL", "FLR", "KBR"]
FORMS = {"424B5", "424B4", "424B1", "424B2", "SUPPL", "F-10"}


def _session():
    import requests
    s = requests.Session(); s.headers.update(UA); return s


def get(S, url, path, limit=None):
    if os.path.exists(path):
        return open(path, "rb").read()
    for k in range(4):
        try:
            r = S.get(url, timeout=30, stream=bool(limit))
            if r.status_code == 200:
                b = r.raw.read(limit, decode_content=True) if limit else r.content
                r.close(); open(path, "wb").write(b); time.sleep(0.12); return b
        except Exception:
            pass
        time.sleep(2 + 3 * k)
    return b""


def classify(raw):
    txt = html.unescape(re.sub(r"<[^>]+>", " ", raw.decode("utf-8", "replace")))
    txt = re.sub(r"\s+", " ", txt)[:60000].lower()
    equity = bool(re.search(r"common (stock|shares)|ordinary shares|units? consisting|pre-funded warrants|american depositary", txt[:15000]))
    debt = bool(re.search(r"\d% (senior |convertible senior |exchangeable )?(notes|debentures)|senior notes due|notes due 20", txt[:15000]))
    conv = bool(re.search(r"convertible (senior )?notes|convertible debentures|exchangeable senior notes", txt[:15000]))
    atm = bool(re.search(r"at[- ]the[- ]market|sales agreement|equity distribution agreement|open market sale|distribution agreement", txt[:20000]))
    resale = bool(re.search(r"selling (stock|share)holders? (named|identified|listed)|offered by the selling", txt[:15000]))
    kind = "convertible" if conv else ("atm" if atm else "underwritten")
    keep = (equity or conv) and not resale and not (debt and not conv and not equity)
    return dict(kind=kind, keep=keep, debt_only=debt and not equity and not conv, resale=resale)


def download():
    S = _session()
    tick = {v["ticker"]: v["cik_str"] for v in json.loads(get(S, "https://www.sec.gov/files/company_tickers.json", f"{SCR}/tickers.json")).values()}
    rows = []
    for t in SPEC + OTHER:
        cik = tick.get(t)
        if cik is None: print(t, "no CIK"); continue
        j = json.loads(get(S, f"https://data.sec.gov/submissions/CIK{cik:010d}.json", f"{SCR}/sub_{t}.json") or b"{}")
        if not j: continue
        blocks = [j["filings"]["recent"]] + [json.loads(get(S, f"https://data.sec.gov/submissions/{f['name']}", f"{SCR}/{f['name']}") or b"{}")
                                              for f in j["filings"].get("files", [])]
        n = 0
        for b in blocks:
            for i, form in enumerate(b.get("form", [])):
                when = b["acceptanceDateTime"][i]
                if when < "2007-06": continue
                is8k = form == "8-K" and re.search(r"\b(1\.01|8\.01)\b", b["items"][i] or "")
                if form not in FORMS and not is8k: continue
                acc = b["accessionNumber"][i].replace("-", ""); doc = b["primaryDocument"][i]
                raw = get(S, f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{doc}", f"{SCR}/docs/{acc}.htm", limit=60000)
                if not raw: continue
                c = classify(raw)
                if is8k:   # 8-K counts only if it announces/prices an equity deal
                    txt = raw.decode("utf-8", "replace").lower()
                    if not re.search(r"underwriting agreement|sales agreement|equity distribution|securities purchase agreement|placement agency", txt):
                        continue
                rows.append(dict(t=t, cik=cik, form=form, acc=acc, when=when, **c)); n += 1
        print(t, n, flush=True)
    E = pd.DataFrame(rows); E.to_csv(f"{SCR}/offerings.csv", index=False)
    print("offering filings", len(E), "kept", int(E.keep.sum()), E[E.keep].kind.value_counts().to_dict())


def test(csv):
    import yfinance as yf
    E = pd.read_csv(csv)
    if "keep" in E: E = E[E.keep.astype(bool)]
    tick = sorted(set(E.t))
    pk = f"{SCR}/px.pkl"
    px = pd.read_pickle(pk) if os.path.exists(pk) else None
    if px is None or not set(tick + ["SPY"]) <= set(px.columns):
        px = yf.download(tick + ["SPY"], start="2007-01-01", auto_adjust=True, progress=False)["Close"]; px.to_pickle(pk)
    idx = px.index
    ts = pd.to_datetime(E.when, utc=True, errors="coerce")
    ts = ts.dt.tz_convert("America/New_York").dt.tz_localize(None)
    # date-only inputs (no time) are treated as 'after the close' so day 0 is the next session (conservative)
    dateonly = E.when.astype(str).str.len() <= 10
    E = E.assign(ts=ts.where(~dateonly, pd.to_datetime(E.when.astype(str).str[:10]) + pd.Timedelta(hours=17)))

    def day0(x):
        i = idx.searchsorted(x.normalize())
        if i < len(idx) and idx[i] == x.normalize() and x.hour * 60 + x.minute >= 16 * 60: i += 1
        return i

    def ex(s, a, b, cost=0.0):
        if a < 0 or b >= len(idx) or not (np.isfinite(s.iloc[a]) and np.isfinite(s.iloc[b])): return np.nan
        return (s.iloc[b] / s.iloc[a] - 1) - (px.SPY.iloc[b] / px.SPY.iloc[a] - 1) - cost

    rows, last = [], {}
    for _, e in E.sort_values("ts").iterrows():
        if e.t not in px: continue
        i = day0(e.ts)
        if i >= len(idx) or (e.t in last and i - last[e.t] < 20): continue
        last[e.t] = i; s = px[e.t]
        rows.append(dict(t=e.t, d=idx[i], kind=e.get("kind", "8-K"), spec=e.t in SPEC, pre20=ex(s, i - 21, i - 1),
                         react=ex(s, i - 1, i), d0_5=ex(s, i, i + 5, .002), d0_20=ex(s, i, i + 20, .002), d0_40=ex(s, i, i + 40, .002)))
    R = pd.DataFrame(rows).dropna(subset=["react"])
    # baseline: every day for the same stocks (hold 20 sessions vs SPY, with cost) -> what AVOID gives up
    r20 = (px[tick].shift(-20) / px[tick] - 1).sub(px.SPY.shift(-20) / px.SPY - 1, axis=0) - .002
    out = {}

    def summ(x, label):
        res = {"n": int(len(x))}
        line = [f"{label:30s} n{len(x):4d}"]
        for c in ["pre20", "react", "d0_5", "d0_20", "d0_40"]:
            v = x[c].dropna()
            if len(v) < 3: continue
            m = v.groupby(x.loc[v.index, "d"].dt.to_period("M")).mean()
            t = m.mean() / (m.std() / np.sqrt(len(m))) if len(m) > 2 and m.std() > 0 else np.nan
            res[c] = dict(mean=round(v.mean() * 100, 2), median=round(v.median() * 100, 2), win=round((v > 0).mean() * 100), t=round(t, 1))
            line.append(f"{c} {v.mean()*100:+6.2f}% (med {v.median()*100:+5.1f}, t{t:+4.1f}, win {(v>0).mean()*100:3.0f}%)")
        print("  ".join(line)); out[label] = res

    for era, a, b in [("2008-18", "2008", "2019"), ("2019-26", "2019", "2027"), ("all", "2000", "2027")]:
        X = R[(R.d >= a) & (R.d < b)]
        summ(X, f"all offerings {era}")
        summ(X[X.spec], f"speculative names {era}")
        for k in sorted(set(X.kind)):
            summ(X[X.kind == k], f"  {k} {era}")
        bl = r20.loc[a:b, tick].stack().dropna()
        out[f"baseline_hold20 {era}"] = round(bl.mean() * 100, 2)
        print(f"  baseline: same stocks, any day, hold 20 vs SPY {bl.mean()*100:+.2f}%")
    R.to_csv(f"{SCR}/offering_events.csv", index=False)
    json.dump(dict(source=csv, events=int(len(R)), results=out), open(os.path.join(HERE, "round78_funding_window.json"), "w"), indent=1)
    return R


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "test"
    if mode == "download": download()
    else: test(sys.argv[2] if len(sys.argv) > 2 else f"{SCR}/offerings.csv")
