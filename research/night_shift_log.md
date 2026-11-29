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
