"""Round 131 (Creator, thread 2, 2026-12-02): do NRC rule publications under EO 14300 move our reactor/fuel names?

Question: the NRC still has ~15 EO 14300 final rules to publish (Dec 15 2026 - Sep 2027, NRC's own target dates). Before
anyone trades them, what did the rules already published do to the basket?

Events: EO 14300 itself (May 23 2025) and NRC rule documents 2025-11 .. 2026-11 (from the NRC 'Wholesale Revision of
Regulations' table and the Federal Register). Day 0 = first public moment: the Federal Register public-inspection day
(normally one business day before the printed date; a 4:15 pm filing counts from the next session) or an earlier NRC
press release. No look-ahead: drift windows start at the close of day 0+1.

Baskets (official Alpaca daily ret, equal weight minus SPY): reactor = OKLO SMR NNE LEU BWXT LTBR; ISR miners = UEC UUUU URG.
Windows: REACT = close of day -1 -> close of day +1 (2 sessions); DRIFT5/DRIFT10 = close of day +1 -> +6 / +11, 0.2% cost.
Placebo: all 2-session / 5 / 10-session windows in the same period (May 2025 - Nov 2026).
Only ~18 months of history exist (EO 14300 is from May 2025), so this cannot pass the two-era bar: context only.
"""
import os
import sys
import json
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import officialdaily as od

REACTOR = ["OKLO", "SMR", "NNE", "LEU", "BWXT", "LTBR"]
MINERS = ["UEC", "UUUU", "URG"]
COST = 0.002

# (day0 = first public session, label, basket)
EVENTS = [
    ("2025-05-23", "EO 14300 signed (NRC reform, 18-month rule deadline)", "reactor"),
    ("2025-11-25", "Final: streamlining rules of practice (Parts 2, 14), FR Nov 26", "reactor"),
    ("2025-12-02", "Final: Sunset Rule, FR Dec 3", "reactor"),
    ("2026-03-27", "Final: Part 53 advanced-reactor framework, FR Mar 30", "reactor"),
    ("2026-04-01", "Proposed: reviews of DOE/DoW-authorized designs, FR Apr 2", "reactor"),
    ("2026-04-14", "Final: optional mandatory hearing, FR Apr 15", "reactor"),
    ("2026-04-27", "Proposed: Part 57 microreactor rule announced (FR May 1)", "reactor"),
    ("2026-09-01", "Proposed: ISR monitoring + decommissioning timeliness online (FR Sep 10)", "miners"),
    ("2026-09-23", "Proposed: regulatory enhancements licensing rule, FR Sep 24", "reactor"),
    ("2026-10-23", "Final: DOE/DoW-authorized designs (PI filed Oct 22 4:15 pm), FR Oct 26", "reactor"),
    ("2026-11-03", "Final: contested adjudications, FR Nov 4", "reactor"),
    ("2026-11-16", "Direct final: ACRS functions rescinded, FR Nov 17", "reactor"),
]


def basket_excess(ret, names):
    b = ret[names].mean(axis=1, skipna=True)
    return b - ret["SPY"]


def cum(x):
    return float(np.prod(1 + x.values) - 1)


def main():
    ret = od.load(REACTOR + MINERS + ["SPY"], "2025-04-01", "2026-12-31", "ret")
    ret = ret.sort_index()
    ret.index = pd.to_datetime(ret.index)
    days = ret.index
    ex = {"reactor": basket_excess(ret, REACTOR), "miners": basket_excess(ret, MINERS)}
    rows = []
    for d0, label, b in EVENTS:
        i = days.searchsorted(pd.Timestamp(d0))
        s = ex[b]
        r = {"day0": str(days[i].date()), "event": label, "basket": b,
             "react": cum(s.iloc[i:i + 2]),
             "drift5": cum(s.iloc[i + 2:i + 7]) - COST if i + 7 <= len(s) else None,
             "drift10": cum(s.iloc[i + 2:i + 12]) - COST if i + 12 <= len(s) else None}
        rows.append(r)
    df = pd.DataFrame(rows)
    pd.set_option("display.width", 200)
    print(df.to_string(index=False, float_format=lambda v: f"{v*100:+.1f}%"))
    out = {"events": rows}
    # placebo: every window in the period, same basket
    s = ex["reactor"]
    s = s[s.index >= "2025-05-01"]
    plac = {}
    for name, a, n in [("react", 0, 2), ("drift5", 2, 5), ("drift10", 2, 10)]:
        vals = np.array([cum(s.iloc[k + a:k + a + n]) for k in range(len(s) - a - n)])
        if name != "react":
            vals = vals - COST
        plac[name] = {"mean": float(vals.mean()), "sd": float(vals.std()), "n": len(vals)}
    sub = df[df.basket == "reactor"]
    summ = {}
    for name in ["react", "drift5", "drift10"]:
        v = sub[name].dropna().astype(float)
        p = plac[name]
        t = (v.mean() - p["mean"]) / (p["sd"] / np.sqrt(len(v)))
        summ[name] = {"n": len(v), "mean": float(v.mean()), "median": float(v.median()),
                      "up": int((v > 0).sum()), "placebo_mean": p["mean"], "placebo_sd": p["sd"], "t_vs_placebo": float(t)}
        print(f"reactor {name}: n {len(v)} mean {v.mean()*100:+.1f}% median {v.median()*100:+.1f}% up {int((v>0).sum())}/{len(v)}"
              f" | placebo {p['mean']*100:+.2f}% sd {p['sd']*100:.1f}% | t {t:+.2f}")
    # excluding EO 14300 itself (the one big headline)
    v = sub[sub.day0 != "2025-05-23"]
    print("reactor, rules only (no EO): react mean %+.1f%% (n %d), drift10 mean %+.1f%%" % (
        v.react.mean() * 100, len(v), v.drift10.dropna().astype(float).mean() * 100))
    out["summary_reactor"] = summ
    out["rules_only_react_mean"] = float(v.react.mean())
    out["rules_only_drift10_mean"] = float(v.drift10.dropna().astype(float).mean())
    out["variants"] = 7  # 3 windows x reactor + rules-only cut (2) + miners single event (1) + placebo framing (1)
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "round131_nrc_rule_days.json"), "w"),
              indent=1, default=str)


if __name__ == "__main__":
    main()
