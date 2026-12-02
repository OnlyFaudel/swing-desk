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

## Round 70 screen: eight more sectors, judged against their own group (Night Shift, 2026-11-29)

Script: research/next_sector/round70_sector_screen.py. Live exits (sharp: +10% close or 10 sessions; panic: +10% or 6),
0.2% costs, trades averaged per day, 2008-2026. New this round: every rule is judged three ways, vs the S&P, vs the
sector ETF, and vs the leave-one-out (LOO) basket = the other names in the same sector, because round 67 showed a
sector can beat the S&P only because the whole group bounces. Sharp drop, entry at the signal close (live):

| Sector (names / with 2008 data) | vs S&P: all (t) / 08-18 / 19-26 | vs LOO: all / 08-18 / 19-26 | vs ETF | Group share of a crash | Verdict |
|---|---|---|---|---|---|
| Nuclear, ours (13 / 5) | +1.44 (1.4) / +0.13 / +1.84 | +0.82 / +2.37 / **+0.34** | URA +1.01 (2010-18 -1.0) | 0.52 | (see below) |
| **Grid equipment (17 / 12)** | **+2.21 (3.2) / +1.76 / +2.57**, all 4 sub-periods + | +0.96 (1.5) / +1.28 / +0.70 | GRID +2.11 (t 3.0) | 0.48 | failed round 71 |
| Oil services (17 / 12) | -0.87 / +0.39 / -1.85 | -0.65 | OIH -0.11 | 0.71 | rejected |
| Shipping / tankers (17 / 9) | +1.08 (1.2) / +0.60 / +1.53; 13-18 -1.4 | +0.99 / +1.57 / +0.43 | none | 0.51 | rejected (panic vs LOO +1.3, t 2.1, but vs S&P 08-18 -0.3) |
| Homebuilders (11 / 9) | +0.94 (1.0) / +1.32 / +0.10 | +0.57 | ITB +1.26 | 0.71 | rejected |
| Regional banks (14 / 13) | +2.15 (2.0) / +2.94 / +0.45 | +0.36 / +0.27 / +0.54 | KRE +1.75 | 0.73 | rejected: the 2008-12 group bounce |
| Solar (11 / 2) | +1.30 (2.0) / +0.32 / +1.90 | +0.45 | TAN +1.34 | 0.50 | rejected: 2 names with 2008 data, ~0 vs LOO |
| Coal (8 / 2) | -1.74 | -0.48 | none | 0.46 | rejected |
| Rare earths, 2008-data names only (8 / 7) | +2.06 (2.2) / +2.44 / +1.75 | +0.49 / +1.20 / **-0.08** | REMX +1.17 | 0.38 | rejected: group bounce |
| Cannabis (7 / 0) | +0.82 (0.7), 2019-26 +0.19 | +1.35 | MSOS +1.42 | 0.55 | untestable (no 2008 history) |

Group share = median of (the other names' 5-day move / the stock's 5-day move) on sharp-drop days. The three sectors
where a crash is ~70% the group's (oil services, homebuilders, regional banks) all fail vs LOO, so a low group share
looks necessary; it is not enough (solar, coal and shipping have ~0.5 and still fail). Splitting each sector's crashes
into own-news (group down <5%) and group crashes gave no consistent sign across sectors (vs LOO: grid +1.6 vs +0.1,
shipping +2.8 vs +0.1, but oil services -1.2 vs -0.2, rare earths -1.1 vs +0.7), so no rule comes out of it.
Item 2 answered: rare earths with only 2008-history names work vs the S&P in both eras, so round 66's 2019-26 failure
came from the newer names (MP, USAR, LAC, NB ...), but vs the other names it is a group bounce (-0.1% in 2019-26), the
same story as precious metals.

**Our own names (item 3):** since 2019 the nuclear sharp-drop and panic rules earn +1.8% / +3.1% vs the S&P but only
+0.3% / +0.2% vs the other core names: most of what they collect is the nuclear group's bounce. In 2008-18 it was the
other way round (+2.4% / +2.8% vs LOO, few names). Desk fact added (context); a group-level entry (URNM / basket after a
group crash) vs the stock-level rules is untested.

## Independent check of grid equipment (Night Shift, round 71, 2026-11-29)

Script: research/next_sector/round71_grid_check.py. About 70 more combinations.

| Basket | Sharp, signal close, vs S&P: all (t) / 08-18 / 19-26 / 23-26 | minus always-in baseline | Panic, signal close, vs S&P |
|---|---|---|---|
| Round-70 18 names (today's winners) | +2.21 (3.2) / +1.76 / +2.57 / +2.4 | +2.02 | +1.38 (2.8) |
| **28 NEW names** (AMSC, FLR, TPC, ENS, GNRC, ITRI, VMI, PLPC, IESC, AGX, STRL, GVA, ACM, TTEK, BDC, ROK, EMR, AME, AEIS, REZI, LII, MOD, TT, J, KBR, GE, CW, APOG) | **+0.70 (1.3) / -0.40 / +1.56 / +2.7** | +0.69 | +0.68 (1.4), 23-26 +3.8 |
| All 46 | +1.32 (2.9) / +0.31 / +2.13 | +1.24 | +0.90 (2.2) |

Whole account (round64_darwin_sweep.py unchanged, live settings, no tier-2 list, $1,000 from 2008):

| Account | %/yr | 08-12 / 13-18 / 19-22 / 23-26 | Worst drop |
|---|---|---|---|
| Nuclear desk (no tier-2) | 24.1 | 9.1 / 24.3 / 25.1 / 43.4 | -41.7% |
| Grid desk, 28 new names | 18.7 | 5.2 / 19.8 / 17.0 / 36.8 | -39.9% |
| Grid desk, round-70 18 names | 17.6 | 5.0 / 20.4 / 18.8 / 28.4 | -43.2% |
| Grid desk, 18 core + 28 related | 19.2 | 1.1 / 19.8 / 22.3 / 40.6 | -47.3% |
| Parking only | 15.3 | 5.7 / 19.4 / 15.5 / 20.2 | -37.5% |
| 50/50 nuclear + grid (new names) | 21.9 | 7.2 / 22.3 / 22.0 / 41.2 | -39.4% |

Reading: the round-70 result is a hindsight basket. On names it never saw the sharp drop has no 2008-18 edge, and the
whole-account grid desk beats parking clearly only in 2023-26 (+1.5 pts in 2019-22, none in 2008-18) (the AI-power capex boom); its account correlates 0.89 with the
nuclear desk's, and many grid names (ETN, PWR, HUBB, NVT, POWL, VRT, GEV, MOD, GE, TT, MTZ, FLR, J, KBR, ACM) are already
in the live panic rule's related list. **Verdict: rejected as a second desk.**

Context (Nov 2026): AI-power names (GEV, VRT, PWR) sold off with AI infrastructure in October and November
([Webull](https://www.webull.com/news/15900081069682688), [Finimize](https://finimize.com/content/ai-infrastructure-stocks-took-a-beating-in-october),
[Trefis, Nov 5](https://www.trefis.com/articles/622736/what-s-happening-with-vertiv-stock/2026-11-05)), i.e. they trade
with our power names. Tankers: VLCC rates came off record highs in November on geopolitics
([Kpler, Nov 13](https://www.kpler.com/blog/vlcc-rates-retreat-from-record-highs-amid-geopolitical-shifts-and-fundamental-pressures),
[Seatrade on DHT's Q4 bookings](https://www.seatrade-maritime.com/tankers/dht-books-68-of-vlcc-q4-spot-days-at-a-staggering-579-900-average?linkId=1034834510)):
a war-distorted cycle, which is the opposite of what a 2008-2026 rule test can lean on.

## Cancer vaccines / mRNA / oncology (round 68, Faudel's idea, 2026-11-29)

Script: research/next_sector/round68_cancer_mrna_scan.py (22 variants). vs the S&P and vs XBI, next-close entry, 0.2% costs.

| Basket | Sharp drop vs XBI: all / 08-18 / 19-26 | Panic vs XBI: all / without 2020 | Crash on its OWN news vs XBI | Names with 2008 data |
|---|---|---|---|---|
| Oncology, RNA and genomics with long history (14) | +0.14% (t 0.2) / -0.86 / +1.40 | +1.62% (t 1.8) / **+0.19% (t 0.3)** | +0.52% (t 0.6) | 14 of 14 loaded |
| mRNA, cancer vaccines, cell and gene therapy (14) | -0.21% / -0.67 / -0.09 | +4.21% (t 2.3) / **+0.86% (t 0.9)** | **-1.20%** | 2 of 14 |

Verdict: rejected. A biotech crash is usually a failed trial or an FDA rejection, real news that keeps sinking the stock;
the only strong number (panic) was the 2020 vaccine boom. A great long-term story (Moderna's Phase 3 win) is a reason to
own a company, not evidence that buying its crashes works. That is a different machine (trend or momentum), untested here.

## Hydrogen and fuel cells (Sector Scout, round 75, 2026-11-29)

Script: research/next_sector/round75_hydrogen.py (round-70 rule code, live exits, 0.2% costs, trades averaged per day,
vs SPY / the PBW clean-energy ETF / the other basket names). 48 combinations. Survivorship: Nikola, Hyzon, Advent and
other failed hydrogen names are missing, which flatters the rebounds; Westport (WPRT) returned only 2026 prices and
Chart Industries (GTLS) is no longer listed, so both are out.

| Basket (names / with 2008 data / liquid most of 2008-12) | Sharp vs S&P, signal close: all (t) / 08-18 / 19-26 | Sharp, next close: 08-18 / 19-26 | Panic vs S&P, signal close: all (t) / 08-18 / 19-26 | Panic, next close: 08-18 / 19-26 |
|---|---|---|---|---|
| Core US: PLUG, FCEL, BLDP, BE, CLNE, GEVO, HYLN + APD, LIN, CMI (10 / 7 / 4) | -0.60 (-0.7) / **-1.45** / -0.22 | -1.64 / +0.08 | +0.73 (0.8) / +0.80 / +0.66 | +0.98 / **-0.31** |
| Pure plays: PLUG, FCEL, BLDP, BE (4 / 3 / 0) | +0.12 (0.1) / **-0.69** / +0.33 | -0.00 / +0.89 | +1.74 (1.2) / +2.23 / +1.51 | +0.92 / **-0.74** |
| Small/mid only, no APD/LIN/CMI (7 / 4 / 1) | -0.89 (-1.0) / **-2.39** / -0.30 | -2.58 / +0.04 | +0.72 (0.6) / +0.25 / +1.14 | +0.01 / **-0.49** |
| Side check, European pure plays ITM, Ceres, Nel, PowerCell (4 / 3 / 0; not tradable on Alpaca) | +1.84 (1.3) / +0.45 (5 days) / +1.94 | -3.85 / -1.68 | +2.77 (1.3), 2019-26 only | 2019-26 +0.76 |

Group share of a crash (sharp): 0.40 core, 0.64 pure plays. Daily correlation of the small/mid basket with our nuclear
core: 0.30 (2010-18), 0.50 (2019-26).

**Verdict: rejected at check 1 (the screen).** The sharp-drop rule loses to the S&P in 2008-18 in every basket. The panic rule
is positive in both eras only when bought at the signal close, and turns negative in 2019-26 when bought at the next
close; the bar needs both, and its t is at most 1.2. It also misses a basic trait of "like ours": only three pure plays
(PLUG, FCEL, BLDP) have 2008 history and none of them passes the liquidity filter on most 2008-12 days. The only liquid
2008 names are CLNE and the big industrial-gas and engine makers (APD, LIN, CMI), which rarely crash. The European side
check flips sign between the two entries too. Context: by mid-2026 the hydrogen trade had narrowed to one name, Bloom
Energy, on its data-center power business ([24/7 Wall St, Aug 26 2026](https://247wallst.com/investing/2026/08/26/plug-power-sinks-5-bloom-and-fuelcell-slip-is-the-hydrogen-trade-narrowing-to-one-name/),
[Motley Fool, Jul 31 2026](https://www.fool.com/coverage/better-buy/2026/07/31/bloom-energy-or-plug-power-which-hot-fuel-cell-stock-is-a-better-buy-in-2026/)).
PLUG and BLDP trade near $1, so most of the group would fail the $3 price floor today as well.

## Lithium on its own (Sector Scout, round 76, 2026-11-29)

Script: research/next_sector/round76_lithium.py (round-70/75 rule code, live exits, 0.2% costs, trades averaged per day,
vs SPY / the LIT lithium ETF (from 2010) / the other basket names). 72 combinations. Lithium was partly inside round 66's
rare-earths/critical-minerals basket (ALB, SQM, LAC); this is the first test of lithium alone, with the small/mid
names and two new-name baskets. Survivorship: Livent and Arcadium (bought out), Piedmont (merged into Elevra), old
Lithium Americas (split 2023), Orocobre/Allkem/Galaxy are gone; Yahoo has no Piedmont or Sayona history. FMC is left
out (ag chemicals; lithium was a small side business until the 2018 Livent spin-off).

| Basket (names / with 2008 data / liquid most of 2008-12) | Sharp vs S&P, signal close: all (t) / 08-18 / 19-26 | Sharp, next close: 08-18 / 19-26 | Panic vs S&P, signal close: 08-18 / 19-26 | Panic, next close: 08-18 / 19-26 |
|---|---|---|---|---|
| US-tradable: ALB, SQM, LAR, SGML, SLI, LAC, ATLX, ELVR, IONR (9 / 2 / 2) | +1.33 (1.3) / +0.60 (18 days) / +1.45 | +2.24 / **+0.19** | +1.04 / +0.93 | +1.06 / **-1.28** |
| Big two only, ALB + SQM (2 / 2 / 2) | +0.28 (0.2) / +0.60 / +0.07 | +2.24 / +0.19 | +1.04 / +1.32 | +1.06 / -0.18 |
| Small/mid only (7 / 0 / 0) | +2.18 (1.6), 2019-26 only | 2019-26 +0.45 | 2019-26 +0.98 | 2019-26 -0.88 |
| NEW (A): Australian miners PLS, MIN, IGO, LTR, CXO (5 / 4 / 0; AUD, not on Alpaca) | +1.17 (0.7) / +3.32 (11 days) / +0.51 | +3.50 / +1.62 | +0.56 / -0.36 | +2.03 / -0.79 |
| **NEW (B): Chinese lithium A-shares Ganfeng, Tianqi, Chengxin, Yahua, Sinomine, Yongxing (6 / 1 / 0; CNY, not on Alpaca)** | **-2.22 (-1.4) / -4.18 / +0.00** | **-4.11 / -2.09** | -1.88 / -8.83 | +1.66 / -4.03 |
| NEW, A + B together (11) | **-0.76 (-0.7) / -2.30 / +0.29** | **-2.21 / -0.00** | -1.04 / -3.41 | +2.34 / -2.62 |

Sharp vs LIT (US basket, signal close): +0.70, 2010-18 -1.82 (8 days), 2019-26 +0.89. Group share of a crash 0.48.
The group itself (LIT down 10%+ in 5 sessions, then 10 sessions): 13 signals, -1.61% (signal close) / -0.71% (next close)
vs the S&P. Daily correlation of the US basket with our nuclear core: 0.22 (2010-18), 0.38 (2019-26).

**Verdict: rejected at check 2 (new names).** The screen is passed only on the letter: the sharp-drop rule on the US basket
is positive in both eras at both entries, but 2008-18 is 18 signal days on ALB and SQM alone (the only two US-tradable
lithium names with 2008 data), the next-close 2019-26 figure is +0.19%, every t is 1.3 or less, and the panic rule turns
negative at the next close in 2019-26. On names it never saw, the rule fails: the Chinese lithium producers (the only
real lithium companies outside the basket with 2008-18 history) lose 4.2% / 4.1% per trade in 2008-18 at the two entries,
and the 11 new names together lose 2.3% / 2.2% in 2008-18 and are about zero in 2019-26. The Australian miners look
positive, but their 2008-15 trades come from companies that were then gold, nickel or iron-ore businesses, on 11 signal
days. Checks 3 and 4 were not run (stop at the first failure). It also misses a basic trait of "like ours": 2 liquid
names with 2008 history, not 8-10. Context: lithium stocks fell in autumn 2026 on fears of a 2027 supply glut (LIT 33%
under its May high on Nov 6; Albemarle -24% over 60 sessions after warning on Q3 margins)
([Rio Times, Nov 6 2026](https://www.riotimesonline.com/lithium-markets-latam-friday-november-6-2026/); the page says it
is written by an automated newsroom), after a late-2025 rally on Ganfeng's 30% demand-growth call
([Seeking Alpha, Nov 17 2025](https://seekingalpha.com/news/4522957-lithium-prices-surge-to-highest-in-more-than-a-year-after-ganfeng-ceos-bullish-outlook)).
A boom-and-bust commodity group, but with too few listed names and too little history for this machine.

## Steel (Sector Scout, round 77, 2026-11-29)

Scripts: research/next_sector/round77_steel.py (round-70/75/76 rule code, live exits, 0.2% costs, trades averaged per day,
vs SPY / the SLX steel ETF / the other basket names; 72 combinations) and research/next_sector/round77_steel_account.py
(the whole-account simulator, research/round64_darwin_sweep.py unchanged, live settings WIDE=1 RES=0.1 SLOTSWAP=sharp
GMIN=0.06 MUT=psize=0.75, same substitution method as round 67; 6 runs). Survivorship: US Steel (bought by Nippon Steel),
AK Steel (Cliffs), Schnitzer/Radius, Haynes, Universal Stainless and Mechel are gone; Yahoo had no Olympic Steel (ZEUS)
history; Worthington is left out (WOR became a building-products company in the 2023 split; its steel arm WS is a new name).

| Basket (names / with 2008 data / liquid most of 2008-12) | Sharp vs S&P, signal close: 08-18 / 19-26 | Sharp, next close: 08-18 / 19-26 | Panic vs S&P, signal close: all (t) / 08-18 / 19-26 | Panic, next close: all (t) / 08-18 / 19-26 |
|---|---|---|---|---|
| US-tradable: CLF, NUE, STLD, CMC, MT, TX, GGB, SID, PKX, TS, RS (11 / 11 / 11) | +0.02 / +0.55 | +1.22 / +0.89 | +1.13 (1.8) / +1.62 / +0.29 | +1.23 (2.0) / +1.81 / +0.23 |
| Steelmakers only, no TS/RS (9 / 9 / 9) | -0.26 / +0.91 | +0.96 / +1.29 | +1.49 (2.3) / +1.90 / +0.80 | +1.35 (2.1) / +1.77 / +0.64 |
| Small/mid high-beta: CLF, SID, GGB, CMC, TX (5 / 5 / 5) | -1.21 / +1.26 | +1.14 / +1.45 | +1.18 (1.4) / +1.75 / +0.10 | +0.68 (0.8) / +1.04 / -0.00 |
| NEW (A): ASTL, WS, MTUS, FRD, NWPX, ATI, CRS, SIM (8 / 5 / 2) | +1.25 / +0.80 | +2.10 / -0.54 | +0.34 (0.4) / +0.49 / +0.09 | +0.13 (0.2) / +0.32 / -0.23 |
| NEW (B): Nippon, JFE, Kobe, Tata, JSW, SAIL, Baosteel, voestalpine, Salzgitter, thyssenkrupp, SSAB, BlueScope (12 / 12 / 2; local currency, not on Alpaca) | -0.26 / -0.01 | +0.82 / -1.27 | -0.06 (-0.1) / -0.01 / -0.20 | +0.58 (0.6) / +0.68 / +0.26 |
| NEW, A + B together (20) | +0.64 / +0.56 | +1.47 / -0.79 | +0.54 (0.7) / +0.38 / +0.90 | +0.24 (0.3) / +0.27 / +0.19 |

Panic vs SLX (US basket): +0.72 / +0.68 (signal close), +0.78 / +0.73 (next close); vs the other basket names +0.39 / +0.55.
Group share of a crash 0.63. The group itself (SLX down 10%+ in 5 sessions, then 10 sessions): 42 signals, +0.01% vs the S&P
(2019-26 -1.06%). Daily correlation of the US basket with our nuclear core: 0.50 (2010-18), 0.49 (2019-26).

Whole account ($1,000 from 2008, %/yr; 2008-12 / 2013-18 / 2019-22 / 2023-26; worst drop):

| Account | %/yr | Four stretches | Worst | Daily corr with nuclear account |
|---|---|---|---|---|
| Nuclear desk, live | 24.8 | 12.3 / 19.8 / 34.2 / 39.9 | -39.1% | 1 |
| **Steel desk, live (11 core + 8 new names as related, tier-2 on)** | 21.0 | 13.7 / 20.4 / 21.3 / 30.4 | -39.7% | **0.90** (08-18 0.93, 19-26 0.86) |
| Steel, 11 core only | 19.3 | 11.8 / **19.0** / 22.6 / 25.3 | -41.2% | 0.90 |
| Steel, 8 new names only as core (no hindsight) | 20.9 | 11.8 / 20.8 / 25.9 / 26.9 | -40.5% | 0.89 |
| Steel, live but no tier-2 list | 17.9 | 6.6 / 22.0 / 17.8 / 26.0 | -41.0% | 0.87 |
| Parking only | 15.3 | 5.7 / 19.4 / 15.5 / 20.2 | -37.5% | 0.79 |
| 50/50 nuclear + steel live | 23.1 | 13.0 / 20.1 / 27.9 / 36.1 | -37.1% | |

**Verdict: rejected at check 4 (its own bet).** Steel is the first sector to get through checks 1-3. Check 1: the panic
rule beats the S&P in both eras at both entries (US basket +1.62 / +0.29 at the signal close, +1.81 / +0.23 at the next
close; t about 2), with 11 liquid names that have 2008 history, the first basket that meets that trait; the 2019-26 edge is
thin and 2023-26 is negative (-0.3 / -0.9). The sharp-drop rule is about zero at the signal close in 2008-18. Check 2 passes
only on the letter: the 20 new names together are positive in all four cells (+0.38 / +0.90 and +0.27 / +0.19, t under 1),
but the US-listed new names lose at the next close in 2019-26 (-0.23) and the foreign steelmakers lose at the signal close.
Check 3 passes: the live steel desk beats parking in all four stretches (by 8.0, 1.0, 5.8 and 10.2 points), and so does the
no-hindsight version that uses only the new names as its core; the core-only version misses 2013-18 by 0.4. Check 4 fails
clearly: the steel account's daily returns correlate 0.90 with the nuclear account's (bar: under 0.6), so the 50/50 blend
earns less than the nuclear desk alone (23.1 vs 24.8%/yr) with a slightly smaller worst drop (-37.1 vs -39.1%). It is the
same desk twice. Part of that is structural: both accounts park in SSO and share the tier-2 list (parking alone correlates
0.79 with the nuclear account and 0.85 with steel), but even the part of each account's return above parking correlates
0.70 (0.80 in 2008-18, 0.59 in 2019-26). Note for Faudel: precious metals (0.80), grid (0.89) and steel (0.90) all fail
check 4 the same way, so with shared SSO parking the 0.6 bar may be out of reach for ANY second desk of this machine;
the question may need to be whether the excess-over-parking returns, not the whole accounts, are a separate bet.
Context: in autumn 2026 steel stocks traded on tariff headlines (Cliffs -9% on Sep 28 and -4% on Oct 15 as tariff doubt
returned, then a pop on Oct 19)
([24/7 Wall St, Sep 28](https://247wallst.com/investing/2026/09/28/cleveland-cliffs-sinks-9-as-selloff-outruns-steel-group-nucor-and-steel-dynamics-pull-back/),
[24/7 Wall St, Oct 15](https://247wallst.com/investing/2026/10/15/cleveland-cliffs-drops-4-as-tariff-doubt-returns-nucor-and-steel-dynamics-slip/),
[Motley Fool, Oct 19](https://www.fool.com/investing/2026/10/19/why-cleveland-cliffs-stock-popped-today/)): a policy-driven
boom-and-bust group, as the "like ours" traits ask, but one that moves with the market and with our own account.

## Fertilizers and potash (Sector Scout, round 79, 2026-11-29)

Script: research/next_sector/round79_fertilizers.py (round-77 rule code, live exits, 0.2% costs, trades averaged per day,
vs SPY / the MOO agribusiness ETF (no pure fertilizer ETF covers 2008-26) / the other basket names). 84 combinations.
Survivorship: Potash Corp and Agrium (merged into Nutrien in 2018; Yahoo has no POT/AGU history, so NTR starts 2018),
Terra Industries, Terra Nitrogen, Rentech Nitrogen, OCI Partners and the PhosAgro/Uralkali ADRs are gone; SQM is left out
as a lithium company now (round 76).

| Basket (names / with 2008 data / liquid most of 2008-12) | Sharp vs S&P, signal close: 08-18 / 19-26 | Sharp, next close: 08-18 / 19-26 | Panic vs S&P, signal close: 08-18 / 19-26 | Panic, next close: 08-18 / 19-26 |
|---|---|---|---|---|
| US-tradable producers: MOS, CF, NTR, IPI, ICL, UAN, LXU (7 / 5 / 3) | **-0.10 / -0.27** | +1.02 / **-0.02** | +0.76 / **-0.80** | +0.69 / **-1.20** |
| Big three MOS, CF, NTR (3 / 2 / 2) | +1.03 / **-0.47** | +1.79 / +0.67 (t 1.1) | +0.72 / **-0.41** | +0.65 / **-0.87** |
| Small/mid IPI, UAN, LXU, ICL (4 / 3 / 1) | **-0.91** / +1.03 | +0.72 / +0.38 | +0.66 / **-1.00** | +0.25 / **-1.25** |
| Broad ag inputs, the 7 + FMC, AVD, SMG, CVI, ASIX, ANDE (13 / 10 / 6; diagnostic) | -0.68 / -0.20 | -0.21 / -1.10 | +0.13 / -1.49 | +0.01 / -1.91 |
| NEW (A): FMC, AVD, SMG, CVI, ASIX, ANDE, CTVA, BG (8 / 6 / 4) | -0.21 / -0.42 | -0.28 / -1.74 | -0.30 / -2.64 | -0.56 / -2.89 |
| NEW (B): Yara, K+S, OCI, Chambal, Coromandel, GSFC, RCF, SABIC Agri-Nutrients, Dyno Nobel, Sinofert, Qinghai Salt Lake, Yuntianhua, Hualu Hengsheng (13 / 11 / 2; local currency, not on Alpaca) | -1.17 / +5.56 (11 days) | +1.76 / +6.21 | -1.62 / -1.23 | -0.84 / -4.57 |

Producers vs the other basket names: sharp +1.53 / -0.04 (signal close), panic +0.57 / +0.01; vs MOO about zero. Group
share of a crash 0.57 (big three 0.72). The group itself (MOO down 10%+ in 5 sessions, then 10 sessions): 13 signals,
+0.91% / +1.28% vs the S&P, 2 of them since 2019. Daily correlation of the producer basket with our nuclear core: 0.45
(2010-18), 0.41 (2019-26).

**Verdict: rejected at check 1 (the screen).** No rule beats the S&P in both eras at both entries on any producer basket:
on the main basket the sharp-drop rule loses in both eras at the signal close (-0.10 / -0.27) and the panic rule loses in
2019-26 at both entries (-0.80 / -1.20). The one cell that is positive at the next close in both eras (big three, sharp,
+1.79 / +0.67, t 1.1) loses at the live signal-close entry in 2019-26 and rests on MOS and CF (42 trades); vs the other
names it is negative. Whatever edge exists is in 2008-12 and has gone since. Checks 2-4 were not needed, but the new names
point the same way: the US ag-input names lose in every cell and the foreign producers' positive sharp-drop cells are
11-18 signal days on Yara and K+S. It also misses the "like ours" traits: big, profitable, mostly institutional companies
(MOS, CF, NTR) plus three small names, only 3 liquid with 2008 history, and crashes that are 57-72% the group's (a
fertilizer crash is a crop-price or gas-price move, not hype unwinding). Context: in 2026 US fertilizer prices moved
sharply in opposite directions by product (urea +9%, UAN28 -11% in early October;
[Fertilizer Daily, Oct 5 2026](https://www.fertilizerdaily.com/20261005-u-s-fertilizer-prices-split-sharply-as-urea-jumps-9-and-uan28-falls-11/md/)),
and farm groups told the Senate Agriculture Committee that fertilizer costs squeeze growers
([Senate Agriculture testimony, May 12 2026](https://www.agriculture.senate.gov/download/05/12/2026/testimony_kubik_05122026pdf)):
a commodity cycle, not a theme that retail buys back after crashes.

## China ADRs (Sector Scout, round 82, 2026-11-29)

Why this sector: README.md's "test these first" list is used up. Hydrogen, lithium, steel and fertilizers were rejected. Uranium-adjacent
Canadian juniors are our own theme, so they could never pass check 4, and they trade on the TSX-V, not Alpaca. The README
rates airlines and casinos a weaker fit. So this is a new sector proposed with the same traits. China ADRs are a theme group that booms and
busts together on policy (Beijing's 2021 crackdown, the Sep 2024 stimulus spike, US delisting and tariff threats). The
small and mid names (BILI, NIO, XPEV, FUTU, TAL) draw heavy retail interest and heavy shorting. The long-term story
(Chinese consumption, cheap valuations) keeps buyers coming back, and the driver is not US power demand. In autumn 2026
the group still traded on policy hopes and letdowns: BABA -5% and JD and PDD -4% on Oct 21 while the US market rose
([24/7 Wall St, Oct 21 2026](https://247wallst.com/investing/2026/10/21/china-tech-stocks-slide-while-broader-market-edges-higher-alibaba-sinks-5-jd-com-and-pdd-drop-4/)),
and China's AI boom was not lifting its stock markets ([CNN via KRDO, Oct 29 2026](https://krdo.com/news/2026/10/29/why-isnt-chinas-ai-and-tech-boom-saving-its-stock-markets/)).

Scripts: research/next_sector/round82_china_adrs.py and round82_china_account.py. The first uses the round-79 rule code
with live exits, 0.2% costs and trades averaged per day, judged vs SPY, vs FXI (KWEB only starts in 2013) and vs the
other basket names: 72 combinations. The second runs the whole-account simulator, research/round64_darwin_sweep.py,
unchanged with live settings, using the round-77 substitution method: 6 runs. Survivorship is heavy. SINA, Changyou,
Perfect World, Shanda, 51job, Home Inns and Qihoo are gone, and so are the state-owned ADRs delisted in 2021-23 (China
Mobile, PetroChina, Sinopec, China Life, Chalco, the airlines) and many small frauds.

| Basket (names / with 2008 data / liquid most of 2008-12) | Sharp vs S&P, signal close: all (t) / 08-18 / 19-26 | Sharp, next close: 08-18 / 19-26 | Panic vs S&P, signal close: 08-18 / 19-26 | Panic, next close: 08-18 / 19-26 |
|---|---|---|---|---|
| Core US-tradable: BABA, PDD, JD, BIDU, NTES, TCOM, EDU, TAL, VIPS, HTHT, BILI, NIO, LI, XPEV, FUTU, BEKE (16 / 4 / 4) | +1.52 (2.1) / +2.69 / +1.04 (23-26 +0.5) | +2.72 / +0.72 (23-26 0.0) | +1.12 / +0.88 | +0.67 / +0.44 |
| Long history, listed by 2012: BIDU, NTES, TCOM, EDU, TAL, HTHT, VIPS (7 / 4 / 4) | +2.23 (2.4) / +3.32 / +1.22 | +3.57 / +1.40 | +1.29 / +1.45 | +1.34 / +1.22 |
| Small/mid high-beta: BILI, NIO, XPEV, LI, FUTU, TAL, EDU, VIPS (8 / 1 / 1) | +1.05 (1.1) / +1.05 / +1.05 | +2.22 / +0.86 | +2.55 / +1.54 | +0.30 / +1.03 |
| NEW (A): 26 US-listed names not in the core (SOHU, MLCO, JOYY, ATHM, WB, MOMO, IQ, TME, YMM, ZTO, NOAH, QFIN, FINV, LX, GOTU, HUYA, DOYU, KC, TIGR, GDS, MNSO, BZ, YRD, XNET, CAAS, UTSI) (26 / 4 / 2) | +0.76 (1.2) / +2.32 / **+0.05** | +1.89 / **+0.03** | **+1.19 / +1.21** | **+1.00 / +0.78** |
| NEW (B): 14 Hong Kong tech/consumer names (Tencent, Lenovo, ZTE, Kingsoft, Geely, BYD, Sunny, AAC, Kingdee, Li Ning, Anta, Galaxy, BYD Electronic, SMIC; HKD, not on Alpaca) (14 / 14 / 0) | +1.77 (1.1) / +5.24 (8 days) / +0.82 | +3.55 / +0.30 | -6.36 / -5.23 (17 days) | -5.17 / -3.76 |
| NEW, A + B together (40) | +0.75 (1.3) / +2.42 / +0.01 | +1.90 / +0.04 | +1.21 / +1.06 | +0.99 / +0.73 |

Core vs the other names, sharp: 2008-18 +1.55 / +1.97, 2019-26 -0.11 / -0.16 (signal / next close): since 2019 it is a
group bounce, like precious metals. Group share of a crash 0.42. The group itself, FXI down 10%+ in 5 sessions then 10
sessions, gave 25 signals at +1.76% (t 1.5); KWEB, the same way, gave 36 signals at -0.18% (signal close). Daily correlation of the core basket with
our nuclear core: 0.38 (2010-18), 0.31 (2019-26), the lowest of any sector tested with 2008 history. The HK names' liquidity
filter fails on split-adjusted 2008 prices (Tencent below US$3), and their panic days are out of sync (Hong Kong closes before
a US -2% day), so row B is rough.

Whole account ($1,000 from 2008, %/yr; 2008-12 / 2013-18 / 2019-22 / 2023-26; worst drop):

| Account | %/yr | Four stretches | Worst | Daily corr with nuclear account (above parking) |
|---|---|---|---|---|
| Nuclear desk, live | 24.8 | 12.4 / 19.8 / 34.2 / 39.9 | -39.1% | 1 |
| China desk, live (16 core + 26 new names as related, tier-2 on) | 13.7 | 12.0 / 22.4 / **2.9** / **13.2** | -38.4% | 0.82 (0.52) |
| China, 16 core only | 18.7 | 16.0 / 22.0 / 17.3 / **17.4** | -34.9% | 0.86 (0.59) |
| China, 26 new names only as core (no hindsight) | 18.5 | 14.9 / 22.5 / **15.2** / **18.4** | -37.6% | 0.83 (0.55) |
| China, live but no tier-2 list | 13.7 | 5.9 / 27.1 / **2.6** / **15.0** | -41.3% | 0.76 (0.32) |
| Parking only | 15.3 | 5.7 / 19.4 / 15.5 / 20.2 | -37.5% | 0.79 |
| 50/50 nuclear + China core only | 22.4 | 14.3 / 21.0 / 25.5 / 31.5 | -33.3% | |

**Verdict: rejected at check 3 (the whole account).** Check 1 passes. On the core basket the sharp-drop rule beats the S&P
in both eras at both entries (+2.69 / +1.04 at the signal close, +2.72 / +0.72 at the next close, t about 2), and so does
the panic rule (t under 1.2). But 2023-26 is about zero, and since 2019 the edge over the other names is nil. Check 2
passes on the panic rule. The 26 US-listed new names make +1.19 / +1.21 and +1.00 / +0.78, while the sharp-drop rule on
them is about zero since 2019 (+0.05 / +0.03). Check 3 fails. No version of a China desk beats parking alone in 2023-26.
The live setup, with the new names as the related list, collapses in 2019-22 (2.9%/yr vs 15.5%), the crackdown years
when China crashes were not bought back. Both clean versions (core only, new names only) beat parking in 2008-18 and lose
it after 2019. Check 4 would also fail: 0.82-0.86, even though the two stock baskets barely move together (0.31-0.38).
This sector has the most independent driver of any tested, so the high account correlation confirms round 77's note: with
shared SSO parking and the tier-2 list, any second desk of this machine lands near 0.8. Only the part above parking
(0.52-0.59) gets under the 0.6 bar.



Every sector so far either (a) beats the S&P only because the whole group bounces (precious metals, rare earths,
regional banks), (b) works on a hindsight basket and fails on new names (grid, precious-metals juniors), (c) works in one
era only (shipping, homebuilders, solar, quantum), or (d) loses (oil services, coal, space, drones, biotech, bitcoin
miners). The nuclear desk itself is partly (a) since 2019. An honest reading: the machine's edge is "buy a hard-hit,
hyped, retail-heavy theme group after a crash, with SSO parking in between", and a second desk of the same machine on a
different theme mostly adds the same parking and the same market risk. If Faudel still wants a second desk, the
remaining candidates that are both niche and testable are few; the alternative is a desk built on a DIFFERENT machine.

## The opposite: what rises when uranium falls? (round 86, chat session, 2026-11-30)

Faudel, Nov 30: "what if we do the complete opposite, finding a sector that moves up when uranium is down". Scripts:
research/next_sector/round86_opposite_data.py (daily closes 2007-2026, yfinance, 120 of 123 symbols),
round86_opposite_screen.py (results in round86_results.json) and round86_trend.py. The yardstick is the nuclear core basket
(equal weight of the 10 core names that existed each day): -3.3%/yr in 2008-18 (worst -84%), +41.8%/yr in 2019-26 (worst
-54%). Its drawdowns of 25%+: 2008 (-83%), Feb 2011-Jan 2016 (-84%), Nov 2021-Jan 2022 (-35%), Apr-May 2022 (-34%), May-Aug
2024 (-26%), Jan-Apr 2025 (-40%), Oct-Nov 2025 (-26%), and Jan 28-Nov 20 2026 (-54%, still open: URA -57%, UUUU -82%, LEU
-76%, while SPY was flat).

Screen of ~90 funds (no trading rule; "does it go the other way, and does it pay to hold"), both eras:

| Group | Daily corr with the basket (08-18 / 19-26) | On the basket's worst 5% of days | Basket drawdowns it gained in | Own %/yr (08-18 / 19-26) | 50/50 with the basket, 2019-26: %/yr, worst |
|---|---|---|---|---|---|
| Every stock sector, industry and country fund (about 70: staples, health care, utilities, defense, gold miners, REITs, banks...) | +0.20 to +0.67 | all fall (staples -0.5 to -0.9%, utilities -1.2%) | 0-5 of 9 | mostly positive | 22-39%, -32 to -66% |
| Short S&P (SH; short Nasdaq PSQ is similar) | -0.52 / -0.56 | +1.8% / +1.9% | 8 of 9 (median +7%) | -10.2 / -13.1 | 15.0%, -29.6% |
| Anti-beta (BTAL, from 2011) | -0.17 / -0.49 | +0.7% / +1.6% | 6 of 7 | -1.2 / -4.4 | 20.6%, -30.6% |
| VIX futures (VIXY) / tail-risk (TAIL) | -0.44 / -0.47 | +5% to +7% (VIXY) | 5 of 7 | -48 / -47 (VIXY) | -4.6%, -57.7% (VIXY) |
| US dollar (UUP) | -0.27 / -0.17 | +0.4% / +0.2% | 7 of 9 | +0.8 / +4.2 | 24.6%, -27.3% |
| Long Treasuries (TLT) | -0.29 / -0.09 | +1.0% / 0.0% | 5 of 9 | +5.7 / -2.1 | 20.9%, -32.5% |
| Gold (GLD) | +0.18 / +0.29 | -0.6% / -1.1% | 3 of 9 | +3.6 / +13.7 | 29.5%, -44.7% |
| T-bills (BIL) | -0.08 / -0.02 | 0 | 7 of 9 (tiny) | +0.4 / +2.7 | **23.4%, -30.3%** |
| Basket alone | 1 | about -5% | 0 | -3.3 / +41.8 | 41.8%, -54.0% |

Trend following (round86_trend.py; the trend funds DBMF/KMLM/CTA only exist since 2019-22, so our own long-only version on
13 funds that exist since 2007: each month hold what beat T-bills over 12 months, equal risk, next-close trades, 0.1%
costs): +1.1%/yr in 2008-18 (worst -12.6%), +5.7%/yr in 2019-26 (worst -17.3%); correlation 0.11 / 0.37 with the basket. It
held up in the crashes (2008: +2% while the basket fell 83%; 2011-16: +12%; 2026: -2% vs -54%), but it earns about what
cash earns, so 50/50 with the basket (25.0%/yr, -32.1% in 2019-26) is no better than 50/50 with T-bills (23.4%, -30.3%).

**Verdict: no "opposite sector" exists, and the opposite funds don't pay.** No stock group rises when uranium falls: every
one moves with it and falls on its worst days, because the basket's bad days are mostly market bad days. What does rise
(short-market funds, anti-beta, VIX, tail hedges, the dollar, and long Treasuries before 2019) is insurance: it loses
money the rest of the time (SH -10 to -13%/yr, VIX -48%/yr). Half in any of them cut the 2019-26 worst drop from -54% to
about -30%, and so did half in plain T-bills, which kept more of the return (23.4%/yr vs 15.0% with SH). The trend
machine is a stable, nearly uncorrelated asset that earns about cash. For this basket the "opposite" that works is being
out of uranium (in cash) during its down-trends: a timing question for the nuclear desk, not a second desk.

Quick basket-level check of that timing (round86_gate.py: hold the basket only while it closed above its N-day average the
day before, otherwise T-bills, 0.2% per switch):

| Gate | 2008-18 %/yr, worst (basket: -3.3, -84%) | 2019-26 %/yr, worst (basket: +41.8, -54%) | Days in uranium (08-18 / 19-26) |
|---|---|---|---|
| 50-day average | +8.4, -49% | +28.8, -44% | 47% / 60% |
| 100-day | -0.8, -65% | +20.6, -56% | 46% / 67% |
| 150-day | +0.2, -73% | +20.7, -51% | 43% / 73% |
| 200-day | +2.5, -67% | +22.3, -60% | 47% / 77% |

Only the 50-day gate helped the bad era much, and it gave up 13 points a year in 2019-26; the slower gates lost most of
the 2019-26 gain to whipsaws without cutting the worst drop. From Jan 28 2026 the 200-day gate lost 21% vs the basket's
45%. So timing is not free either. The live desk does not hold the basket all the time (it buys crashes and parks in
SSO), so any gate has to be judged in the whole-account simulator, not on the basket.
Counted: 1 round, about 95 funds screened (no trading rule tuned), 1 trend rule (one setting) and 4 gate lengths.

## Open (for the Night Shift)

1. ~~Precious metals with live exits, whole-account simulator, juniors and silver separately~~ done (round 67): rejected.
2. ~~Rare earths with only the names that have 2008 history~~ done (round 70): works vs the S&P both eras, ~0 vs the group.
3. ~~Group share screen, incl. our own names vs URA/URNM~~ done (round 70): see above.
4. ~~Grid equipment, oil services, shipping, homebuilders, regional banks, cannabis, solar, coal~~ done (rounds 70-71): all rejected.
5. ~~Live-desk follow-up (not this thread): a group-level crash rule (URNM or the core basket down 10-15% in 5 sessions)
   vs the stock-level sharp/panic rules, whole-account simulator, both eras~~ done (Night Shift round 123, 2026-12-02,
   official 2016-26): rejected. Sharp picks beat the basket by ~2 pts per trade; every group add-on or replacement lowers
   the account (36.9%/yr baseline vs 27.5-36.3%). See the desk fact 'Group-level crash rule'.
6. Still untested and niche: steel (CLF, NUE, STLD, X gone), lithium on its own, water utilities, airlines, gaming/casinos,
   uranium-adjacent Canadian juniors on TSX-V (data access), plus hydrogen and fuel cells and fertilizers/potash.
   Faudel answered on 2026-11-29: keep testing with the same machine until one passes (see README.md for the pass bar
   and the "like ours" traits to test first). Cancer vaccines / mRNA / oncology done (round 68): rejected.
   Hydrogen and fuel cells done (round 75, Sector Scout): rejected at the screen.
   Lithium on its own done (round 76, Sector Scout): rejected at the new-names check.
   Steel done (round 77, Sector Scout): passes checks 1-3, rejected at check 4 (account correlation 0.90 with nuclear).
   Fertilizers and potash done (round 79, Sector Scout): rejected at the screen (no rule positive in both eras at both entries).
   China ADRs done (round 82, Sector Scout; a new sector proposed after the README list ran out): passes checks 1-2,
   rejected at check 3 (loses to parking in 2023-26; account correlation 0.82-0.86 with nuclear).
   Uranium-adjacent Canadian juniors skipped: our own theme (fails check 4 by design) and TSX-V, not Alpaca.
   Sector Scout stopped after round 82 (Faudel's stop rule: no more sectors that genuinely fit; see the round-82 verdict).
   What is left either lacks 2008 history (EVs, cannabis), repeats tested drivers (oil and gas producers after oil
   services and natural gas; chip stocks, which are already in the nuclear desk's AI-power and tier-2 lists), or is rated a weaker
   fit in README.md (airlines, casinos). Faudel's call: whether check 4 should judge the returns above parking.

## Second sector on official data (round 100, Hunter, 2026-12-01, req-second-sector-official)

Faudel, Nov 30: "Instead of an opposite sector, look for one that doesn't crash on the same days as nuclear and that our
system could trade the same way. Show me candidates and how they did on uranium's worst days." Script:
research/next_sector/round100_second_sector_official.py, results in round100_results.json. Official data only
(officialdaily, Alpaca adjusted daily returns, 2016-01 to 2026-11; no Yahoo), so the eras are 2016-20 and 2021-26.
Every Sector Scout basket from rounds 66-82 (US-listed names only; the foreign lists have no Alpaca data; 45 baskets
with 3+ names) and every round-86 fund (about 100). Missing from the official data: CEIX, CURLF, GTBIF, MSOS, GRID.

**The yardstick.** The nuclear core basket (equal weight of the 10 core names that traded each day) made 26.1%/yr in
2016-20 and 34.3%/yr in 2021-26. Its worst 5% of days (138 days) average -5.3% (-4.2% in 2016-20, -5.8% in 2021-26).
Its crashes of 25%+ (peak to trough): 2017-02-14 to 2017-10-30 (-25%), 2019-04-10 to 2020-03-18 (-43%), 2021-11-12 to
2022-01-27 (-33%), 2024-05-28 to 2024-08-05 (-26%), 2025-01-23 to 2025-04-04 (-40%), 2025-10-15 to 2025-11-21 (-26%),
2026-01-28 to 2026-11-20 (-54%). The last five match round 86's Yahoo dates. Apr-May 2022 is under 25% on official data.
2017 and 2019-20 show up as their own crashes only because the official record starts in 2016.

**How the candidates did on uranium's worst days** (the table Faudel asked for; groups ordered roughly by how little they
fell, then the reference funds). The crash returns are in the order of the seven crashes above.

| Group | Corr with uranium 16-20 / 21-26 | Avg on uranium's worst 5% of days 16-20 / 21-26 | Fell on those days | Return in the 7 crashes (%) | Crashes it gained in | Sharp drops per name per year | Liquid names now |
|---|---|---|---|---|---|---|---|
| Gold royalty (WPM FNV RGLD OR) | +0.22 / +0.44 | -0.9% / -2.2% | 80% | +12 / -5 / -13 / -1 / +13 / -11 / -26 | 2/7 | 0.4 | 4 |
| Regional banks (18) | +0.44 / +0.33 | -3.0% / -1.2% | 73% | +4 / -51 / -0 / +5 / -24 / +0 / -2 | 3/7 | 0.6 | 15 |
| China ADRs, core (16) | +0.35 / +0.30 | -1.7% / -1.9% | 75% | +36 / -4 / -33 / -15 / +4 / -6 / -33 | 2/7 | 1.9 | 16 |
| China ADRs, small/mid (8) | +0.27 / +0.29 | -1.4% / -2.1% | 70% | +23 / +10 / -41 / -14 / +3 / -7 / -39 | 3/7 | 2.6 | 8 |
| Homebuilders (15) | +0.39 / +0.25 | -3.2% / -0.8% | 72% | +43 / -48 / -10 / +11 / -18 / -1 / -4 | 2/7 | 0.7 | 13 |
| Gold majors (10) | +0.21 / +0.43 | -1.0% / -3.0% | 80% | -15 / +8 / -13 / +0 / +14 / -9 / -38 | 3/7 | 1.3 | 10 |
| Biotech: oncology/RNA (17) | +0.38 / +0.37 | -2.6% / -1.7% | 78% | +58 / -16 / -27 / +5 / -28 / -4 / -8 | 2/7 | 1.9 | 10 |
| Biotech: mRNA/cell/gene (14) | +0.33 / +0.39 | -2.4% / -2.5% | 73% | -8 / +37 / -38 / -9 / -32 / -24 / -3 | 1/7 | 2.8 | 10 |
| Biotech small/mid (12) | +0.38 / +0.37 | -2.8% / -1.5% | 75% | +37 / -23 / -17 / +15 / -22 / -2 / -10 | 2/7 | 1.5 | 12 |
| Shipping/tankers (18) | +0.48 / +0.40 | -3.0% / -1.9% | 75% | -2 / -23 / -8 / -16 / -19 / +15 / +30 | 2/7 | 1.0 | 15 |
| Oil services (18) | +0.48 / +0.44 | -4.4% / -2.5% | 81% | -26 / -82 / +10 / -6 / -37 / +15 / -5 | 2/7 | 1.8 | 17 |
| Grid equipment (18) | +0.54 / +0.61 | -2.7% / -3.0% | 88% | +0 / -43 / -11 / -16 / -34 / -4 / -9 | 1/7 | 0.7 | 18 |
| Solar (11) | +0.43 / +0.42 | -3.2% / -2.7% | 82% | +45 / +17 / -46 / -24 / -19 / -8 / -61 | 2/7 | 3.1 | 10 |
| Copper/industrial metals (10) | +0.56 / +0.58 | -3.6% / -3.5% | 91% | -9 / -62 / -1 / -20 / -20 / -7 / -25 | 0/7 | 1.9 | 9 |
| Space (12) | +0.39 / +0.51 | -1.9% / -4.1% | 94% | +10 / -20 / -44 / +4 / -41 / -30 / -39 | 2/7 | 2.3 | 11 |
| Bitcoin miners/AI hosts (11) | +0.21 / +0.50 | -2.5% / -6.3% | 91% | -8 / -82 / -60 / +9 / -50 / -44 / -54 | 1/7 | 3.6 | 10 |
| SH short S&P (fund) | -0.54 / -0.56 | +1.8% / +1.5% | 10% | -10 / +13 / +7 / +4 / +21 / +2 / +4 | 6/7 | n/a | n/a |
| BTAL anti-beta (fund) | -0.33 / -0.55 | +0.9% / +1.6% | 15% | +2 / +25 / +14 / +8 / +21 / +2 / +0 | 6/7 | n/a | n/a |
| TLT long Treasuries (fund) | -0.23 / -0.03 | +0.5% / +0.1% | 47% | +6 / +18 / -3 / +11 / +8 / -1 / -3 | 4/7 | n/a | n/a |
| BIL T-bills (fund) | -0.04 / +0.00 | +0.0% / +0.0% | 14% | +0 / +2 / -0 / +1 / +1 / +0 / +3 | 6/7 | n/a | n/a |
| GLD gold (fund) | +0.07 / +0.33 | -0.1% / -1.1% | 73% | +4 / +14 / -4 / +2 / +10 / -3 / -35 | 4/7 | n/a | n/a |
| XLP staples (fund) | +0.40 / +0.07 | -1.1% / +0.0% | 51% | +0 / +0 / +3 / +2 / +2 / -2 / +12 | 6/7 | n/a | n/a |
| XLU utilities (fund) | +0.29 / +0.28 | -1.0% / -0.7% | 70% | +15 / -2 / +2 / +2 / -5 / -5 / +1 | 4/7 | n/a | n/a |
| SPY (fund) | +0.55 / +0.55 | -1.9% / -1.4% | 91% | +12 / -17 / -7 / -2 / -17 / -1 / -0 | 1/7 | n/a | n/a |
| SSO (our parking) (fund) | +0.54 / +0.55 | -3.7% / -2.9% | 91% | +22 / -35 / -15 / -6 / -32 / -3 / -6 | 1/7 | n/a | n/a |
| URA (yardstick) (fund) | +0.81 / +0.93 | -3.1% / -5.2% | 100% | -38 / -44 / -33 / -26 / -33 / -28 / -57 | 0/7 | n/a | n/a |

What the table says:
- **No stock group stays up when uranium crashes.** Every one of the 45 baskets fell on 70-94% of uranium's worst
  days, and none gained in more than 3 of the 7 crashes.
- **The least-hit groups** lose about 1-2% on days the basket loses about 5%, so roughly a third of the hit: gold royalty,
  regional banks, China ADRs and homebuilders. Daily correlation is still +0.2 to +0.45.
- **Only hedges rise.** Short-S&P, anti-beta, VIX funds and T-bills go up, as round 86 found. Staples were flat on those
  days in 2021-26.
- **"Trades like ours."** Measured as sharp drops (15% in 5 sessions, liquid names) per name per year, the high-crash
  groups lead: bitcoin miners 3.6, solar 3.1, mRNA 2.8, China small/mid 2.6, space 2.3. The least-hit groups mostly
  rarely crash: royalty 0.4, banks 0.6, homebuilders 0.7. Only China ADRs (1.9-2.6) and the cancer/RNA biotech baskets
  (1.9-2.8) rank in the top third on both.

**The machine's check 1 (round-70 screen) on the shortlist.** Rules as before: sharp and panic rebound rules, 0.2% costs,
t-stats on days. Each cell is the average per buy day, entry at the signal close, with t; 2016-20 / 2021-26 in brackets.

| Basket | Sharp vs SPY | Sharp vs the other names | Panic vs SPY | Panic vs the other names |
|---|---|---|---|---|
| Biotech: oncology/RNA (17) | +1.89% t2.9 (+2.1 / +1.7) | +1.43% t2.4 (+0.8 / +2.0) | +0.95% t0.9 | -0.37% |
| Biotech: mRNA/cell/gene (14) | +1.44% t2.1 (+2.0 / +1.2) | +0.76% t1.2 | +3.53% t3.4 (+5.5 / +2.0) | +0.98% t1.0 |
| China ADRs core (16) | +1.34% t1.5 (+1.8 / +1.2) | +0.38% t0.5 | +1.12% t0.9 (+4.4 / -1.5) | +0.95% t1.2 |
| China ADRs small/mid (8) | +1.26% t1.2 | +0.30% t0.3 | +1.83% t1.2 (+6.6 / -1.4) | +1.94% t1.9 (+4.4 / +0.3) |
| Gold majors (10) | +2.77% t2.7 (+6.0 / +0.6) | -0.07% (GDX -0.04%) | +1.62% t1.0 | +0.41% |
| Check 2, China new names (26) | +0.70% t1.0 | +0.58% t1.0 | +1.79% t1.9 (+2.2 / +1.3) | +1.92% t3.0 (+2.1 / +1.7) |
| Check 2, biotech small/mid (12) | +0.82% t0.9 | +0.42% t0.5 | +1.71% t1.7 | -0.11% |

Entry at the next close changes little. For example, oncology/RNA sharp is +1.65% t2.7 vs SPY and +1.30% t2.3 vs the
other names.

**Verdict: no second sector passes on official data.**
- **Luck bar.** Nothing clears t >= 3.7 for the next_sector family (about 980 trials with this round). The closest:
  - Oncology/RNA biotech's sharp rule (t 2.9, positive in both halves and partly its own, not just the group bounce).
    That basket still fell on 78% of uranium's worst days.
  - The mRNA panic rule (t 3.4). Almost all of it is the group bounce (+1.0% vs the other names) and the 2016-20 half.
- **China ADRs** again work only as a group bounce (sharp rule +0.3-0.4% vs the other names). Round 82 already failed
  them at check 3.
- **Gold majors** are all gold-fund bounce.
- **Check 3 skipped.** Nothing passed check 1, so the whole-account simulator (check 3) was not run. The official
  simulator exists now (round64_data_official.py) if Faudel wants the oncology/RNA basket run there as context only.
- **The honest answer to Faudel's question.** Nothing we can trade the same way avoids uranium's bad days. The groups
  that fall least (royalty, banks, homebuilders) are slow movers the crash-rebound machine rarely triggers on. The fast
  movers that crash often (biotech, China, solar, crypto miners, space) fall with uranium on most of its worst days.
- **What does go the other way.** Hedges and cash. That points back to round 86's answer: diversify with a different
  machine or with cash, not with a second sector run on this one.

Counted: family next_sector, 84 rule variants (7 baskets x 2 rules x 2 entries x 3 benchmarks), plus a descriptive screen
of 45 baskets and about 100 funds (no rule tuned).
