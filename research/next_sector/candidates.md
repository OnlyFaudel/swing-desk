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
| **Precious metals miners** | **+1.66% (2.3) / +1.36 / +1.95** | **+1.94% (2.0) / +2.24 / +1.83** | **15 of 15** | **0.42** | **0.31** |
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

- **Precious metals miners are the only sector besides ours where both rebound tests made money in BOTH eras**, with every
  name trading since 2008 (so every rule can be tested the desk's way), and they move least with our uranium stocks (0.42)
  and with the S&P (0.31). As a second desk they would smooth the combined account, not double the same bet.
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

## Open (for the Night Shift)

1. Rerun the precious-metals tests with the live exits (+10% take-profit) and inside a copy of the whole-account simulator
   with this basket, and check comeback, fear-fade and year-end on it.
2. An independent check: junior miners (GDXJ names) and silver-only names separately.
3. Rare earths with only the names that have 2008 history, to see if 2019-26 is a data artifact.
