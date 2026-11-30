# Shared owners and group moves (Nov 29, 2026)

Question (Faudel): do shared owners help explain group moves, like LEU jumping with Oklo on Nov 6?

Data: the SEC's Form 13F data set for holdings at Jun 30, 2026 (8,891 filings, public by Aug 14), 20 listed nuclear
names (our 13 plus LTBR, ASPI, EU, UROY, URG, FRMI, IMSR). Shared ownership of a pair = the sum, over managers holding
both, of the smaller of each one's share of the two stocks' 13F-reported shares; computed with and without the index
giants (BlackRock, Vanguard, State Street, Geode and similar). Returns: daily, Aug 15 to Nov 27, 2026 (after the
holdings were public, so no look-ahead). 190 pairs.

| Test | Result |
| --- | --- |
| Shared owners (no index giants) vs how closely each pair moves | rank correlation +0.51 (p < 0.0001) |
| Same, after taking out the whole group's daily move | +0.27 (p = 0.0002) |
| Regression of that group-adjusted co-movement on shared owners and same sub-group | shared owners +0.54 (t 2.6); same sub-group +0.26 (t 5.3) |
| Pairs inside the same sub-group (miners, fuel, power, small reactors), n = 47 | +0.53 (p < 0.001) |
| Pairs across sub-groups, n = 143 | +0.00 (p = 0.96) |
| Nov 6: each name's shared owners with OKLO vs its move that day (vs the S&P), n = 19 | +0.09 (p = 0.71) |
| Nov 6: each name's sensitivity to the group (Aug 15 - Nov 4) vs its move | +0.23 (p = 0.33) |

Verdict: shared owners do explain part of how our names move together, but only inside sub-groups, where the same ETFs
and funds hold them (VanEck and Global X's managers hold 8-11% of both LEU and OKLO). They did not explain Nov 6:
almost every name bounced after the Nov 5 sell-off, and who bounced most did not line up with who shares OKLO's
holders. LEU has the highest sensitivity to the whole group of the 20 names (1.4x), which fits a big move on a
group-wide rebound; one day is too few to say more. Holdings are 45+ days old, so this is for who could get dragged
along, not for timing. Script: run inline in the Nov 29 chat session; the bot recomputes the overlaps each quarter
(holders13f.py, memory/shared_owners.json).
