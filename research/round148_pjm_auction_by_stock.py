"""Round 148 (Night Shift, 2026-12-05): PJM capacity-auction results days, stock by stock, at the cap vs not.

Queue item (Questioner, Dec 2): "Event study on the PJM capacity auction results days (2016-2026): for CEG, VST and TLN,
measure the day-0 move and the 5- and 20-session returns vs the S&P, split by whether the auction cleared at the cap.
Count every auction and every variant tried, and require the result to hold in both halves before any sizing rule is written."

Rounds 21 and 102 already did the merchant BASKET vs XLU (facts 'What PJM capacity-auction results do...' and 'Trimming
CEG/VST/TLN into the pop'). This round only adds the cut the question asks for: each stock, vs SPY, cap vs no cap.
Data: official daily prices (officialdaily.load). Events and prices as in round 102 (dates from research/hunt/calendar.json).
Results are posted after the close, so day 0 here = the next session (the reaction day); the posting day itself is shown too.
TLN counts from 2024-07-10 (earlier rows are zero-volume filler), VST from 2017-05-10, CEG from 2022-02-02.
'At the cap' = the three auctions run under the price collar that cleared at its cap: 2026/27, 2027/28, 2028/29.
No costs (nothing is traded; this is an event read). Variants: 3 stocks x 3 windows x 2 splits (cap, price up) = 18.
Run: python3 research/round148_pjm_auction_by_stock.py   (writes research/round148_pjm_auction_by_stock.json)
"""
import json, os, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import officialdaily as od

EVENTS = [  # posted date, delivery year, RTO price, prior RTO price, cleared at the collar cap
    ("2016-05-24", "2019/20", 100.00, 164.77, False),
    ("2017-05-23", "2020/21", 76.53, 100.00, False),
    ("2018-05-23", "2021/22", 140.00, 76.53, False),
    ("2021-06-02", "2022/23", 50.00, 140.00, False),
    ("2022-06-21", "2023/24", 34.13, 50.00, False),
    ("2023-02-27", "2024/25", 28.92, 34.13, False),
    ("2024-07-30", "2025/26", 269.92, 28.92, False),
    ("2025-07-22", "2026/27", 329.17, 269.92, True),
    ("2025-12-17", "2027/28", 333.44, 329.17, True),
    ("2026-07-14", "2028/29", 325.00, 333.44, True),
]
STOCKS = ["CEG", "VST", "TLN"]
f = {k: od.load(STOCKS + ["SPY"], "2016-01-01", None, k) for k in ("ret", "volume")}
ret = f["ret"].mask(f["volume"] <= 0)
ret.loc[:"2024-07-10", "TLN"] = np.nan
dates = ret.index


def ex(tk, i0, i1):
    """Stock minus SPY, compounded, from the close of row i0 to the close of row i1 (percent)."""
    r, s = ret[tk].iloc[i0 + 1:i1 + 1], ret["SPY"].iloc[i0 + 1:i1 + 1]
    if r.isna().any() or len(r) < i1 - i0:
        return None
    return round(float(((1 + r).prod() - (1 + s).prod()) * 100), 2)


rows = []
for d, dy, p, prev, cap in EVENTS:
    i = dates.get_indexer([d])[0]  # posting day (results after the close)
    row = {"posted": d, "delivery_year": dy, "rto_price": p, "prior": prev, "at_cap": cap, "price_up": p > prev}
    for tk in STOCKS:
        row[tk] = {"posting_day": ex(tk, i - 1, i), "day0": ex(tk, i, i + 1),
                   "next5": ex(tk, i + 1, i + 6), "next20": ex(tk, i + 1, i + 21)}
    rows.append(row)


def summ(sel):
    out = {}
    for tk in STOCKS:
        out[tk] = {}
        for w in ("day0", "next5", "next20"):
            v = [r[tk][w] for r in rows if sel(r) and r[tk][w] is not None]
            out[tk][w] = {"n": len(v), "mean": round(float(np.mean(v)), 2) if v else None,
                          "negative": int(sum(x < 0 for x in v)), "values": v}
    return out


res = {"about": __doc__.split("\n")[0], "events": rows,
       "at_cap": summ(lambda r: r["at_cap"]), "not_at_cap": summ(lambda r: not r["at_cap"]),
       "price_up": summ(lambda r: r["price_up"]), "price_down": summ(lambda r: not r["price_up"]),
       "era_2016_20": summ(lambda r: r["posted"] < "2021"), "era_2021_26": summ(lambda r: r["posted"] >= "2021"),
       "variants": 18}
json.dump(res, open(os.path.join(ROOT, "research", "round148_pjm_auction_by_stock.json"), "w"), indent=1)
for r in rows:
    print(r["posted"], r["delivery_year"], "cap" if r["at_cap"] else "   ", "up  " if r["price_up"] else "down",
          {tk: (r[tk]["day0"], r[tk]["next5"], r[tk]["next20"]) for tk in STOCKS})
for k in ("at_cap", "not_at_cap", "price_up", "price_down", "era_2016_20", "era_2021_26"):
    print(k, {tk: {w: (v["n"], v["mean"], v["negative"]) for w, v in res[k][tk].items()} for tk in STOCKS})
