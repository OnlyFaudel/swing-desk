"""Round 123 (Night Shift, 2026-12-02): a GROUP-level crash rule vs the live stock-level sharp-drop rule.

Open item: research/next_sector/candidates.md 'Open (for the Night Shift)' #5 and desk fact 51 ('Not tested yet: a
group-level version (buy URA/URNM or the basket after a group crash) versus the stock-level rules'). Fact 51 found that
since 2019 the sharp-drop and panic rebounds mostly collect the nuclear GROUP's bounce (vs the other core names +0.3% /
+0.2%), so the question is whether buying the group (the 10-name basket or URA) after a group crash earns as much with
less single-stock risk.

Data: officialdaily.load() only (data/daily, Alpaca SIP adjusted daily returns, 2016-01 to 2026-12-01). No Yahoo.
Zero-volume filler rows before a listing (TLN) are masked (desk fact 113). Halves 2016-20 and 2021-26 (no official
source before 2016).

Signals (all known at the signal-day close, entry at that close like the live 3:30-3:58 pm rules; next-close entry as a
check):
  BASKET k: equal-weight daily basket of CCJ NXE UEC DNN UUUU LEU BWXT CEG VST TLN is down k% or more over 5 sessions
            (k = 10, 12.5, 15). URA k: URA itself down k% in 5 sessions.
  One signal per episode: a new signal needs the previous trade closed (no overlapping trades), so each trade is one
  independent day and the t-stat is across signal days (clustered by day by construction).
What is bought on each signal day (all compared on the SAME days):
  basket  = the 10-name equal-weight basket          ura = URA
  sharp   = the live sharp-drop picks that day: core names down 15%+ in 5 sessions, $3+, $5M/day (equal weight)
  worst3  = the 3 core names with the worst 5-session return
Exits: the live sharp exit (+10% close or 10 sessions) and fixed 5 / 10 / 20 sessions. Excess vs SPY over the same
holding window. 0.2% round trip. Also: the stock-level sharp rule on ALL its own days (no group condition) as the
yardstick, and the share of sharp-rule days that had no group crash.
"""
import json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import officialdaily as od

NUC = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
ETF = ["URA", "SPY"]
COST = 0.002
ret = od.load(NUC + ETF, "2016-01-01", None, "ret")
cl = od.load(NUC + ETF, "2016-01-01", None, "close")
vol = od.load(NUC + ETF, "2016-01-01", None, "volume")
cl, vol = cl.reindex(ret.index), vol.reindex(ret.index)   # the first day (Jan 4 2016) has no return row
live = (vol > 0) & cl.notna()
ret = ret.where(live)
idx = ret.index
# total-return price indexes
px = (1 + ret.fillna(0)).cumprod().where(live)
bret = ret[NUC].mean(axis=1)                  # equal weight of names that traded
B = (1 + bret.fillna(0)).cumprod()
r5 = px / px.shift(5) - 1
B5 = B / B.shift(5) - 1
dv = (cl * vol).rolling(20).mean()
ok = (cl > 3) & (dv > 5e6)


def fwd(series, i, h=None, tp=None, hold=None):
    """return from close i to exit: fixed h sessions, or +tp close / hold sessions. Returns (ret, exit index)."""
    s = series.values
    if np.isnan(s[i]):
        return np.nan, i
    if h is not None:
        j = min(i + h, len(s) - 1)
        return s[j] / s[i] - 1, j
    for j in range(i + 1, min(i + hold, len(s) - 1) + 1):
        if not np.isnan(s[j]) and s[j] >= s[i] * (1 + tp):
            return s[j] / s[i] - 1, j
    j = min(i + hold, len(s) - 1)
    return s[j] / s[i] - 1, j


def pos_ret(cols, i, mode):
    """equal-weight position in cols bought at close i. Live sharp exit is per name (+10% or 10 sessions)."""
    out = []
    for c in cols:
        if mode == "live":
            r, j = fwd(px[c], i, tp=0.10, hold=10)
        else:
            r, j = fwd(px[c], i, h=mode)
        out.append((r, j))
    return out


def spy_over(i, j):
    return px["SPY"].iat[j] / px["SPY"].iat[i] - 1


def study(trigger, entry_lag=0):
    """trigger: boolean Series. Returns DataFrame one row per signal day (non-overlapping on the live exit of the
    basket position)."""
    rows = []
    busy_until = -1
    T = np.where(trigger.fillna(False).values)[0]
    for i0 in T:
        if i0 <= busy_until or i0 < 25:
            continue
        i = i0 + entry_lag
        if i >= len(idx) - 2:
            continue
        d = idx[i0]
        row = dict(date=d, era="2016-20" if d.year <= 2020 else "2021-26", b5=B5.iat[i0])
        names = [c for c in NUC if live[c].iat[i0] and not np.isnan(r5[c].iat[i0])]
        sharp = [c for c in names if r5[c].iat[i0] <= -0.15 and ok[c].iat[i0]]
        worst3 = sorted(names, key=lambda c: r5[c].iat[i0])[:3]
        row["n_sharp"] = len(sharp)
        last_exit = i
        for mode in ("live", 5, 10, 20):
            tag = "live" if mode == "live" else f"h{mode}"
            # basket: modeled as the basket index (daily rebalanced equal weight)
            if mode == "live":
                rb, jb = fwd(pd.Series(B.values, index=idx), i, tp=0.10, hold=10)
            else:
                rb, jb = fwd(pd.Series(B.values, index=idx), i, h=mode)
            row[f"basket_{tag}"] = rb - COST - spy_over(i, jb)
            if mode == "live":
                last_exit = max(last_exit, jb)
            if mode == "live":
                ru, ju = fwd(px["URA"], i, tp=0.10, hold=10)
            else:
                ru, ju = fwd(px["URA"], i, h=mode)
            row[f"ura_{tag}"] = ru - COST - spy_over(i, ju)
            for nm, cols in (("sharp", sharp), ("worst3", worst3)):
                if not cols:
                    row[f"{nm}_{tag}"] = np.nan
                    continue
                pr = pos_ret(cols, i, mode)
                row[f"{nm}_{tag}"] = np.nanmean([r - COST - spy_over(i, j) for r, j in pr])
                if nm == "sharp" and mode == "live":
                    row["sharp_worst_name_live"] = np.nanmin([r - COST for r, j in pr])
            # raw (not vs SPY) for the live basket, to see absolute
        rows.append(row)
        busy_until = last_exit
    return pd.DataFrame(rows)


def tstat(x):
    x = pd.Series(x).dropna()
    return (x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))) if len(x) > 2 and x.std() > 0 else np.nan


def summarize(df, label):
    out = {"label": label, "n_days": int(len(df))}
    if df.empty:
        return out
    for col in [c for c in df.columns if any(c.startswith(p) for p in ("basket_", "ura_", "sharp_", "worst3_")) and "worst_name" not in c]:
        cell = {}
        for era, g in [("all", df)] + list(df.groupby("era")):
            x = g[col].dropna()
            cell[era] = dict(n=int(len(x)), avg=round(x.mean() * 100, 2) if len(x) else None,
                             t=round(tstat(x), 2) if len(x) > 2 else None,
                             won=round((x > 0).mean() * 100) if len(x) else None)
        out[col] = cell
    if "sharp_worst_name_live" in df:
        x = df["sharp_worst_name_live"].dropna()
        out["sharp_worst_single_name_live_raw"] = round(x.min() * 100, 1) if len(x) else None
    out["days"] = [str(d.date()) for d in df["date"]]
    return out


RES = {}
variants = 0
for k in (0.10, 0.125, 0.15):
    trig = (B5 <= -k)
    for lag in (0, 1):
        df = study(trig, lag)
        lab = f"basket5d<=-{k*100:g}%" + (" next-close" if lag else "")
        RES[lab] = summarize(df, lab)
        variants += 4 * 4
for k in (0.10, 0.15):
    trig = (r5["URA"] <= -k)
    df = study(trig, 0)
    lab = f"URA5d<=-{k*100:g}%"
    RES[lab] = summarize(df, lab)
    variants += 16

# Yardstick: the stock-level sharp rule on its own days (any core name down 15%+ in 5 sessions), non-overlapping by
# day, with and without a group crash the same day.
sharp_any = pd.concat([(r5[c] <= -0.15) & ok[c] for c in NUC], axis=1).any(axis=1)
df_all = study(sharp_any, 0)
RES["sharp-rule days (any core name -15% in 5d)"] = summarize(df_all, "sharp-rule days")
if not df_all.empty:
    no_group = df_all[df_all.b5 > -0.10]
    grp = df_all[df_all.b5 <= -0.10]
    RES["sharp-rule days, basket NOT down 10%"] = summarize(no_group, "sharp days, no group crash")
    RES["sharp-rule days, basket down 10%+"] = summarize(grp, "sharp days, group crash")
variants += 3 * 16

RES["_meta"] = dict(variants=variants, data_end=str(idx[-1].date()), cost=COST,
                    note="excess vs SPY over the same holding window; live = +10% close or 10 sessions")

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "round123_group_crash.json")
json.dump(RES, open(out, "w"), indent=1, default=str)


def line(lab, col):
    c = RES[lab].get(col)
    if not c:
        return ""
    return " | ".join(f"{e} {c[e]['avg']:+.2f}% t{c[e]['t']} n{c[e]['n']} w{c[e]['won']}" for e in ("all", "2016-20", "2021-26") if e in c and c[e]['avg'] is not None and c[e]['t'] is not None)


for lab, r in RES.items():
    if lab.startswith("_"):
        continue
    print(f"\n== {lab}: {r['n_days']} signal days; worst single sharp name (live, raw) {r.get('sharp_worst_single_name_live_raw')}")
    for col in ("basket_live", "ura_live", "sharp_live", "worst3_live", "basket_h10", "ura_h10", "sharp_h10", "basket_h20", "ura_h20", "sharp_h20"):
        s = line(lab, col)
        if s:
            print(f"   {col:12s} {s}")
print("\nvariants", variants)
