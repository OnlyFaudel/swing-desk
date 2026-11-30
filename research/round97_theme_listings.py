"""Explorer round 97 (beat: new_listings, trial). Do new nuclear/uranium listings (IPOs, de-SPAC debuts) and big
listing headlines mark tops or bottoms for our names?

Idea: a hot thematic IPO pulls 'nuclear money' into a new ticker (supply of the theme) and tends to come after a run-up,
so the group may lag afterwards; a pulled IPO (Holtec Sep 2026) may mark a washout.

Events: first regular-way trading day of each theme listing (debut) and dated listing headlines (SPAC announced,
filing made public, roadshow, suspension). Basket: our 10 nuclear names + OKLO/SMR/NNE/LTBR when listed, minus the
debuting name. Returns in excess of SPY. House timing: we decide the day after, so the tradeable window starts at the
close of d+1 (d = event day); d0 and d+1 shown for information only. Control: every day whose basket 20-session
run-up falls in the same bucket as the event's (IPOs cluster after rallies), so the run-up is not mistaken for the event.

Dates: debut dates checked against the first yfinance bar of the post-merger ticker where history starts at the debut
(NNE, FRMI, XE, NUCL); de-SPAC dates for SMR, OKLO, NWCL from the closing press releases (NWCL: NucNet Sep 22 2026,
NUCL: Eagle 8-K ex 99.6 Feb 25 2026); older SPAC announcement dates are from memory (flagged).
Run: python3 research/round97_theme_listings.py
"""
import json, math, os, sys
import numpy as np
import pandas as pd
import yfinance as yf

NUC = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
SPEC = ["OKLO", "SMR", "NNE", "LTBR"]
COST = 0.2

DEBUTS = [  # (date of first regular-way session, ticker, label, approx size $M)
    ("2018-11-13", "KAP.IL", "Kazatomprom IPO (London/AIX)", 450),
    ("2022-02-02", "CEG", "Constellation spin-off regular-way", 0),
    ("2022-05-03", "SMR", "NuScale de-SPAC debut", 380),
    ("2022-11-10", "ASPI", "ASP Isotopes IPO", 5),
    ("2024-05-08", "NNE", "NANO Nuclear IPO", 10),
    ("2024-05-10", "OKLO", "Oklo de-SPAC debut", 306),
    ("2025-10-01", "FRMI", "Fermi America IPO", 680),
    ("2026-02-25", "NUCL", "Eagle Nuclear de-SPAC debut", 0),
    ("2026-04-24", "XE", "X-energy IPO ($1.02B)", 1020),
    ("2026-09-22", "NWCL", "newcleo de-SPAC debut", 247),
]
HEADLINES = [  # (date the news hit the US session, label, memory flag)
    ("2021-12-14", "NuScale SPAC announced", "memory"),
    ("2022-12-06", "X-energy SPAC (Ares) announced", "memory"),
    ("2023-07-11", "Oklo SPAC (AltC) announced", "memory"),
    ("2023-11-01", "X-energy SPAC terminated", "memory"),
    ("2026-03-20", "X-energy public S-1 (Axios)", "source"),
    ("2026-07-31", "Westinghouse confidential IPO filing", "source"),
    ("2026-09-08", "Holtec IPO roadshow launch", "source"),
    ("2026-09-16", "Holtec IPO suspended (Reuters/Bloomberg)", "source"),
    ("2026-11-03", "Nuclea Energy SPAC announced", "source"),
]


def load():
    tick = NUC + SPEC + ["SPY"]
    px = yf.download(tick, start="2008-01-01", auto_adjust=True, progress=False)["Close"]
    return px.dropna(how="all")


def main():
    px = load()
    r = px.pct_change() * 100
    spy = r["SPY"]
    days = px.index

    def basket_ret(excl=None):
        cols = [c for c in NUC + SPEC if c != excl]
        return r[cols].mean(axis=1, skipna=True)

    def fwd(b, i, a, z):  # compounded basket-minus-SPY from close of day i+a to close of day i+z
        if i + z >= len(days):
            return np.nan
        bb = np.prod(1 + b.iloc[i + a + 1:i + z + 1] / 100) - 1
        ss = np.prod(1 + spy.iloc[i + a + 1:i + z + 1] / 100) - 1
        return (bb - ss) * 100

    base = basket_ret()
    # basket 20-session run-up in excess of SPY, known at the close of day i
    cum_b = (1 + base.fillna(0) / 100).cumprod()
    cum_s = (1 + spy.fillna(0) / 100).cumprod()
    runup = ((cum_b / cum_b.shift(20)) - (cum_s / cum_s.shift(20))) * 100

    def row(d, label, excl=None):
        d = pd.Timestamp(d)
        i = days.searchsorted(d)
        if i >= len(days):
            return None
        b = basket_ret(excl)
        out = {"date": str(days[i].date()), "event": label,
               "pre20": round(fwd(b, i - 21, 0, 20), 1) if i > 21 else None,
               "d0": round((b.iloc[i] - spy.iloc[i]), 1),
               "d1": round((b.iloc[i + 1] - spy.iloc[i + 1]), 1) if i + 1 < len(days) else None}
        for h in (5, 20, 60):
            v = fwd(b, i, 1, 1 + h)
            out[f"x{h}"] = None if np.isnan(v) else round(v - COST, 1)
        out["runup20"] = None if np.isnan(runup.iloc[i]) else round(runup.iloc[i], 1)
        return out

    deb = [row(d, l, t if t in NUC + SPEC else None) for d, t, l, _ in DEBUTS]
    hed = [row(d, l) for d, l, _ in HEADLINES]

    # control: non-overlapping-ish sample of all days, same run-up bucket, same windows
    allx = {}
    for h in (5, 20, 60):
        s = pd.Series([fwd(base, i, 1, 1 + h) for i in range(30, len(days) - 62)], index=days[30:len(days) - 62])
        allx[h] = s - COST
    ctrl_run = runup.loc[allx[20].index]

    def control(run, h):
        if run is None:
            return np.nan
        lo, hi = run - 10, run + 10
        m = (ctrl_run >= lo) & (ctrl_run <= hi)
        return allx[h][m].mean()

    for rows, name in ((deb, "DEBUTS"), (hed, "HEADLINES")):
        print(f"\n{name}")
        df = pd.DataFrame(rows)
        for h in (5, 20, 60):
            df[f"ctrl{h}"] = [round(control(x, h), 1) for x in df["runup20"]]
        print(df.to_string(index=False))
        for h in (5, 20, 60):
            v = (df[f"x{h}"] - df[f"ctrl{h}"]).dropna()
            if len(v) > 1:
                t = v.mean() / (v.std(ddof=1) / math.sqrt(len(v)))
                print(f"  x{h} minus run-up control: mean {v.mean():+.1f}%  median {v.median():+.1f}%  "
                      f"share below 0 {np.mean(v < 0):.0%}  n {len(v)}  t {t:+.2f}")
        df.to_json(os.path.join(os.path.dirname(__file__), f"round97_{name.lower()}.json"), orient="records", indent=1)

    # how did the debuting names themselves do after their first close (survivorship-free: all listed here)
    print("\nDEBUT NAMES: first close -> later (raw %, not vs SPY)")
    for d, t, l, _ in DEBUTS:
        if t in ("CEG", "KAP.IL"):
            continue
        try:
            h = yf.Ticker(t).history(start=d, auto_adjust=True)["Close"]
            c0 = h.iloc[0]
            pick = {k: round((h.iloc[min(k, len(h) - 1)] / c0 - 1) * 100) for k in (20, 60, 120)}
            print(f"  {t:5s} {d} first close {c0:7.2f}  +20 {pick[20]:+4d}%  +60 {pick[60]:+4d}%  +120 {pick[120]:+4d}%  "
                  f"now {h.iloc[-1]:.2f} ({(h.iloc[-1]/c0-1)*100:+.0f}%)")
        except Exception as e:
            print("  ", t, "ERR", e)


if __name__ == "__main__":
    main()
