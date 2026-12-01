# Evidence file: "our sector is near a cyclical bottom" (and the case against)

for: req-cycle-bottom-thesis. Gathered by the Playbook & Data Hunter. The chat session writes the thesis; this file only
holds sourced evidence. Every number has its source and date. Pass 1 written 2026-12-01 ~17:20 ET (sections 1, 2, 5 mostly
done, 3 started; 4, 6, 7 open; see "What is left" at the bottom).

## The one thing to read first

The equities and the commodity are in different places. The uranium **long-term (term) price is at its highest month-end
level in Cameco's series since 1996**: US$98.00/lb at end-October 2026, above the 2007-08 peak of $95.00. Spot is
$91.55, 8.7% below its Jan 2024 high of $100.25. The stocks, though, are 40-93% below their highs (official Alpaca prices,
to 2026-11-30): CCJ -50.9% from 2026-01-28, URA -51.7%, URNM -55.1%, NLR -50.1%, LEU -79.7%, OKLO -87.6%, SMR -93.0%,
while SPY is -5.9% from its high. So any "bottom" here is a bottom in **share prices and sentiment**, not in the uranium
price. The 2011-2020 bust was a bust in the uranium price itself (spot -87%, term -69%). The two are not the same kind of
cycle, and the thesis should say which one it means.

## 1. Uranium term and spot price indicators, month-end, 2007 to now

- File: `research/thesis/uranium_prices.csv` (month, term_usd_lb, spot_usd_lb, source), 2007-01 to 2026-10, 238 months.
  Source: Cameco's free month-end indicators (average of UxC and TradeTech), https://www.cameco.com/invest/markets/uranium-price,
  as saved by the bot (uprice.py -> memory/intel/uranium_price.json, fetched 2026-11-30). November 2026 is not out yet.
- Term price path (Cameco): $95.00 peak May 2007; $71.50 Jan 2011 (just before Fukushima); trough $29.00 Mar 2018;
  $90 end-Q1 2026; $96.50 end-Aug 2026; **$98.00 end-Oct 2026, the series high**.
- Spot path (Cameco): $136.00 peak Jun 2007; $72.63 Jan 2011; trough **$18.00 Nov 2016**; $100.25 Jan 2024 (cycle high);
  $94.28 Jan 2026; $91.55 Oct 2026.
- Crux Investor (2026-12-01 headline, not yet read): "Uranium Deals Stay Small Even as Term Price Reaches a Record US$99
  per Pound", i.e. November may print ~$99. Listed at https://www.cruxinvestor.com/posts/uranium-contract-price-hits-96-50-deeper-supply-deficits-ahead (sidebar).
- Term premium over spot: $6.82/lb at end-Aug 2026 (Crux Investor, 2026-09-10,
  https://www.cruxinvestor.com/posts/uranium-contract-price-hits-96-50-deeper-supply-deficits-ahead). Term above spot is
  what a market looks like when utilities need to lock in supply and producers won't sell spot.
- No free official daily/weekly spot series exists (UxC/TradeTech history is paid; Cameco is monthly; FRED PURANUSDM is
  monthly IMF data). Day-dated moves are in research/hunt/events.json, card uranium_price.

## 2. Utility long-term contracting vs replacement rate, and uncovered requirements

- **Global term contracting 2025: ~116.2 million lb, "broadly flat on 2024"**, vs global reactor requirements of
  **~179 million lb** (UxC Weekly "2025 Uranium Term Contracting Review", 2026-02-09, as quoted on Yellow Cake's market page,
  modified 2026-08-14, https://www.yellowcakeplc.com/uranium-market/). Same ~116 Mlb figure attributed to Cameco by Crux
  Investor 2026-05-06 (https://www.cruxinvestor.com/posts/ai-power-demand-utility-undercontracting-tighten-uranium-supply-as-contract-prices-reach-90-per-pound),
  which also says contracting has been **below replacement for 13 straight years**.
- **2026 so far: industry term contracting ~42 Mlb in the first nine months vs ~45 Mlb a year earlier** (Cameco Q3 2026
  results, 2026-10-30, as reported by Finsee, source of the figure not named there: https://finsee.ai/earnings/ccj/2026/q3/en/).
  So 2026 is running slower than 2025, even with the term price at a record. Cameco's Grant Isaac on the call: utilities
  still buying below replacement; prices must rise further to justify new capacity (Zacks, https://zacks.com/stock/news/3023346/cameco-q3-earnings-call-highlights-uranium-pricing-discipline).
- Earlier years (weaker sourcing, INN 2025-07-29, https://investingnews.com/uranium-forecast-q2-2025/): 2023 ~160 Mlb
  (about 30% one deal), 2024 ~110 Mlb, H1 2025 ~25 Mlb. Note the conflict: Yellow Cake/UxC put 2024 near 116 Mlb.
  Year-by-year 2010-2022 still to find (pass 2: Cameco annual MD&As quote UxC each year).
- **Uncovered requirements: ~3.1 billion lb through 2045** (UxC, via Yellow Cake page above).
- **US (EIA 2025 Uranium Marketing Annual Report, released 2026-07-29, re-released 2026-08-13,
  https://www.eia.gov/uranium/marketing/index.php and https://www.eia.gov/uranium/marketing/table12.php):**
  - US owners/operators bought 46.9 Mlb in 2025 (2024: 55.9, -16%) at a weighted $58.46/lb (+11%). 87% long-term at
    $55.91, 13% spot at $76.01.
  - Only 22 new purchase contracts signed in 2025, with 4 Mlb delivered in 2025 at $70.46.
  - Inventories end-2025: 170 Mlb total US commercial (+9%), of which owners/operators 118 Mlb (+3%), suppliers 51 Mlb (+27%).
    That is about 2.5-3 years of US reactor needs held by operators (~40-43 Mlb a year anticipated, Table 12).
  - **Unfilled requirements 2026-2035: 186 Mlb of 360 Mlb maximum anticipated (52%).** Year by year (thousand lb,
    unfilled / max anticipated): 2027 2,358/39,794; 2028 6,036/33,923; 2029 8,244/31,457; 2030 12,021/29,955; 2031
    23,061/33,209; 2032 26,350/35,343; 2033 33,591/36,742; 2034 37,236/39,470 (2026 and 2035 withheld). US utilities are
    well covered to 2029 and mostly uncovered from 2031.
  - S&P Global's read (2026-08-05): operators "bought less U3O8, held more inventory in 2025",
    https://www.spglobal.com/energy/en/news-research/latest-news/electric-power/080526-us-nuclear-reactor-operators-bought-less-u3o8-held-more-inventory-in-2025-eia
  - History table S1a (purchases 2003-2025) exists on EIA's site but a fetch asked for approval and was skipped; pass 2 should
    find it through a search result.
- Coverage norm: utilities typically keep 80-85% of needs under long-term contract (Yellow Cake page, unsourced there).

## 3. Supply (pass 1, partial)

- **Kazatomprom** cut its 2026 nominal (100%) level from 32,777 tU (subsoil-use agreements) to **29,697 tU**, ~-10%, about
  8 Mlb or ~5% of world primary supply, mostly at JV Budenovskoye; CEO: not returning to "100% levels at this time" (WNN
  2025-08-22, https://world-nuclear-news.org/articles/kazatomprom-to-lower-uranium-production-in-2026). 2027+ plans: not
  found yet (pass 2).
- Kazatomprom's new sulfuric acid plant slipped from early 2027 to late 2027/early 2028, and Russia restricted exports; a risk
  to 2027 Inkai output (Cameco Q3 2026, via Finsee, https://finsee.ai/earnings/ccj/2026/q3/en/). JV Inkai 2026: 10.4 Mlb
  (100%), Q3 2.8 Mlb (+17% y/y) (Cameco Q3 release, https://seekingalpha.com/pr/20707115, 2026-10-30 06:32 ET).
- **Cameco 2026 guidance narrowed** to 19.5-20.5 Mlb (from 19.5-21.5); McArthur River/Key Lake 10.0-10.5 Mlb (from
  10.0-11.5) after a Key Lake mill outage; Q3 output -20% to 3.5 Mlb; unit cost of sales raised to $67-70/lb (Cameco Q3,
  same sources). Cameco contract book: >28 Mlb a year average deliveries over five years, floors in the mid-to-high $70s,
  ceilings approaching $160 (Zacks link above).
- **Niger:** SOMAIR (Arlit; Orano 63.4%) under Niger's control since Dec 2024, nationalised Jun 2025; Niger said it would sell
  the uranium on the world market despite an ICSID order not to (WNN 2025-12-01,
  https://world-nuclear-news.org/articles/niger-reveals-plans-to-sell-somair-uranium); Arlit permit awarded to state company
  TSUMCO on 2026-08-21 (WNN 2026-08-26, https://wnn.world-nuclear.org/articles/niger-awards-arlit-uranium-mining-permit-to-state-owned-company).
  Stockpile size and buyer: not in these sources. Supply that may reach non-Western buyers rather than vanish: cuts both ways.
- Secondary supply fell to ~12 Mlb in 2025, projected 6-7% of demand over the next decade (MineSpans Q3 2025, via Yellow Cake page).
- Physical funds (SPUT + Yellow Cake) hold ~85 Mlb, about half a year of reactor needs (Sprott 2025-11-07, Yellow Cake Apr 2026, via Yellow Cake page).
- UxC estimate of 2025 world production: 164 Mlb (INN 2025-07-29) vs ~179 Mlb requirements.
- Still to do: Cigar Lake guidance, Orano, Russian ban waiver end (Dec 31 2027), Langer Heinrich and Rook I delays (research/licensing/calendar.json), conversion and enrichment.

## 4. Demand: restarts, uprates, new builds, data-center deals

Not started (pass 2/3). Use research/desk_facts.json and memory/contracts.json first so nothing is re-searched.
- WNA (2025 Nuclear Fuel Report, via Crux 2026-05-06): demand ~87,000 tU/yr by 2030 from a 67,000 tU 2024 baseline. (Units tU.)

## 5. Past cycles (prices and equities)

File: `research/thesis/cycles.json` (built by research/thesis_cycle_build.py from Cameco's series and officialdaily).
- **Last bust, prices (Cameco month-end):** spot $136.00 (Jun 2007) -> $18.00 (Nov 2016) = **-87% over 9.4 years**; term
  $95.00 (May 2007) -> $29.00 (Mar 2018) = **-69% over 10.8 years**. After Fukushima (Mar 2011, spot $72.63/term $71.50 in
  Jan 2011) spot sat **below $40 for 99 months** between Jun 2013 and Aug 2021; term was below $40 for 62 months of 2016-2021.
- **What ended it:** supply discipline first (Kazatomprom's 10% cut announced 2017-01-11, spot +10% that day; Cameco's
  McArthur River suspension Nov 2017, extended Jul 2018), then a new buyer (Sprott Physical Uranium Trust from Jul 2021;
  spot nine-year high $48 on 2021-09-15). Sources in cycles.json. Spot took ~4.7 years from the 2016 trough to clear $40 for good.
- **Equities, official prices, 2016 on** (adjusted total return; CCJ and URA before 2016 pending, VM-only Tiingo): from
  their 2016-20 lows (mostly the March 2020 COVID low) CCJ +1,118%, NXE +1,274%, URA +424%, URNM +468%, NLR +181% to
  2026-11-30. From their highs (miners and ETFs 2026-01-28; SMR/OKLO/LEU/CEG Oct 2025): CCJ -50.9% (worst -56.7%), NXE
  -46.2%, URA -51.7%, URNM -55.1%, NLR -50.1%, BWXT -49.5%, CEG -40.2%, VST -41.4%, TLN -16.5%, LEU -79.7%, OKLO -87.6%,
  SMR -93.0%, NNE -82.0%. Last 3 months: CCJ -33.3%, URA -34.4%, URNM -33.6%; SPY -4.2%.
- Read: a 50-55% fall in the uranium ETFs is the size of a big correction inside a bull market (the commodity is still
  rising), not yet the 2011-2016 kind of bust where the commodity itself collapsed. Whether past uranium-equity drawdowns of
  this size happened with term prices still rising needs pre-2016 data (pending).

## 6. Free research on commodity cycles

Not started (pass 2): IMF Cashin, McDermott and Scott (booms and slumps), NBER Jacks (from boom to bust), World Bank
Commodity Markets Outlook, Erten and Ocampo (super-cycles), mining capex and supply-response lags.

## 7. The case against

Not written yet (pass 3). Points already visible in the evidence above, to be sourced and argued in full:
- The commodity is at a record, not a bottom: term $98 is the series high, so "bottom" can only mean the stocks.
- Utilities are not panicking: 2026 term contracting is running below 2025 (42 vs 45 Mlb in nine months), US utilities are
  covered to ~2029 and hold ~118 Mlb of inventory (EIA), and purchases fell 16% in 2025.
- Stocks fell 50-93% while the commodity rose, so what sold off was the valuation/AI-power story (SMR/OKLO/NNE/LEU peaked
  together in Oct 2025), which a uranium price can't fix.
- Supply responses: Niger's material, Kazatomprom's flex back toward subsoil-use levels, new mines.

## What is left (for the next runs)

- Pass 2: Section 6 (cycle research), Section 4 (restarts with dates, data-center deals), the rest of Section 3
  (Kazatomprom 2027, Russian waiver, Cigar Lake, Orano, enrichment), 2010-2022 term contracting by year (Cameco MD&As),
  EIA Table S1a via a search result, the Crux 2026-12-01 "record $99" article, dated sources for McArthur suspension.
- Pass 3: Section 7 in full, with its holders' sources.
