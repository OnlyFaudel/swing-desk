# Evidence file: "our sector is near a cyclical bottom" (and the case against)

for: req-cycle-bottom-thesis. Gathered by the Playbook & Data Hunter. The chat session writes the thesis; this file only
holds sourced evidence. Every number has its source and date. Pass 1 written 2026-12-01 ~17:20 ET; pass 2 ~18:20 ET added sections 4 and 6 and most of 3,
and corrected the "$99" note in section 1. Pass 3 (~18:20 ET) wrote section 7. See "What is left" for optional follow-ups.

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
- **Pass 2 correction:** the "record US$99" is **TradeTech's** Long-Term Price Indicator for **2026-10-31** (published
  2026-11-02), the highest since its series began in 1996; TradeTech had held $97.00 from June to September (Crux Investor,
  2026-11-03, https://www.cruxinvestor.com/posts/record-us-99-uranium-contract-price-favors-miners-with-supply-left-to-sell).
  It is not a November print. Cameco's $98.00 for end-October is the average of UxC and TradeTech, so UxC was ~$97. The next
  month-end indicators (Nov 30) were not yet out at pass 2. Same article: BMI (2026-10-15) forecasts spot averaging US$95/lb in
  2027; Cameco realized US$65.78/lb in Q3 2026 against a $96.50 term price, i.e. its contract book still lags the market.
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

## 3. Supply (passes 1-2)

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
- **Kazatomprom, pass 2:** 2026 production guidance 27,500-29,000 tU on a 100% basis (71.5-75.4 Mlb), 14,500-15,500 tU
  attributable, reiterated with 1H2026 results (dated 21 August, year inferred 2026; figures from a summary of the page, not
  read verbatim). H1 2026 output 13,291 tU (100%); average realized price US$67.88/lb. The TQZ sulphuric acid plant slipped
  from Q1 2027 to Q3 2027-Q1 2028 after construction was suspended (paleontological finds); Kazatomprom says this is not
  material to mining and "will be factored into" 2027 guidance; C1 cash cost +37% in H1, partly acid
  (https://www.kazatomprom.kz/en/media/view/Kazatomprom%20announces%201H2026%20Financial%20Results). **2027: no figure yet.**
  Management has said 2027 should be "broadly consistent with 2026"; formal guidance is expected early February 2027
  (Discovery Alert 2026-09-18, citing an unnamed IR representative, https://discoveryalert.com/analysis/kazatomprom-uranium-production-outlook-september-2026/).
  That early-February release is a dated catalyst for the thesis.
- **Cameco/Orano, Cigar Lake:** 2026 guidance 17.5-18.0 Mlb (100%) after a roughly two-week stop in July 2026, when Orano's
  McClean Lake mill (which processes all Cigar Lake ore) shut its acid plant for repairs; 2025 output 19.1 Mlb (100%). Cameco's
  share rose to 57.418%. Separately, McArthur River and Key Lake were suspended in May 2026 after flooding damaged the
  Smoothstone River bridge (Zacks via Nasdaq, 2026-07-15, https://www.nasdaq.com/articles/cameco-resolves-cigar-lake-disruption-are-2026-targets-track).
  The Cigar Lake restart release (BusinessWire 2026-07-14) was not readable here.
- **Rook I (NXE):** NexGen targets first ore in Q3 2030 (Crux 2026-11-03, link above). Langer Heinrich: not done in pass 2.
- **Russian enriched-uranium ban (US):** the Prohibiting Russian Uranium Imports Act (signed 2024-05-13, ban effective
  2024-08-11) lets DOE grant waivers with quota caps for 2024-2027; **"waivers shall terminate no later than January 1,
  2028"**; the Act runs to 2040-12-31 (NRC backgrounder, https://www.nrc.gov/reading-rm/doc-collections/fact-sheets/uranium-import-ban.html).
  So 2028 is the first year US utilities can import no Russian LEU at all; that pulls demand toward Western conversion and
  enrichment (LEU, CCJ via Westinghouse/Orano/Urenco), and is a date the bear case can't wave away. Russia also restricted
  enriched-uranium exports to the US in Nov 2024 (S&P Global headline, https://spglobal.com/commodity-insights/en/news-research/latest-news/electric-power/111524-russia-temporarily-bans-exports-to-us-of-enriched-uranium-after-us-curbed-imports).
- **OECD NEA/IAEA Red Book "Uranium 2026" (2026-09-14):** 2024 world production 61,924 tU vs reactor requirements ~64,500
  tU/yr; mine projects typically take 15-20 years; exploration and development spend >US$1.78bn in 2023-24 (+46%), but
  development drilling "relatively stagnant"; requirements 84,800-143,900 tU by 2050
  (https://oecd-nea.org/jcms/pl_121582/adequate-uranium-resources-available-but-sustained-investment-essential-to-support-global-nuclear-capacity-growth).
- **USGS Fact Sheet 2025-3057:** primary production ~161.7 Mlb U3O8 in 2025, about 90% of requirements (87% in 2024, 83%
  in 2023); exploration to production "can take 15-30 years" (https://pubs.usgs.gov/publication/fs20253057/full).
- Still to do (pass 3 if wanted): Orano group output, Langer Heinrich, conversion and SWU prices.

## 4. Demand: restarts, uprates, new builds, data-center deals

Pass 2 (2026-12-01 ~18:20 ET). [DESK #N] = taken from research/desk_facts.json entry N and the source it cites; the rest is
new web search. No hyperscaler PPA price has been made public.

**Restarts**
- **Palisades (Holtec, MI, 805 MWe):** still not restarted. Fuel (204 assemblies) loaded, head tensioned, plant in Mode 5
  (cold shutdown) on 2026-11-30; criticality, grid sync and power ascension still ahead, no dates given (WNN 2026-11-30,
  https://world-nuclear-news.org/articles/palisades-enters-cold-shutdown-on-road-to-restart). Energy Secretary Wright said on
  2026-10-29 it was "a few weeks" away (https://www.michiganpublic.org/transportation-infrastructure/2026-10-29/historic-palisades-nuclear-plant-restart-may-only-be-weeks-away-energy-secretary-says).
  Axios headline 2026-11-03: "restart a year behind schedule" (body not read). Fuel-load pause after a tilted assembly, NRC
  "chilled work environment" finding (2026-10-15) [DESK #54, #103, #104].
- **Crane (ex-TMI-1, CEG, 835 MW, Microsoft 20-yr PPA from 2024-09-20):** CEG says "on track 2H 2027" (Q3 call 2026-11-09)
  [DESK #61]; NRC FONSI Sep 2026, operating-license amendment still pending, decision "expected in 2027"
  (https://www.nrc.gov/about-nrc/news-releases/2026/nrc-finds-no-significant-environmental-impact-proposed-crane-clean-energy-center-restart) [DESK #77, #109].
- **Duane Arnold (NextEra, IA, ~615 MWe, Google 25-yr PPA, 2025-10-27/28):** target early 2029 / Q1 2029; NRC licensing
  bundle "before January 2028" (https://wnn.world-nuclear.org/articles/duane-arnold-restart-underpins-nextera-energy-and-google-collaboration,
  https://www.ans.org/news/2026-04-16/article-7942/nrc-shares-duane-arnold-restart-progress-at-public-hearing/).
- Read: the three US restarts add ~2.25 GW, and only Palisades could run before 2027 H2. Small against ~179 Mlb of world
  needs (section 2), large for sentiment; Palisades slipping is a sentiment drag, not a uranium-demand change.

**Uprates**
- CEG: DOE conditional loan up to $5B for ~1.1 GW at 15 reactors (ANS 2026-10-27, https://ans.org/news/2026-10-27/article-8523/constellation-to-get-up-to-5b-doe-loan-for-planned-uprates);
  Google deal 890 MW of uprates at 11 units + 15-yr supply of 2,700 MW from the fleet, first uprate by 2028
  (CEG 2026-10-06, https://constellationenergy.com/news/2026/10/google-and-constellation-announce-landmark-agreement-to-bring-890-mw-of-new-nuclear-capacity-to-pjm-grid.html);
  Amazon Calvert Cliffs 690 MW incl. a 190 MW uprate, online 2030-32 (CEG 2026-09-30, https://www.constellationenergy.com/news/2026/09/constellation-and-amazon-announce-20-year-power-purchase-agreement-at-calvert-cliffs.html);
  270 MW uprate deal, unnamed customer (Q3 call) [DESK #61].
- VST: DOE conditional loan ~$4.2B for 433 MW at Beaver Valley, Davis-Besse, Perry, early 2030s (ANS 2026-10-06,
  https://www.ans.org/news/2026-10-06/article-8464/vistra-gets-42b-doe-loan-for-planned-uprates-in-ohio-pennsylvania/).

**New builds**
- US-Westinghouse/Brookfield/Cameco: at least $80B of AP1000s announced 2025-10-28 (https://bep.brookfield.com/press-releases/bep/united-states-government-brookfield-and-cameco-announce-transformational).
  **No definitive US AP1000 order yet**: Cameco's Q3 2026 MD&A (2026-10-29) assumes Westinghouse signs definitive agreements
  and warns delays could hit its outlook; it cites a non-binding US-Korea framework of up to $120B / 8 large reactors and a
  Westinghouse pipeline of up to 91 reactors (105 GWe) (https://www.sec.gov/Archives/edgar/data/0001009001/000119312526439858/d106072dex992.htm).
- TVA Clinch River BWRX-300: first US SMR construction permit (2026-09-28/29) but TVA "has not yet decided" to build and
  its board loses quorum 2027-01-03; JBIC/NEXI listed 10 BWRX-300s, earliest financing decision ~2026-12-07 [DESK #133].
- OPG Darlington BWRX-300 Unit 1: will miss its Oct 2030 date and C$7.7B budget; reassessment ~mid-2027 (WNN 2026-11,
  https://www.world-nuclear-news.org/articles/opg-to-revise-timeline-and-cost-of-first-smr-unit).
- China approved 8 Hualong One units (~1,127 MW each) in filings posted 2026-07-31 (https://www.powermag.com/chinese-government-approves-eight-new-nuclear-units-as-major-reactor-buildout-continues/).
- WNA World Nuclear Outlook 2026 (2026-11-23): 88 GWe under construction (from 76), 112 GWe planned, 294 GWe proposed;
  11 construction starts in 2025 (9 China, 2 Russia); record 2,702 TWh in 2025
  (https://world-nuclear.org/our-association/publications/world-nuclear-outlook-report/executive-summary-world-nuclear-outlook-report-2026).

**Data-center / hyperscaler deals (MW, term, date)**
- Talen-Amazon (Susquehanna): 1,920 MW front-of-meter through 2042, ~$18B at full volume, ramp 840-1,200 MW in 2029 to
  1,680-1,920 MW in 2032; revised 2025-06-11 after FERC rejected the 300 MW co-location deal in Nov 2024
  (https://www.utilitydive.com/news/talen-amazon-aws-susquehanna-nuclear-data-center-t/750440/). No second TLN data-center
  contract as of the 2026-11-03 call [DESK #61, #76].
- CEG-Meta (Clinton): 1,121 MW, 20 yr, from June 2027 + 30 MW uprate (2025-06-03). CEG-Microsoft (Crane) 835 MW. CEG-CyrusOne
  380 MW (2026-02-09) [DESK #95]. CEG-Google and CEG-Amazon above.
- VST-Meta (2026-01-09): >2.1 GW from Perry and Davis-Besse + 433 MW of uprates, 20 yr. Meta total "up to 6.6 GW" incl.
  TerraPower (690 MW firm, first 2032) and Oklo (up to 1.2 GW, Pike County OH, as early as 2030; Oklo's CEO says it is a
  prepayment to reserve capacity, not a binding build) (https://about.fb.com/news/2026/01/meta-nuclear-energy-projects-power-american-ai-leadership/) [DESK #61].
- VST-AWS (Comanche Peak): 1.2 GW of 2.4 GW, 20 yr, from 2027; **Texas PUC vote due 2026-12-03** (deadline Dec 12), staff
  backs approval [DESK #45] (https://interchange.puc.texas.gov/Search/Filings?ControlNumber=59399).
- Google-Kairos 500 MW by 2035 (2024-10-15); Amazon-X-energy >5 GW by 2039 (2024-10-16)
  (https://www.utilitydive.com/news/amazon-small-modular-reactor-deals-nuclear-dominion-x-energy-energy-northwest/730022/).
- Carnegie (2026-06-02): up to ~13 GW of hyperscaler nuclear commitments, ~6.9 GW in PPAs on existing plants and ~6.1 GW in
  venture-style deals on uncommercialized designs; even if all delivered, <20% of projected US demand growth to 2035
  (https://carnegieendowment.org/research/2026/06/beyond-the-hype-assessing-hyperscaler-nuclear-commitments-against-us-energy-realities).
- Desk's own price evidence: deal headlines pop ~+4% on days 0-1 then fade ~-3.7% vs XLU over 20 sessions (n=10) [DESK #95, #127].

**Forecasts**
- WNA Nuclear Fuel Report 2025 (2025-09-05): requirements ~68,920 tU in 2025; 2040 reference just over 150,000 tU (lower
  >107,000, upper >204,000); 746 GWe in 2040 (https://world-nuclear.org/news-and-media/press-statements/world-nuclear-fuel-report-2025-investment-in-nuclear-fuel-cycle-needed-as-demand-for-nuclear-power-grows).
  2030 reference: Reuters reports "+28% by 2030" from ~67,000 t (https://www.miningweekly.com/article/uranium-demand-set-to-surge-28-by-2030-as-nuclear-power-gains-momentum-wna-says-2025-09-05).
- IEA WEO 2026 (via WNN 2026-11-19): from 420 GW (2024), Stated Policies 592 GW in 2035 and 886 GW in 2050 (prior edition
  728 GW); Net Zero 1,203 GW in 2050 (https://world-nuclear-news.org/articles/energy-crisis-reinforces-comeback-of-nuclear-power-says-iea).
- Tripling pledge: 39 countries after six joined since COP30 incl. China and Brazil (WNA 2026-11-12,
  https://world-nuclear.org/news-and-media/press-statements/nuclear-energy-at-cop31).

**Demand disappointments in 2026 (feeds section 7)**
- No US AP1000 definitive order; Darlington SMR late and over budget; Palisades ~a year late; Oklo's first powerhouse moved
  to 2028-29 and PJM withdrew its Virginia interconnection after FERC rejected its complaint (2026-09-25); NuScale/ENTRA1-TVA
  6 GW still without a PPA ~14 months on; no further HALEU cascade money in DOE's FY2027 budget [DESK #54, #61, #109, #122, #133].
- Fermi America's prospective tenant ended a $150M advance on 2025-12-12; stock -34-40% (https://www.bnnbloomberg.ca/business/2025/12/12/data-center-reit-fermi-tumbles-40-after-potential-customer-backs-out-of-funding-deal/).
- Grid and state politics: FERC suspended PJM's reliability backstop procurement (2026-09-29); PJM "Fast Energization"
  filing ER27-531 (2026-11-16) makes non-firm data-center load curtailable in 5 minutes, FERC asked to rule by 2027-03-16 [DESK #73];
  Texas froze new data-center energizations (Aug-Sep 2026) and the governor-elect promises a moratorium from 2027-01-19;
  Jefferies puts 13.3 GW at risk [DESK #46, #66]; Pennsylvania PUC moving toward a mandatory-interruptible data-center class,
  final order ~Jul 2027 [DESK #76].
- Hyperscaler capex is NOT being cut broadly: Q3 2026 calls held or raised 2026 budgets (Alphabet $195-205B, Amazon ~$220B,
  Meta $135-145B floor raised); Microsoft reportedly trimmed calendar 2026 to ~$170B from ~$175B (secondary source,
  conflicting with an April report of $190B; unverified) (https://www.useluminix.com/reports/industry-analysis/hyperscaler-capex-q3-2026).
- Read: the demand story slipped on **timing** (restarts and new builds a year or more late, no firm AP1000 order, grid and
  state pushback on data centers) rather than on **size** (forecasts were raised in Nov 2026 by IEA and WNA, capex held).
  That fits the equities falling (they price timing and financing) while the term price rose (utilities price 2030s supply).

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

Pass 2 (2026-12-01 ~18:20 ET). "Direct" = figure read on the source page; otherwise noted.
- **Cashin, McDermott & Scott, "Booms and Slumps in World Commodity Prices"**, IMF WP 99/155 (1999); J. Development
  Economics 69(1), 2002 (https://econpapers.repec.org/RePEc:imf:imfwpa:1999/155). Direct, abstract: for most commodities
  **slumps last longer than booms**; the fall in a slump is slightly larger than the rise in the next boom; **no duration
  dependence** (the chance a slump ends does not rise with how long it has lasted). The paper's months/percent tables could
  not be read here (full-text PDFs did not load).
  - Same method on 20 metals, 1910-2011 (Rossen, HWWI, ETR Results Nr. 2, Nov 2014,
    https://economic-trends-research.de/wp-content/uploads/2014/11/ETR-Results-Ergebnisse-Nr2.pdf): slumps average **54.0
    months**, booms **33.3 months**; prices are in slumps **63.7%** of the time; no general duration dependence.
- **Jacks, "From Boom to Bust: A Typology of Real Commodity Prices in the Long Run"**, NBER WP 18874 (2013, rev. 2018);
  Cliometrica 13(2), 2019 (https://www.nber.org/papers/w18874; version read: April 2017,
  https://www.sfu.ca/~djacks/research/workingpapers/CPBB_1704.pdf). 40 commodities, real prices 1900-2015. Super-cycles
  (20-70 yr band): 91 complete cycles, mostly under 35 years (post-WWII estimate **34.5 years**), peak ~**16-20 years after
  the start**, amplitude mostly +20% to +50% over trend. Short-run: post-WWII average boom **+54.7%**, average bust
  **-30.2%**, most lasting 0-1 years. Booms "do not mechanically generate" busts.
- **Erten & Ocampo, "Super-cycles of commodity prices since the mid-nineteenth century"**, UN DESA WP 110 (2012); World
  Development 44 (2013) (https://desapublications.un.org/working-papers/super-cycles-commodity-prices-mid-nineteenth-century).
  Direct, abstract: **four super-cycles 1865-2009, each 30-40 years, amplitude 20-40% above or below trend**; non-oil cycles
  are demand-driven (follow world GDP).
- **World Bank, Kabundi, Vasishtha & Zahid, "The Nature and Drivers of Commodity Price Cycles"** (ch. 3, likely in
  *Commodity Markets: Evolution, Challenges, and Policies*, 2022; https://thedocs.worldbank.org/en/doc/b4ff84b2d5dc4d0963a5074102460cc1-0350012022/related/Commodity-Markets-Chapter-3.pdf).
  Real-price variance 1970-2019: 47% permanent, 32-33% medium-term cycles (8-20 yr), 17% business-cycle (2-8 yr); energy
  ~55% medium-term. Three medium-term cycles since 1970, peaks 1978, 1994, 2010. Blog (2022-01-18,
  https://blogs.worldbank.org/developmenttalk/commodity-price-cycles-three-charts): cycles average almost 6 years peak to
  peak; booms rise ~4%/month, slumps fall ~1%/month.
- **World Bank CMO** April 2026 (https://thedocs.worldbank.org/en/doc/f3138644a1e8e2bb631399ae11d6c408-0050012026/original/CMO-April-2026.pdf)
  and October 2026 (+23% index in 2026, -7% in 2027; Kitco/Reuters 2026-10-28,
  https://www.kitco.com/news/off-the-wire/2026-10-28/world-bank-sees-commodity-prices-23-2026-due-middle-east-war-other):
  **no uranium coverage**; useful only as the backdrop (metals and energy at or near records).
- **Supply lags:** S&P Global MI: discovery to production **15.7 years** across 127 mines (2023-06-05); **12.7 years** for
  mines started 2005-09 vs **17.9 years** for 2020-23 (2024-04-10); 17.8 years for mines operational 2020-24, US 19.1 years
  (2025-04-11, https://www.spglobal.com/market-intelligence/en/news-insights/research/from-6years-to-18years-the-increasing-trend-of-mine-lead-times).
  IEA (2021): >16 years for major mines online 2010-19, of which 4-5 years construction
  (https://www.iea.org/reports/the-role-of-critical-minerals-in-clean-energy-transitions/reliable-supply-of-minerals).
  Uranium: Red Book 2026 15-20 years; USGS 15-30 years (section 3).
- **Equities vs the commodity (industry, not academic; no peer-reviewed lead-lag study found):** Sprott (fund sponsor, not
  neutral), "Uranium Miners: A Liquidity Shock, Not a Broken Thesis", 2026-10-28 (https://sprott.com/insights/uranium-miners-a-liquidity-shock-not-a-broken-thesis/):
  URNM -52% from 2026-01-29 to 2026-10-23 with term at a record; to 2026-09-30 spot +9.9% YTD vs junior miners -19.3% and
  global miners -12.4%; URNM tracked spot until late August, then traded with small caps and liquidity proxies; URA/term
  ratio near -1 standard deviation; SPUT ~15% below NAV. Sprott 2024-06-20: miners beat spot over 1 year (+95.8% vs +63.7%)
  but lagged over 3 years (+24.6% vs +42.1%) (https://sprott.com/insights/uranium-miners-lead-market-higher/).
- **What the literature implies for this thesis:**
  - Commodity slumps are long (≈4.5 years for metals) and have no duration dependence, so "it has fallen a lot" says nothing
    by itself about the end. But that literature is about the commodity, which here is still rising.
  - Super-cycles run 30-40 years with the peak ~16-20 years after the start. If uranium's upswing began at the 2016-18
    trough, the commodity would be ~8-10 years in: mid-cycle by these averages, not late. This is an analogy, not a forecast.
  - Average real commodity busts are -30%; a -50% to -55% fall in the uranium ETFs with the commodity up is an equity
    (valuation, liquidity, small-cap) drawdown, not a commodity bust. The best-supported description is "equity correction
    inside a commodity upswing", which bottoms on equity-market timing (liquidity, flows), not on commodity-cycle timing.
  - 15-20 year mine lead times mean supply can't answer a price signal quickly; that supports the commodity, not a
    specific equity bottom date.

## 7. The case against

Pass 3 (2026-12-01 ~18:20 ET). Each point names who makes it and where; links are the pages read. Bull rebuttals that the
same sources give are listed after each point so the thesis can weigh them.

1. **"Bottom" can't mean the commodity: uranium is at a record.** Term $98.00 (Cameco, end-Oct 2026), TradeTech $99.00
   (2026-10-31) (section 1). A commodity at its high has room to fall, not a bust behind it. Rebuttal: the cycle literature
   (section 6) puts super-cycle peaks ~16-20 years after the start; uranium's upswing is ~8-10 years old.
2. **Utilities are not buying in size, and have inventory to wait.** Term volumes ~15% lower y/y to Aug 31 and utility
   "sticker shock" (ZeroHedge via Oilprice, 2026-10-01, https://oilprice.com/Alternative-Energy/Nuclear-Power/Uranium-Hits-Record-High-While-Nuclear-Stocks-Slide.html;
   24/7 Wall St 2026-10-03, https://247wallst.com/investing/2026/10/03/uranium-prices-just-broke-a-19-year-record-but-nuclear-stocks-are-collapsing-anyway/:
   just over 38 Mlb); 42 vs 45 Mlb in nine months (Cameco Q3); US operators hold 118 Mlb and are covered to ~2029 (EIA,
   section 2; Oilprice 2026-09-02, https://oilprice.com/Alternative-Energy/Nuclear-Power/Why-Uranium-Stocks-Are-Falling-as-US-Production-Triples.html).
   TD Cowen's own model shows a **2030-33 surplus** before a 2035 deficit of -42 Mlb (via the Oilprice 2026-10-01 piece).
   Rebuttal: TD Cowen (Hutchison, Liang): "a question of when, not if" term volumes pick up; uncovered needs ~3.1 bn lb to 2045.
3. **The near-term AI power buyer wants speed, which favours gas.** Goldman's sector specialist: nuclear "inbounds have been
   extremely light"; a Korean $100B+ reactor headline became a $22.3B Texas gas plant (TD, via Oilprice 2026-10-01);
   "hyperscalers need megawatts in 2027, not gigawatts in 2037" (24/7 Wall St). Piketon's largest AI buyer chose a 10 GW gas
   campus (desk fact #134); Carnegie: all hyperscaler nuclear deals cover <20% of US demand growth to 2035 (section 4).
4. **Delivery keeps slipping.** No definitive US AP1000 order a year after the $80B announcement; Palisades ~a year late
   and in cold shutdown on 2026-11-30; Darlington SMR late and over budget; Oklo's first powerhouse 2028-29 and its PJM queue
   position lost; NuScale/ENTRA1-TVA no PPA; TVA board quorum lost 2027-01-03 (section 4). BNEF's Chris Gadomski: "There's a
   lot going on, and nothing is going on" (Oilprice, Alex Kimani, 2025-11-17, https://oilprice.com/Alternative-Energy/Nuclear-Power/Nuclear-Stocks-Crash-With-A-Potential-Payoff-Still-Years-Away.amp.html).
5. **Valuations were (and are) rich, and earnings are falling, not rising.** CCJ: trailing P/E 149, forward 52 (24/7 Wall St,
   2026-10-03); Q3 2026 adjusted net loss C$2M; analysts cut 2026 normalized EPS to C$1.08 from C$1.45 and 2027 to C$2.41 from
   C$2.66; consensus target down from ~C$189 to C$165; forward P/E ~51x; at-the-market program doubled to US$1B on 2026-11-05
   (TIKR, 2026-11-17, https://www.tikr.com/blog/cameco-sinks-12-in-a-week-to-a-new-52-week-low-is-the-selling-overdone).
   Cameco realized US$65.78/lb in Q3 vs a $96.50 term price, so the record price reaches earnings slowly (Crux 2026-11-03).
   Goldman downgraded Paladin to Sell on valuation (Hugo Nicolaci, A$9.70 target, 2026-06-18,
   https://thebull.com.au/news/paladin-energy-shares-move-red-ytd-as-goldman-shifts-rating-to-sell/); BMO downgraded UEC on
   valuation (Seeking Alpha headline); Roth/MKM rates UUUU Sell (headline). SMR names: XE 48x and SMR 91x trailing EV/sales,
   Truist (Christopher Souther) initiated OKLO/SMR/NNE at Hold, Benchmark's Everett Randle compared sentiment to late 2021
   (Stocktwits 2026-07-17, https://stocktwits.com/news-articles/markets/equity/why-did-oklo-xe-smr-nne-uec-stocks-tumble-on-thursday/cZZ74pnR7ta).
   Rebuttal: TIKR's author calls the CCJ selling "overdone"; 2027 EPS still expected to roughly double; consensus target 75%
   above the C$94.40 close.
6. **Supply is coming, and the pre-revenue names keep issuing stock.** Dilution: NuScale 410M shares from 23M in 2021; Oklo
   185M from 122M in 2024; NuScale filed to raise $750M (Aug 2026), Oklo a $1B share sale; short interest 17% (OKLO) and 16%
   (SMR); shorts made >$2B this year per the FT (Benzinga, Sep 2026, https://www.benzinga.com/markets/equities/26/09/61885903).
   Holtec pulled a ~$10B IPO; Standard Nuclear traded ~17% under its offer price (Oilprice 2026-10-01; Stocktwits 2026-07-17).
   Westinghouse's IPO filing (Jul 2026) adds more nuclear paper (desk fact). On the commodity: US output 2.13 Mlb in H1 2026
   (Oilprice 2026-09-02); Niger's SOMAIR material may be sold; Kazatomprom says 2027 "broadly consistent with 2026" rather than
   further cuts (section 3); BMI sees spot at US$95 in 2027, i.e. flat (Crux 2026-11-03).
7. **The equities had run far ahead.** URNM more than tripled from its April 2025 low to the January 2026 peak (Oilprice
   2026-09-02); a -50% fall gives back about half of that. In 2007-2016 the commodity itself fell 87% (section 5; how the
   stocks behaved then needs pre-2016 prices, still pending). This time the commodity has not followed, which is the bulls'
   point, but a commodity turn (e.g. the 2030-33 surplus in TD Cowen's model) would remove it.
8. **The selling is flow-driven, so it can go on regardless of fundamentals.** Sprott (a fund sponsor, so a bull) says the
   miners have traded with small caps and liquidity proxies since late August, SPUT is ~15% below NAV (it raises money to buy uranium only by
   issuing units at or above NAV, so the discount stops its buying), and the drawdown is a "liquidity shock" (section 6). The bear reading of the same fact: there is no
   fundamental floor while the marginal buyer is a momentum/AI-theme fund, and the SPUT discount means the 2021-24 buyer of
   last resort is switched off.

**Net of the case against (Hunter's read, for the thesis writer):** the bear case is strong on *timing* (utilities covered
to ~2029, AI buyers choosing gas, new builds slipping, falling earnings estimates, dilution, SPUT unable to raise) and weak
on *direction* (record term price, 15-20 year mine lead times, uncovered needs from 2031, Russian waivers ending by 2028,
IEA/WNA raising forecasts). "Near a cyclical bottom" is defensible only for the share prices and only if it is framed as an
equity correction inside a commodity upswing; it is not a bottom in the 2016 sense, and none of the sources above dates the
equity low. Dated tests of the thesis: Kazatomprom 2027 guidance (~early Feb 2027), Cameco's 2027 plan (Feb 2027), term
contracting totals for 2026 (UxC/Cameco, ~Jan-Feb 2027), SPUT's discount closing (it can then buy again).

## What is left (optional follow-ups)

- All seven sections now have sourced evidence (pass 3 wrote section 7 at ~18:20 ET). Optional follow-ups: the Nov 30 month-end term/spot prints
  once Cameco posts them (bot's uprice.py), Langer Heinrich, Orano output, conversion/SWU prices, 2010-2022 term contracting
  by year (Cameco MD&As), EIA Table S1a through a search result, dated sources for the McArthur suspension (2017-18).
- Dated catalysts found so far: Texas PUC vote on VST-AWS Comanche Peak 2026-12-03; JBIC/NEXI BWRX-300 financing decision
  ~2026-12-07; TVA board quorum lost 2027-01-03; Kazatomprom 2027 guidance ~early Feb 2027; FERC ruling on PJM ER27-531 by
  2027-03-16; Crane NRC decision 2027; Russian LEU waivers end by 2028-01-01.

## Late addition (Hunter, 2026-12-02, from req-claims-log run 3)

- **Kazakhstan plans a state strategic uranium reserve by end-2027** (target at least 150,000 t by 2050). First dated public
  report: Kazakhstan Today, Nov 3 2026 10:31 Almaty (Deputy PM Zhumangarin at a government meeting); Tokayev backed it in
  late October (Mining.com.au Nov 25, no exact date); Atomic Energy Agency chair Satkaliyev (Nov 2, and Kursiv Nov 16): some
  deposits "will be mothballed and reserved for future generations". The reserve may mix deposits left in the ground,
  natural-uranium stocks and finished fuel; the split and financing are not set. For the thesis: only the stock and fuel
  parts take mined pounds off the market (Benchmark: deposits set aside cost the market "nothing today"), so it is a
  supply-side plus of unknown size, not a measured one. Watch Kazatomprom's 2027 guidance (~early Feb 2027) for any pounds
  routed to the reserve. Sources: https://www.kt.kz/eng/government/kazakhstan_to_create_strategic_uranium_reserve_for_its_1378003564.html ,
  https://timesca.com/kazakhstan-uranium-reserve-planned-2027/ , https://mining.com.au/kazakhstans-uranium-reserve-plan-could-deepen-looming-supply-deficit/ ,
  https://kz.kursiv.media/en/2026-11-16/engk-yeri-kazakhstan-to-mothball-uranium-deposits-for-future-nuclear-plants/
- **Term contracting, 2026 year to date (secondary, TD Cowen on UxC data, Unbiased Headlines Oct 1 2026):** just over 38M lb
  by late August (about -15% y/y), 42.2M lb by Sep 15 (about -3% vs 2025's pace), "tracking at the bottom of the past five
  years". Cameco (Q3 call Oct 30): utilities still "continuing to purchase below replacement requirements". Supports the
  "contracting is behind, the gap is the catalyst" leg; the Nov-Dec months (historically 26-30M lb in a month) decide 2026.
  https://unbiasedheadlines.com/article/uranium-hits-all-time-high-of-96-a-pound-while-cameco-and-nuclear-stocks-keep-falling
- **November 2026 month-end indicators (Hunter, 2026-12-02 13:15 ET):** Cameco's average of UxC and TradeTech for
  2026-11-30 is **term US$98.50/lb** (up from $98.00, a new high for the series since 1996) and **spot US$89.78/lb** (down
  from $91.55). Read from the bot's own copy of Cameco's page (uprice.py -> memory/intel/uranium_price.json, updated
  2026-12-02 07:06 ET); row added to `uranium_prices.csv`. So the commodity kept firming in November while the stocks did
  not: term is still rising, spot drifted ~2% lower. https://www.cameco.com/invest/markets/uranium-price
