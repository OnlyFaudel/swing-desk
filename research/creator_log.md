# Creator log

One entry per run: time, thread, what was found, verdict, what the next run should do.
Rotation: 1 insiders/holders -> 2 government/regulators -> 3 people -> 4 idea lab -> 5 data scout -> 1 ...

## 2026-11-29 08:55 UTC, thread 1 (insiders and big holders)
- Built the full official insider record: SEC Insider Transactions Data Sets (every Form 4, 2006 to 2026 Q3, 83 quarterly zips)
  for the 85-stock universe -> research/insider_trades_edgar.csv.gz (all open-market buys + officer/director sales >= $10k).
  Scripts: round66_insider_edgar.py (build), round66_insider_buys_test.py (buys), round66_insider_sells_check.py (sells).
- Buys: 8 variants (any >= $10k, >= $50k, CEO/CFO >= $100k, clusters of 2+ / 3+ insiders in 30 days, $250k+ in 30 days,
  and buys into a 20%+ fall). None works in both eras; win rates 43-50%, medians negative. Buys after a 20%+ fall look good
  (+4.5% / +6.0% in 20 days) but any 20%+ fall already gives +0.9% / +3.4% without insiders (t ~1 for the difference).
  Verdict: REJECTED fact added. Note agents.py's whale prompt and intel.py's note still say insider-buy clusters "matter";
  the rejected fact now overrides that for the agents. (Not edited: outside this run's file scope.)
- Sells: heavy/clustered insider selling is followed by slightly BETTER returns vs SPY (+0.4% to +0.9% in 20 days). Updated
  the existing "Insider sales in general" fact with the 18-year evidence.
- Current (Sep 15 - Nov 28 2026, EDGAR submissions API): only open-market buys were URG (CFO + VP Finance, Nov 11, $0.65-0.67;
  stock now $0.49) and ASPI (small, Sep). TLN/OKLO selling is mostly 10b5-1. 13G round for Sep 30: Global X / VanEck
  each own 5-7% of OKLO, SMR, LTBR, NNE, LEU (ETF-flow crowding). No activist 13D in our names. Facts added (context).
- Gaps: CCJ, NXE, DNN insiders report on Canada's SEDI, not EDGAR. 13F: the SEC 13F data set for Q3 2026 holdings
  (filings Sep-Nov 2026) is not out yet (latest covers filings to Aug 31); check in December.
- Access notes: SEC blocks User-Agents with the github noreply email; the repo's UA "SwingDesk research swingdesk.bot@gmail.com" works.
- Next run: thread 2 (government and regulators): NRC ADAMS licensing milestones for OKLO (Aurora COL), TerraPower/Kemmerer,
  SMR/TVA, Palisades restart status; DOE/LPO awards; FERC/PJM co-location and the Dec 2026 PJM auction; uranium import rules
  (Russian ban waivers end 2027, Section 232). Then congressional trades in our names (House Clerk / Senate eFD).
