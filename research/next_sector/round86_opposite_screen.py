"""Round 86: what rises when uranium falls? (Faudel, Nov 30 2026: "what if we do the complete opposite, a sector that
moves up when uranium is down")

For ~90 sector, commodity, bond, currency, volatility and hedge funds (round86_opposite_data.py), against the nuclear core
basket (equal weight of the 10 core names that existed each day) and URA, in both eras (2008-18, 2019-26):
  corr      daily correlation with the basket
  worst5    the candidate's average return on the basket's worst 5% of days (the basket averages about -5% those days)
  wkworst   the candidate's average return in the basket's worst 10% of weeks
  dd        the basket's big drawdowns (peak to trough 25%+): how many the candidate gained in, and its median return
  cagr      the candidate's own buy-and-hold return per year (does it make money when uranium is NOT falling?)
  blend     50/50 basket + candidate, rebalanced monthly: return per year and worst drop vs the basket alone
No trading rule here: this is the "does it go the other way, and does it pay to hold" screen. Prints a table and writes
round86_results.json."""
import os, pickle, json
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
D = pickle.load(open(os.path.join(HERE, "round86_px.pkl"), "rb"))
px, names = D["px"], D["names"]
CORE = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
R = px.pct_change(fill_method=None)
R = R.where(R.abs() < 0.8)  # bad prints
basket = R[[c for c in CORE if c in R]].mean(axis=1, skipna=True)
basket = basket[basket.index >= "2008-01-02"]
ERAS = {"08-18": ("2008-01-01", "2018-12-31"), "19-26": ("2019-01-01", "2026-12-31")}


def cagr(r):
    r = r.dropna()
    if len(r) < 120:
        return np.nan
    return (np.prod(1 + r) ** (252 / len(r)) - 1) * 100


def maxdd(r):
    eq = np.cumprod(1 + r.fillna(0))
    return float((eq / np.maximum.accumulate(eq) - 1).min() * 100)


def blend(rb, rc, w=0.5):
    """Monthly-rebalanced w in the candidate, 1-w in the basket (days the candidate didn't exist: basket only)."""
    df = pd.DataFrame({"b": rb, "c": rc}).dropna(subset=["b"])
    df["c"] = df["c"].fillna(df["b"])
    out, vb, vc = [], 1 - w, w
    month = None
    for d, row in df.iterrows():
        if month is not None and d.month != month:
            tot = vb + vc
            vb, vc = tot * (1 - w), tot * w
        month = d.month
        before = vb + vc
        vb *= 1 + row.b
        vc *= 1 + row.c
        out.append((vb + vc) / before - 1)
    return pd.Series(out, index=df.index)


def drawdowns(r, depth=0.25):
    eq = np.cumprod(1 + r.fillna(0))
    peak, peak_d, eps, in_dd, trough, trough_d = eq.iloc[0], eq.index[0], [], False, None, None
    for d, v in eq.items():
        if v >= peak:
            if in_dd and trough / peak - 1 <= -depth:
                eps.append((peak_d, trough_d, trough / peak - 1))
            peak, peak_d, in_dd, trough, trough_d = v, d, False, None, None
        else:
            in_dd = True
            if trough is None or v < trough:
                trough, trough_d = v, d
    if in_dd and trough is not None and trough / peak - 1 <= -depth:
        eps.append((peak_d, trough_d, trough / peak - 1))
    return eps


EPS = drawdowns(basket)
wk_b = (1 + basket).resample("W-FRI").prod() - 1
rows = []
for s, label in names.items():
    if s not in R or R[s].notna().sum() < 400:
        continue
    rc = R[s].reindex(basket.index)
    row = {"sym": s, "what": label, "since": str(R[s].first_valid_index().date())}
    for era, (a, b) in ERAS.items():
        m = (basket.index >= a) & (basket.index <= b)
        rb_, rc_ = basket[m], rc[m]
        ok = rc_.notna()
        if ok.sum() < 250:
            for k in ("corr", "worst5", "wkworst", "cagr", "blend_cagr", "blend_dd", "basket_cagr", "basket_dd"):
                row[f"{k}_{era}"] = np.nan
            continue
        rb2, rc2 = rb_[ok], rc_[ok]
        row[f"corr_{era}"] = round(float(rb2.corr(rc2)), 2)
        cut = rb2.quantile(0.05)
        row[f"worst5_{era}"] = round(float(rc2[rb2 <= cut].mean() * 100), 2)
        wb = (1 + rb2).resample("W-FRI").prod() - 1
        wc = (1 + rc2).resample("W-FRI").prod() - 1
        wcut = wb.quantile(0.10)
        row[f"wkworst_{era}"] = round(float(wc[wb <= wcut].mean() * 100), 2)
        row[f"cagr_{era}"] = round(cagr(rc2), 1)
        bl = blend(rb2, rc2)
        row[f"blend_cagr_{era}"] = round(cagr(bl), 1)
        row[f"blend_dd_{era}"] = round(maxdd(bl), 1)
        row[f"basket_cagr_{era}"] = round(cagr(rb2), 1)
        row[f"basket_dd_{era}"] = round(maxdd(rb2), 1)
    ups, rets = 0, []
    for p, t, depth in EPS:
        seg = rc[(rc.index > p) & (rc.index <= t)].dropna()
        if len(seg) < 0.8 * len(rc[(rc.index > p) & (rc.index <= t)]) or len(seg) < 5:
            continue
        x = float(np.prod(1 + seg) - 1) * 100
        rets.append(x)
        ups += x > 0
    row["dd_up"] = f"{ups}/{len(rets)}"
    row["dd_median"] = round(float(np.median(rets)), 1) if rets else np.nan
    rows.append(row)

df = pd.DataFrame(rows).set_index("sym")
print("Nuclear core basket: %%/yr 08-18 %.1f, 19-26 %.1f; worst drop %.0f%% / %.0f%%" % (
    df["basket_cagr_08-18"].dropna().iloc[0], df["basket_cagr_19-26"].dropna().iloc[0],
    df["basket_dd_08-18"].dropna().iloc[0], df["basket_dd_19-26"].dropna().iloc[0]))
print("Basket drawdowns of 25%+:", [(str(p.date()), str(t.date()), f"{d:.0%}") for p, t, d in EPS])
cols = ["what", "since", "corr_08-18", "corr_19-26", "worst5_08-18", "worst5_19-26", "wkworst_08-18", "wkworst_19-26",
        "dd_up", "dd_median", "cagr_08-18", "cagr_19-26", "blend_cagr_08-18", "blend_dd_08-18", "blend_cagr_19-26", "blend_dd_19-26"]
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200); pd.set_option("display.max_colwidth", 28)
print(df.sort_values("corr_19-26")[cols].to_string())
json.dump({"basket_drawdowns": [(str(p.date()), str(t.date()), round(d, 3)) for p, t, d in EPS],
           "rows": json.loads(df.reset_index().to_json(orient="records"))}, open(os.path.join(HERE, "round86_results.json"), "w"), indent=1)
