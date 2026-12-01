"""req-cycle-bottom-thesis, sections 1 and 5 (price part): month-end uranium spot and long-term indicators from the
bot's own Cameco copy (memory/intel/uranium_price.json, fetched by uprice.py from Cameco's free uranium-price page),
plus equity drawdowns from official Alpaca daily prices (officialdaily.load, 2016 on). No Yahoo. Read-only on memory/ and
data/; writes research/thesis/uranium_prices.csv and research/thesis/cycles.json."""
import json, os, sys
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import officialdaily

SRC = "https://www.cameco.com/invest/markets/uranium-price"
d = json.load(open(os.path.join(ROOT, "memory", "intel", "uranium_price.json")))
S, L = pd.Series(d["spot"], dtype=float), pd.Series(d["long_term"], dtype=float)
idx = sorted(k for k in set(S.index) | set(L.index) if k >= "2007-01")
rows = [{"month": k, "term_usd_lb": L.get(k, np.nan), "spot_usd_lb": S.get(k, np.nan),
         "source": "Cameco month-end indicators (avg of UxC and TradeTech), " + SRC} for k in idx]
pd.DataFrame(rows).to_csv(os.path.join(ROOT, "research", "thesis", "uranium_prices.csv"), index=False)

def turns(x, lo, hi):
    x = x[(x.index >= lo) & (x.index <= hi)]
    return {"peak": [x.idxmax(), float(x.max())], "trough": [x.idxmin(), float(x.min())]}

out = {"source": SRC, "price_cycles": {}}
# 2007 peak -> 2011 rebound -> 2016-18 trough -> now
out["price_cycles"]["spot_2007_peak"] = turns(S, "2006-01", "2008-12")["peak"]
out["price_cycles"]["spot_2011_post_peak"] = turns(S, "2010-06", "2011-06")["peak"]
out["price_cycles"]["spot_trough_2011_2020"] = turns(S, "2011-03", "2020-12")["trough"]
out["price_cycles"]["term_2007_2008_peak"] = turns(L, "2007-01", "2008-12")["peak"]
out["price_cycles"]["term_2011_peak"] = turns(L, "2010-06", "2011-12")["peak"]
out["price_cycles"]["term_trough_2011_2020"] = turns(L, "2011-03", "2020-12")["trough"]
out["price_cycles"]["spot_peak_2021_now"] = turns(S, "2021-01", "2026-12")["peak"]
out["price_cycles"]["term_peak_2021_now"] = turns(L, "2021-01", "2026-12")["peak"]
last = max(S.index)
out["latest"] = {"month": last, "spot": float(S[last]), "term": float(L[last]),
                 "spot_vs_2021_now_peak_pct": round(100 * (S[last] / S[S.index >= "2021-01"].max() - 1), 1),
                 "term_is_series_high_since_1996": bool(L[last] >= L.max())}
# months spot stayed below 40 / term below 40 in the bust
bs = S[(S.index >= "2011-03") & (S.index <= "2021-12")]
out["bust_length"] = {"spot_months_below_40_2013_2021": int((bs < 40).sum()),
                      "spot_first_below_40": bs[bs < 40].index[0], "spot_last_below_40_before_2022": bs[bs < 40].index[-1],
                      "term_months_below_40_2016_2021": int((L[(L.index >= "2016-01") & (L.index <= "2021-12")] < 40).sum())}

# equities, official prices, 2016 on (adjusted via ret)
tick = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN", "OKLO", "SMR", "NNE", "URA", "URNM", "NLR", "SPY"]
r = officialdaily.load(tick, "2016-01-01", "2026-12-31", "ret")
v = officialdaily.load(tick, "2016-01-01", "2026-12-31", "volume")
eq = {}
for t in tick:
    if t not in r.columns:
        eq[t] = "not in data/daily"; continue
    x = r[t].dropna()
    if t in v.columns:  # drop filler rows with no volume (TLN before Jul 2024)
        x = x[v[t].reindex(x.index).fillna(0) > 0]
    if t == "TLN":  # official history is filler before Jul 2024 (Hunter log 2026-12-01 09:30)
        x = x[x.index >= "2024-07-01"]
    if len(x) < 30:
        eq[t] = "too short"; continue
    w = (1 + x).cumprod()
    peak_d = w.idxmax(); trough_after = w[w.index >= peak_d].idxmin()
    dd_now = float(w.iloc[-1] / w.max() - 1)
    lo16 = w[(w.index <= "2020-12-31")]
    e = {"first": str(x.index[0].date()), "last": str(x.index[-1].date()),
         "high_date": str(peak_d.date()), "now_vs_high_pct": round(100 * dd_now, 1),
         "max_drawdown_after_high_pct": round(100 * float(w[trough_after] / w[peak_d] - 1), 1),
         "ret_1y_pct": round(100 * float(w.iloc[-1] / w[w.index <= w.index[-1] - pd.Timedelta(days=365)].iloc[-1] - 1), 1) if (w.index[-1] - w.index[0]).days > 370 else None,
         "ret_3m_pct": round(100 * float(w.iloc[-1] / w[w.index <= w.index[-1] - pd.Timedelta(days=91)].iloc[-1] - 1), 1)}
    if len(lo16) > 200:
        e["low_2016_20"] = [str(lo16.idxmin().date())]
        e["gain_from_2016_20_low_pct"] = round(100 * float(w.iloc[-1] / lo16.min() - 1), 1)
    eq[t] = e
out["equities_official"] = eq
out["equities_note"] = "Adjusted total-return index from officialdaily ret (Alpaca SIP), 2016 on; URA and CCJ before 2016: pending (VM-only Tiingo)."
out["what_ended_the_last_bust"] = [
 {"date": "2017-01-11", "what": "Kazatomprom announced a 10% output cut; UxC spot +10% in a day to $24.25", "source": "https://www.engineeringnews.co.za/article/uranium-gains-10-as-top-producer-plans-output-cut-amid-glut-2017-01-11"},
 {"date": "2021-09-08", "what": "Sprott Physical Uranium Trust buying (launched Jul 2021); Nymex futures +15% in a week", "source": "https://www.bnnbloomberg.ca/uranium-surges-to-six-year-high-as-fund-buys-up-physical-supply-1.1649297"},
 {"date": "2021-09-16", "what": "Platts spot $48, nine-year high, as Sprott resumed purchases", "source": "https://www.spglobal.com/energy/en/news-research/latest-news/electric-power/091521-uranium-spot-price-reaches-nine-year-high-as-sprott-resumes-purchases"}]
out["what_ended_the_last_bust_note"] = "Cameco's McArthur River suspension (Nov 2017, extended indefinitely Jul 2018) is the other named supply cut; dated sources still to add (pass 2)."
out["for"] = "req-cycle-bottom-thesis"
json.dump(out, open(os.path.join(ROOT, "research", "thesis", "cycles.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
