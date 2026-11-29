"""Round 68 (Decision-Makers, thread 1: local and state decisions).
How did the power stocks react to the 2026 state-level data-center political shocks?
Texas-exposed generators (VST, NRG, CEG via Calpine) vs the PJM-only peer TLN and XLU.

Events (first trading day the news could be traded, no look-ahead):
  2026-08-03  Gov. Abbott press release: PUCT/ERCOT audit of every data center in the interconnection queue
              (time of day not stated, so day 0 = Aug 3 and Aug 4 shown separately)
  2026-09-21  Abbott letter: TCEQ to issue no data-center permits until the audit is done
  2026-11-04  Day after Nov 3 election: Texas elects Gina Hinojosa (pledged a data-center moratorium);
              Ohio elects Amy Acton (conditional moratorium); PA Democrats win a trifecta.
Earnings dates kept apart: NRG Aug 4 (confounds NRG on Aug 4), VST Aug 10 and Nov 6, TLN Nov 3.

Only 3 events: this is context, not a tradeable rule (no 2008-2018 history exists for this kind of shock).
"""
import yfinance as yf, pandas as pd, warnings
warnings.filterwarnings("ignore")
T = ["VST", "NRG", "CEG", "TLN", "XLU", "SPY"]
px = yf.download(T, start="2026-07-01", auto_adjust=True, progress=False)["Close"].dropna()
r = px.pct_change()

def show(label, d):
    x = r.loc[d]
    print(f"{label:<34}" + " ".join(f"{t}:{x[t]*100:+6.1f}" for t in T),
          f"| VST-TLN {(x.VST-x.TLN)*100:+5.1f}  NRG-TLN {(x.NRG-x.TLN)*100:+5.1f}")

def window(label, a, b):
    x = px.loc[b] / px.loc[a] - 1
    print(f"{label:<34}" + " ".join(f"{t}:{x[t]*100:+6.1f}" for t in T),
          f"| VST-TLN {(x.VST-x.TLN)*100:+5.1f}  NRG-TLN {(x.NRG-x.TLN)*100:+5.1f}")

print("Daily returns (%)")
for lab, d in [("Aug 3 (Abbott audit, day 0)", "2026-08-03"), ("Aug 4 (day 1; NRG earnings)", "2026-08-04"),
               ("Sep 21 (TCEQ permit pause)", "2026-09-21"), ("Sep 22", "2026-09-22"),
               ("Nov 3 (election day)", "2026-11-03"), ("Nov 4 (results)", "2026-11-04"),
               ("Nov 5", "2026-11-05"), ("Nov 6 (VST Q3 earnings)", "2026-11-06")]:
    show(lab, d)
print("\nWindows (%)")
window("Jul 31 -> Aug 7 (pre VST earn.)", "2026-07-31", "2026-08-07")
window("Nov 3 -> Nov 5", "2026-11-03", "2026-11-05")
window("Nov 3 -> Nov 27", "2026-11-03", "2026-11-27")
window("Jul 31 -> last close", "2026-07-31", px.index[-1])
