"""Round 113: the honest scoreboard, backtest half (Faudel, Dec 1 2026, #8): "In the Saturday report, show our account vs.
just holding the 1x S&P fund the whole time, and how much of our return came from nuclear trades vs. the parking fund.
Show it for the backtest and for live paper."

The account with today's live rules (the approved settings: luck-bar tiers, caps 20/30/60, idle cash in the 1x S&P fund
above its 200-day and T-bills below, stocks + fund at most 80% overnight, 0.2% round-trip costs) on official prices, from
$1,000 on two start dates (2016-10-17, the first S&P 200-day average; and 2019-01-02), against $1,000 put in the 1x S&P
fund on the same day and held. The account's gain is split, in dollars, into: each trading rule's trades (realized after
costs, plus open lots marked at the last close), the parking fund, T-bills and cash, with the costs paid shown on their
own line (they are already inside the trades). The parts must add up to the total; the residual is printed.
Output: research/scoreboard_backtest.json (the bot's Saturday report reads it). Run:  python3 research/round113_scoreboard.py
"""
import json
import os
import sys
import time

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import earned_sizing as E  # noqa: E402

NAMES = {"panic": "panic rebound", "sharp": "sharp drop", "comeback": "comeback", "fear": "fear fading", "ai": "AI power day",
         "yearend": "year-end", "tg": "Thanksgiving"}
NUCLEAR = set(E.NUC) | {"OKLO", "SMR", "NNE", "LTBR", "ASPI", "URNM", "URA", "NLR", "URG", "CEG", "VST", "TLN"}  # lineup + nuclear names


def board(start, warm_rec):
    res = E.run(start, dict(E.APPROVED, _used={}, ext_rec=warm_rec))
    e = res["e"]
    spy = E.C["SPY"].loc[e.index[0]:e.index[-1]].ffill()
    hold = 1000.0 * spy / spy.iloc[0]
    tr = res["trades"]
    by_rule = (tr.ret * tr.cost).groupby(tr.rule).sum().to_dict() if len(tr) else {}
    nuc_mask = tr.tk.isin(NUCLEAR) if len(tr) else []
    by_group = {"nuclear and uranium stocks": float((tr.ret * tr.cost)[nuc_mask].sum()) if len(tr) else 0.0,
                "other stocks (power, AI, big stocks)": float((tr.ret * tr.cost)[~nuc_mask].sum()) if len(tr) else 0.0}
    for lot in res["open_lots"]:
        by_rule[lot["k"]] = by_rule.get(lot["k"], 0.0) + lot["value"] - lot["cost"]
        g = "nuclear and uranium stocks" if lot["tk"] in NUCLEAR else "other stocks (power, AI, big stocks)"
        by_group[g] += lot["value"] - lot["cost"]
    gain = float(e.iloc[-1] - 1000.0)
    a = res["attr"]
    parts = {NAMES.get(k, k): round(v, 2) for k, v in sorted(by_rule.items(), key=lambda kv: -abs(kv[1]))}
    trades_total = sum(by_rule.values())
    nuc = tr[tr.entry.notna()] if len(tr) else tr
    out = {
        "start": str(e.index[0].date()), "end": str(e.index[-1].date()),
        "account": {"end_usd": round(float(e.iloc[-1]), 2), "growth_pct_yr": round(float(E.cagr(e)), 1),
                    "worst_drop_pct": round(float(E.dd(e)), 1), "total_pct": round(gain / 10, 1)},
        "hold_1x_sp500": {"end_usd": round(float(hold.iloc[-1]), 2), "growth_pct_yr": round(float(E.cagr(hold)), 1),
                          "worst_drop_pct": round(float(E.dd(hold)), 1), "total_pct": round(float(hold.iloc[-1] / 10 - 100), 1)},
        "gain_usd": round(gain, 2),
        "from": {"trades_by_rule": parts, "trades_by_group": {k: round(v, 2) for k, v in by_group.items()},
                 "trades_total": round(trades_total, 2), "parking_fund": round(a["park"], 2),
                 "tbills_and_cash": round(a["tbill"], 2), "costs_paid_inside_trades": round(a["costs"], 2)},
        "residual_usd": round(gain - trades_total - a["park"] - a["tbill"], 2),
        "trades": int(len(tr)),
    }
    out["share_of_gain"] = {k: (round(v / gain * 100) if gain else None) for k, v in
                            [("trades", trades_total), ("parking_fund", a["park"]), ("tbills_and_cash", a["tbill"])]}
    return out


if __name__ == "__main__":
    t0 = time.time()
    start = str(max(pd.Timestamp("2016-01-01"), E.sma.first_valid_index()).date())
    unc = E.run(start, dict(E.BASE, _used={}))
    out = {"written": time.strftime("%Y-%m-%d %H:%M"), "rules": "approved live settings (research/earned_sizing.py APPROVED)",
           "prices": "official (Alpaca SIP daily bars, round64_data_official.py), 0.2% round trip",
           "note": "T-bill income is whatever the simulator's T-bill series gives; trades are after costs",
           "boards": {start: board(start, unc["rec"]), "2019-01-02": board("2019-01-02", unc["rec"])}}
    json.dump(out, open(os.path.join(HERE, "scoreboard_backtest.json"), "w"), indent=1)
    for k, b in out["boards"].items():
        print(k, "account", b["account"], "| hold SPY", b["hold_1x_sp500"], "| from", b["from"], "| residual", b["residual_usd"])
    print("done", round(time.time() - t0), "s")
