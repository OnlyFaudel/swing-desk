"""Round 92 (Night Shift, 2026-11-30): does the data-center demand angle predict VST / NRG / CEG / TLN vs the market?

Question (research_queue, 2026-11-29): "Test whether a 'database uplift' / data-center-demand angle has any predictive
edge for VST, NRG, CEG, TLN versus the S&P, using the desk's existing event files before any trade is proposed."
(round81 already covered regulator decisions; this covers the two other kinds of data-center news.)

PART A - company deal announcements (a power company signs a data-center customer). Dates checked against company
releases / SEC filings / dated press (Night Shift run 8). One number per event. Reaction = day 0 + day 1 vs XLU
(day 0 = first session the news could trade). Drift = close of day 1 (news fully public, no look-ahead) to N sessions
later vs XLU and vs SPY, minus 0.2% round-trip cost. Also a day-0-close entry (only valid for pre-open releases).
Sympathy: the other power names' reaction and drift on the same days. Independent check: deals at names outside the
four (OKLO, NEE, D).

PART B - hyperscaler earnings (MSFT, GOOGL, AMZN, META report after the close; their capex guidance is the main
public read on data-center demand). Per quarter: buy the power basket at the close of the first report day (before
the news), sell at the close of the last reaction day ("capex week"); then the drift 5/10/20 sessions after that,
overall and split by the basket's reaction during capex week (> +2% / < -2% vs XLU). One number per quarter
(clustered), 0.2% cost, both eras: 2008-18 (placebo: no data-center link then) and 2019-26, plus 2023-26 (AI era).
Basket: NRG, EXC (until the Feb 2022 Constellation spin), CEG, VST (Oct 2016+), TLN (2023+).
Independent check basket: regulated utilities with data-center load (D, DUK, ETR, NEE, PEG).

Run: python3 research/round92_datacenter_deals.py   (needs yfinance; downloads ~19 tickers)
"""
import warnings, numpy as np, pandas as pd, yfinance as yf
warnings.filterwarnings("ignore")
COST = 0.002
TICK = ["CEG", "VST", "TLN", "NRG", "PEG", "EXC", "NEE", "D", "DUK", "ETR", "XLU", "SPY", "OKLO", "SMR",
        "MSFT", "GOOGL", "AMZN", "META"]
px = yf.download(TICK, start="2007-06-01", auto_adjust=True, progress=False)["Close"]
r = px.pct_change()
days = px.index

# date = first session the news could trade (after-close news moved to the next day)
DEALS = [
    ("2024-03-04", "TLN", "Talen sells Cumulus campus to AWS + Susquehanna supply (TLN then OTC)"),
    ("2024-09-20", "CEG", "Microsoft 20-yr PPA, Crane (TMI-1) restart, 835 MW"),
    ("2025-06-03", "CEG", "Meta 20-yr PPA, Clinton, 1.1 GW"),
    ("2025-06-11", "TLN", "Amazon 1.92 GW Susquehanna PPA to 2042"),
    ("2025-09-29", "VST", "Comanche Peak 20-yr 1.2 GW PPA (8-K Mon Sep 29; buyer later named AWS)"),
    ("2026-01-09", "VST", "Meta 20-yr PPAs Perry/Davis-Besse 2.2 GW + uprates"),
    ("2026-02-09", "CEG", "CyrusOne 380 MW at Freestone TX (8:00 ET release; developer, not hyperscaler)"),
    ("2026-08-04", "NRG", "1.2 GW hyperscaler gas-plant deal (with Q2 results: confounded)"),
    ("2026-10-01", "CEG", "Amazon 20-yr 690 MW Calvert Cliffs (after close Sep 30)"),
    ("2026-10-06", "CEG", "Google 20-yr PPA + 2.7 GW PJM supply"),
]
CHECK = [
    ("2024-10-16", "D", "Amazon-Dominion SMR MOU"),
    ("2024-12-18", "OKLO", "Switch 12 GW framework"),
    ("2025-10-27", "NEE", "Google 25-yr PPA, Duane Arnold restart"),
    ("2026-01-09", "OKLO", "Meta 1.2 GW Pike County campus"),
]
FOUR = ["CEG", "VST", "TLN", "NRG"]


def loc(d):
    return days.searchsorted(pd.Timestamp(d))


def cum(t, i0, i1):  # return from close i0 to close i1
    a, b = px[t].iloc[i0], px[t].iloc[i1]
    return b / a - 1 if np.isfinite(a) and np.isfinite(b) else np.nan


def tstat(x):
    x = np.array([v for v in x if np.isfinite(v)])
    return (x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))) if len(x) > 2 else np.nan


def event_rows(evts):
    out = []
    for d, t, lab in evts:
        i = loc(d)
        row = {"date": d, "tic": t, "what": lab,
               "react": (cum(t, i - 1, i + 1) - cum("XLU", i - 1, i + 1)) * 100}
        for n in (5, 10, 20):
            if i + 1 + n < len(days):
                row[f"d{n}"] = (cum(t, i + 1, i + 1 + n) - cum("XLU", i + 1, i + 1 + n) - COST) * 100
                row[f"s{n}"] = (cum(t, i + 1, i + 1 + n) - cum("SPY", i + 1, i + 1 + n) - COST) * 100
                row[f"e{n}"] = (cum(t, i, i + n) - cum("XLU", i, i + n) - COST) * 100  # day-0 close entry
        peers = [p for p in FOUR if p != t and np.isfinite(px[p].iloc[i - 1])]
        row["peer_react"] = np.nanmean([cum(p, i - 1, i + 1) for p in peers]) * 100 - cum("XLU", i - 1, i + 1) * 100
        if i + 21 < len(days):
            row["peer_d20"] = np.nanmean([cum(p, i + 1, i + 21) for p in peers]) * 100 - cum("XLU", i + 1, i + 21) * 100 - COST * 100
        out.append(row)
    return pd.DataFrame(out)


pd.set_option("display.width", 220, "display.max_colwidth", 60)
print("=== PART A: deal announcements, deal company vs XLU (%), drift from day-1 close, 0.2% cost ===")
A = event_rows(DEALS)
print(A.round(1).to_string(index=False))
for c in ["react", "d5", "d10", "d20", "s20", "e20", "peer_react", "peer_d20"]:
    x = A[c].dropna()
    print(f"  {c:10s} n={len(x):2d} mean {x.mean():+6.2f} median {x.median():+6.2f} t {tstat(x):+5.2f} pos {np.mean(x>0):.0%}")
# baseline: unconditional 20-session excess vs XLU for the same names over 2024-03..2026-11
base = []
for t in FOUR:
    s = (px[t].shift(-20) / px[t] - 1) - (px["XLU"].shift(-20) / px["XLU"] - 1)
    base.append(s.loc["2024-03-01":"2026-10-30"])
b = pd.concat(base) * 100 - COST * 100
print(f"  baseline any-day 20-session excess (same 4 names, 2024-26): mean {b.mean():+.2f}  median {b.median():+.2f}")
print("--- independent check: deals outside the four ---")
C = event_rows(CHECK)
print(C[["date", "tic", "what", "react", "d5", "d20", "s20"]].round(1).to_string(index=False))

# ---------------- PART B ----------------
ed = {}
for s in ["MSFT", "GOOGL", "AMZN", "META"]:
    e = yf.Ticker(s).get_earnings_dates(limit=100)
    ed[s] = sorted({pd.Timestamp(x.date()) for x in e.index if x.tz_convert("America/New_York").hour >= 16 or x.hour >= 16})
allrep = sorted({d for v in ed.values() for d in v if pd.Timestamp("2008-01-01") <= d <= pd.Timestamp("2026-11-25")})
# group into quarters: reports within 14 days of each other
groups, cur = [], []
for d in allrep:
    if cur and (d - cur[-1]).days > 14:
        groups.append(cur); cur = []
    cur.append(d)
groups.append(cur)


def basket(i0, i1, names_fn):
    vals = [cum(t, i0, i1) for t in names_fn(days[i0]) if np.isfinite(px[t].iloc[i0])]
    return np.nanmean(vals) if vals else np.nan


def merchant(d):
    n = ["NRG"]
    n += ["EXC"] if d < pd.Timestamp("2022-02-01") else ["CEG"]
    if d >= pd.Timestamp("2016-10-10"): n.append("VST")
    if d >= pd.Timestamp("2023-07-01"): n.append("TLN")
    return n


def utils(d):
    return ["D", "DUK", "ETR", "NEE", "PEG"]


rows = []
for g in groups:
    i0 = days.searchsorted(g[0])          # close of first report day (news after the close)
    if days[i0] != g[0]: continue
    i1 = days.searchsorted(g[-1]) + 1     # close of the reaction day of the last report
    if i1 + 21 >= len(days): continue
    row = {"q": g[0].date(), "n_rep": len(g), "len": i1 - i0}
    for nm, fn in (("M", merchant), ("U", utils)):
        row[nm + "win"] = (basket(i0, i1, fn) - cum("XLU", i0, i1)) * 100
        row[nm + "winS"] = (basket(i0, i1, fn) - cum("SPY", i0, i1)) * 100
        for n in (5, 10, 20):
            row[f"{nm}d{n}"] = (basket(i1, i1 + n, fn) - cum("XLU", i1, i1 + n) - COST) * 100
            row[f"{nm}s{n}"] = (basket(i1, i1 + n, fn) - cum("SPY", i1, i1 + n) - COST) * 100
    rows.append(row)
B = pd.DataFrame(rows)
B["q"] = pd.to_datetime(B["q"])
# baseline: same-length random window excess (mean daily excess x length), per era
def era(df, a, b):
    return df[(df.q >= a) & (df.q <= b)]
ERAS = [("2008-18", "2008-01-01", "2018-12-31"), ("2019-26", "2019-01-01", "2026-12-31"), ("2023-26", "2023-01-01", "2026-12-31")]
print("\n=== PART B: hyperscaler earnings ('capex week'), power basket vs XLU / SPY, one number per quarter ===")
print(f"quarters found: {len(B)} (first {B.q.min().date()}, last {B.q.max().date()}), avg window {B['len'].mean():.1f} sessions")
for nm, lab in (("M", "merchant NRG/EXC-CEG/VST/TLN"), ("U", "utilities D/DUK/ETR/NEE/PEG (check)")):
    print(f"-- {lab}")
    for e, a, b_ in ERAS:
        x = era(B, a, b_)
        # baseline daily excess in the era x window length
        bn = merchant if nm == "M" else utils
        line = f"  {e} n={len(x):2d} window vs XLU {x[nm+'win'].mean():+5.2f} (t {tstat(x[nm+'win']):+4.1f})  vs SPY {x[nm+'winS'].mean():+5.2f} (t {tstat(x[nm+'winS']):+4.1f})"
        line += f" | after: d5 {x[nm+'d5'].mean():+5.2f} d10 {x[nm+'d10'].mean():+5.2f} d20 {x[nm+'d20'].mean():+5.2f} (t {tstat(x[nm+'d20']):+4.1f}) s20 {x[nm+'s20'].mean():+5.2f} (t {tstat(x[nm+'s20']):+4.1f})"
        print(line)
        for cond, mask in (("strong week >+2%", x[nm + "win"] > 2), ("weak week <-2%", x[nm + "win"] < -2)):
            y = x[mask]
            if len(y) >= 2:
                print(f"      {cond:17s} n={len(y):2d} d10 {y[nm+'d10'].mean():+5.2f} d20 {y[nm+'d20'].mean():+5.2f} (t {tstat(y[nm+'d20']):+4.1f}) s20 {y[nm+'s20'].mean():+5.2f} pos {np.mean(y[nm+'d20']>0):.0%}")
# unconditional baseline for the merchant basket: average 20-session excess vs XLU on all days, per era
mb = []
for i in range(300, len(days) - 21, 5):
    mb.append((days[i], (basket(i, i + 20, merchant) - cum("XLU", i, i + 20) - COST) * 100))
mb = pd.Series(dict(mb))
for e, a, b_ in ERAS:
    print(f"  baseline merchant any-day d20 vs XLU {e}: {mb.loc[a:b_].mean():+.2f}")
print("\nlast 8 quarters (merchant):")
print(B[["q", "n_rep", "len", "Mwin", "MwinS", "Md10", "Md20", "Ms20"]].tail(8).round(2).to_string(index=False))
