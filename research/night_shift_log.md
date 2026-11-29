# Night Shift log

One entry per run: time, what was picked up (and from which log), what was found, verdict, what's still open.

## 2026-11-29 ~09:40 UTC (run 1, NEXT SECTOR thread: log had 0 entries)
- Picked: research/next_sector/candidates.md "Open (for the Night Shift)" item 1-2, the independent check of the round-66
  precious-metals result (the only candidate that passed both eras). PJM auction / regulator checks left to Creator thread 2,
  which is scheduled for them next.
- Did: round67_pm_rules.py (live exits, five live rules, original 15 vs 20 NEW junior names, silver-only, royalties, entry
  at the signal close and the next close, vs the S&P and vs GDX) and round67_pm_account.py (the whole-account simulator,
  unchanged, live settings, on a precious-metals stock list; plus 50/50 with the nuclear desk). ~130 variants.
- Found: vs GDX every rule is ~0, so the bounce is the gold-miner group's, not the stock's; the 20 new juniors fail (sharp
  +0.4%, 2008-18 negative); at the live entry the sharp drop has no 2008-18 edge (+0.2%). Whole account: precious-metals
  stocks alone add ~3 pts/yr over parking (18.3 vs 15.3%/yr) and lose to parking in 2013-18; the nuclear desk adds ~9 and
  beats parking in every sub-period. The PM desk's 23.9% with tier-2 is the shared tier-2 list (daily corr 0.80 with ours).
  A post-hoc gold-below-200d split looked strong (t 3.4) and reversed on the juniors.
- Verdict: REJECTED as a second desk; desk fact added (status rejected), candidates.md updated (table flagged, new section).
- Still open: rare earths with only 2008-history names; a pre-test screen for each candidate (how much of a stock's crash is
  its sector's move: stock vs sector ETF), incl. our own names vs URA/URNM; untested sectors (grid equipment, shipping,
  oil services, homebuilders, regional banks, solar). No sector has passed yet; decision.md not written.

## 2026-11-29 ~10:45 UTC (run 2, live-desk follow-up)
- Picked: the round64 Darwin audit's open item (desk_facts "Darwin audit", signals: "slot swap kept, watch it", only 2 of 4
  sub-periods). Not the PJM/FERC or Dec 3 PUC checks: Creator thread 2 and Decision-makers thread 2 are scheduled for those next.
  Pattern Lab ledger doesn't exist yet (lab started today; data/pattern_lab/ not in the repo) and the queue is empty.
- Did: fresh round64_data.py download; round69_slotswap_check.py (round64 copy + COST and a swap dump) and
  round69_slotswap_events.py (each swap vs keeping the sold lot, live exits, vs the S&P, minus the extra 0.2% round trip).
  Grid: swap on/off, sell-at 4/6/8/10%, costs 0.2/0.4%, with and without the tier-2 list. ~25 variants.
- Found: per swap the edge is ~0 in both eras (-0.46% n22 / -0.03% n40, t ~0); new lot and kept lot both ~-0.5% vs the S&P.
  Whole account, live settings: OFF 25.6%/yr vs ON 24.9%, worse in all four sub-periods; worse again at 0.4% costs;
  sell-at-8% ties OFF, 4% clearly worse. Only the no-tier-2 sim favours it, from 5 swaps in 2008-12.
  Side findings: Yahoo no longer serves X (delisted) and serves SQ as XYZ, so fresh runs sit ~1 pt/yr below the round64
  figures (2008-12 most); the panic 3/4-size change still wins in all four sub-periods on fresh data.
- Verdict: slot swap = no edge, small cost. Desk fact added (status live, recommendation: switch off
  sharp_drop.swap.enabled; config not touched, Faudel's call). One-line pointer added to the Darwin fact.
- Still open: Faudel to decide on the swap; restore X history for the simulator (a cached copy on the VM?) so fresh
  environments reproduce round64; next run (3) is the NEXT SECTOR thread (pre-test screen stock vs sector ETF, rare earths,
  untested sectors).
