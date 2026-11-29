# Next sector (a second desk like the uranium one)

The owner wants a second desk built exactly like Swing Desk for another sector with big upside, niche, and workable
(liquid stocks, public catalysts, data back to 2008 so the rules can be tested in both eras). Candidates and the
quantitative check (our crash-rebound rules run on each sector's basket, 2008-2026, vs the S&P after costs) live here.
The decision goes in decision.md once a sector passes and the owner picks it; after that the new desk's own chat takes over.

## Faudel's decision (2026-11-29, noon)

Keep testing sectors with the SAME machine until one passes. When one does, it gets a desk built exactly like this one,
learning and progressing the same way. Once both desks have live data, the AIs learn from both sides and the knowledge
gets combined into one better trading program. Until a sector passes, there is no decision.md, so the Night Shift keeps
every third run on this thread.

## The pass bar (all must hold; this is how precious metals and grid equipment were judged)

1. Screen: a sharp-drop or panic rule beats the S&P after 0.2% costs in BOTH 2008-18 and 2019-26 (live exits, entry at
   the signal close and at the next close).
2. New names: the same rule on names NOT in the screening basket (juniors, mid-tiers, recent listings) is positive in
   both eras. This guards against a basket picked with hindsight.
3. Whole account: in the account simulator (research/round64_darwin_sweep.py, unchanged, live settings) a desk on that
   sector beats parking alone in all four stretches: 2008-12, 2013-18, 2019-22, 2023-26. The nuclear desk does.
4. Its own bet: that account's daily returns move less than 0.6 with the nuclear desk's (otherwise it's the same desk twice).
5. Not required: beating its own sector fund. Our own desk mostly rides group bounces too (round 70); record the group
   share as a diagnostic, not a veto.
6. Count everything: 50 baskets and roughly 807 variants so far (rounds 66-71, 68, 75, 76, 77, 79, 82; round 82 = China ADRs, 6 baskets, 72 screen variants + 6 account runs, passed checks 1-2, rejected at check 3 (loses to parking in 2023-26) and 0.82 on check 4; round 79 = fertilizers and potash, 7 baskets, 84 variants, rejected at the screen; round 75 = hydrogen, 4 baskets, 48 variants; round 76 = lithium, 6 baskets, 72 variants; round 77 = steel, 6 baskets, 72 screen variants + 6 account runs; first sector through checks 1-3, failed check 4 at 0.90). The more baskets tested, the more
   likely one passes by luck, so checks 2 and 3 are never skipped.

## What "like ours" means (test these first)

A theme group that booms and busts together on policy, commodity prices or hype; small and mid caps with heavy retail
interest and high short interest; a long-term demand story, so crashes get bought back; at least 8-10 liquid names with
2008 history. Untested sectors that fit: ~~hydrogen and fuel cells (PLUG, FCEL, BLDP, BE)~~ (round 75: rejected), ~~lithium on its own~~ (round 76: rejected), ~~steel~~ (round 77: rejected at check 4, correlation 0.90),
~~fertilizers and potash (MOS, CF, NTR, IPI)~~ (round 79: rejected at the screen), ~~uranium-adjacent Canadian juniors~~ (skipped: our own theme, so check 4 fails by design, and TSX-V, not Alpaca). Weaker fit (no
long-term story): airlines, casinos. Proposed after the list ran out: ~~China ADRs~~ (round 82: rejected at check 3).
The Sector Scout stopped after round 82: no untested sector left that genuinely fits (see candidates.md, Open item 6).
