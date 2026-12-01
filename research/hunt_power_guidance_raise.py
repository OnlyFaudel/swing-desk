"""Hunter, 2026-11-30 (queue item unanswered-3a4a5a14ff): do REAL guidance-raise days in CEG, VST, TLN drift afterwards?

Night Shift round 87 answered this with Yahoo prices and a proxy (beat + big reaction stands in for "beat + raise").
This re-check uses (1) official prices only: daily closes built from the repo's Alpaca 15-minute bars (data/candles15,
last bar of each day), and (2) guidance actions read from the companies' own earnings releases (8-K exhibits / IR pages),
labelled by the midpoint rule: RAISE = current-year guidance midpoint up (EBITDA/EPS headline metric; VST Q3 2025 raised
only FCFbG, marked raise_fcf_only). Report dates: memory/earnings_dates.json "past".

Window: reaction = close before the report day to the close of the session after it (covers before-open and after-close
releases). Entry = next close after that (what the bot could do), hold 5/10/20 sessions, excess vs SPY, minus 0.2% cost.
Same-day entries averaged before the t-stat. Raw (unadjusted) closes: no splits in CEG/VST/TLN over these dates; dividends
(<1%/quarter) ignored. Only 2021-26 exists for these names in official data (CEG listed 2022, TLN relisted 2023, VST
bars from 2017 but report dates only from 2021), so there is no 2016-20 half: the test cannot pass the house rules by design.

Run: python3 research/hunt_power_guidance_raise.py
"""
import glob, json
import numpy as np, pandas as pd

# Guidance action per release (source URLs in research/hunt/answers.json, "for": "unanswered-3a4a5a14ff").
# R = raised current-year midpoint; F = raised FCF midpoint only; N = reaffirmed / narrowed same midpoint / lowered / none.
LABELS = {
    "VST": {"2022-05-06": "N", "2022-11-04": "N", "2023-03-01": "N", "2023-05-09": "N", "2023-08-09": "R",
            "2023-11-07": "R", "2024-08-08": "N", "2024-11-07": "R", "2025-02-27": "N", "2025-08-07": "N",
            "2025-11-06": "F", "2026-05-07": "N", "2026-08-07": "N", "2026-11-06": "R"},
    "CEG": {"2023-08-03": "R", "2023-11-06": "R", "2024-08-06": "R", "2024-11-04": "R", "2025-05-06": "N",
            "2026-02-24": "N", "2026-08-06": "R", "2026-11-09": "R"},
    "TLN": {"2024-11-14": "R", "2025-05-08": "N", "2025-08-07": "N", "2025-11-05": "N", "2026-02-26": "N",
            "2026-08-05": "R", "2026-11-03": "N"},
}
COST = 0.002


def closes():
    out = []
    for f in sorted(glob.glob("data/candles15/20*.csv.gz")):
        d = pd.read_csv(f, usecols=["t", "ts", "close"])
        d = d[d.t.isin(["CEG", "VST", "TLN", "SPY"])]
        d["day"] = d.ts.str[:10]
        out.append(d.sort_values("ts").groupby(["t", "day"]).close.last().reset_index())
    C = pd.concat(out).pivot(index="day", columns="t", values="close")
    C.index = pd.to_datetime(C.index)
    return C


def main():
    C = closes()
    past = json.load(open("memory/earnings_dates.json"))["past"]
    rows = []
    for t in LABELS:
        idx = C[t].dropna().index
        for ds in past[t]:
            d = pd.Timestamp(ds)
            if d.year < 2021 or (t == "TLN" and d.year < 2024):
                continue
            i0 = idx.searchsorted(d)
            if i0 < 1 or i0 + 2 >= len(idx):
                continue
            s = C["SPY"]
            r = dict(t=t, d=ds, lab=LABELS[t].get(ds, "?"),
                     rx=(C[t][idx[i0 + 1]] / C[t][idx[i0 - 1]] - 1) - (s[idx[i0 + 1]] / s[idx[i0 - 1]] - 1),
                     entry=idx[i0 + 2])
            k0 = i0 + 2
            for h in (5, 10, 20):
                r[f"x{h}"] = (C[t][idx[k0 + h]] / C[t][idx[k0]] - 1) - (s[idx[k0 + h]] / s[idx[k0]] - 1) - COST \
                    if k0 + h < len(idx) else np.nan
            rows.append(r)
    E = pd.DataFrame(rows)
    pd.set_option("display.width", 200)
    print(E.round(4).to_string(index=False))

    def st(S, col):
        S = S.dropna(subset=[col])
        g = S.groupby("entry")[col].mean()
        n = len(g)
        t = g.mean() / g.std() * np.sqrt(n) if n > 2 and g.std() > 0 else np.nan
        return f"n {n:2d}  mean {g.mean()*100:+6.2f}%  t {t:+5.2f}  up {(g > 0).mean()*100:3.0f}%"

    groups = {"raise (R)": E.lab == "R", "raise incl. FCF-only (R+F)": E.lab.isin(["R", "F"]),
              "no raise (N)": E.lab == "N", "all labelled": E.lab != "?", "all reports 2021-26": E.lab == E.lab}
    nvar = 0
    for name, m in groups.items():
        for h in (5, 10, 20):
            print(f"{name:28s} {h:2d}d  {st(E[m], f'x{h}')}")
            nvar += 1
    print("variants:", nvar, " (raise cells that count as new trials: 6)")


if __name__ == "__main__":
    main()
