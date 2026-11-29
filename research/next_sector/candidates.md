# Next sector: candidates and the machine test (2026-11-29)

## The test (research/next_sector/round66_sector_scan.py)

The desk's own crash-rebound tests run on each candidate basket, 2008-2026, the same way for every sector: signal at a
close, entry at the next close, return minus the S&P 500 over the same days after 0.2% costs, no overlapping trades in a
stock, trades on the same day averaged first (t-stats on days). Liquidity filter: price >= $3 and 20-day dollar volume
>= $5M. Sharp = down 15%+ in 5 sessions, hold 10. Panic = S&P -2% and the stock -3% on the day and 15%+ under its 20-day
high, hold 5. Deep = down 25%+ in 5 sessions, hold 10.

| Sector | Sharp: all (t) / 2008-18 / 2019-26 | Panic: all (t) / 2008-18 / 2019-26 | Names with 2008 data | Corr. with our basket | Corr. with S&P |
|---|---|---|---|---|---|
| Uranium/nuclear (ours) | +1.76% (1.4) / +0.45 / +2.29 | +1.01% (1.2) / +0.94 / +1.62 | 5 of 13 | 1.00 | 0.54 |
| **Precious metals miners** (failed the round-67 check) | **+1.66% (2.3) / +1.36 / +1.95** | **+1.94% (2.0) / +2.24 / +1.83** | **15 of 15** | **0.42** | **0.31** |
| Rare earths / critical minerals | +1.55% (1.4) / +4.24 / +0.16 | +0.73% (1.0) / +0.89 / +0.67 | 7 of 15 | 0.61 | 0.54 |
| Copper / industrial metals | +0.78% (0.9) / +1.28 / +0.17 | +0.52% (0.8) / +1.17 / -0.08 | 8 of 10 | 0.56 | 0.65 |
| Natural gas / LNG | -0.16% / +1.31 / -1.80 | +1.45% (1.4) / +1.83 / +0.90 | 5 of 11 | 0.15 | 0.09 |
| Quantum | +3.41% (0.8), 2019-26 only | -3.10% | 1 of 5 | 0.27 | 0.23 |
| Bitcoin miners turned AI hosts | -0.10% | -0.16% | 1 of 11 | 0.47 | 0.45 |
| Drones / defense tech | -0.15% | -0.48% | 7 of 12 | 0.45 | 0.50 |
| Space | -0.51% | -0.94% | 3 of 12 | 0.51 | 0.51 |
| Small/mid biotech | -0.43% | -0.04% | 9 of 12 | 0.40 | 0.58 |

Baskets: precious metals NEM, B (Barrick), AEM, KGC, AU, PAAS, AG, HL, CDE, EGO, IAG, SSRM, HMY, GFI, FSM. Rare earths and
critical minerals MP, USAR, ALB, SQM, LAC, UAMY, NB, PPTA, TMC, CRML, FCX, SCCO, TECK, IDR, AMR. Space RKLB, ASTS, LUNR, PL,
RDW, SPCE, IRDM, VSAT, BKSY, GSAT, MNTS. Quantum IONQ, RGTI, QBTS, QUBT, ARQQ. Bitcoin/AI hosts MARA, RIOT, CLSK, IREN, CIFR,
WULF, HUT, CORZ, APLD, BTDR. Drones/defense KTOS, AVAV, RCAT, ONDS, UMAC, DPRO, LHX, NOC, LMT, HII, PLTR, MRCY. (The natural
gas basket's volatility figure is distorted by one or more bad price series; treat that row as rough.) 30 sector-test
combinations were run, so a single t near 2 is not proof on its own.

## Reading

- **Precious metals miners passed this first screen, but failed the independent check (round 67, below).** Both rebound
  tests made money in both eras here, with every name trading since 2008 and low correlation with our stocks (0.42) and the
  S&P (0.31). The Night Shift's follow-up shows the edge is the whole gold-miner group bouncing (zero vs GDX), it fails on
  20 new junior names, and at the live entry (same-day close) the sharp-drop rule loses its 2008-18 edge.
- **Rare earths / critical minerals have the most uranium-like story** (US government equity stakes, China's export
  controls, a strategic stockpile bill), but the sharp-drop rebound only worked in 2008-18 (+0.16% since 2019), half the
  basket has no 2008 history, and it moves with our stocks (0.61): a second desk there would mostly add more of the same risk.
- **Quantum, space, bitcoin miners turned AI hosts, and drones**: the rebound machine loses money or can't be tested (too
  little history). Exciting stories, wrong fit for this machine.

## Context (Nov 2026, sources)

- Gold: record ETF holdings (4,256 t) and Q3 2026 average price $4,262/oz (World Gold Council via PR Newswire, Nov 9 2026);
  gold crossed $5,000 for the first time in January 2026 (Seeking Alpha, Jan 26 2026). Silver: below $49 at its 2026 low
  before rebounding above $52 in November (Kitco/Heraeus, Nov 9 2026), after trading near $110 earlier in the year.
- Rare earths: US government stakes in MP Materials (about 15%) and USA Rare Earth (about 10%, with $1.6B of support);
  China still throttling shipments under a truce expiring in November 2026 (Nasdaq/Benzinga/Columbia CGEP, 2025-26).
- Quantum: pure plays down 41-65% over the year to Nov 10 2026, with tiny revenues (24/7 Wall St, Nov 10 2026).
- Bitcoin miners turned AI hosts: huge 2025-26 rally on hyperscaler leases (IREN-Microsoft $9.7B, Cipher-AWS $5.5B).
- Drones: AVAV, RCAT and KTOS down significantly in 2026 despite record backlogs (Barchart, 2026).
- Space: the SpaceX IPO happened in 2026; smaller names trade on its halo (Motley Fool, Nasdaq, 2026).

## Independent check of precious metals (Night Shift, round 67, 2026-11-29)

Scripts: research/next_sector/round67_pm_rules.py (per-trade, live exits) and round67_pm_account.py (the whole-account
simulator research/round64_darwin_sweep.py, unchanged, with live settings, on a precious-metals stock list). About 130
variants in all, so a single t near 2 means little.

**Per trade, live exits (sell at a +10% close or after 10 / 6 sessions), vs the S&P after 0.2% costs, trades averaged per day:**

| Rule, basket | Buy at the signal close (live) | Buy at the next close (round 66 style) | vs GDX instead of the S&P |
|---|---|---|---|
| Sharp drop, original 15 | +1.22% (t 2.0); 2008-18 **+0.19**, 2019-26 +2.63 | +1.71% (t 2.7); +1.22 / +2.37 | **-0.18%** |
| Sharp drop, 20 NEW juniors/mid-tiers (EXK, MUX, SA, NG, BTG, DRD, SKE, VGZ, THM, ASM, USAS...) | +0.81% (t 0.9); **-0.81** / +2.02 | +0.40% (t 0.4); -0.63 / +1.18 | -0.52% |
| Panic, original 15 | +1.64% (t 1.6); +1.71 / +1.55 (2013-18 -5.2) | +2.15% (t 2.3); +2.03 / +2.35 | -0.11% |
| Panic, 20 NEW juniors | **-0.37%**; -1.34 / +0.59 | +1.25% (t 1.0); +0.58 / +1.88 | +0.05% |
| Comeback / fear fading / year-end, original 15 | +2.4% / +0.7% / +3.4%, each 18-39 signal days, t < 1.7, eras or sub-periods disagree | similar | +2.2% / -0.3% / +0.2% |

Silver-only (9 names) and royalty companies (WPM, FNV, RGLD, OR) look the same: positive vs the S&P mostly in 2019-26,
about zero vs GDX. A miner's crash is almost always the whole group crashing; the bounce is the group's, so picking the
stock adds nothing. The group itself: GDX down 10%+ in 5 sessions, then 10 sessions: +1.8% (signal close) / +2.2% (next
close) vs the S&P, t 1.3 / 1.9, 56 signals; at 8% or 12% thresholds the eras disagree. Weak.

**Whole account (same rules, sizes, parking in SSO / T-bills, 10% cash, costs), $1,000 from 2008:**

| Account | %/yr | 2008-18 | 2019-26 | Sub-periods 08-12 / 13-18 / 19-22 / 23-26 | Worst drop |
|---|---|---|---|---|---|
| Nuclear desk, live (with the tier-2 big-stock list) | 24.8 | 16.8 | 36.7 | 12.4 / 19.8 / 34.2 / 39.9 | -39.1% |
| Precious-metals desk, same live setup | 23.9 | 20.0 | 29.4 | 23.4 / 16.6 / 28.5 / 30.3 | -32.5% |
| Nuclear desk, sector stocks only (no tier-2) | 24.1 | 17.6 | 33.7 | 9.1 / 24.3 / 25.1 / 43.4 | -41.7% |
| Precious-metals desk, sector stocks only | 18.3 | 14.5 | 23.7 | 12.0 / 16.1 / 19.4 / 28.2 | -40.2% |
| Precious-metals, 15 core names only (no juniors) | 19.8 | 16.3 | 24.7 | 13.1 / 18.3 / 20.1 / 29.5 | -36.7% |
| Parking only (no stock rules) | 15.3 | 13.5 | 17.8 | 5.7 / 19.4 / 15.5 / 20.2 | -37.5% |
| 50/50 nuclear + precious metals (live setups) | 24.4 | 18.5 | 32.9 | 18.4 / 17.9 / 31.0 / 35.0 | -31.5% |

Reading: with only its own stocks, a precious-metals desk adds about 3 points a year over parking (1 in 2008-18, 6 in
2019-26) and LOSES to parking in 2013-18 (the gold bear: money in miners instead of SSO); the nuclear desk beats parking in
all four sub-periods. The precious-metals desk's good live-setup number comes mostly from the tier-2 big-stock list it
shares with the nuclear desk, which is why the two accounts' daily returns correlate 0.80: a second desk built this way
would not be a separate bet. Adding the juniors hurts (18.3 vs 19.8). A 50/50 split trims the worst drop (-31.5% vs
-39.1%) for about the same return, but that is mostly two half-size copies of the same parking and tier-2 trades.
Post-hoc split tried and rejected: miner crashes while gold is below its 200-day looked strong on the original 15 (sharp,
next close, +3.2%, t 3.4, both eras) but reversed on the new juniors (-0.9%), so it was a fluke.
Survivorship: all baskets are today's listed names (bankrupt juniors are missing), which flatters juniors most.

**Verdict:** precious-metals miners are not a second desk for this machine. The crash-rebound rules there only collect the
gold-miner group's bounce, which is weak on its own (GDX-level t under 2) and depends on the gold cycle.

## Open (for the Night Shift)

1. ~~Precious metals with live exits, whole-account simulator, juniors and silver separately~~ done (round 67): rejected.
2. Rare earths with only the names that have 2008 history, to see if the 2019-26 failure is a data artifact.
3. The machine favours sectors where a single stock's crash is often its OWN news (not the group's): check, for each
   remaining candidate, how much of a crash day is the sector's move (stock vs sector ETF) before testing; our nuclear
   names' rebounds should also be checked vs URA/URNM to see how much is stock-level.
4. Sectors not yet tested: utilities-adjacent grid equipment, shipping/tankers, oil services, homebuilders, regional
   banks, cannabis, solar (TAN names with 2008 history: FSLR, ENPH from 2012, SEDG from 2015).
