"""Round 183 (Night Shift, Dec 21 2026): the mistakes review's Dec 18 idea. "For panic_rebound trades, replace the 'sell at the
open if it gaps up 5%+' exit with the standard exit (+10% or 6 sessions) when the gap-up is less than 8%."

The live rule (run.py gap_bank, gap_bank_pct 5): a held panic lot that opens 5%+ above yesterday's close is sold about 9:35 and
bought back near the close, unless that close ends the trade (+10% from the first buy, or the 6th session): then the morning
sale was the exit. So the two rules differ ONLY on days a held lot opens up 5-8%, by the move from the open to the close.

Written before the first run:
  Trades    (a) the panic rule's own buys (top 3, one lot a stock), (b) every stock of ours that met the panic conditions.
  Variants  threshold never / 3% / 5% (live) / 8% (the idea) / 10%: 4 tests against the live one.
  Costs     0.2% round trip on every buy and sale; repeated with 0.4% and 0.6% on the extra morning round trip.
  Fills     the official open; then the 9:35 price from 5-minute bars, with the 5% test made on that price (core names).
  Passes if the average per trade beats today's rule in BOTH halves (2016-20, 2021-26), the account's worst drop is no deeper
            (earned_sizing.py, approved live settings), and the difference reaches t 2 with returns averaged by buy day.
  Check     the same open-to-close move after a 5-8% gap-up on ALL days of our list (not panic trades), a much larger sample.
No prices before 2016 from an official source, so the 2008-15 part the idea asks for can't be run.
Needs research/round64_data_official.py first. Paper research only.

Result: rejected, keep 5%. On the rule's own buys 8% beat 5% by +0.07 points a trade in 2016-20 (t 1.0) and +0.29 in 2021-26
(t 0.9), from 26 changed trades; on every qualifying stock it was +1.0 then -0.4; the account's worst drop got deeper (-17.2% vs
-16.6%) and its yearly return didn't move (14.2 vs 14.4%, 19.0 vs 18.9%). Selling morning jumps at all is a wash: without its
one biggest trade, live minus never is -0.1 points a trade. The 5% rule's "help in bad years" came from 2008-18 Yahoo data and
only 2 of 16 trades in official 2016-18 were touched, so that claim is unconfirmed, not disproved.
Second finding: the live code sells at any 5%+ price from 9:35 to 10:15, not only after a 5%+ open (as_coded below)."""
import json, os, sys, glob
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import earned_sizing as E
C, O, idx, CI = E.C, E.O, E.idx, E.CI
START = str(E.sma.first_valid_index().date()); H = {"2016-20": (START, "2020-12-31"), "2021-26": ("2021-01-01", "2026-12-31")}
TH = {"never": 9.9, "3%": .03, "5% (live)": .05, "8% (idea)": .08, "10%": .10}

def bars935():
    """first 5-minute bar's close / open for core names: turns the official open into a 9:35 price"""
    out = {}
    for f in sorted(glob.glob(os.path.join(HERE, "..", "data", "candles5", "*.csv.gz"))):
        d = pd.read_csv(f, usecols=["t", "ts", "open", "close"]); d = d[d.ts.str.endswith("09:30")]
        for t, ts, o, c in d.itertuples(index=False): out[(t, ts[:10])] = c / o
    return out
B = bars935()

def trade(j, i0, th, extra=0.002, m935=False, cost=0.002):
    """one trade from the close of i0; returns (net return, exit index, [gap days: (i, gap, open-to-close)])"""
    e = C.iat[i0, j]; q = 1 / (1 + cost / 2); ev = []; last = e     # q: units of the first buy price e, per $1
    for i in range(i0 + 1, min(i0 + 12, len(idx))):
        px, op, pc = C.iat[i, j], O.iat[i, j], C.iat[i - 1, j]
        if np.isnan(px): continue
        if m935 and not np.isnan(op):
            r = B.get((E.COLS[j], str(idx[i].date())))
            if r is None: return None
            op = op * r
        end = px >= e * 1.10 or i - i0 >= 6
        if not np.isnan(op) and not np.isnan(pc) and op / pc - 1 >= th:
            ev.append((i, op / pc - 1, px / op - 1, end))
            if end: return q * op / e * (1 - cost / 2) - 1, i, ev
            q = q * op * (1 - extra / 2) / (px * (1 + extra / 2))
        elif end: return q * px / e * (1 - cost / 2) - 1, i, ev
    return None

def window():
    """5-minute closes from 9:35 to 10:15 divided by the 9:30 open, core names: the live code's selling window"""
    out = {}
    for f in sorted(glob.glob(os.path.join(HERE, "..", "data", "candles5", "*.csv.gz"))):
        d = pd.read_csv(f, usecols=["t", "ts", "open", "close"]); h = d.ts.str[11:16]; d = d[(h >= "09:30") & (h <= "10:10")]
        for (t, day), g in d.groupby(["t", d.ts.str[:10]]):
            g = g.sort_values("ts")
            if g.ts.iloc[0].endswith("09:30"): out[(t, day)] = (g.close / g.open.iloc[0]).tolist()
    return out

def as_coded(sig, W, cost=0.002):
    """Added after the first run (1 more variant): run.py checks the price every loop from 9:35 to 10:15, not the open. Compares
    holding, selling only when the 9:35 price is 5%+ up, and selling at the first 5%+ price inside the window (the live code)."""
    rows, touch = [], {}
    for i0, j in sig:
        e = C.iat[i0, j]; r = {}
        for mode in ("hold", "9:35 only", "as coded"):
            q = 1 / (1 + cost / 2)
            for i in range(i0 + 1, min(i0 + 12, len(idx))):
                px, op, pc = C.iat[i, j], O.iat[i, j], C.iat[i - 1, j]; w = W.get((E.COLS[j], str(idx[i].date())))
                if w is None or np.isnan(px) or np.isnan(op): r = None; break
                ps = [op * x for x in (w if mode == "as coded" else w[:1])]; hit = next((x for x in ps if x / pc - 1 >= .05), None) if mode != "hold" else None
                end = px >= e * 1.10 or i - i0 >= 6
                if hit and mode == "as coded" and ps[0] / pc - 1 < .05: touch[(i, j)] = (i, .06, px / hit - 1)
                if end: r[mode] = q * (hit or px) / e * (1 - cost / 2) - 1; break
                if hit: q *= hit * .999 / (px * 1.001)
            if r is None or mode not in r: r = None; break
        if r: rows.append(dict(r, day=idx[i0]))
    d = pd.DataFrame(rows); res = {}
    for h, (a, b) in H.items():
        w = d[(d.day >= a) & (d.day <= b)]
        res[h] = dict(trades=len(w), days=int(w.day.nunique()), **{m: round(w[m].mean() * 100, 2) for m in ("hold", "9:35 only", "as coded")},
                      coded_vs_hold=round((w["as coded"] - w.hold).mean() * 100, 2), t=tstat(w["as coded"] - w.hold, w.day)[0],
                      coded_vs_935=round((w["as coded"] - w["9:35 only"]).mean() * 100, 2), t935=tstat(w["as coded"] - w["9:35 only"], w.day)[0])
    return dict(res, late_touch_sale_to_close=otc(list(touch.values())))

def tstat(x, days):
    g = pd.Series(np.asarray(x, float)).groupby(np.asarray(days)).mean()
    return (round(g.mean() / (g.std(ddof=1) / np.sqrt(len(g))), 2) if len(g) > 2 and g.std() > 0 else None), len(g)

def table(sig, **k):
    out = {}
    for n, th in TH.items():
        out[n] = {(i, j): (r[0] if (r := trade(j, i, th, **k)) else np.nan) for i, j in sig}
    d = pd.DataFrame(out).dropna(); d["day"] = [idx[a[0]] for a in d.index]; res = {}
    for h, (a, b) in H.items():
        w = d[(d.day >= a) & (d.day <= b)]; res[h] = dict(trades=len(w), days=int(w.day.nunique()))
        for n in TH:
            df = (w[n] - w["5% (live)"]) * 100; t, _ = tstat(df, w.day)
            res[h][n] = dict(avg=round(w[n].mean() * 100, 2), up=round((w[n] > 0).mean() * 100), worst=round(w[n].min() * 100, 1), vs_live=round(df.mean(), 2), t=t, changed=int((df.abs() > 1e-9).sum()))
    return res

def account(th):
    def xf(p, i):
        j = p["j"]; px, op, pc = C.iat[i, j], O.iat[i, j], C.iat[i - 1, j]; end = px >= p["e"] * (1 + E.P["ptp"]) or i - p["i"] >= E.P["phold"]
        if not np.isnan(op) and not np.isnan(pc) and op / pc - 1 >= th:
            if end: return ("sell", op)
            p["q"] *= op * .999 / (px * 1.001); return "hold"
        return ("sell", px) if end else "hold"
    r = E.run(START, dict(E.APPROVED, _used={}, ext_rec=UNC, exits={"panic": xf})); e = r["e"]
    return {**{h: dict(cagr=round(E.cagr(e.loc[a:b]), 2), dd=round(E.dd(e.loc[a:b]), 2)) for h, (a, b) in H.items()}, "all_dd": round(E.dd(e), 2)}

def otc(rows):
    d = pd.DataFrame(rows, columns=["i", "gap", "otc"]); d["day"] = [idx[k] for k in d.i]; res = {}
    for nm, lo, hi in (("5-8%", .05, .08), ("8%+", .08, 9)):
        for h, (a, b) in H.items():
            w = d[(d.gap >= lo) & (d.gap < hi) & (d.day >= a) & (d.day <= b)]; t, n = tstat(w.otc, w.day)
            res[f"{nm} {h}"] = dict(n=len(w), days=n, avg=round(w.otc.mean() * 100, 2), median=round(w.otc.median() * 100, 2), up=round((w.otc > 0).mean() * 100) if len(w) else None, t=t)
    return res

if __name__ == "__main__":
    un = E.run(START, dict(E.BASE, _used={})); UNC = un["rec"]; out = {"start": START, "end": str(idx[-1].date())}
    pr = E.run(START, dict(E.BASE, _used={}), rules=("panic",))["trades"]; pos_ = {d: k for k, d in enumerate(idx)}
    own = [(pos_[d], CI[t]) for d, t in zip(pr.entry, pr.tk)]
    i0 = pos_[pd.Timestamp(START)]; dn = np.where((E.spy.pct_change() <= E.P["pmkt"]).values)[0]
    every = [(i, CI[t]) for i in dn if i >= i0 for t in E.U if E.ok.iat[i, CI[t]] and E.R.iat[i, CI[t]] <= E.P["pstk"] and C.iat[i, CI[t]] / E.HI20.iat[i, CI[t]] - 1 <= E.P["phigh"]]
    for nm, sig in (("rule's own buys", own), ("every stock that qualified", every)):
        out[nm] = {f"extra cost {x*100:.1f}%": table(sig, extra=x) for x in (.002, .004, .006)}
        out[nm]["9:35 fills, core names"] = table(sig, m935=True, extra=.004)
        for k, v in out[nm].items():
            print("\n==", nm, "|", k)
            for h in v: print(h, v[h]["trades"], "trades", v[h]["days"], "days"); print(pd.DataFrame({n: v[h][n] for n in TH}).T.to_string())
        ev = {(i, j): (i, g, m) for a, j in sig if (r := trade(j, a, .05)) for i, g, m, _ in r[2]}     # one stock-day once
        out[nm]["open to close on gap days"] = otc(list(ev.values())); print(pd.DataFrame(out[nm]["open to close on gap days"]).T.to_string())
    gap = O / C.shift(1) - 1; rows = [(i, gap.iat[i, CI[t]], C.iat[i, CI[t]] / O.iat[i, CI[t]] - 1) for t in E.U for i in np.where((gap[t] >= .05).values)[0] if i >= i0 and E.ok.iat[i, CI[t]]]
    out["all gap-ups of our list, open to close"] = otc(rows); print("\nALL GAP-UPS\n", pd.DataFrame(otc(rows)).T.to_string())
    W = window(); out["as coded, core names"] = {nm: as_coded(sig, W) for nm, sig in (("rule's own buys", own), ("every stock that qualified", every))}
    print(json.dumps(out["as coded, core names"], indent=1, default=float))
    out["account"] = {n: account(th) for n, th in TH.items()}
    for n, v in out["account"].items(): print(n, v)
    json.dump(out, open(os.path.join(HERE, "round183_gap_bank_threshold.json"), "w"), indent=1, default=float)
