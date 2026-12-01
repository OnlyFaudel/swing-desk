# Playbook & Data Hunter log

One entry per run, newest at the bottom: time, item id and kind, what was found (with sources), verdict, what is still open.

## 2026-11-29 19:36 ET: inbox_test-d897816185 (inbox_test, priority 5)

- First Hunter run. Picked the inbox test because it was the highest-priority open item. The four "unanswered" spot moves and the radar question are still open.
- Record available: `data/vault` doesn't exist yet. `memory/intel/items.json` starts Nov 17 and `news_feed` covers Nov 25-30, and both keep publication times, not the time we saw each item. So the test window is Nov 17-29, and the Oct 30 - Nov 6 radar spots couldn't be tested against it.
- Read the online archives of Heatmap AM, Megawatt News, Canary Media (Nov 2026 issues blocked), Axios Generate (no Nov issues found), NEI (undated), DOE-NE, FERC (Nov 19 meeting summary), ERCOT market notices, PUCT (pages wouldn't load) and the IR press-release lists of 12 companies.
- Result: company news has no gap; all 7 releases reached us the same morning through the wires, SEC and Yahoo. Regulators, grid operators and state policy have a real gap: 6 missed (ERCOT Large Load portal on Nov 17, ERCOT data-center RFI release and 16 TAC 25.58 on Nov 20, DOE 202(c) Mid-Atlantic orders on Nov 19/21, PUCT Project 59999 standard large-load agreement, Fermi America/Matador) and 2 late (NY advanced nuclear master plan, ~5 days; Senate permitting vote, ~4 days). On the PJM large-load proposal we were 3 days ahead of Heatmap.
- VERDICT: not worth it yet. The gaps sit on public pages the VM can poll; 5 data requests are in sources.json (ERCOT notices archive, energy.gov 202(c), new Google News terms for NY/Fermi/PUCT/permitting, FERC eSubscription and Heatmap AM as email-only options). Full table: research/hunt/inbox_test.md.
- Sources: https://www.ercot.com/services/comm/mkt_notices/archives, https://ferc.gov/news-events/news/summaries-november-2026-commission-meeting, https://www.energy.gov/articles/energy-secretary-acts-protect-mid-atlantic-grid, https://www.wamc.org/2026-11-18/at-a-summit-in-rochester-hochul-announces-the-release-of-a-nuclear-power-plan-for-new-york, https://www.texastribune.org/2026/11/20/texas-tech-cody-campbell-board-fermi-data-center-matador/, https://heatmap.news/am/canada-smr, https://buttondown.com/megawatt-news/archive/, https://www.troutmanenergyreport.com/2026/11/puct-staff-proposes-a-standard-large-load-interconnection-agreement-what-data-center-developers-utilities-and-investors-need-to-know/
- Still open: re-test in about 2 weeks (around Dec 13) using the vault's `seen` times. That run should also read Canary Media's Nov issues if they become reachable.
- Note for future runs: canarymedia.com and heatmap.news/am refused automated fetches (approval prompts). Skip them and use per-issue pages found by search.
- Side note: at 19:05 `intel_health` showed about 50 Google-News-based local intel places as null/failed, and news.google.com had a recent HTTP 429. The 19:15 feed-verify check-in owns this.

## 2026-11-29 20:16 ET: unanswered-0f6aeb3947 (unanswered, priority 4): LEU +17.5% on 2026-11-06

- Picked it as the first priority-4 item; the inbox test (priority 5) was worked at 19:36 and is waiting for the VM to close it.
- Answer: group move, no Centrus-specific news. Nov 4-5 was a post-midterm AI/data-center sell-off (S&P -4.4% on Nov 5). On Nov 6 at 06:30 ET Oklo put out Q3 results with a small beat and a forgings deal for 27 Aurora modules, and the AI sell-off stopped (AP, 09:37 ET). OKLO closed +22.7%, ASPI +20.6%, SMR +16.2% and NNE +15.3%. LEU regressed on that basket (beta 0.81) should have been about +15.3%, so +17.5% is only 0.7 sd above. Oklo is Centrus's lead HALEU customer, so the link is real.
- LEU's own news came on other days: Q3 on Nov 4 at 16:30 (adjusted loss, plus a warning that the FY27 DOE budget has no HALEU-cascade funding), the insider lock-up ending Nov 9, a board seat on Nov 10, and the definitive Oklo HALEU contracts on Nov 12 (LEU fell 7.4% that day).
- Wrote answers.json (cause_kind group_move, confidence medium) and map_additions.json (OKLO -> LEU, +).
- Sources: https://finviz.com/news/418307/oklo-publishes-third-quarter-2026-financial-results-and-business-update, https://www.trefis.com/stock/oklo/articles2/623735/what-is-behind-the-move-in-oklo-stock/2026-11-07, https://spectrumnews1.com/wi/green-bay/business/2026/11/06/the-worldwide-sell-off-for-ai-stocks-halts, https://finviz.com/news/416081/centrus-reports-third-quarter-2026-results, https://www.webull.com/news/15910836134659072
- For the Radar: when a move matches the move of its group basket within about 1 sd, call it group_move first and name the peer whose release came first (here OKLO at 06:30). The other Nov 4-6 spots (power names -9.2% on Nov 4, VST +10.6% on Nov 6) look like the same post-midterm data-center scare and rebound. Next run: unanswered-e22b152778 (Nov 4 power names), where the economies.com and StockWire pages already name the midterm data-center-moratorium fear.
- Not checked: Benzinga's LEU call transcript (fetch failed), the Barchart page (empty), and ETF flow data (URA/URNM creations are not public intraday).
- Still open: the other three spot moves and the radar drift-test question.

## 2026-11-29 21:14 ET: unanswered-e22b152778 (unanswered, priority 4): BWXT, CEG, VST, TLN -9.2% on 2026-11-04

- Picked it as the next priority-4 item. Skipped the inbox test (priority 5): its answer is written and it waits for the VM to close it; the re-test is due around Dec 13.
- Answer (high confidence): the midterm result. On Nov 3 Democrats won both houses of Congress. The big surprise for power stocks was Gina Hinojosa beating Abbott for Texas governor; she has pledged to pause new data-center approvals until the Legislature acts. Data-center limits also won in Ohio and Georgia and in almost every local referendum. The market sold the AI/data-center power trade, not power in general. The S&P rose 1.7% and regulated utilities and renewables rose (NEE +4.9%). The AI-power basket fell 10.9% (GEV -9.3%, VRT -12.9%, PWR -11.7%, ETN -9.9%).
- Checked against our prices, using each stock's beta to the GEV/VRT/PWR/ETN basket (Oct 2025-Oct 2026). BWXT (z -0.2), CEG (-0.3) and TLN (-0.3) fell no more than the basket predicted, so the group move explains them fully. VST (-13.8% vs -6.6% expected, z -2.7) and NRG (z -2.6) fell about 7 points more. That extra drop is the Texas layer (ERCOT exposure), plus KeyBanc downgrading VST the same day. VST traded 4x its usual volume and NRG 3.5x.
- Company news that day was small. BWXT announced a $500M 2034 notes offering at 07:49 ET, to refinance its 4.125% 2028/29 notes; no new shares. The basket explains BWXT's whole move. Fix for desk_facts: the Q3 fact says "BWXT -7.8% Nov 4 on a debt offering". That overstates it, and Night Shift should reword it to "with the AI-power group on the election result". Earnings came on other days: BWXT Nov 2, TLN Nov 3, VST Nov 6, CEG Nov 9.
- Wrote answers.json (cause_kind news) and map_additions.json (Texas Governor -> VST, -).
- Sources: https://www.itiger.com/news/2681097675 (Dow Jones), https://stocktwits.com/news-articles/markets/equity/vst-ceg-stocks-drop-as-election-outcome-hits-merchant-power-generators/cNGLkduR93x, https://fortune.com/2026/11/04/seismic-blue-wave-sinking-oil-prices-energy-stocks-power-permitting-reform/, https://www.businessinsurance.com/ai-data-center-stocks-dip-renewables-surge-after-democrat-sweep-in-us-midterm-elections/ (Reuters, premarket 08:40 ET), https://www.nbcnewyork.com/news/national-international/ai-data-centers-midterm-elections/6568865/?amp=1, https://finviz.com/news/415444/bwx-technologies-inc-announces-proposed-offering-of-senior-notes, https://www.sec.gov/Archives/edgar/data/0001486957/000110465926122661/tm2628973d1_8k.htm
- For the Radar: add an "AI-power basket" (GEV, VRT, PWR, ETN) next to the nuclear basket. On Nov 4 it explained three of the four names within 0.3 sd. When it does, call it group_move and look for a second layer only in what is left over (here Texas for VST/NRG). Also treat scheduled political events (election nights, Jan 19 inauguration, Texas Legislature from Jan 12) as known event-risk days.
- Usage note: research_minutes_today now includes estimates (27 and 8 min) for the two earlier Hunter runs, which the scheduler still shows as pending with no finish time.
- Still open: unanswered-ba79c79cdc (VST +10.6% on Nov 6; likely its Q3 report that morning plus the AI rebound; finviz 418259 and 418966 are the starting pages), unanswered-ccbb32fee3 (CCJ -7.9% on Oct 30), the radar drift-test question, and three thin cards.

## 2026-11-29 22:42 ET: req-x-test (request, priority 5): is X worth paying for?

- Picked it as a priority-5 request (requests go before queue items at equal priority). Faudel's chat session moved it to the top at 21:43 and asked for the shortlist and the price. The other two priority-5 requests (req-players-verify, req-etf-mechanics) are still open.
- Our record for the comparison: `data/vault` still doesn't exist and `news_latency` is empty. Minute stamps exist only in `news_feed` (Nov 25-30) and intel items (Nov 17 on); before that, the headline archive has day stamps.
- Cases found (4): (1) the Hinojosa "pause until Texans have protections" interview, relayed on X by Sawyer Merritt (01:15 UTC Nov 6) and the Kobeissi Letter (~01:30 UTC). The Hill, Reuters and DCD had it on Nov 5, so we were first. (2) Hinojosa's own Oct 22 moratorium video: no edge, since her stance was in the archive from Oct 19. (3) Musk's "data centers in space" reply, Nov 4-5: a reaction after CNBC had the sell-off, so nothing to trade. (4) Rep. Hurd's White Mesa visit post (UUUU): its date conflicts on the page and it looks out of window; kept as an example of a politician post that can move UUUU. No account is near 3 beats.
- Price (official page): X API is now pay-per-use, $0.005 per post read. Reads are capped at 3M posts/month, and a post already charged isn't charged again the same UTC day. Ten accounts at 15 posts a day comes to about $22.50/month. No free read tier.
- Checked with no X citation: Northern Miner Huang/uranium (Nov 23; Nvidia 8-K, our intel 15:11 UTC), Newsweek Texas (Nov 6), 24/7 Wall St Energy Fuels 1M lb (Nov 23; PR Newswire, our intel 11:18 UTC). Unreadable: tech-insider.org (client error), zerohedge (redirect loop). Search engines here don't index x.com posts, so cases have to come through news stories, and most quote posts without a link or ID.
- Wrote research/hunt/x_test.md (method, table, cost, interim reading). No VERDICT line yet, so the request stays open.
- Sources: https://fourweekmba.com/ai-hinojosa-texas-must-pause-data-centers-musk-on-her-terms/, https://www.roic.ai/news/texas-governor-elect-hinojosa-puts-data-centers-on-notice-says-musk-partnership-must-be-on-our-terms-11-06-2026, https://newsweek.com/texas-hits-brakes-on-data-centers-and-elon-musks-plans-12675796, https://www.northernminer.com/news/uranium-stocks-rally-as-huang-returns-to-nvidia/1003898133/, https://stocktwits.com/news-articles/markets/equity/energy-fuels-stock-s-retail-chatter-heats-up-as-congressional-visit-raises-speculation-of-us-deal/chDKwlZR3dM, https://247wallst.com/investing/2026/11/23/energy-fuels-surges-8-on-plan-to-produce-1-million-pounds-of-uranium-oklo-climbs-7-nuscale-power-gains-6/, https://docs.x.com/x-api/getting-started/pricing
- PART-DONE, next run continues it: find 10+ more in-window cases (search list in x_test.md "Next run"), prefer stories that embed post links (Benzinga, zerohedge, Stocktwits) so the ID gives the exact time, then write the VERDICT line with the shortlist and its monthly cost.

## 2026-11-29 23:40 ET: req-x-test (request, priority 5): is X worth paying for? Run 2, finished

- Picked it because the 22:42 run left it part-done for this run, and Faudel asked for the shortlist and the price. The 07:35 ET morning check also reads this file for a VERDICT line.
- Found 8 more cases, 12 in all (6 inside the Oct 5 - Nov 30 window). Where a story linked a post, its time came from the post ID; X itself was never opened.
  - @sama on Oklo criticality: 2026-08-07 16:29 UTC. Bloomberg was in our archive Aug 6, so we were first.
  - @StockSavvyShay relaying Musk's SpaceX-call remark ("power and cooling, not chips"): 2026-10-21 00:19 UTC. Our first item was Oct 22, so X was first by 1-1.5 days. It was a relay of a public call.
  - Trump on **Truth Social** that data centers must "make their own electricity": 2026-10-21 05:37 UTC (ID >> 16). We had nothing. Oct 21: CEG +4.6%, VST +3.9%, TLN +2.9%, BE +7.1% (shared with the Musk remark).
  - Trump "Golden Goose" on Truth Social (Aug 31): we missed it; prices barely moved.
  - @KobeissiLetter on the DOE $200M Oklo/X-energy story: 2026-07-21 22:12 UTC, after Bloomberg. We missed the Bloomberg story.
  - Chris Wright's own X post (Jul 14 2025): OKLO +11.3%, SMR +12.4%. Our archive had nothing. This is the one original X beat.
  - zerohedge embeds (Holtec IPO and TEPCO, Sept 29-30): after the wires. We never had the Holtec IPO story.
  - @zerohedge Nov 6: commentary on a move already under way.
- VERDICT (in x_test.md): not worth paying for yet. No account was first 3+ times, and in the window X was first once, as a relay. The optional hedge would be an officials-only list of about 6 accounts and ~45 posts a day, about $7/month at $0.005 a post. It needs Faudel's yes, and its handles should be confirmed from the agencies' own pages.
- Real gaps found: Truth Social posts by the President, megacap earnings-call remarks about power, and Bloomberg scoops. Two data requests are in sources.json: the American Presidency Project's daily Truth Social pages (history and next-day only; UCSB terms still to check) and 8-K/earnings-call watching for SpaceX, Tesla, Nvidia and the hyperscalers.
- Sources: https://www.newsquawk.com/headlines/sam-altman-congratulates-oklo-oklo-for-achieving-criticality, https://stocktwits.com/news-articles/markets/equity/be-stock-leads-energy-rally-after-space-x-ceo-elon-musk-says-ai-s-real-constraint-is-power-and-cooling-not-chips/cZxtm3rRBHh, https://stocktwits.com/news-articles/markets/equity/trump-urges-data-center-companies-to-pay-communities-a-dividend-says-make-deals-and-get-them-built/cZxtzEHRBvc, https://www.newsquawk.com/headlines/us-president-trump-posts-that-he-is-watching-data-centres-closely, https://247wallst.com/investing/2026/10/22/trump-wants-data-centers-to-pay-a-dividend-to-their-neighbors/, https://longbridge.com/en/news/297545711, https://stocktwits.com/news-articles/markets/equity/trump-administration-taps-oklo-x-energy-in-200-m-push-to-power-ai-data-centers/cZZSo6qR7wb, https://www.investing.com/news/stock-market-news/nuclear-energy-stocks-rise-after-secretary-of-energys-positive-comments-93CH-4134270, https://www.zerohedge.com/energy/blue-wave-same-reactors-nuclear-one-energy-source-washington-still-agrees, https://zerohedge.com/energy/uranium-term-prices-hit-record-so-why-nuclear-getting-nuked, https://www.world-nuclear-news.org/articles/holtec-postpones-market-launch, https://www.presidency.ucsb.edu/documents/truth-social-posts-september-1-2026. Prices: yfinance daily closes.
- Request closed (VERDICT line written). Still open: re-test after Dec 13 with the vault's seen times. Next priority-5 requests: req-players-verify and req-etf-mechanics.
- Ops note: the scheduler still shows every Hunter run as PENDING with no finish time, even runs that finished and pushed. research_minutes_today uses 25-28 minute estimates for those runs.

## 2026-11-30 00:25 ET: req-players-verify (request, priority 5): confirm the 'to confirm' players. Run 1, part-done

- Picked it because it is the oldest open priority-5 request (added 21:30, same priority as req-etf-mechanics and req-yahoo-gaps). Nobody worked it in the last 2 hours.
- Wrote 15 entries to players.json. 14 are confirmed and 1 is not (Baran).
  - **ALPS Advisors** is the *sub-adviser* of URNM and URNJ (portfolio managers Mischker and Kleckner). The adviser is Sprott Asset Management USA, and the distributor is ALPS Distributors (SAI, Apr 30 2026). So 13F lines under "ALPS ADVISORS" are these ETFs' holdings, not ALPS's own bets. The holder_match in memory/players.json is right.
  - **John Ciampaglia** is still CEO of Sprott Asset Management and Senior Managing Partner of Sprott Inc. **Per Jander** is Director, Nuclear Fuel and Investor Services at WMC, which is Technical Advisor to the Sprott trust. Sprott publishes through Uranium Watch (latest item Nov 17 2026, Sprott Radio ep. 103), Spotify, Apple, YouTube and email. No RSS link was found on sprott.com.
  - **Segra Capital** is still active (Q1 2026 13F: 14 positions, CEG and VST calls, NXE put, Amentum cut 66.9%). It filed a 13G/A on Ur-Energy on Feb 13 2025. **Arthur Hyde** is its PM, X @JekyllCapital (firm @segracapital). His last archived thread is from Aug 2024, so he has little public output.
  - **Tribeca**: the Tribeca Nuclear Energy Opportunities Fund (APIR ETL8237AU, since Jul 31 2018), an Australian fund run by PM Guy Keller. It holds equities, ETFs, swaps and debt, with no physical uranium stated. I added Guy Keller as its voice.
  - **NUKZ** tracks the VettaFi Nuclear Renaissance Index (formerly the Range index), with 52 names and Cameco at 8.6%. It rebalances on the **3rd Friday of March and September**.
  - **Yellow Cake**: "up to USD100 million of U3O8 a year to end-2027" at an undisturbed spot price. The 2026 option was used in Feb 2026 (1,160,766 lb at $86.15, delivery 2H 2026), and only the 2027 option is left. The agreement "may not be extended beyond … 31 December 2027". It issues shares only at or above NAV and bought back $10M of shares Jun 15 - Jul 10 2026. It held 24,374,996 lb after delivery.
  - **UxC**: President Jonathan Hinze and EVP Anna Bryndza. The daily spot price is for subscribers only. **TradeTech**: President Treva Klingbiel. It has an RSS feed at https://www.uranium.info/uranium.xml (its terms are not read yet). The long-term price was at a "milestone high" in its Nov 2 2026 release.
  - **Macfarlane** is at UBC (Kleinman podcast Nov 2025; E&E Feb 2026). **Jaczko** runs Rexan and Clear Strategy and teaches at Princeton; he backed New York's moratorium bill on May 27 2026. **Baran** left DOE in Feb 2025, and I found no current public role, so he is confirmed: false. Suggestion: bench him and add Steve Burns (ex-NRC chair, quoted Feb 2026).
- Sources: https://api.sprott.com/media/gtkh5alc/etfs-statement-of-additional-information.pdf, https://sprott.com/people/john-ciampaglia/, https://sprott.com/people/per-jander, https://www.sprott.com/uranium-watch, https://www.sec.gov/Archives/edgar/data/1607512/0001607512-25-000002-index.html, https://13foresight.com/fund/segra-capital-management-llc/holdings, https://threadreaderapp.com/user/JekyllCapital, https://www.investsmart.com.au/managed-funds/fund/tribeca-nuclear-energy-opps-stgy-a/44813, https://www.theassay.com/articles/guy-keller-on-the-global-uranium-crunch-and-the-new-nuclear-investment-wave/, https://index-docs.vettafi.com/Factsheets/NUKZX%20Factsheet.pdf, https://www.yellowcakeplc.com/wp-content/uploads/2026/07/Yellow-Cake-IAR-2026_9b-1.pdf, https://www.tradingview.com/news/reuters.com%2C2026-07-27%3Anewsml_RSa9494Na%3A0-reg-yellow-cake-plc-quarterly-operating-update/, https://www.uxc.com/p/data/about-uranium-prices, https://wnn.world-nuclear.org/articles/podcast-the-intersection-of-economics-and-policy---how-price-reporting-informs-the-fuel-cycle, https://www.cruxinvestor.com/posts/uranium-contract-price-hits-96-50-deeper-supply-deficits-ahead, https://www.uranium.info/press_releases.php, https://en.wikipedia.org/wiki/Allison_Macfarlane, https://www.eenews.net/articles/how-the-nrc-lost-its-independence/, https://illuminem.com/illuminemvoicesprofile/gregory-jaczko, https://www.exchangemonitor.com/new-york-should-pump-the-brakes-on-adding-new-nuclear-power-former-nrc-chair-jaczko-says/, https://www.exchangemonitor.com/ex-nrc-commissioner-baran-takes-buyout-option-leaves-doe-2/
- Failed or unread: mining.com "hedge funds pile into uranium" (client error), Segra's 13G primary doc (client error), and rangeetfs.com/nukz (not in a search result).
- PART-DONE, next run continues it: (1) **the reporters**. Name who most often breaks stories on our stocks at Reuters, Bloomberg, Utility Dive, WNN, Heatmap and Canary, from bylines on the stories behind our radar spots and news_feed. Add their public channels (Bluesky, newsletters with RSS; Utility Dive and WNN have RSS). Generic searches by name didn't work this run, so start from bylines on known stories. (2) Read TradeTech's terms for the RSS feed. (3) Find NUKZ's adviser on its own site if a search turns up the page.

## 2026-11-30 01:19 ET: req-players-verify (request, priority 5): confirm the 'to confirm' players. Run 2, part-done

- Picked it because the 00:25 run left it part-done for this run (priority 5; requests go before queue items).
- **Reporters** (6 entries added to players.json; 4 confirmed):
  - **Ethan Howland**, Senior Reporter at Utility Dive (FERC, Congress, electricity markets). He had 8 stories Nov 16-25, including the large-load interconnection filings at FERC (Nov 17), "PJM urged to delay base capacity auction" (Nov 19) and "Midterms provide clarity on data center development: Vistra CEO" (Nov 24). His X handle is @ethanhowland27, and there's no author RSS. He's the most active byline on our power names' regulatory news.
  - **Jeff St. John**, Chief Reporter and Policy Specialist at Canary Media (grid, PJM, batteries). His X handle is @jeffsaintjohn. Canary's RSS is site-wide (https://www.canarymedia.com/rss.rss).
  - **Robinson Meyer** at Heatmap. His byline is on "Trump's Big Nuclear Play Is Here" (Jun 23 2026: DOE loans of up to $17.5B for up to 10 AP1000s) and on the May 6 2026 data-center-opposition exclusive. The practical channel is the email newsletter.
  - **World Nuclear News** runs no bylines, so the outlet itself is the player (RSS https://world-nuclear-news.org/?rss=feed). It usually runs a day after the company release (Centrus-Oklo: Nov 13 10:41, after the Nov 12 news), so it confirms news rather than breaks it.
  - Unconfirmed: **Will Wade** (Bloomberg). His author RSS works, but nothing new has come since May 11 2026, so he may be off the beat. **Matthew Zeitlin** (Heatmap): only a 2024 byline was read.
  - Not done: **Reuters** names. Search engines here don't index reuters.com bylines. Syndicated copies (Business Insurance, itiger, NBC) asked for approval, and Stockopedia came back empty.
- **TradeTech correction:** its RSS feed (https://www.uranium.info/uranium.xml) is not its press releases. It holds 3 undated third-party headlines and no prices, so it is no use for the long-term price. Its terms say no content "may be reproduced, redistributed, or utilized for commercial use without TradeTech's prior authorization", "including ... prices", and say nothing about automated reading. Headlines and dates from the press-release page are fine. Storing its prices needs TradeTech's OK.
- **NUKZ:** the adviser is Exchange Traded Concepts, LLC (Exchange Traded Concepts Trust, CIK 1452937), with no sub-adviser. Its PMs are Serowik, Alberico, Tan and Cooper, and the fee is 0.85%. The index is calculated by Indxx. The summary prospectus (Mar 30 2026) says it rebalances "at the end of March and September", but the VettaFi factsheet says the 3rd Friday. The bot should use the 3rd Friday until a VettaFi notice settles it. 13F lines under Exchange Traded Concepts mix NUKZ with the trust's other ETFs.
- Sources: https://www.utilitydive.com/editors/ehowland/, https://canarymedia.com/about/people/jeff-st-john/p2, https://heatmap.news/daily/trumps-big-nuclear-play-is-here, https://heatmap.news/politics/local-opposition-data-center-cancellations, https://heatmap.news/economy/advanced-nuclear-data-centers, https://www.bloomberg.com/authors/AQKkcaEIb6M/will-wade.rss, https://www.world-nuclear-news.org/articles/centrus-oklo-deal-secures-fuel-for-ohio-reactor-deployment, https://uranium.info/copyright_and_disclaimer.php, https://www.uranium.info/uranium.xml, https://www.sec.gov/Archives/edgar/data/1452937/000121390026036350/ea0282657-07_497k.htm
- Fetch note for future runs: pages that appeared only in an earlier run's search results (businessinsurance.com, fortune.com, itiger.com, nbcnewyork.com) asked for approval this run. Only fetch pages from this run's own search results.
- Data idea for the VM (fix proposal, not a source): when the collector opens an article page, it could save the byline (meta author or "Reporting by" line) on the intel item. After a few weeks, a simple count would show which reporters break our stocks' news first. That would answer this question from our own data instead of from search.
- PART-DONE, next run: one pass for Reuters and Bloomberg names using story pages found in that run's own search (syndicated Reuters copy carries a "Reporting by" line). Also recheck Wade and Zeitlin with 2026 bylines. Then close the request, Reuters names or not. If no names turn up, the byline-capture idea above is the honest route. Next priority-5 requests: req-etf-mechanics and req-yahoo-gaps.

## 2026-11-30 02:32 ET: req-players-verify (request, priority 5): confirm the 'to confirm' players. Run 3, FINISHED

- Picked it because the 01:19 run left it part-done for this run, with one pass for Reuters and Bloomberg names before closing.
- **Will Wade** (Bloomberg) is now confirmed. His bloomberg.com author RSS is stale (last build May 11), but his Bloomberg Law syndication page lists newer stories. They include "US Offers Constellation $5 Billion Financing to Spur Nuclear" (Oct 27 2026, 21:07 UTC; CEG), Kairos's $643M raise (Oct 14), "US Orders Biggest Grid to Overhaul 'Flawed' Data-Center Plan" (Sep 30; PJM) and the Georgia PSC election story (Nov 4). Earlier 2026 bylines: the Oklo-Centrus fuel venture talks (Mar 9, 15:06 UTC) and DOE's plutonium-fuel pick of Oklo (May 26, 20:23 UTC). His co-bylines include Ari Natter (Bloomberg, DOE/Washington) and Matthew Miller. The Bloomberg Law author page, not the RSS, is the place to see his latest headlines.
- **Matthew Zeitlin** (Heatmap) is now confirmed from a 2026 byline: "Electricity Price Increases Hit Different in Virginia" (Apr 1 2026; PJM capacity costs). He writes analysis, not scoops.
- **Reuters**, from "Reporting by" lines on syndicated copies:
  - **Kavya Balaraman** is confirmed: "PJM plan could accelerate data center power deals, analysts say" (Feb 13 2026, with Sumit Saha; VST).
  - **Laila Kearney** is not confirmed as current. Her bylines are on Constellation's co-location and FERC stories, but the latest one found is May 6 2025.
  - No Reuters uranium-beat name (Cameco, Kazatomprom, Sprott) turned up. Searches for Reuters bylines on those stories return only company documents and trade press. Timothy Gardner (Reuters, US energy policy) came up only as a guess of mine, with no byline found this run, so he is not added.
- players.json now holds 23 entries. 2 new this run, and 2 changed from unconfirmed to confirmed.
- Sources: https://news.bloomberglaw.com/author/will-wade-16950385, https://news.bloomberglaw.com/capital-markets/oklo-and-centrus-plan-venture-to-supply-advanced-nuclear-fuel, https://news.bloomberglaw.com/environment-and-energy/altman-backed-nuclear-firm-oklo-rises-on-us-reactor-fuel-program, https://heatmap.news/energy/electricity-price-hub-pjm, https://heatmap.news/energy/summer-of-load, https://www.stockopedia.com/share-prices/vistra-NYQ:VST/news/pjm-plan-could-accelerate-data-center-power-deals-analysts-say-019e6a0c-b7f1-7d9f-954f-56c673de3f13/, https://www.thestar.com.my/tech/tech-news/2025/05/06/constellation-refocusing-on-grid-connected-ai-data-center-power-projects, https://streetinsider.com/Reuters/Constellation+seeks+data+centers+at+power+plants+despite+regulatory+setback/23921561.html
- VERDICT: request finished. Every 'to confirm' player from the detail has been checked. Baran and Kearney are confirmed: false, with reasons. Who breaks our stocks' news most often can't be settled from search results: the trade-press reporters are known (Howland at Utility Dive, St. John at Canary, Wade at Bloomberg), but Reuters bylines are hidden from search. The honest route is the byline-capture fix proposal in the 01:19 entry (save the article's author on each intel item and count first-to-report after a few weeks).
- Still open, not part of this request: the Reuters uranium-beat reporter, for the byline-capture data to answer. Next priority-5 requests: req-etf-mechanics (oldest), then req-yahoo-gaps.

## 2026-11-30 03:16 ET: req-etf-mechanics (request, priority 5): how the uranium and nuclear funds are forced to trade. Run 1, part-done

- Picked it because it is the oldest open priority-5 request now that req-players-verify is finished. Nobody had worked it in the last 2 hours.
- **What each fund tracks, and when it has to trade** (51 calendar.json entries, 33 confirmed):
  - **URNM** tracks the **VettaFi Global Uranium Mining Index (URNMX)**. It was the North Shore index, bought by VettaFi and renamed Apr 30 2026. New rules took effect after the close on **Dec 19 2025** (Sprott release, Oct 17 2025 08:00 ET):
    - Reconstitution moved to the **third Friday of June and December**, with weight-only rebalances on the **third Friday of March and September**. Both are after the close.
    - Single-name cap rose to 20% (from 15%).
    - 17.5% goes to physical-uranium and royalty holders. That bucket holds Sprott Physical Uranium Trust (19.0%) and Yellow Cake (5.1%) as of Nov 27.
    - The other VettaFi document, "VettaFi Sprott Uranium Miners Index" (URNMXA, last trading day of March and September), is **not** URNM's index. Last run's players note had mixed the two up.
  - **URNJ** tracks the **Nasdaq Sprott Junior Uranium Miners Index (NSURNJ)**. The funds trade at the close on the third Friday; the change is effective at the next open. Reconstitution is June and December. Rebalances have been quarterly since the change of 9/21/2026. Changes are announced **after the close on the 6th trading day before**.
    - Caps: 12%, and 4.75% for anything outside the top four.
    - NexGen (14.8%) and Denison (12.1%) are over 12% in the fund on Nov 27, so expect trims at the next rebalance.
  - **URA** tracks the **Solactive Global Uranium & Nuclear Components** index.
    - Schedule: rebalances at the close on the **last business day of January and July**, with cap reviews on the last business day of **April and October**. The selection day is 10 business days before.
    - Global X caps (summary dated 3/26/24): pure-play 22.5%, pure-plays at or above 5% together 47.5%, physical-uranium trusts together 10%.
  - **NLR** follows MarketVector's quarterly reviews. They are announced on the **second Friday** and carried out at the **third-Friday close** (examples: Sep 13 → Sep 20 2024, Dec 12 2025). The methodology PDF wouldn't load, so these entries are confirmed: false.
  - **NUKZ**: the factsheet says the 3rd Friday, but the prospectus says the end of March and September. Left as confirmed: false.
- **The big date: Friday Dec 18 2026.** URNM reconstitutes, URNJ reconstitutes, NLR's quarterly review takes effect, and December options expire, all at the same close. URNJ announces after the close on **Dec 11**, and MarketVector posts NLR's changes after the US close on Dec 11 (pattern). Next is URA on **Jan 29 2027**, with selection around Jan 15.
- **Sprott Physical Uranium Trust is shut out of buying right now.**
  - Nov 27: NAV US$21.45 against a TSX close of US$18.00, a **-16.1% discount**. It traded at a premium on 0 of 63 days in Q3 2026 (12 of 251 days in 2025). It holds 81,697,348 lb, with 344,156,215 units outstanding.
  - Its ATM (US$1.0B, updated Jan 26 2026) sells units at market prices "to acquire physical uranium". The rule that it won't sell below NAV comes from a summary of the Jan 3 2024 prospectus supplement, not a verbatim read. So the sprott_purchase card should be treated as **dormant** until the discount closes.
  - The trust is also limited to 9.0M lb a year of spot buying (verbatim). It bought 8.67M lb in 2025 (mining.com).
- **Lead for unanswered-ccbb32fee3 (CCJ -7.9% on 2026-10-30): not a cause.** Oct 30 2026 was URA's cap-review day (last business day of October). Cameco is URA's biggest holding (22.3% on Nov 27, near the 22.5% cap). Checking whether URA trimmed CCJ at that close needs URA's Oct 29 and Oct 30 holdings files or shares-outstanding change. Not checked; no cause claimed.
- **sources.json** has 6 new entries:
  - the daily holdings and shares-outstanding pages for URA, URNM/URNJ and NLR. Each page has a download link whose address wasn't visible in the text, so the VM should follow the link off the page and not build one;
  - EDGAR N-PORT as the fallback that is certainly allowed;
  - the index documents;
  - Sprott's daily pounds and units block, to log each buying day.
  - Fund sites' terms weren't read, so terms_ok is null.
- Sources: https://www.globenewswire.com/news-release/2025/10/17/3168570/0/en/Changes-to-Index-Tracked-by-Sprott-Uranium-Miners-ETF-URNM.html, https://index-docs.vettafi.com/Documents/d65fd2ac-4a2f-475c-8ff3-e6bf78d69941/VettaFi%20Global%20Uranium%20Mining%20Index%20Methodology.pdf, https://index-docs.vettafi.com/Factsheets/URNMX%20Factsheet.pdf, https://sprottetfs.com/changes-to-index-tracked-by-sprott-uranium-miners-etf-urnm/, https://api.sprott.com/media/13qng3ig/surnm-index-rebalance.pdf, https://sprottetfs.com/urnm-sprott-uranium-miners-etf, https://indexes.NASDAQomx.com/docs/methodology_NSURNJ.pdf, https://api.sprott.com/media/do2dyj31/urnj-index-rebalance.pdf, https://www.sprottetfs.com/urnj-sprott-junior-uranium-miners-etf, https://www.solactive.com/downloads/Guideline-Solactive-SOLURAN2.pdf, https://wp.globalxetfs.com/content/files/URA-IM.pdf, https://www.globalxetfs.com/funds/ticker/ura, https://www.etfstrategy.com/ura_us/, https://www.vaneck.com/us/en/investments/uranium-nuclear-energy-etf-nlr/overview/, https://marketvector.com/indices/hard-asset/mvis-global-uranium-nuclear-energy, https://www.marketvector.com/data/reviews/hard-asset, https://marketvector.com/insights/index-performance/quarterly-and-semi-annual-index-review-results-for-q3-2024, https://prod.marketvector.com/insights/index-updates/quarterly-and-semi-annual-index-review-results-for-q2-2025, https://sprott.com/uranium, https://sprott.com/investment-strategies/exchange-listed-products/physical-commodity-funds/uranium/press-releases/sprott-physical-uranium-trust-updates-its-at-the-market-equity-program/, https://api.sprott.com/media/eg0onhs4/sput-prospecus-supplement.pdf, https://www.mining.com/?p=1196163, https://www.trackinsight.com/en/etf-news/sprotts-uranium-trust-resumes-buying-spree
- Failed: the MVNLR factsheet PDF (client error).
- PART-DONE. The next run should do these:
  1. Sprott trust **buying periods since 2021**, dated, as calendar.json "Sprott bought" entries from its news releases and trade-press reports. Start from the Aug 17 2021 ATM launch, the 2023 US$1.3B ATM, the Sep 8 2023 update and the Jan 2026 "new year 100,000-lb buy".
  2. **Yellow Cake** raises and purchases with dates, from RNS announcements on investegate or the company site.
  3. A verbatim check of the trust's at-or-above-NAV rule (Plan of Distribution in the prospectus supplement or the AIF https://sprott.com/media/z0zjfn40/sput-annual-information-form.pdf).
  4. If found in search: MarketVector's MVNLR methodology (to confirm the NLR dates) and a VettaFi NUKZ rebalance notice.

## 2026-11-30 04:32 ET: req-etf-mechanics (request, priority 5): how the uranium and nuclear funds are forced to trade. Run 2, FINISHED

- Picked it because run 1 (03:16) left it part-done for the next run; still the oldest open priority-5 request.
- **Sprott trust buying, dated** (14 calendar.json entries matching the sprott_purchase card, 8 confirmed):
  - First buying period: ATM launched **Aug 17 2021**; buying spree through **Sep 8** (24M lb held, sometimes over 500,000 lb a day, US$1B in assets); ATM expansion to US$1.3B filed **Sep 10** (S&P 19:32 UTC); "resumes purchases" **Sep 15** (S&P, after the close). Oct 4 (400,000 lb) and Oct 13 (1.15M lb) come from a page summary only, so they're unconfirmed.
  - UxC (Aug 2022): two buying periods, "mid-August to mid-November 2021, and late February to early April 2022". After that the trust mostly traded at a discount.
  - Back at a premium Nov 13-16 2023: 2.6M units issued and 150,000 lb bought (S&P summary, unconfirmed).
  - **Jun 16 2025**: US$100M bought deal, upsized to US$200M the same morning; spot +9% (Sprott release). Closed **Jun 20 2025**.
  - **Jan 26 2026**: ATM updated to US$1.0B. **Feb 10 2026**: about 4M lb bought so far in 2026, nearly 79M lb held (Northern Miner, after the close).
  - Year totals (annual reports and the Jan 2026 prospectus supplement): 22.4M lb in 2021 / 18.0M in 2022 / 3.9M in 2023 / 3.06M in 2024 / 8.57M in 2025. ATM units: 88.3M (2021), 73.9M (2022), 18.4M (2023), 14.1M (2024). Big buying = 2021-22 and mid-2025 to early 2026.
  - Undated stories, not entered: "Sprott buys most uranium in 2.5 years" (about 950,000 lb in a week, likely Aug-Sep 2025), "Sprott soars on 500,000-lb uranium buy" (a Tuesday in Q1, year not shown), and "buying hits milestone" (Q1 3.65M lb, 78.4M held, likely early Feb 2026).
- **The NAV rule, now verbatim.** The trust may not issue units unless net proceeds per unit "are not less than 100% of the most recently calculated NAV". Sources: base shelf prospectus Jan 22 2026, Description of the Trust Units and Plan of Distribution; the same in Note 7 of the 2023 and 2024 annual reports. So at today's -16% discount the trust cannot raise money, and **the sprott_purchase card stays dormant**. I updated the sprott.com sources.json entry with this.
- **Yellow Cake** (7 calendar entries, 4 confirmed):
  - Apr 11 2019: GBP25.9M placing, 1.175M lb from Kazatomprom at US$25.88.
  - Mar 2021: full US$100M option plus 440,000 lb. Unconfirmed day; S&P had it by Mar 15 05:11 UTC.
  - Oct 26 2021: ~US$150M placing, 3M lb.
  - Feb 9 2023: 1.4M lb at US$48.90. Inferred day, unconfirmed.
  - Sep 24 2025 07:00 UK: ~US$125M placing at 564p, 1.33M lb at US$75.08.
  - Feb 12 2026: ~US$110M at GBP6.29 for the 2026 option.
  - Next forced buy: the **2027 option**, the last one (the agreement ends Dec 31 2027).
  - These entries don't name Sprott, so they don't feed the sprott_purchase card. They're context for physical-buyer days.
- **NUKZ confirmed**: VettaFi Nuclear Renaissance Index methodology (v1.0.0 Feb 2026, v1.1.0 Aug 2026): reconstitution and rebalance "semi-annually effective after the market close on the third Friday in March and September". I set the 2026-27 entries to confirmed. The 2025 dates were under the old Range index, so they stay unconfirmed.
- **NLR is still unconfirmed.** The MarketVector equity guide (v6.61, May 2024) was read only as a summary: quarterly indexes are "announced on the second Friday" and implemented at the "closing prices of the third Friday" of Mar/Jun/Sep/Dec. Its MVNLR section (4.81, p.181) wasn't reached, and the MVNLR factsheet fails (client error). NLR entries stay confirmed: false.
- Calendar: 72 entries, 49 confirmed. sources.json: +1 (SPUT annual reports and the prospectus Prior Sales table, for buying history before the bot's daily log).
- Sources: https://www.spglobal.com/energy/en/news-research/latest-news/electric-power/091021-uranium-fund-files-for-1-billion-share-sale-to-expand-holdings, https://www.spglobal.com/energy/en/news-research/latest-news/electric-power/091521-uranium-spot-price-reaches-nine-year-high-as-sprott-resumes-purchases, https://www.bnnbloomberg.ca/uranium-surges-to-six-year-high-as-fund-buys-up-physical-supply-1.1649297, https://www.miningweekly.com/article/sprott-funds-buying-spree-propels-uranium-stocks-to-decade-high-2021-09-14, https://www.spglobal.com/market-intelligence/en/news-insights/articles/2021/10/sprott-fund-transforms-uranium-spot-market-67100457, https://sprott.com/media/5617/uxc-sput-one-year-out-article-final.pdf, https://www.trackinsight.com/en/etf-news/sprotts-uranium-trust-resumes-buying-spree, https://www.mining.com/?p=1196163, https://www.mining.com/?p=1181514, https://www.mining.com/sprott-buys-50000-lb-for-5b-uranium-trust, https://www.mining.com/?p=1188746, https://www.mining.com/?p=1198684, https://www.spglobal.com/energy/en/news-research/latest-news/electric-power/061625-spot-uranium-jumps-almost-9-as-physical-fund-announces-100-million-fund-raise, https://sprott.com/investor-relations/press-releases/sprott-physical-uranium-trust-announces-us-100-million-bought-deal-financing/, https://sprott.com/investor-relations/press-releases/sprott-physical-uranium-trust-closes-upsized-us-200-million-bought-deal-financing/, https://sprott.com/investor-relations/press-releases/sprott-physical-uranium-trust-raises-us-2555-million-through-non-brokered-private-placement/, https://www.northernminer.com/news/uranium-market-gathers-momentum-in-2026-sprott/1003887637/, https://www.spglobal.com/energy/en/news-research/latest-news/electric-power/112123-interview-sprott-ceo-says-utility-restocking-low-supply-sparking-record-high-uranium-prices, https://sprott.com/media/eg0onhs4/sput-prospectus-supplement.pdf, https://sprott.com/media/hkfprbak/sput-q4-2024.pdf, https://api.sprott.com/media/zstfbyll/sput-q4-2023.pdf, https://api.sprott.com/media/6306/sput-q4-2022.pdf, https://world-nuclear-news.org/articles/yellow-cake-announces-next-uranium-purchase, https://world-nuclear-news.org/articles/yellow-cake-to-make-additional-uranium-purchases, https://www.spglobal.com/market-intelligence/en/news-insights/articles/2021/3/yellow-cake-to-exercise-100m-uranium-purchase-agreement-with-kazatomprom-63166680, https://www.morningstar.co.uk/uk/news/AN_1675938709438446800/yellow-cake-buys-14-million-pounds-of-uranium-from-kazatomprom.aspx, https://www.miningweekly.com/article/yellow-cake-launches-125m-placing-to-fund-uranium-purchase-2025-09-25, https://www.lse.co.uk/news/yellow-cake-to-buy-more-uranium-as-supply-demand-imbalance-intensifies-va4a6gctouvch7w.html, https://www.investegate.co.uk/announcement/rns/yellow-cake--yca/results-of-placing/9426825, https://index-docs.vettafi.com/Documents/a1e2843e-6e64-4c57-9995-444e4a56b2e2/VettaFi%20Nuclear%20Renaissance%20Index%20Methodology.pdf, https://index-docs.vettafi.com/Factsheets/NUKZX%20Factsheet.pdf, https://redesign.marketvector.com/rulebooks/download/mv_equity_guide.pdf
- Failed or not read: the SPUT annual information form (approval prompt, skipped), MVNLR.q.pdf (client error), the lse.co.uk Yellow Cake quarterly update (client error), and Northern Miner pages past the paywall.
- Verdict: FINISHED. The leftovers overlap req-calendar-history (priority 3), which asks for past URA/URNM/NLR rebalance days and Sprott buying days anyway:
  1. confirm NLR from section 4.81 of the MarketVector guide;
  2. date the three undated 2025-26 Sprott buys, using the trust's Prior Sales table or dated reprints.
- Next run: req-yahoo-gaps (the last open priority-5 request: short interest and SEDI).

## 2026-11-30 05:30 ET: req-yahoo-gaps (request, priority 5): official free sources for what still comes from Yahoo. FINISHED

- Picked it because it was the last open priority-5 request and nobody had worked it. The 04:32 run named it next.
- Scope: after Faudel's Nov 29 23:45 update, items 2-5 (Asia indexes, oil/gas, 10-year, dollar) use Alpaca ETF stand-ins. Item 6 (earnings dates) is already off Yahoo in earnings_dates.py: Benzinga date announcements plus a 52-week estimate. So this run worked (1) short interest and (7) Canadian insiders. 4 new sources.json entries.
- **(1) Short interest: solved, free.** Use FINRA's Query API dataset otcMarket/consolidatedShortInterest. The catalog says it covers "exchange-listed and OTC equity securities". The data is "available via the dataset by 4:40 PM ET on the publication date". Fields: symbolCode, settlementDate, currentShortPositionQuantity, previousShortPositionQuantity, changePercent, averageDailyVolumeQuantity, daysToCoverQuantity, revisionFlag.
  - Access: the bot already pulled it with no key in round 73 (history from 2017-12-29). FINRA's docs say a credential is required, so if it ever refuses, a free Individual "Public" credential ($0/month) is the fix.
  - Terms: the otcMarket terms allow non-commercial personal use and free redistribution with FINRA named as the source. Scraping is banned, but the API is the permitted channel. Poll once per publication day.
  - FINRA has no float, so "% short" should be % of shares outstanding from SEC filings.
  - Short interest is already a rejected signal (round 73), so this is for context only.
- **(7) Canadian insiders: no free route that allows automation. A paid official one exists, and EDGAR catches part of it.**
  - New rule this year: since **Mar 18 2026**, insiders (directors and officers) of foreign private issuers must file Forms 3/4/5 with the SEC (HFIA Act; SEC fact sheet 34-104903). But an **SEC order of Mar 5 2026 (34-104931)** exempts those who report on a "substantially similar" home system: Canada via SEDI, plus the EEA, UK, Switzerland, Korea and Chile. So Cameco, NexGen and Denison insiders stay on SEDI. StockTitan's lists show no Form 3/4/5 for CCJ (Mar-May 2026) or DNN (Feb-Mar 2026).
  - **Partial free catch on EDGAR: Form 144.** Cameco officer Ronald Liam Mooney filed a Form 144 on 2026-03-24 19:48 ET: 2,000 shares, US$216,080, NYSE via Solium. Proposal for insiders.py on the VM: add CCJ/NXE/DNN to the filing-list pass and keep forms 144/3/4/5. This only shows planned US-market sales of affiliate stock, never buys or TSX trades.
  - **Full record: CSA Data Distribution Services.** Daily SEDI files by SFTP, with insider transaction reports, holdings and issuer-insider links. Price on request (data-distribution-services@csa-acvm.ca). Marked paid (needs Faudel's OK).
  - **The public sedi.ca is not usable by a bot.** Its public-filings and terms pages redirect automated readers to a ShieldSquare bot check, so the terms couldn't be read. SEDAR+'s terms (same CSA) ban robots and building a database. Manual lookups only.
  - Third-party paid fallback: InsiderScreener (SEDI since Jan 2023). Web plans run US$129-469/yr; the API costs US$49-499/month, "internal use only". Its terms weren't readable, and its API page doesn't say Canada is included.
- Sources: https://developer.finra.org/catalog, https://developer.finra.org/docs#query_api-equity-consolidated_short_interest, https://developer.finra.org/fees/public, https://developer.finra.org/specific-terms-equity-data, https://developer.finra.org/finra-api-terms-service, https://api.finra.org/metadata/group/otcmarket/name/consolidatedShortInterestMock, https://www.sec.gov/files/34-104903-fact-sheet.pdf, https://www.venable.com/insights/publications/2026/03/sec-grants-conditional-section-16a-relief, https://www.jdsupra.com/legalnews/sec-exempts-d-os-of-canadian-issuers-1130996/, https://www.dwpv.com/insights/2026/insider-reporting-in-the-us, https://www.cozen.com/news-resources/publications/2026/u-s-insider-reporting-rules-expand-to-foreign-private-issuers-what-canadian-companies-and-directors-need-to-know, https://www.stocktitan.net/sec-filings/CCJ/144-cameco-corp-sec-filing-48ac3f7c5776.html, https://www.stocktitan.net/sec-filings/CCJ/page-2.html, https://www.stocktitan.net/sec-filings/DNN/page-2.html, https://www.securities-administrators.ca/?p=33446, https://www.securities-administrators.ca/?p=2406, https://systems.securities-administrators.ca/?p=4978, https://www.sedi.ca/sedi/new_help/english/public/PDF_en/FAQs_Factsheet_-SEDI_(FINAL).pdf, https://www.insiderscreener.com/en/canada/, https://www.insiderscreener.com/en/pricing, https://www.insiderscreener.com/en/api-pricing, https://cds.ca/solutions/data-products
- Failed or not read:
  - The FINRA static files page and FINRA's API PDF: the fetch was refused, so I skipped them.
  - sedi.ca's public-filings and terms pages: they redirect to the bot check.
  - InsiderScreener's terms page: an approval timeout.
  - The Harvard corpgov summary: rate limited.
- VERDICT: request finished.
  - Short interest: free and allowed, ready to plug in.
  - Canadian insiders: no free automated route. The options are (a) a Form 144/Form 4 catch on EDGAR, free and partial (a VM code change), (b) a price quote from CSA DDS (Faudel's email), or (c) InsiderScreener as a paid fallback.
  - This also settles insiders.py's "pending the Hunter's check of its terms" note: scripted reading of sedi.ca is out.
- Still open, not part of this request: the per-person eligibility under the SEC order wasn't checked insider by insider. Next priority-5 work: none open. Next run: req-legal-sources (priority 4; SEDI is now covered, so the House/Senate disclosures, the LDA API key question, USAspending and transcripts remain), or the priority-4 unanswered moves (VST +10.6% Nov 6, CCJ -7.9% Oct 30), whichever is older.

## 2026-11-30 06:26 ET: req-legal-sources (request, priority 4): which player-data sources allow automated reading. Run 1, part-done

- Picked it because no priority-5 work is open and, at priority 4, a request goes before the two unanswered moves (VST Nov 6, CCJ Oct 30). The 05:30 run named it next. SEDI was already settled by req-yahoo-gaps (scripted reading of sedi.ca is out; CSA DDS is the paid official feed), so this run covered the House, the Senate, lobbying, USAspending and the first transcripts. 6 new sources.json entries.
- **House members' trades: allowed for our own research, free bulk files.** The Clerk offers one ZIP per year (2008-2026) at public_disc/financial-pdfs/{YEAR}FD.zip, and each PTR is a PDF at public_disc/ptr-pdfs/{YEAR}/{DocID}.pdf. I checked 2 PTRs (2020, 2025): both are text PDFs with columns Owner, Asset ('Apple Inc. (AAPL) [ST]'), Type P/S, Date, Notification Date, Amount range. The ZIP's index file (expected XML/TXT with DocID and filing type) couldn't be opened here, so the VM should check it.
  - Legal limit (5 U.S.C. 13107(c)): no use for an unlawful, commercial (except news media), credit-rating or fundraising purpose; up to a $10,000 civil penalty. A personal paper bot isn't on that list, but "commercial" isn't defined. So: never republish or sell it, and ask Faudel before it feeds money run for anyone else.
  - The House Terms of Service PDF couldn't be read (approval timeout).
- **Senate trades: no automated route.** eFD has no API and no bulk file. Every search needs the reader to accept "I understand the prohibitions on obtaining and use of financial disclosure reports". A bot ticking that would accept it in Faudel's name, so it's marked "needs Faudel's OK" (terms_ok false). For now: manual lookups or news coverage.
- **Lobbying (LDA): free, no key needed, allowed.** The API has **moved to lda.gov** (lda.senate.gov says it is gone after 06/30/2026 on one page and 07/31/2026 on another). The VM's data request in research/influence/log.md still uses lda.senate.gov/api/v1/filings/, so it should switch to https://lda.gov/api/v1/filings/.
  - Limits: 15 requests a minute without a key, 120 with one. Registration shows no fee but isn't needed for a daily poll, so I propose no sign-up.
  - Terms (Aug 2019): no ban on automated use; cite the date retrieved; don't alter content.
  - Filter names come from the CRAN 'lobby' package source (the redoc page needs JavaScript): client_name, registrant_name, filing_year, filing_period, filing_type, filing_dt_posted_after/before, filing_specific_lobbying_issues, ordering, page_size. Verify with one call on the VM.
  - The result has dt_posted (the exact public moment), income/expenses, issue codes (ENG = Energy/Nuclear) and bill text.
- **USAspending: free, no key, no stated limits or terms.** Endpoints: POST /api/v2/search/spending_by_award/, /api/v2/autocomplete/recipient/, GET /api/v2/awards/<id>/, plus bulk /api/v2/download/awards/.
  - 'recipient_search_text' and 'time_period' weren't on the pages read, so test them on the VM.
  - There is no explicit licence anywhere (data.gov: Access Level public, no License field). It's federal data published for the public.
  - It's slow, confirming data (DoD contracts lag 90 days), never first news.
- **Transcripts, started (2 of 13 done):**
  - **CCJ:** Cameco posts full transcripts as PDFs on cameco.com (Q4 2025 call Feb 13 2026; archive to 2019).
  - **BWXT:** BWXT posts FactSet CallStreet corrected transcripts as static files on investors.bwxt.com (Q3 2025, Q4 2025). They carry FactSet's copyright, so internal reading only.
  - For both, the bot must take the link from the IR page after each call, since BWXT's addresses are random IDs.
  - Not a transcript: the CEG and TLN IR "node/…/pdf" files that searches surfaced are press releases (CEG Q4 2025 results, TLN Q3 2025 results).
- Sources: https://disclosures-clerk.house.gov/FinancialDisclosure/ViewReport, https://disclosures-clerk.house.gov/FinancialDisclosure/ViewSearch, https://disclosures-clerk.house.gov/public_disc/ptr-pdfs/2025/20032080.pdf, https://disclosures-clerk.house.gov/public_disc/ptr-pdfs/2020/20017924.pdf, https://www.law.cornell.edu/uscode/text/5/13107, https://efdsearch.senate.gov/search/, https://lda.gov/api/, https://lda.gov/api/tos/, https://lda.gov/api/register/, https://lda.senate.gov/api, https://lda.gov/api/v1/filings/?format=api, https://rdrr.io/cran/lobby/src/R/list_filings.R, https://api.usaspending.gov/docs/endpoints, https://api.usaspending.gov/docs/intro-tutorial, https://catalog.data.gov/dataset/usaspending-gov-federal-award-subaward-and-account-data, https://www.cameco.com/sites/default/files/documents/CCO-transcript-2025-Q4-call.pdf, https://investors.bwxt.com/static-files/606dbf1b-7837-481f-96df-0e8bb5af25f5, https://investors.constellationenergy.com/node/9816/pdf, https://ir.talenenergy.com/node/8946/pdf
- Failed or not read:
  - The House Terms_of_Service.pdf: an approval timeout, skipped.
  - The lda.gov redoc page: needs JavaScript.
  - The yearly House ZIP: not openable here.
- VERDICT so far:
  - House and LDA: yes, plug in (free, allowed).
  - USAspending: yes (free, allowed, slow).
  - Senate eFD: no automated route without Faudel's OK.
  - SEDI: no (settled earlier).
- STILL OPEN for the next run (pick this up, it is part-done):
  - Transcripts for the other 11: NXE, UEC, DNN, UUUU, LEU, CEG, VST, TLN, OKLO, SMR, NNE. Check each IR site's events/results page for a posted transcript.
  - The terms of free third-party transcript sites (fool.com and others that searches surface), and whether any allow automated reading.
  - The cameco.com and investors.bwxt.com terms.
  - Then close the request.

## 2026-11-30 07:27 ET: req-legal-sources (request, priority 4): which player-data sources allow automated reading. Run 2, FINISHED

- I picked it because the 06:26 run left it part-done and named it next. No priority-5 work is open. At priority 4, a request goes before the two unanswered moves.
- **Transcripts, all 13 names now covered.** Only 4 companies post call transcripts on their own sites:
  - **CCJ:** Cameco posts its own PDFs.
  - **BWXT:** posts FactSet CallStreet PDFs.
  - **UUUU (new):** Energy Fuels posts Cision-prepared "FINAL TRANSCRIPT" PDFs on filecache.investorroom.com (FY2025 call Feb 27 2026; Q1 2026 call May 7 2026, 11:00 ET).
  - **SMR (new):** NuScale posts S&P Global Market Intelligence PDFs on nuscalepower.com (2024 and 2026 files; Q2 2026 call Aug 5 2026). Each carries S&P's copyright and a no-reproduce, no-distribute notice.
  - **DNN:** only one-off special-call transcripts (the 2018 Wheeler River PFS call). Its quarterly calls are webcast-only.
  - **NXE, UEC, LEU, CEG, VST, TLN, OKLO, NNE:** none post transcripts, only webcast replays. The CEG "static-files" PDF that looked like a transcript is the Feb 24 2026 8-K press release.
- **Terms:**
  - **cameco.com:** content is for "personal, non-commercial use only", and copying, redistribution or publication needs Cameco's written consent. There is no clause on bots or AI. So the bot may read it for its own analysis but must never republish it. CCJ is now terms_ok true (internal only).
  - **BWXT:** no terms page found, only the privacy notice. FactSet's copyright is the limit.
  - **NuScale:** the S&P notice is the limit. Keep quotes and summaries in the repo, not the full text.
  - **Energy Fuels:** its legal page was found, but the fetch was refused, so it's still unread. Treat it as internal reading only.
- **Third-party transcript sites: no.**
  - stockanalysis.com (terms updated Sept 18 2026) bans "bots, scripts, scrapers, browser automations or any other automated or programmatic methods". The only exception is for crawlers that follow robots.txt. It also bans republishing in full and bans using its data "to train AI or machine learning models".
  - fool.com: the index page has no clauses, and the operative "Fool Rules" page timed out on approval, so it's treated as unknown, which means no.
  - Seeking Alpha and GuruFocus are paywalled, and getting around a paywall is off-limits.
  - So the only clean way to get full text for all 13 is a paid licensed feed (needs Faudel's OK; I didn't check prices).
- I wrote 5 new sources.json entries (UUUU, SMR, DNN, the 8 with no transcripts, and third-party sites) and updated the CCJ and BWXT entries.
- Sources: https://filecache.investorroom.com/mr5ircnw_energyfuels/1458/Energy-Fuels-Inc.-Q1-2026-Conference-Call%20May-7-2026.pdf, https://www.nuscalepower.com/hubfs/Website/Investors/2026/SMR-2Q26-Transcript.pdf?hsLang=en, https://nuscalepower.com/-/media/nuscale/pdf/investors/2024/smr-3q24-transcripts.pdf, https://www.denisonmines.com/site/assets/files/5657/2018-09-23_wheeler_river_pfs_conference_call_final.pdf, https://investors.constellationenergy.com/static-files/1072eff8-8b24-4063-9f5d-f0f354cf559e, https://ir.talenenergy.com/events/event-details/talen-energy-corporation-q2-2026-earnings-call, https://www.cameco.com/terms-of-use, https://stockanalysis.com/terms-of-use, https://www.fool.com/legal/terms-and-conditions
- Not read:
  - https://www.fool.com/legal/terms-and-conditions/fool-rules/ (approval timeout).
  - https://energyfuels.com/legal/ and energyfuels.com/llms.txt (fetch refused).
- VERDICT for the whole request:
  - House PTRs, LDA (lda.gov) and USAspending: plug in (free, allowed).
  - Senate eFD: needs Faudel's OK (statutory click-through).
  - SEDI: no (CSA DDS is the paid route).
  - Transcripts: read the 4 company-posted ones (CCJ, BWXT, UUUU, SMR) for internal use only. The other 9 have no free, allowed route, so use press releases, 8-K/6-K slides and news write-ups of the calls.
- Still open, not blocking: read the Energy Fuels legal page on the VM; have the VM check the House ZIP index file. Request req-legal-sources is closed.
- Next run: the two priority-4 unanswered moves (CCJ -7.9% Oct 30 is older, then VST +10.6% Nov 6), or the priority-4 requests req-reddit-test and req-truth-social-official. Requests come first at equal priority, so next is req-truth-social-official or req-reddit-test (both untouched; truth-social was added later, so reddit-test first).

## 2026-11-30 08:20 ET: req-reddit-test (request, priority 4): is Reddit (and 4chan) ever first? FINISHED

- Picked it because no priority-5 work is open. At priority 4 a request goes before the two unanswered moves, and the 07:27 run named reddit-test next (truth-social was added later). Nobody had worked it.
- **Moves checked:** all 27 single-stock moves of 8% or more in our names, Oct 2 - Nov 27 (memory/price_events.json), plus the CCJ -7.9% Oct 30 radar spot. For each, I compared crowd chatter with our first record (memory/events.json, answers.json).
- **Reddit threads: none visible.** Four targeted searches, including `site:reddit.com`, returned zero reddit.com addresses. Reddit post times can't be seen within the rules (search results only).
- **ApeWisdom: no history.** The API gives the current 24h plus a 24h-ago figure. It has filters for all-stocks, wallstreetbets, 4chan and others, updated about hourly. The bot's own log (data/social, from intel.py) starts Nov 29. There, CCJ, DNN and UUUU show 1 mention per 24h, UEC 1 (18 of 19 snapshots), SMR 1 once, and the rest aren't in the top 500. NVDA has 815 (AltIndex, Nov 30). Noise level.
- **Relayed Reddit readings all came after or alongside the move:**
  - Stocktwits on the Oct 6 CEG/VST/TLN Google-deal jump (14:31 ET, after);
  - 24/7 Wall St on CCJ -6% Nov 6 2025 (a reaction);
  - Tiger on UUUU Oct 15 2025 ("coincides");
  - 24/7 Wall St on the OKLO WSB post Feb 19-20 2026 (no move tied to it);
  - Fortune on the Sept 2021 uranium meme run, which followed Sprott's buying.
- **Where a cause is known, it was a filing, a company release or the election** (UUUU 424B5 Oct 13; the Nov 4 midterm calls; the UUUU loan and White Mesa news Nov 20-24).
- Wrote research/hunt/reddit_test.md (table and VERDICT) and 1 sources.json entry: widen the free ApeWisdom pull to all pages and the all-stocks, wallstreetbets and 4chan filters. Log hourly with explicit zeros, and check whether the constant "1" is stale.
- Sources: https://stocktwits.com/news-articles/markets/equity/ceg-vst-tln-jump-google-s-power-deal-sparks-a-nuclear-rally/cZDtQh2RBlL, https://finance.yahoo.com/news/cameco-stock-ccj-falls-6-180914515.html, https://www-web.itiger.com/news/1104185943, https://www.aol.com/articles/oklo-down-24-reddit-betting-183255625.html, https://fortune.com/2021/09/14/uranium-miners-reddit-wallstreetbets-meme-stock-treatment/, https://www.insidermonkey.com/blog/energy-fuels-jumps-14-7-as-winter-energy-demand-heats-up-1669639/?amp=1, https://oanor.com/api/apewisdom-api/llms.txt, https://nexusfi.com/d/data-providers/ape-wisdom/, https://altindex.com/toplist/reddit-mentions
- Not read: ApeWisdom's own site and terms (no search result surfaced them; addresses are never typed by hand).
- VERDICT: no. Reddit and 4chan were never shown first on our stocks in the window. Don't pay for anything, and no Reddit API key is needed. I can't fully rule it out without history, so re-test around 2027-01-25 on the bot's own hourly ApeWisdom log.
- Still open, not blocking: the VM change in sources.json (for: req-reddit-test). Next run: req-truth-social-official (priority 4 request, untouched), then the priority-4 unanswered moves (CCJ -7.9% Oct 30 is older, then VST +10.6% Nov 6).

## 2026-11-30 09:22 ET: req-truth-social-official (request, priority 4): an official, allowed route to the President's Truth Social posts. FINISHED (VM checks left)

- Picked it because no priority-5 work is open, a request goes before the two priority-4 unanswered moves, and the 08:20 run named it next. Nobody had worked it.
- **(1) Truth Social's own feed or API.**
  - There is no free public API or developer portal.
  - The only official machine feed is Trump Media's **"Truth API"**. It was announced on Jul 16 2026 and launched on Aug 1 2026. It is a licensed real-time feed for trading firms, sold by email (licensing@tmediatech.com).
  - Price: "$100,000" (Washington Examiner), or $60-100k a month (the interim CEO to the FT, as relayed by a vendor blog). More than 10 firms signed up. There is no free, cheap or delayed tier.
  - The claimed head start is "50 milliseconds" (relayed, unverified). The President's own account is implied ("highest-ranking accounts") but not stated in what I read.
  - It is legal but absurd for a $1k paper account, so it is listed as paid only.
  - Truth Social's Terms of Service text is still unread. The help-center page that mentions it came back without links, and the Wikipedia route timed out on approval.
  - Third-party "Truth Social scrapers" (Apify actors, ScrapeCreators, rss.app and others) scrape, and one says it bypasses detection, so they are off-limits.
- **(2) White House republication.**
  - whitehouse.gov/releases/ sometimes posts "ICYMI: Statement from President Donald J. Trump". Each one is an image plus a link, not text, and only for selected posts.
  - Measured once: post 117055247374455490 (Aug 7, 16:48:48 UTC) appeared on whitehouse.gov at 18:04:10 UTC, **75 minutes later**.
  - No feed link was visible on the page. It is official and public domain, but slow and sparse. Its use is to confirm the exact post id and time, not to be early.
- **(3) Fastest relays** (post time = id >> 16):
  - **Newsquawk free headline pages:** a steady **20-21 minutes** after the post in 3 of 3 cases. Oct 21 data-centres post 05:37:08 -> 05:58 UTC; Mar 23 04:10 (+21.5); Aug 28 12:47 (+20.4). That looks like a deliberate delay for non-subscribers. Each page links the post id.
    - **Correction to x_test.md case 7:** the public page is stamped 05:58 UTC, not "05:38".
    - Newsquawk's terms page came back with no clauses, so automated reading is not proposed.
  - **The Oct 21 post (01:37 ET) by outlet:** Newsquawk 05:58 UTC; Stocktwits 06:46 ET (10:46 UTC, +5h09, before the open); InvestmentNews 11:25 UTC; Daily Beast 11:46 UTC; Just the News "9:35am"; Al Jazeera ~15:09; Bisnow 19:59 UTC; Reuters (via GV Wire syndication) 17:36 UTC.
    - So for an overnight post, any pre-open news route (the bot's Google News searches surface Stocktwits) is enough.
    - An intraday post would need the ~20-minute Newsquawk-type speed or better, and no free, allowed route that fast was found.
  - **trumpstruth.org** (Defending Democracy Together's archive): has an RSS feed with date filters and exact post times.
    - Its terms, robots.txt and capture lag are unknown. The FAQ and feed fetches timed out on approval, and the item page shows a later re-capture date.
    - It is a candidate only if the VM confirms robots.txt allows our agent and the lag is under ~10 minutes.
  - **Other relay feeds:**
    - investingLive has an RSS feed (investinglive.com/rss/), but its terms are unread.
    - The fxstreet.com/rss feed came back stale (last build Nov 19) and its terms page failed.
    - Neither is proposed yet.
- I wrote 4 new sources.json entries (for: req-truth-social-official): Truth API (paid, needs Faudel's OK, not recommended), whitehouse.gov ICYMI releases (proposed, low value), Newsquawk pages (terms unknown), and trumpstruth.org RSS (proposed, pending a robots/terms/latency test on the VM).
  - The older UCSB/APP entry stays in the file for history only: the request says the bot won't read it (its robots.txt blocks AI crawlers).
- My own slip: one fetch asked for a feed address with "?limit=5" added by me. It timed out on approval and nothing was read. Future runs should fetch only addresses exactly as shown.
- Sources: https://www.cbsnews.com/news/truth-api-trump-media/, https://www.washingtonexaminer.com/news/business/4682459/truth-social-early-access-trump-post-high-price-trump-media-second-quarter-assets/, https://getanyapi.com/blog/truth-social-api, https://investinglive.com/stocks/trump-to-sell-faster-access-to-his-truth-social-posts, https://scrapecreators.com/blog/truth-social-api-trump, https://www.whitehouse.gov/releases/2026/08/icymi-statement-from-president-donald-j-trump/, https://www.newsquawk.com/headlines/us-president-trump-posts-that-he-is-watching-data-centres-closely, https://www.newsquawk.com/headlines/us-president-trump-posts-peace-through-strength-to-put-it-mildly, https://www.newsquawk.com/headlines/us-president-trump-posts-an-image-saying-no-more-mr-nice-guy-, https://trumpstruth.org/about, https://www.trumpstruth.org/statuses/42533, https://stocktwits.com/news-articles/markets/equity/trump-urges-data-center-companies-to-pay-communities-a-dividend-says-make-deals-and-get-them-built/cZxtzEHRBvc, https://gvwire.com/2026/10/21/trump-says-companies-should-pay-dividend-to-communities-to-make-data-centers-popular/, https://www.investmentnews.com/equities/trump-urges-data-centers-to-pay-communities-a-dividend-for-support/268679, https://www.thedailybeast.com/trump-80-unravels-in-bizarre-typo-riddled-137-am-rant, https://www.bisnow.com/news/national/data-center-community-relations/trump-data-centers-mandated-to-supply-own-electricity-should-pay-dividend-to-communities, https://justthenews.com/nation/technology/trump-urges-data-centers-pay-dividends-locals-foster-good-will, https://www.aljazeera.com/news/2026/10/21/trump-says-ai-data-centres-should-pay-dividends-in-pre-midterm-shift, https://www.fxstreet.com/rss
- Not read: Truth Social Terms of Service; trumpstruth.org FAQ, feed and robots.txt; newsquawk.com/terms clauses; fxstreet terms; investingLive terms; the Quartz Truth API story (fetch failed).
- VERDICT:
  - There is no free official real-time route. The official one costs $60-100k a month: no.
  - The White House republishes only some posts, 75+ minutes late.
  - Keep the bot's news-relay route (Google News). It is enough for overnight posts like Oct 21, which Stocktwits relayed at 06:46 ET, before the open.
  - The best free candidate for exact post times is the trumpstruth.org RSS, pending a VM check of its robots.txt, terms and lag.
- Still open, not blocking (VM, which has direct access): read trumpstruth.org robots.txt and FAQ, then measure its feed lag for a week; read the Truth Social and Newsquawk terms. Request req-truth-social-official is closed for the Hunter.
- Next run: the priority-4 unanswered moves (CCJ -7.9% Oct 30 is older, then VST +10.6% Nov 6). req-x-retest waits until Dec 14.

## 2026-11-30 10:20 ET: unanswered-ccbb32fee3 (unanswered, priority 4): CCJ -7.9% on 2026-10-30. FINISHED

- Picked it because no priority-5 work is open, no priority-4 request is open (req-x-retest waits until Dec 14), and the 09:22 run named it next (older of the two unanswered moves). Nobody had worked it.
- **Answer (high confidence): Cameco's own Q3 2026 results, on top of a risk-off day.**
  - Release: Fri Oct 30, **06:32 ET** (Business Wire), call 08:00 ET. Adjusted net loss C$2M vs C$32M profit a year earlier; adjusted EBITDA C$267M vs C$310M; gross margin 19.7% vs 27.7%; cash from operations C$3M vs C$156M. A longer Key Lake mill outage cut Q3 production to 3.5M lb (4.4M) and raised the cash cost to C$40.73/lb (C$25.20). 2026 guidance trimmed: production 19.5-20.5M lb (was 19.5-21.5M), deliveries 29.5-30.5M lb (was 29-32M), unit cost and admin costs raised. Headline net earnings (C$42.7M) looked fine only because of non-operating items.
  - Price path (repo candles15): opened -9.3%, low 73.89, closed -7.9% at 76.91 (52-week low), 3.0x October volume, recovered ~1.3 points in the last 45 minutes.
  - Group layer: after Oct 29 after-hours results from Alphabet, Amazon and Intel, the S&P fell 1.8%, Nasdaq 2.9%, chips 7.2% (Reuters). Every nuclear name gapped down at the open (SMR -7.4%, LEU -7.1%, OKLO -6.1%, UUUU -6.0%, UEC -5.5%, DNN -4.9%, NXE -3.9%). Sprott's Paul Wong wrote the same day that uranium equities were being hit by liquidity shocks and deleveraging in high-beta small caps.
  - Split on our prices: CCJ beta 0.68 to the DNN/UUUU/UEC/NXE basket (n=251 days); basket -5.8% predicts -3.9%; the remaining ~-4.0 points (z -2.7) is the Cameco results. Some of the peers' fall is likely read-across from Cameco itself, so the group share is an upper bound.
- Wrote answers.json (cause_kind news, published 2026-10-30 06:32 ET).
- Why the Radar missed it: the only trace in memory/events.json is "6-K filed: 6-K" (SEC backfill, untitled). For foreign filers (CCJ, NXE, DNN) an untitled 6-K on a results day should be read as the earnings release. memory/earnings_dates.json had no CCJ Q3 date.
- Sources: https://seekingalpha.com/pr/20707115, https://www.sec.gov/Archives/edgar/data/0001009001/000119312526439858/d106072dex993.htm, https://www.bnnbloomberg.ca/business/company-news/2026/10/30/uranium-miner-cameco-reports-43m-q3-profit-revenue-edges-up-from-year-ago/, https://www.rttnews.com/3706590/cameco-9-month-profit-falls-narrows-fy26-guidance.aspx, https://www.rttnews.com/3706729/cameco-stock-falls-10-after-lower-9-month-profit.aspx?type=alleco, https://www.tikr.com/blog/cameco-sinks-9-on-q3-adjusted-loss-as-ceo-insists-customer-requirements-do-not-disappear, https://www.trefis.com/stock/ccj/articles/621881/what-is-behind-the-move-in-cameco-stock/2026-11-01, https://trading-treff.de/trading/cameco-aktie-rote-zahlen-und-ein-gestutzter-ausblick, https://virginiabusiness.com/wall-street-lower-ai-cash-burn-tech-selloff/, https://virginiabusiness.com/nasdaq-2-trillion-wipeout-ai-spending-concerns/, https://www.engineeringnews.co.za/article/liquidity-shocks-risk-off-sentiment-heavily-impacting-uranium-equities-sprott-reports-2026-10-30
- Not checked: consensus estimate for Q3 (no free source surfaced); URA's Oct 29/30 holdings (cap-review day lead from 04:32; could only touch the closing volume, not the 06:32 gap). The kalkine.ca Energy Fuels page failed to fetch.
- Still open: unanswered-ba79c79cdc (VST +10.6% Nov 6; next run), the radar drift-test question (unanswered-3a4a5a14ff), the thin cards, and requests at priority 3 (conference calendar, claims log, calendar history, bigtech transcripts, Canada insiders). req-x-retest not before Dec 14.

## 2026-11-30 11:20 ET: unanswered-ba79c79cdc (unanswered, priority 4): VST +10.6% on 2026-11-06. FINISHED

- Picked it because no priority-5 work is open, the only priority-4 request (req-x-retest) waits until Dec 14, and the 10:20 run named it next. Nobody had worked it.
- **Answer (high confidence on the cause, rough on the split): Vistra's own Q3 2026 results, released Fri Nov 6 at 07:00 ET (PR Newswire; call 10:00 ET), as a relief rally after the Texas election sell-off.**
  - Release: record Ongoing Ops Adjusted EBITDA $2,378M vs $1,581M (+50%); EPS $3.23 vs $2.94 consensus; revenue $6.35B missed (ignored); 2026 EBITDA guidance narrowed to $7.1-7.5B, midpoint raised; first 2027 guidance $7.7-8.5B EBITDA, $4.3-5.1B FCF before growth (includes Cogentrix, closed in October, and the Meta Perry PPA); buyback raised $1.5B (~$2.5B left through 2028); ~98% of 2027 hedged; new 20-year 207 MW PPA with New Era at Odessa.
  - Price path (repo data/intraday): premarket +5.8%, open +5.9%, close +10.5%, 1.6x October volume. It came after VST -13.8% Nov 4 and -6.1% Nov 5 (52-week low the day before results), and on the day AP reported the worldwide AI sell-off halted (S&P +0.3%, Nasdaq +1.1%).
  - Split on our prices (betas Oct 2025-Oct 2026, n=273): the AI-power basket (GEV/VRT/PWR/ETN, avg +3.7%) predicts only +2.0% for VST (z 3.1 left over). NRG rose +9.6% the same day with no news of its own (its Q3 was Nov 9, 05:51 ET), so a big part is a Texas-generator snap-back shared with NRG, partly read-across from Vistra's 07:00 release (NRG +4.2% premarket). Against NRG, VST's residual is only +2.8 (z 1.4); against CEG/TLN +5.6 (z 3.5). Rough split: ~2 pts AI/market, ~5-6 pts Texas-generator rebound, ~3 pts Vistra-specific.
  - It was a partial retracement: VST was still -10.6% over Nov 4-6 (NRG -8.3%, CEG -5.1%). Earnings Whispers (Nov 9): "Texas policy risk now drives the stock". No Texas policy news dated Nov 5-6 found, and no analyst upgrade on Nov 6-7.
- Wrote answers.json (cause_kind news, published 2026-11-06 07:00 ET) and map_additions.json (VST -> NRG, +, Texas merchant-generator peers).
- **Why the Radar missed it, and the fix:** the cause was already in our own files. memory/earnings_dates.json had VST Nov 6 since Sep 29, and memory/events.json has "8-K filed: earnings" for VST on Nov 6. For the Radar: before searching the web, check earnings_dates.json and the SEC-backfill events for the same ticker and date; a scheduled results day explains the move by default, then split it against the peer basket. Also add NRG (Texas generator) as the second peer for VST next to the AI-power basket.
- Sources: https://finviz.com/news/418259/vistra-reports-third-quarter-2026-results, https://www.prnewswire.com/news-releases/vistra-reports-third-quarter-2026-results-302931798.html, https://finviz.com/news/418349/vistra-shares-rise-5-as-q3-profit-surges-despite-revenue-miss-raises-2026-outlook, https://www.tikr.com/blog/vistra-soars-8-on-50-ebitda-jump-and-first-2027-outlook-more-of-these-opportunities, https://www.xtb.com/en/market-analysis/vistra-shares-surge-nearly-10-after-earnings-driven-by-strong-ai-power-demand, https://www.zacks.com/stock/news/3027394/vst-q3-earnings-beat-on-strong-power-pricing-revenues-rise-yy, https://www.earningswhispers.com/article/VST/r2259, https://spectrumnews1.com/wi/green-bay/business/2026/11/06/the-worldwide-sell-off-for-ai-stocks-halts, https://finviz.com/news/418862/nrg-energy-reports-third-quarter-2026-results-reaffirms-2026-financial-guidance-and-initiates-2027-guidance, https://www.trefis.com/stock/nrg/articles/624089/what-sent-nrg-energy-stock-higher/2026-11-10
- Not checked: Trefis VST Nov 7 page, kalkine and finviz 418966 (fetch failed), energynews.pro call write-up (bot-check page), options open interest and ETF flows for Nov 6, 2027 EBITDA consensus.
- Dating trap for later runs: Utility Dive's "Vistra supports Texas data center pause" (827434) and "NRG nears 1.2 GW hyperscaler deal" (827212) are Aug 2026 Q2-call stories, not Nov; Abbott's interconnection pause dates from Aug 3 2026.
- Still open: unanswered-3a4a5a14ff (radar drift test: earnings-beat-plus-guidance days in CEG/VST/TLN; this run adds two data points, VST Nov 6 r1 +7.3 and NRG's Nov 9), the thin cards, and priority-3 requests (conference calendar, claims log, calendar history, bigtech transcripts, Canada insiders). req-x-retest not before Dec 14. Next run: unanswered-3a4a5a14ff, or req-conference-calendar if requests are preferred at priority 3.

## 2026-11-30 12:10 ET: req-calendar-history (request, priority 3): past dates for the calendar cards. Run 1, part-done

- Picked it because no priority-5 or -4 work is open (req-x-retest waits until Dec 14). Among the priority-3 requests it has the widest reach: it also feeds four queue items with 0 dated days (thin_card-766464331d agency_day, thin_card-d114cdd533 political_day, thin_card-d35afdcdc5 sprott_purchase, and the index_rebalance card). Nobody had worked it.
- **Wrote 47 calendar.json entries ("for": "req-calendar-history"), 45 confirmed.** Checked with mechanics.hunter_dates(): agency_day 0 -> 10, political_day 0 -> 22, index_rebalance 39 -> 50, sprott_purchase 8 (unchanged).
  - **PJM capacity auction (BRA) result days, 10 confirmed:** 2016-05-24 (2019/20), 2017-05-23 (2020/21, 17:37 ET), 2018-05-23 (2021/22), 2021-06-02 (2022/23), 2022-06-21 (2023/24), 2023-02-27 (2024/25), 2024-07-30 (2025/26, after the close; CEG/VST/TLN reacted Jul 31), 2025-07-22 (2026/27), 2025-12-17 (2027/28), 2026-07-14 (2028/29). Sources: PJM's BRA reports ("the results were posted on ..."), PJM releases and Inside Lines.
  - **Upcoming PJM, unconfirmed:** 2029/30 BRA results **2026-12-22** (window Dec 9-15). The exact days come only from ESAI Power's calendar. PJM itself says only "December of 2026". The 2030/31 BRA window opens 2027-05-12 (ESAI), and that date may move (see below).
  - **Russell reconstitution, 13 confirmed:** fourth Friday of June 2016-2026 (2020, 2023, 2024 and 2026 stated outright by FTSE Russell; the other years computed from the rule, and both wordings of the rule give the same days). Plus **the first December reconstitution: Fri 2026-12-11 after the close**: rank day Oct 30, lock-down began today (Nov 30), new indexes from the Dec 14 open. June 2027 = 2027-06-25 from the rule (check FTSE Russell's schedule around March 1).
  - **Political days, 22 confirmed:**
    - US general election days 2016-2026 (2 U.S.C. 7).
    - Inaugurations: 2017-01-20, 2021-01-20, 2025-01-20 (a market holiday, so the card uses Jan 21).
    - Texas regular session starts: 85th-89th (Senate journals, TPR, State Law Library) and the **90th on 2027-01-12** (Texas Legislative Council). Also the 89th 2nd called session, 2025-08-15.
    - Pennsylvania new two-year sessions: 2017-01-03, 2019-01-01, 2021-01-05, 2023-01-03, 2025-01-07 and **2027-01-05** (Pa. Const. Art. II §4, House journals). I left out PA's even-year January sessions on purpose: they mean little and sit on top of the new-year effect.
  - Wording note for later runs: mechanics.py maps an entry to a card by the first regex that matches "what", and agency_day is checked before political_day. So a political entry must not name FERC, PJM, ERCOT, PUCT, NRC or DOE. My first draft did, and I fixed it before committing.
- **Found on the way (CEG, VST, TLN):** Exelon filed FERC complaint **EL27-11** on Nov 3 2026 (https://www.pjm.com/-/media/DotCom/documents/ferc/filings/2026/20261103-el27-11-000.pdf).
  - It asks FERC to scrap PJM's three-year-forward capacity auction and replace it with a "prompt" auction two months before each delivery year, starting 2030/31.
  - It asks for Fast Track and an order by Jan 31, 2027, and it leaves the December 2029/30 auction alone.
  - Only the first part of the filing was read word for word. I didn't add a calendar entry, because FERC has set no date. It's a lead for the Decision-Makers researcher.
- Sources: https://www.pjm.com/markets-and-operations/rpm, https://www.prnewswire.com/news-releases/pjm-capacity-auction-continues-to-attract-new-resources-at-competitive-prices-300274352.html, https://prnewswire.com/news-releases/pjm-capacity-auction-sees-strong-response-from-market-participants-to-strict-performance-standards-300462809.html, https://www.pjm.com/-/media/DotCom/markets-ops/rpm/rpm-auction-info/2021-2022/2021-2022-base-residual-auction-report.ashx, https://www.pjm.com/-/media/DotCom/markets-ops/rpm/rpm-auction-info/2022-2023/2022-2023-base-residual-auction-report.ashx, https://www.pjm.com/-/media/DotCom/markets-ops/rpm/rpm-auction-info/2023-2024/2023-2024-base-residual-auction-report.ashx, https://insidelines.pjm.com/pjm-capacity-auction-procures-adequate-resources/, https://www.pjm.com/-/media/DotCom/markets-ops/rpm/rpm-auction-info/2025-2026/2025-2026-base-residual-auction-report.ashx, https://www.pjm.com/-/media/DotCom/markets-ops/rpm/rpm-auction-info/2026-2027/2026-2027-bra-report.pdf, https://www.pjm.com/-/media/DotCom/about-pjm/newsroom/2025-releases/20251217-pjm-auction-procures-134479-mw-of-generation-resources.pdf, https://insidelines.pjm.com/pjm-capacity-auction-procures-138318-mw-of-generation-resources-as-work-continues-to-address-growing-electricity-demand/, https://www.pjm.com/-/media/DotCom/markets-ops/rpm/rpm-auction-info/2029-2030/2029-2030-planning-period-parameters-for-base-residual-auction-report.pdf, https://www.esaipower.com/capacity-market-auction-calendar/pjm-capacity-auction-calendar/, https://www.lseg.com/en/media-centre/press-releases/ftse-russell/2026/ftse-russell-announces-december-2026-russell-us-indexes-reconstitution-schedule, https://lseg.com/en/media-centre/press-releases/ftse-russell/2026/russell-reconstitution-2026-schedule, https://www.lseg.com/content/dam/ftse-russell/en_us/documents/ground-rules/russell-us-equity-indexes-history-of-ground-rule-updates.pdf, https://www.lseg.com/content/dam/ftse-russell/en_us/documents/policy-documents/ftse-faq-document-russell-us-equity-2024.pdf, https://lseg.com/content/dam/lseg/en_us/documents/media-centre/press-releases/2023/2023_russell_recon_schedule_announcement_-_3_1_23_final_4.pdf, https://www.lseg.com/content/dam/ftse-russell/en_us/documents/announcement/russell-us-indexes-move-to-semi-annual-reconstitution.pdf, https://www.govinfo.gov/content/pkg/USCODE-2023-title2/html/USCODE-2023-title2-chap1-sec7.htm, https://www.law.cornell.edu/constitution/constitution.amendmentxx.html, https://tlc.texas.gov/docs/legref/Dates-of-Interest.pdf, https://sll.texas.gov/spotlight/2025/01/89th-regular-legislative-session-kicks-off, https://www.sll.texas.gov/spotlight/2023/01/88th-regular-legislative-session-begins, https://journals.senate.texas.gov/sjrnl/85r/pdf/85RSJ01-10-F.PDF, https://journals.senate.texas.gov/SJRNL/86R/HTML/86RSJ01-08-F.HTM, https://www.tpr.org/government-politics/2021-01-12/its-opening-day-of-the-2021-texas-legislative-session, https://50constitutions.org/pa/constitution/article-ii-the-legislature/section-4-sessions, https://legis.state.pa.us/WU01/LI/HJ/2021/0/20210105.pdf, https://www.pachamber.org/media/19443/state_lawmakers_head_to_capitol_for_swearing_in_day_start_of_2025_26_legislative_session/, https://www.pjm.com/-/media/DotCom/documents/ferc/filings/2026/20261103-el27-11-000.pdf
- Not read: the Texas Government Code 301.001 page returned only the site's shell. The 2017, 2019 and 2023 Senate/House journal pages were cited from their search-result file names (which carry the date), not opened. The PJM RPM page's BRA schedule table has unlabeled columns, so it couldn't settle the 2029/30 dates.
- Still open for run 2 (next run):
  1. FERC open meetings since 2016 (third Thursday each month; FERC's yearly schedule notices) and the 2027 schedule.
  2. Confirm the 2029/30 BRA dates from PJM itself.
  3. Confirm NLR's rule (MarketVector guide, section 4.81) and the URNM rebalance history.
  4. Date the three undated 2025-26 Sprott buys.
  5. Optional: Texas primaries, and the Texas 89th 1st called session (summer 2025).
  The other priority-3 requests (conference calendar, claims log, bigtech transcripts, Canada insiders) come after this one.

## 2026-11-30 13:16 ET: req-calendar-history (request, priority 3): past dates for the calendar cards. Run 2, part-done

- Picked it because no priority-5 or -4 work is open (req-x-retest waits until Dec 14) and the 12:10 run left it part-done for this run.
- **Wrote 133 calendar.json entries ("for": "req-calendar-history"), 120 confirmed.** Checked with mechanics.hunter_dates(): agency_day 10 -> 128, political_day 22 -> 23, sprott_purchase 8 -> 9, index_rebalance 50 (unchanged).
  - **FERC monthly open meetings 2016-2027, 125 entries (117 confirmed).**
    - From FERC's own yearly schedule releases: 2016 (released Sep 28 2015), 2018 (Sep 12 2017), 2019 (Sep 14 2018), 2021, 2022, 2023 (Jan-Nov), 2025 and **2027**.
    - 2027 schedule: Jan 21, Feb 18, Mar 18, Apr 15, May 20, Jun 17, Jul 15, Sep 16, Oct 21, Nov 18, Dec 16 (no August meeting).
    - The 2020, 2024 and 2026 schedule pages lost their date tables when read, so those years come one meeting at a time from FERC transcript, event and agenda pages, plus the Federal Register notice for Dec 19 2024. The agenda-file and transcript entries are confirmed from their FERC page titles; the notes say which pages were not opened.
    - Exceptions in the data: 2017 had no meetings Feb-Aug (FERC lost its quorum; the Feb 16 2017 meeting was cancelled), and meetings resumed Wed Sep 20 2017. 2021-01-19 was a Tuesday (Inauguration Day). 2023-12-19 was a Tuesday (moved from Dec 21). 2026-09-10 was moved from Sep 17 (FERC notice, Jan 5 2026).
    - Fourth-Thursday meetings are common: Jan 22 2026, and Apr-Jul 2024. So the "third Thursday" rule alone would misdate about 1 meeting in 5.
    - Unconfirmed, kept with confirmed false: Jan 19 and Nov 16 2017, Feb/Mar/Jul/Sep 2020, the May 13 2024 special meeting (Order 1920; seen only as an agenda file name), and **Dec 17 2026**. FERC has a "change in date for December Commission open meeting" page that would not load and whose year is unknown, so the December 2026 Sunshine notice (about Dec 10) decides it.
    - Every FERC entry names FERC only. They carry CEG, VST and TLN, because FERC's PJM and co-location orders are what move those three.
  - **Sprott: dated one of the three undated buys.** Fri **Sep 19 2025**: 450,000 lb, and 950,000 lb that week, the biggest week in about 2.5 years (The Deep Dive, Sep 24 2025 10:50 ET; the Friday detail is in mining.com's undated copy of the same story).
    - The other two stay undated. "Adds again" (400,000 lb on a Wednesday, 72.4M lb held) falls after Q3 2025, so most likely October 2025. "Milestone" (Q1 3.65M lb, 78.4M held) is already covered by the confirmed Feb 10 2026 entry.
  - **Texas primaries.** Mar 3 2026 is confirmed (Texas SOS Election Advisory 2025-17). The 2016-2024 primaries are entered from the first-Tuesday-in-March rule with confirmed false.
  - **PJM 2029/30 auction: half-confirmed from PJM itself.** PJM's "Large Load Registry and BYONC RPM Auction Planning Parameters" (https://www.pjm.com/-/media/DotCom/markets-ops/large-load/large-load-registry-and-byonc-schedule.pdf) puts **Dec 9, 2026** on the 2029/30 BRA row and **May 12, 2027** on the 2030/31 row. Both match ESAI's bidding-window open dates.
    - The table's columns didn't survive extraction, so the results day (ESAI: Dec 22) is still not stated by PJM. I left the Dec 22 entry unconfirmed.
  - **NLR (MVIS Global Uranium & Nuclear Energy).** MarketVector's review table lists it as quarterly, with the last review "Dec 2025" published Dec 12 2025 after the US close. The Sep 2024 review was announced Fri Sep 13 and implemented Fri Sep 20.
    - That fits the third-Friday entries already in the file, but MarketVector doesn't state the effective-day rule, and the MVNLR factsheet failed to load. The NLR entries stay unconfirmed; I added a note to the Dec 19 2025 entry.
- Sources: https://ferc.gov/news-events/news/ferc-announces-2027-commission-meeting-schedule, https://ferc.gov/news-events/news/ferc-announces-2016-commission-open-meeting-schedule, https://www.ferc.gov/news-events/news/ferc-announces-2018-open-meeting-schedule, https://www.ferc.gov/news-events/news/commission-announces-2019-open-meeting-schedule, https://www.ferc.gov/news-events/news/ferc-announces-2021-commission-open-meeting-schedule, https://ferc.gov/news-events/news/ferc-announces-2022-commission-open-meeting-schedule, https://ferc.gov/news-events/news/ferc-announces-2023-commission-open-meeting-schedule, https://www.ferc.gov/news-events/news/ferc-announces-2025-commission-meeting-schedule, https://ferc.gov/sites/default/files/2026-01/Notice%20of%20Change%20in%20September%202026%20Meeting%20date.pdf, https://ferc.gov/news-events/news/ferc-set-resume-open-meeting-schedule, https://ferc.gov/news-events/news/no-ferc-meeting-february, https://www.ferc.gov/news-events/news/summaries-october-2024-commission-meeting, https://www.govinfo.gov/content/pkg/FR-2024-12-17/html/2024-30057.htm, https://ferc.gov/news-events/news/sunshine-notice-november-2026-commission-meeting, https://www.ferc.gov/sites/default/files/2020-07/transcript.pdf, https://thedeepdive.ca/sprott-ramps-up-uranium-buying-to-highest-level-since-2023/, https://www.mining.com/?p=1188746, https://www.mining.com/?p=1189732, https://www.mining.com/sprott-uranium-buying-hits-milestone-but-spot-price-falls/, https://www.pjm.com/-/media/DotCom/markets-ops/large-load/large-load-registry-and-byonc-schedule.pdf, https://www.marketvector.com/data/reviews/hard-asset, https://marketvector.com/insights/index-performance/quarterly-and-semi-annual-index-review-results-for-q3-2024, https://www.sos.texas.gov/elections/laws/advisory2025-17-mar-3-2026-primary-elec-law-cal-and-may-26-2026-primary-runoff-elec-law-cal.shtml, plus the FERC transcript, event and agenda pages named in each entry's source.
- Not read (failed): the FERC 2020, 2024 and 2026 schedule tables; FERC's December date-change notice; the Sep 2026 change news page; the 2020-09 transcript page; the MVNLR factsheet; Northern Miner (paywall).
- Still open for run 3 (next run):
  1. NLR's effective-day rule (MarketVector index guide or methodology document), and the URNM rebalance history before Dec 2025.
  2. PJM's own results day for the 2029/30 BRA (check PJM's RPM auction schedule or a PJM release around Dec 9).
  3. The Dec 2026 FERC meeting day (Sunshine notice about Dec 10).
  4. Optional: confirm 2016-2024 Texas primaries from Texas SOS pages; NRC commission meetings and DOE milestones for agency_day.
  After that this request can close. The other priority-3 requests (conference calendar, claims log, bigtech transcripts, Canada insiders) are next.

## 2026-11-30 14:22 ET: req-canada-insiders (request, priority 3): an official, allowed route to Canadian insider trades (CCJ, NXE, DNN). FINISHED

- Picked it because no priority-5 or -4 work is open (req-x-retest waits until Dec 14). Among the priority-3 requests it is Faudel's direct ask ("keep looking"), and it is the last gap behind the insider card (thin_card-64d738c98b is thin for CCJ, NXE and DNN). req-calendar-history run 3 is still open; its remaining parts (the Dec FERC Sunshine notice, PJM's results day) mostly can't be found before about Dec 10.
- **Verdict: there is no free official route a bot may read. The two allowed routes cost money, and neither publishes a price.** Wrote 5 sources.json entries ("for": "req-canada-insiders"), one for each of the request's five points:
  1. **CSA DDS (official bulk SEDI).** Daily SFTP files with "insider transaction reports" and "securities holdings and changes in holdings". History only "from the launch of each current system forward". No published price and no free or research tier: price and licence come out of a scoping call. Licences include "internal organizational use". Contact: data-distribution-services@csa-acvm.ca (an email from Faudel; no sign-up). Status: paid (needs Faudel's OK).
  2. **TMX Datalinx "Canadian Insider Transaction Feed".** A pass-through file of SEDI with history from 2003. Daily file at 1:00 AM ET with the prior business day's reports, plus a weekly change log. Delivered by sFTP or the TMX Webstore. No published price ("contact a member of our team"), and no trial. The licence is a separate agreement I couldn't read. The Webstore page asked for an approval, so I skipped it. It is the only official route with the history to fill the insider card back to 2003. Status: paid (needs Faudel's OK).
  3. **The companies themselves.** None issues press releases for routine insider trades. The yearly circulars (filed on EDGAR as 6-K exhibits) give each director's shares as of the record date. Denison's 2025 circular has no prior-year or change column, so a "net buyer" can only be found by diffing two years. Too slow to trade on. Listed as optional, low value.
  4. **SEDAR+ early-warning and alternative monthly reports.** The terms rule out bots ("will not perform automated searches", no "scraping", no building "a database of any kind"). There is no RSS feed or API, and email alerts cover only financial disclosure documents. The allowed route is that early-warning filers must also issue a news release, which the bot's news search can catch: add "early warning" with the three names. Over-5% holders also file 13D/13G on EDGAR, which the bot already reads. This covers 10% holders only, and Denison says it has none.
  5. **Regulator open data.** OSC open data: none of the 20 datasets shown out of 44 holds insider data. The OSC Bulletin's weekly "Insider Reporting" chapter is copyright CDS Inc., and the OSC says it is in print and on Thomson Reuters' paid SecuritiesSource. The OSC's own answer to "where can I find insider trading reports?" points only to sedi.ca, which is manual-only and behind a bot check. Nothing found for CIRO or BCSC.
- What still works for free (already in sources.json from req-yahoo-gaps): Form 144 notices and any stray Form 4 on EDGAR for NYSE sales by Cameco, NexGen and Denison officers. That is a partial view: sales only, US brokers only.
- Recommendation: if Faudel wants full Canadian insider data, the cheapest next step is two emails asking for an internal-use price for 3 issuers (DDS at the address above, and TMX through its contact form). Ask TMX whether the 2003+ history can be bought once. Otherwise accept the gap: CCJ/NXE/DNN insider signals stay on Form 144 only.
- Sources: https://www.securities-administrators.ca/?p=33446, https://www.securities-administrators.ca/?p=114, https://tmxinfoservices.com/tmx-datalinx?lang=en, https://tmxinfoservices.com/corporate-and-reference-data/regulatory-and-disclosure-data/canadian-insider-transaction-feed, https://tmxinfoservices.com/terms-of-use, https://mondovisione.com/news/tsx-datalinx-to-offer-unique-same-day-insider-trading-information-2011124, https://www.sec.gov/Archives/edgar/data/1063259/000165495425004018/denison-circular2025agmvf.htm, https://systems.securities-administrators.ca/?p=4978, https://www.sedarplus.ca/onlinehelp/general-help/getting-started/general-public-access, https://www.osc.ca/en/open-data, https://osc.gov.on.ca/en/19854.htm, https://www.osc.ca/en/sedi, https://www.osc.ca/en/securities-law/osc-bulletin, https://www.osc.ca/sites/default/files/2023-03/20230323_oscb_4612.pdf
- Not read: the TMX Webstore (asked for an approval; skipped); the TMX feed licence; the NexGen and Cameco 2026 circulars; the body of the OSC Bulletin's insider chapter (the PDFs were cut off before it); the other 24 OSC datasets.
- Still open: nothing for this request. Next runs: req-calendar-history run 3 (best after about Dec 10, once FERC's December Sunshine notice is out), then req-conference-calendar, req-claims-log and req-bigtech-transcripts, then the priority-3 queue items.

## 2026-11-30 15:27 ET: req-conference-calendar (request, priority 3): the yearly calendar of conferences where our players speak. Run 1, part-done

- Picked it because no priority-5 or -4 work is open (req-x-retest waits until Dec 14), a request goes before the priority-3 queue items, and the 14:22 run named it next. req-calendar-history run 3 is still best after about Dec 10 (FERC's December Sunshine notice).
- **Wrote 23 calendar.json entries ("for": "req-conference-calendar"), all confirmed, each with "kind" ("conference" or "company talk"), "end_date", and where known "presenters" and "webcast".** 17 are upcoming (Nov 30 2026 to Dec 9 2027), 6 are past 2026 Cameco appearances that show which bank conferences it attends each year. Checked with mechanics.hunter_dates(): no entry maps to a card (agency_day 128, index_rebalance 50, political_day 23, sprott_purchase 9, all unchanged). Wording note for later runs: conference entries must not name FERC, PJM, NRC, ERCOT, PUCT, DOE, "Department of Energy", "election", "primary", "legislat", "rebalanc" or "Sprott ... buy", or they leak into the calendar cards; the script asserts this.
  - **The one that matters most: Centrus (LEU) Investor Day, Mon Dec 7 2026, webcast from 9:00 AM ET** at the Piketon plant. CEO Vexler and CFO Tinelli present, plus a fireside chat with former Energy Secretary Dan Brouillette and panels with construction partners and customers. Live and replay on investors.centrusenergy.com (webinar.net link in the release); slides go up before it starts. Announced Nov 24 (PRNewswire). It is LEU's biggest scheduled company date before Q4 results.
  - NuScale (SMR): UBS Global Technology and AI Conference (Nov 30-Dec 3, Scottsdale) and B. Riley Convergence (Dec 2, NYC). Both are invitation-only for the banks' clients, with no webcast.
  - Industry meetings, 2027: WNA January working groups (Jan 12-14, London; members only), POWERGEN (Jan 18-21, Salt Lake City), AME Roundup (Jan 25-28, Vancouver; from Mining News North, the AME page asked for an approval and was skipped), **NEI Nuclear Fuel Supply Forum (Jan 26, Washington; half-day, in person)**, NARUC Winter Policy Summit (Feb 7-10), EPSA Competitive Power Summit (Mar 2), **PDAC (Mar 7-10, Toronto)**, CERAWeek (Mar 8-12, Houston), **World Nuclear Fuel Cycle (Apr 20-22, Tokyo; NEI + WNA)**, ANS Annual (Jun 13-16, Lake Buena Vista), EEI 2027 (Jun 14-16, Orlando), NECX (Aug 30-Sep 2, New Orleans), **World Nuclear Symposium (Sep 8-10, London)**, World Nuclear Exhibition (Dec 7-9, Paris).
  - Cameco's 2026 pattern (all Grant Isaac): Goldman Sachs Energy, CleanTech & Utilities (Jan 7, virtual fireside), CIBC Western Institutional (Jan 22, Whistler), BMO Global Metals, Mining & Critical Minerals (Feb 23; conference Feb 22-25, Hollywood FL), Raymond James Institutional (Mar 2), Bernstein Strategic Decisions (May 29). Plus its own "Nuclear Pure Play" podcast (ep. 6 on Nov 6 2026).
- **Where talks get published:**
  - **Cameco** posts every appearance on cameco.com/invest/events-presentations/<event-slug>: audio files (e.g. /sites/default/files/audio/Cameco_GS.mp3), slide PDFs (/sites/default/files/documents/...), or webinar.net webcasts kept "for three months" (BMO page).
  - **Centrus** uses its IR site plus webinar.net.
  - **NuScale** lists its conferences on nuscalepower.com/investors/events, but they are invitation-only, with nothing to replay.
  - **WNA Symposium** recordings are for registered delegates only. NEI's fuel forum and policy forum show no public stream (the policy forum is open to media).
  - Bank conference transcripts sit on paid sites (Seeking Alpha, Quartr), so they are not usable.
- Sources: https://www.centrusenergy.com/news/centrus-energy-to-host-investor-day-on-december-7-2026/, https://www.nuscalepower.com/investors/events, https://finance.yahoo.com/energy/articles/terra-innovatum-announces-upcoming-investor-121100599.html, https://www.cameco.com/invest/events-presentations, https://www.cameco.com/invest/events-presentations/goldman-sachs-energy-cleantech-utilities-conference-virtual-fireside, https://www.cameco.com/invest/events-presentations/bmo-35th-global-metals-mining-critical-minerals-conference, https://www.cameco.com/invest/events-presentations/nuclear-pure-play-podcast-e6, https://newsroom.bmo.com/2026-02-11-BMO-Capital-Markets-to-Host-35th-Annual-Global-Metals,-Mining-Critical-Minerals-Conference,-Feb-22-Feb-25, https://world-nuclear.org/events/world-nuclear-fuel-cycle-2027, https://www.wna-symposium.org/, https://world-nuclear.org/Events, https://world-nuclear.org/events/otherconferences, https://pdac.ca/convention-2027, https://www.northernminer.com/event/pdac-2027-toronto/, https://www.miningnewsnorth.com/story/2026/09/18/news/ame-roundup-2027-minerals-for-tomorrow/9870.html, https://www.nei.org/conferences/nuclear-fuel-supply-forum, https://nei.org/conferences/nuclear-energy-policy-forum, https://www.ans.org/meetings/ac2027/, https://www.ans.org/file/18540/8/2027+meeting+calendar.pdf, https://www.utilitydive.com/news/top-electric-power-sector-and-utility-conferences-in-2027/832259/, https://www.centrusenergy.com/news/centrus-energy-to-participate-in-upcoming-investor-conferences/
- Not read: the UxC events calendar (the fetch was refused; not retried), Canaccord's events page (bot-protection challenge), the AME Roundup schedule (asked for an approval), Northern Miner's events-by-day page (client error), cna.ca's conference site (different host, not fetched). NEI's 2027 Policy Forum dates are not posted yet (2026 was May 12-13).
- Still open for run 2 (next run):
  1. Investor-relations event pages for UEC, UUUU, DNN, NXE, BWXT, CEG, VST, TLN, OKLO and NNE: which bank conferences each one attends, and where its webcasts go.
  2. The 2027 bank conference dates. Banks and companies announce these only 1-3 weeks ahead, so check in mid-December for the Goldman Sachs Energy, CleanTech & Utilities and CIBC Western conferences in January. Others to date: BMO Global Metals & Mining (late Feb), Raymond James (early Mar), Morgan Stanley Energy & Power and UBS's nuclear and energy conferences (March), Roth (March), BofA and JPMorgan energy and power (May-June), Bernstein (late May), and the EEI Financial Conference (November).
  3. Where the funds speak: Sprott (the Natural Resource Symposium in July, Ciampaglia's podcasts) and Yellow Cake's results days.
  4. CNA2027 (Canadian Nuclear Association, usually February in Ottawa).

## 2026-11-30 16:36 ET: req-conference-calendar (request, priority 3): the yearly calendar of conferences where our players speak. Run 2, part-done

- Picked it because no priority-5 or -4 work is open (req-x-retest waits until Dec 14) and the 15:27 run left it part-done for this run.
- **Wrote 14 calendar.json entries ("for": "req-conference-calendar"), all confirmed, with "kind", and where known "end_date", "presenters" and "webcast".** 1 is upcoming, 13 are past 2025-26 appearances that show each company's yearly pattern. Checked with mechanics.hunter_dates(): no entry maps to a card (agency_day 128, index_rebalance 50, political_day 23, sprott_purchase 9, all unchanged); the script asserts the card words are absent.
  - **Upcoming: 39th Annual Roth Conference, Mar 7-9 2027, Dana Point** (roth.com; invitation only). NANO Nuclear did a panel and a fireside chat there in 2026.
  - **Nuclear-only bank events found (new to the file):** the TD Cowen Nuclear Roundtable (11th edition, virtual, Oct 8 2026; NNE fireside 2:50 PM ET, replay about 30 days) and the inaugural Roth Emerging Nuclear Technology Conference (New York, Oct 1 2026). Both look yearly in early October; 2027 dates are not out. NNE also did Piper Sandler's Energy Conference (Mar 17-18 2026, Las Vegas) and Daiwa Miami (Nov 19 2026).
  - **PDAC 2026 uranium session (Mar 3 2026, 2:00-4:30 PM, Toronto):** 15-minute slots for Cameco, Denison, Energy Fuels and Uranium Energy (plus IsoEnergy, CanAlaska, Skyharbour, enCore, Premier American, Global Atomic). NexGen was not in it. PDAC doesn't say the talks are recorded. PDAC 2027 (Mar 7-10) is already in the file.
  - **UEC at Goldman Sachs Energy, CleanTech & Utilities, Jan 8-9 2025:** Adnani fireside 2:20 PM ET, announced Dec 19 2024 08:00 ET (3 weeks ahead), no webcast. The 2026 edition (Aventura, FL, early January, two days) had Cameco's Grant Isaac; no UEC release for 2026 was found.
  - **Power names (CEG, TLN, BWXT) don't list bank conferences.** Their own IR event pages for Dec 2025-Nov 2026 show only earnings calls, AGMs and their own big days: Constellation's 2026 Business and Earnings Outlook call (Mar 31, 8:00 AM EDT), Talen's Business Update Call (Jan 15, 8:30 AM ET), and BWXT's Investor Day (Sep 29, New York, 8:30 AM-12:00 PM EDT, Vimeo replay) plus a "March 2026 Investor Briefing" deck (Mar 17). All three webcast on edge.media-server.com. So for these names the "conference calendar" is in practice their own calls and investor days. Vistra's events list loads by script, and the fetch got only its Q4 2025 call (webinar.net), so VST is still unknown, not empty.
  - **NexGen:** Mining Forum Americas, Sep 28 2026 (date from Quartr's event list; city not stated). It is the only 2026 NexGen conference talk found outside its own calls. NexGen's and Denison's releases announce only results calls. Denison gave an investor presentation on Mar 13 2026 (Quartr), but no conference name was found, so it was not added.
  - **Energy Fuels:** no conference releases in Mar-Jul 2026. The last one found is LD Micro in Dec 2020. Apart from PDAC, UUUU seems to present only on its own calls.
  - **Oklo:** Benzinga shows no Oklo event since 2024 (JPMorgan Energy in June, Evercore clean energy, Canaccord Growth, Needham). Its Aug 2026 Enercom row doesn't confirm Oklo attended, so it was not added.
  - **Yellow Cake:** annual results Jul 15 2026, AGM Sep 8 2026, and quarterly operating updates (June quarter on Jul 27 2026: 23.2M lb held, 1.16M lb bought from Kazatomprom for $100M, NAV about £6.34). No 2027 dates are posted yet.
  - **Sprott symposium:** no 2026 or 2027 dates found (the only page read covered 2019).
- Sources: https://roth.com/conferences, https://b2idigital.com/39th-annual-roth-conference, https://pdac.ca/convention-2026/programming-2026/corporate-presentations-for-investors-2026/uranium-2026, https://nanonuclearenergy.com/031726-nano-nuclear-to-participate-in-upcoming-investor-events/, https://www.globenewswire.com/news-release/2026/10/07/3376456/0/en/index.html, https://prnewswire.com/news-releases/uranium-energy-corp-to-speak-at-goldman-sachs-energy-cleantech--utilities-conference-302335866.html, https://www.tipranks.com/news/company-announcements/uranium-energy-to-present-at-goldman-sachs-conference, https://fintool.com/news/goldman-sachs-energy-conference-2026, https://investors.bwxt.com/news-events/events, https://investors.bwxt.com/presentations, https://www.benzinga.com/quote/BWXT/events, https://ir.talenenergy.com/events/event-details/talen-energy-business-update-call, https://ir.talenenergy.com/news-events/events, https://investors.constellationenergy.com/events-and-presentations/past-events, https://investor.vistracorp.com/events-and-presentations?item=70, https://quartr.com/events/nexgen-energy-ltd-nxe-mining-forum-americas-2026_FGBrM36z, https://quartr.com/companies/denison-mines-corp_18059, https://investors.energyfuels.com/news-releases?o=10, https://www.benzinga.com/quote/OKLO/events, https://de.marketscreener.com/kurs/aktie/YELLOW-CAKE-PLC-44531623/termine/, https://www.investegate.co.uk/announcement/rns/yellow-cake--yca/quarterly-operating-update/9688448, https://www.miningandenergy.ca/read/sprott-natural-resource-symposium
- Not read: catacal's Goldman conference page (server error, not retried); the Barchart NNE story (empty page); Vistra's script-loaded event list; Piper Sandler's list showed only two non-energy conferences (possibly filtered), so its 2027 Energy Conference date is still open. The Yellow Cake figures came from Investegate's summary, not the RNS body.
- Still open for run 3. **It waits until about Dec 14**, because banks and companies announce January conferences 1-3 weeks ahead:
  1. Releases for the Jan 2027 Goldman Sachs Energy, CleanTech & Utilities conference and CIBC Western (Cameco, UEC and others).
  2. Dates for the 2027 Piper Sandler Energy, BMO Metals & Mining (late Feb), Raymond James (early Mar), Morgan Stanley and UBS energy and power, BofA and JPMorgan (May-June), Bernstein (late May), and EEI Financial (Nov) conferences.
  3. Vistra's event list, the Sprott symposium date and Ciampaglia's podcasts, and Yellow Cake's late-January operating update.
  The next run should take req-claims-log or req-bigtech-transcripts instead.

## 2026-11-30 17:45 ET: req-bigtech-transcripts (request, priority 3): where the big power buyers publish call transcripts, and their next results days. Run 1, part-done

- Picked it because no priority-5 or -4 work is open (req-x-retest waits until Dec 14), req-conference-calendar run 3 waits until about Dec 14, and the 16:36 run named this or req-claims-log next. This one finishes cleanly in one run apart from the dates that aren't announced yet.
- **What each company publishes (8 sources.json entries, "for": "req-bigtech-transcripts"):**
  - **Microsoft: yes, HTML.** The full transcript is inline on the quarter's event page, microsoft.com/en-us/investor/events/fy-<YYYY>/earnings-fy-<YYYY>-q<n>, plus a Word copy (aka.ms/transcriptfy27q1 -> cdn-dynmedia-1.microsoft.com/is/content/microsoftcorp/TranscriptFY<yy>Q<n>, a .docx).
  - **Alphabet: yes, as a PDF** on its IR host, s206.q4cdn.com/479360582/files/doc_events/<YYYY>/<Mon>/<DD>/<YYYY>_Q<n>_Earnings_Transcript.pdf (same pattern for 2025 Q3 and 2026 Q3). The CEO's prepared remarks also go up as HTML on blog.google during the call (2026-10-28 21:05 UTC).
  - **Meta: yes, as PDFs**, s21.q4cdn.com/399680738/files/content_files/META-Q<n>-<YYYY>-Earnings-Call-Transcript.pdf and ...-Prepared-Remarks.pdf.
  - **SpaceX: yes**, its own "Edited Transcript" PDF on s21.q4cdn.com/184289198/. The folder and file name changed between Q2 and Q3, so the link has to be found, not built. Date notice about 15 days ahead (Jul 20 for Aug 4).
  - **Nvidia: partly.** Its own CFO commentary PDF goes up about 1:20 PM PT, before the call (Q3 FY27: "Securing land, power and shell for data centers has become the next critical phase in the AI infrastructure buildout."). The call transcript on its IR host is made by FactSet CallStreet (copyright FactSet, "no reproduction"), so it is for internal reading at most.
  - **Amazon: no transcript**, webcast only ("at least three months at amazon.com/ir").
  - **Oracle: no transcript mentioned**, webcast only. It announces its results day 8 days ahead (Sep 2 for Sep 10 2026; Dec 2 for Dec 10 2025).
  - **Tesla: none found.** Searches showed only third-party transcripts and its update deck; ir.tesla.com was not opened.
  - **How soon:** Microsoft, Alphabet, Meta and SpaceX transcripts were all findable on the results day or the day after. Alphabet's PDF folder is dated the call day. Exact posting hours weren't checked.
- **Terms: not settled.** The Microsoft, Google, NVIDIA and Meta terms pages each asked for an approval, so they were skipped, not retried. None of the IR pages read forbids reading. SpaceX's "Privacy and Legal" page has no terms of use at all. terms_ok is null in every entry. Safe use: read once per quarter with the bot's identified User-Agent, and never republish.
- **Wrote 5 calendar.json entries** (confirmed, kind "results day", with "ticker" set to the big-tech company and "tickers" CEG, VST, TLN) for the latest calls: MSFT Oct 28, GOOGL Oct 28, META Oct 21, SPCX Oct 20, NVDA Nov 17.
  - Only MSFT (the event page) and GOOGL (the blog remarks) got a "transcript_url", because those are HTML.
  - The PDFs went in "transcript_pdf" (and "prepared_remarks_pdf" for Meta), so the bot doesn't use them up (see the fix below).
  - Checked with mechanics.hunter_dates(): no card changed (agency_day 128, index_rebalance 50, political_day 23, sprott_purchase 9). bigtech.power_sentences() catches both SpaceX Musk lines.
- **FIX PROPOSAL for bigtech.check_transcripts() (Faudel or a code session; I don't change .py):**
  - Today it decodes whatever it fetches as text and strips HTML. On a PDF or .docx that yields only compressed bytes, so power_sentences() finds nothing (tested: an empty list).
  - Worse, the URL is then added to "seen", so it is never read again.
  - The fix: if the bytes start with b"%PDF", use house_trades.text_of() (pypdf is already in requirements.txt). If they start with b"PK", read word/document.xml from the zip. Also read r.get("transcript_pdf") and r.get("prepared_remarks_pdf") along with "transcript_url".
  - Until that ships, Meta, SpaceX, Nvidia and Alphabet's full transcript are on the calendar but not read. SpaceX matters most: its Oct 20 call ("the constraint ... is more in power and cooling and infrastructure than it is in chips"; "an incremental 20 GW of power, cooling, and infrastructure next year") is the one that moved BE, CEG, VST and TLN on Oct 21.
- **Next results days: none announced yet**, so no confirmed future entries. Expected from last year's pattern:
  - Oracle Q2 FY27: about Dec 8-10 2026, with the notice around Dec 1-3.
  - Microsoft, Meta and Tesla: late January 2027; notices in early January.
  - Alphabet and Amazon: early February 2027.
  - Nvidia Q4 FY27: late February 2027; last year's notice came Jan 28 for Feb 25.
  - SpaceX Q4: a notice about 15 days ahead.
- Sources: https://www.microsoft.com/en-us/investor/events/fy-2027/earnings-fy-2027-q1, https://cdn-dynmedia-1.microsoft.com/is/content/microsoftcorp/TranscriptFY26Q1, https://abc.xyz/investor/events/event-details/2025/2025-Q3-Earnings-Call-2025-4OI4Bac_Q9/, https://s206.q4cdn.com/479360582/files/doc_events/2026/Oct/28/2026_Q3_Earnings_Transcript.pdf, https://blog.google/company-news/inside-google/message-ceo/alphabet-earnings-q3-2026/, https://investor.atmeta.com/investor-news/press-release-details/2026/Meta-Reports-Third-Quarter-2026-Results/default.aspx, https://s21.q4cdn.com/399680738/files/content_files/META-Q3-2026-Earnings-Call-Transcript.pdf, https://s21.q4cdn.com/184289198/files/content_files/SpaceX-Third-Quarter-2026-Webcast-Transcript.pdf, https://s21.q4cdn.com/184289198/files/doc_financials/2026/q2/SpaceX-Q2-2026-Earnings_Transcript-FINAL.pdf, https://ir.spacex.com/updates/releases-details/2026/SpaceX-to-Post-Second-Quarter-2026-Results-and-Host-Webcast-on-August-4-2026-2026-g8layJlbFm/default.aspx, https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Announces-Financial-Results-for-Third-Quarter-Fiscal-2027/default.aspx, https://s201.q4cdn.com/141608511/files/doc_financials/2027/Q327/Q3FY27-CFO-Commentary.pdf, https://s201.q4cdn.com/141608511/files/doc_financials/2026/q4/NVDA-Q4-2026-Earnings-Call-25-February-2026-5_00-PM-ET.pdf, https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Sets-Conference-Call-for-Fourth-Quarter-Financial-Results/default.aspx, https://aboutamazon.com/news/company-news/amazon-earnings-q3-2026-report, https://investor.oracle.com/investor-news/news-details/2026/Oracle-Sets-the-Date-for-its-First-Quarter-Fiscal-Year-2027-Earnings-Announcement/default.aspx, https://investor.oracle.com/investor-news/news-details/2025/Oracle-Sets-the-Date-for-its-Second-Quarter-Fiscal-Year-2026-Earnings-Announcement/default.aspx, https://www.fool.com/investing/2026/10/21/why-spacex-stock-popped-after-earnings
- Still open for run 2:
  1. **About Dec 2-4:** add Oracle's Q2 FY27 results day (confirmed, from its "Oracle Sets the Date" release).
  2. **About Jan 5-15:** add the Microsoft, Meta, Tesla, Alphabet, Amazon and SpaceX results days as their notices come out. Nvidia's notice comes late January.
  3. **After each call:** add the transcript links. Use "transcript_url" for HTML; for PDFs use "transcript_url" only once the PDF fix above has shipped.
  4. Open ir.tesla.com for a deck or transcript, and retry the terms pages only if a search result gives a fetchable copy.
  Until about Dec 2, the next run should take req-claims-log.

## 2026-11-30 18:35 ET: req-claims-log (request, priority 3): log the players' public claims and grade them when due. Run 1, part-done

- Picked it because no priority-5 or -4 work is open (req-x-retest waits until Dec 14), req-conference-calendar waits until about Dec 14, req-bigtech-transcripts waits for Oracle's date notice (about Dec 2), and the 17:45 run named this one next.
- **Started research/hunt/claims.json: 10 claims ("for": "req-claims-log").** Each has a link, a short paraphrase, a direction, a due date where the speaker gave a horizon, outcome null, and a "note" with interim facts. The interim facts are not outcomes.
  - **In the 8-week window (Oct 5 - Nov 30), 3 claims:**
    - Ciampaglia, Nov 4 (Sprott Inc. Q3 call): supply deficit until the early 2030s. Due 2032-12-31.
    - Ciampaglia, Nov 4 (same call): investors used the uranium-stock weakness to add to positions. A statement; check against URNM flows.
    - Sprott Asset Management (Paul Wong), Oct 28: the miners' fall is "a liquidity shock, not a broken thesis". A statement with no horizon.
  - **Older than the window, but logged because they come due this month (Dec 31):**
    - Ciampaglia, Sep 10 (WNS video): the rest of 2026 "much more constructive"; $90 spot is attractive.
    - Ciampaglia, Sep 10: SPUT will get "another spurt of capital raising". Interim: SPUT sat at about a 15-20% discount to NAV through Oct-Nov, so it could not raise money. Baseline: 81.70M lb held at Sep 30.
    - Per Jander, Mar 28: prices higher as 2026 goes on (spot about $85 then).
    - Sprott/Jacob White, Sep 24: seasonal pickup in term contracting after the Symposium.
  - **Also logged, but with no horizon given, so they can't be graded on a date:** Ciampaglia, Sep 28 (podcast ep. 100), that prices go "only higher from here", and that the U.S. government will step up buying, perhaps with a floor price for U.S.-origin pounds (matters for UEC and UUUU).
  - **One claim is already past due but not graded:** Jacob White, Aug 18, "contracting momentum expected to improve in September". No September or Q3 2026 term volume was found, so the outcome stays null rather than guessed.
  - **Prices for grading at Dec 31:**
    - TradeTech spot: $90.02 on Nov 20; $89 in Thanksgiving week.
    - TradeTech long-term: $99 on Nov 17, a nominal record (mid-term $95).
    - Sprott, as of Oct 31: spot $92.74 and long-term $97; the VettaFi uranium miners index -10.4% in October and -21.5% YTD.
- **No in-window claims found** for Guy Keller (Tribeca; latest dated interview Oct 2025), Arthur Hyde/Segra, Yellow Cake (its Oct 27 RNS body didn't load on the LSE page), UxC or TradeTech (price prints only, no forecasts), or the ex-NRC chairs Macfarlane and Jaczko. The bank analysts were left out as the request says.
- Sources: https://www.fool.com/earnings/call-transcripts/2026/11/04/sprott-sii-q3-2026-earnings-call-transcript/, https://sprott.com/uranium-watch/uranium-miners-a-liquidity-shock-not-a-broken-thesis/, https://www.kitco.com/opinion/2026-10-30/uranium-miners-liquidity-shock-not-broken-thesis, https://sprott.com/insights/world-nuclear-symposium-2026-capital-returns-to-uranium/, https://sprott.com/uranium-watch/sprott-sprott-radio-podcast-wns-2026-and-the-new-buyer/, https://sprott.com/insights/uranium-market-update-why-stability-may-signal-strength/, https://sprott.com/uranium-watch/record-term-prices-mark-a-new-phase-for-uranium/, https://sprott.com/uranium-watch/on-the-cusp-of-a-new-contracting-cycle/, https://sprott.com/uranium-watch/critical-materials-mining-monthly-october-2026/, https://fnarena.com/2026/12/01/uranium-week-ai-sell-off-ignores-future-deficit/, https://discoveryalert.com/analysis/uranium-market-outlook-term-price-november-2026/, https://sprott.com/media/ttzpepac/sprott-physical-uranium-trust-investor-presentation.pdf, https://www.sec.gov/Archives/edgar/data/0001009001/000119312526439858/d106072dex991.htm, https://www.theassay.com/articles/guy-keller-on-the-global-uranium-crunch-and-the-new-nuclear-investment-wave/
- Not read: the body of Yellow Cake's Oct 27 2026 RNS (the LSE page showed only its gate); the middle of Energy Fuels' Q3 10-Q; the mining.com "Sprott CEO" article (paywall, likely late 2024).
- No rule variants were tested (no trials).
- Still open for run 2:
  1. Yellow Cake's Oct 27 operating update, through a mirror such as Investegate if a search shows it.
  2. Sprott's November/December uranium report and any new Ciampaglia or Jander talks.
  3. **About Jan 2-10:** grade the four claims due Dec 31 (spot and long-term at year-end, SPUT pounds bought and money raised from Sep 10 to Dec 31, and UxC's Q4 term volume), plus the Aug 18 September-contracting claim.
  This request stays open as a standing job. The next run can take a priority-3 queue item (unanswered-3a4a5a14ff or a thin card) instead.

## 2026-11-30 19:15 ET: unanswered-3a4a5a14ff (unanswered, priority 3): do beat-plus-guidance-raise days in CEG, VST, TLN drift afterwards? FINISHED

- Picked it because no priority-5 or -4 work is open (req-x-retest waits until Dec 14), every priority-3 request is waiting on dates (req-conference-calendar ~Dec 14, req-bigtech-transcripts ~Dec 2, req-calendar-history ~Dec 10, req-claims-log grades ~Jan 2-10), and the 18:35 run named this item next.
- Night Shift round 87 (desk fact, rejected) had already answered it, but with Yahoo prices and a proxy (a beat plus a big reaction standing in for "beat + raise"). This run re-checked it the way the question asks: **real guidance raises, official prices only.**
  - **Guidance labels from 29 company releases** (SEC 8-K exhibits, IR pages, Business Wire, and finviz/Seeking Alpha copies of the releases). Midpoint rule: a raise means the current-year guidance midpoint went up.
    - **12 raises:** VST Aug 9 2023, Nov 7 2023, Nov 7 2024, Nov 6 2026; CEG Aug 3 2023, Nov 6 2023, Aug 6 2024, Nov 4 2024, Aug 6 2026, Nov 9 2026; TLN Nov 14 2024, Aug 5 2026.
    - **1 FCF-only raise:** VST Nov 6 2025.
    - **15 no-raise** (reaffirmed, narrowed around the same midpoint, lowered, or no guidance given). TLN Nov 5 2025 "narrowed" but its midpoint fell. CEG Feb 24 2026 gave no guidance (it came on a later call).
  - **Prices:** daily closes built from data/candles15 (Alpaca 15-minute bars; last bar of each day). Report dates from memory/earnings_dates.json.
  - **Method:** entry at the close after the 2-session reaction window, then 5/10/20 sessions vs SPY, minus 0.2% cost, same-day trades averaged first.
- **Result: a raise is priced on the day; nothing drifts afterwards.**
  - Raise days: 5 sessions -0.19% (n 12, t -0.22, 42% up); 10 sessions -1.27% (t -0.94); 20 sessions -0.71% (n 10, t -0.26, 50% up).
  - Counting the FCF-only raise: 20 sessions -1.82% (n 11).
  - No-raise reports: 20 sessions -0.51% (n 14).
  - All 49 reports from 2021-26: 20 sessions +0.62% (n 46, t 0.43).
  - The two latest raises were down vs SPY 10 sessions later: VST Nov 6 2026 -4.0%, CEG Nov 9 2026 -8.8%.
- **Verdict: rejected, which agrees with round 87.** Don't add a guidance-raise search as a trading rule for the power names, and keep earnings_pop's 8% bar.
  - A guidance-raise headline is still worth tagging as the CAUSE of a results-day move (it explains Radar blind spots). It is not a reason to buy afterwards.
  - Limits:
    - There is no 2016-20 half (CEG listed in 2022, TLN relisted in 2023, VST report dates only from 2021), so this could never pass the house rules.
    - At about 10 raises, even a +5% mean couldn't clear the hurdle (t >= 3.4).
    - 12 of the 49 reports are unlabelled: VST 2021-22 and some Q4/Q1 releases. CEG's Q1 2026 page failed to load.
    - Raw closes: no splits in these names; dividends ignored.
- **Luck check:** family power_earnings_drift (Night Shift round 87 tested 300 variants; not in the ledger yet). This run adds **6 variants**: raise and raise-including-FCF, each at 5/10/20 sessions. The no-raise and all-report rows are baselines. N is about 306 and the hurdle is t >= 3.38. Nothing came close (best |t| 1.24, and negative).
- Written: research/hunt/answers.json ("for": "unanswered-3a4a5a14ff"), script research/hunt_power_guidance_raise.py. Sources are the 29 release URLs listed in the answers.json entry.
- Still open: nothing for this item. Next runs: the other three Radar earnings questions:
  - unanswered-9cba67478c (earnings-miss and guidance-cut keyword alerts for the miners);
  - unanswered-bf1566fd05 (earnings and guidance headlines catching stock-specific moves);
  - unanswered-fd4918a971 (analyst upgrades on the fuel names): partly covered already by the desk fact "News and filings that do NOT predict our stocks". Check that fact first and re-test on official data.
  Then the thin cards.

## 2026-11-30 20:20 ET: req-calendar-history (request, priority 3): past dates for the calendar cards. Run 3, part-done (only the Dec FERC day and PJM's results day left)

- Picked it because the priority-5 requests req-sim-official and req-second-sector-official both need data/daily, which is not complete yet (data/daily/_progress.json: months 2016-01 to 2016-10, no _complete), so this run says "waiting for data/daily" for them. No priority-4 work is open (req-x-retest waits until Dec 14). At priority 3 a request goes before a queue item, and run 2 left items 1, 2 and 4 of this one doable now.
- **15 new calendar.json entries, 19 updated ("for": "req-calendar-history").** Checked with mechanics.hunter_dates(): index_rebalance 50 -> 69, political_day 23 -> 28, agency_day 128 -> 129, sprott_purchase 9 (unchanged). Script: research/hunt_calendar_run3.py.
  - **NLR rule read and confirmed.** MarketVector Index Guide v6.61 (May 2024), s.4.81: MVNLR is "reviewed on a quarterly basis, and it follows review schedule 1". s.3.4.1: changes are "based on the closing prices of the third Friday of every quarter-end month ... Changes become effective on the next business day." s.3.4: data cut-off is the last business day of Feb/May/Aug/Nov, and results are announced on the second Friday of Mar/Jun/Sep/Dec. The 12 NLR entries for 2025-27 are now confirmed. I added Dec 20 2024 (announced Dec 13).
    - Two holiday traps: Fri Jun 19 2026 (Juneteenth) and Fri Jun 18 2027 (Juneteenth observed) are US market holidays. NLR's trade then happens at Thursday's close. Both entries say so. The bot's index_rebalance rule dates (_third_friday) will land on a closed day for those two; the bot's _adjust should move them back a day, so check that.
  - **URNM history, and a correction.** URNM was NOT always semi-annual. Its summary prospectus dated Jan 1 2021 says "reconstituted and rebalanced on a quarterly basis in March, June, September, and December". The ETF supplement of Oct 27 2021 switched it to "a semi-annual basis in March and September". The Indxx methodology (March 2022), s.1.7, then gives the day: "effective at the close of last trading day of March and September". Selection Day is the nearest Friday at least a month before, and weights are fixed ten days before.
    - Added 6 confirmed semi-annual days: 2022-03-31, 2022-09-30, 2023-03-31, 2023-09-29, 2024-03-28 (Mar 29 was Good Friday) and 2024-09-30.
    - Added 7 quarterly days for 2020-21 (Mar/Jun/Sep/Dec ends, Mar 2020 to Sep 2021) as confirmed false, because no 2020-21 document names the day. There was no December 2021 rebalance.
    - The Oct 17 2025 Sprott release (June/December reconstitution plus third-Friday March/September rebalances from Dec 19 2025) is already in the file.
  - **PJM 2029/30 BRA: the window-open day is now confirmed from PJM.** PJM's large-load schedule table has "2029/30 BRA Dec. 9, 2026" in its auction column. The columns are flattened in extraction, so the day is read by position, and ESAI's calendar gives the same day. Added as an agency_day entry (2026-12-09).
    - The results day is still not stated by PJM. I read the MRC minutes (Jul 28, Aug 19 2026), the 2029/30 planning parameters (Sep 3 2026), the 2028/29 results report and the Jul 14 Inside Lines: none of them gives it. The Dec 22 entry stays unconfirmed. PJM's "RPM Auction Schedule (XLS)" would settle it, but no search turns it up.
    - The same table lists the 2030/31 BRA on May 12 2027. That entry stays unconfirmed because of Exelon's EL27-11 complaint.
  - **Texas primaries 2016-2024 confirmed from Texas SOS calendars:** 2020-03-03, 2022-03-01 (Advisory 2021-18) and 2024-03-05 (Advisory 2023-21) were read. 2016-03-01 and 2018-03-06 come from the SOS page titles and names; those pages were not opened.
- Sources: https://redesign.marketvector.com/rulebooks/download/mv_equity_guide.pdf, https://www.sec.gov/Archives/edgar/data/1452937/000121390020044086/s129251_497k.htm, https://www.sec.gov/Archives/edgar/data/1452937/000121390021054897/s134118_497.htm, https://index-docs.vettafi.com/Documents/eaffcee7-63d3-4251-a840-e3e3b1d3247f/North%20Shore%20Sprott%20Uranium%20Mining%20Index%20March%202022.pdf, https://www.betashares.com.au/wp-content/uploads/2022/06/indxx-north-shore-uranium-mining-index-methodology.pdf, https://sprott.com/investor-relations/press-releases/changes-to-index-tracked-by-sprott-uranium-miners-etf-urnm/, https://www.pjm.com/-/media/DotCom/markets-ops/large-load/large-load-registry-and-byonc-schedule.pdf, https://www.pjm.com/-/media/DotCom/markets-ops/rpm/rpm-auction-info/2029-2030/2029-2030-planning-period-parameters-for-base-residual-auction-report.pdf, https://www.pjm.com/-/media/DotCom/markets-ops/rpm/rpm-auction-info/2028-2029/2028-2029-bra-results-report.pdf, https://insidelines.pjm.com/pjm-capacity-auction-procures-138318-mw-of-generation-resources-as-work-continues-to-address-growing-electricity-demand/, https://www.pjm.com/-/media/DotCom/committees-groups/committees/mc/2026/20260928-web/item-05a---mrc-report.pdf, https://www.pjm.com/-/media/DotCom/committees-groups/committees/mc/2026/20260824-web/item-06a---mrc-report.pdf, https://www.sos.state.tx.us/elections/laws/advisory2023-21-march-5-2024-primary-calendar-2.shtml, https://www.sos.texas.gov/elections/forms/march-1-2022-primary-election-law-calendar.pdf, https://www.sos.texas.gov/elections/forms/2020-march-primary-calendar.pdf, https://www.sos.state.tx.us/elections/laws/primary-election-calendar-2016.shtml, https://www.sos.texas.gov/elections/laws/march-6-primary-calendar-2018.shtml
- Not read: the MVNLR factsheet (client error, not retried); URA's rebalance rule before 2024 (its Mar 2019 summary prospectus gives no schedule). The Betashares copy of the URNM methodology is dated Sep 2026 but still says March/September and conflicts with Sprott's 20% cap, so it was not used for the new rules.
- No rule variants were tested (no trials).
- Still open:
  1. **About Dec 10:** the Dec 2026 FERC meeting day (Sunshine notice) and PJM's 2029/30 results day (PJM release or Inside Lines when the window closes Dec 15). After those, close this request.
  2. Optional: URA's pre-2024 rebalance rule (an older Global X statutory prospectus), and URNM's 2020-21 quarterly day.
  3. Next run: the priority-5 requests still wait for data/daily. Take unanswered-9cba67478c (earnings-miss and guidance-cut alerts for the miners) next.

## 2026-11-30 21:14 ET: unanswered-9cba67478c (unanswered, priority 3): do earnings-miss and guidance-cut alerts for the uranium miners predict multi-day drift? FINISHED

- Picked it because no priority-5 or -4 work is doable now (req-sim-official and req-second-sector-official wait for data/daily, which reached 2019-12 at 20:37; req-x-retest waits until Dec 14), every priority-3 request is waiting on dates, and the 20:20 run named this one next.
- **Baseline re-built on official prices.** The Radar's "company_update (miners)" figure comes from the SEC history file. On data/candles15 closes (CCJ, UEC, UUUU, DNN vs SPY, 0.2% cost, entry the close after the event): 180 days, -1.1% at 20 sessions, 39% up (t -1.07). All of them fall in 2016-18, because the history file stops there for these names. This matches the Radar's -0.9% / 44%. For comparison, every 5th session for the same names gives +1.3% at 20 (n 545).
- **The repo's headline archives have almost no miss headlines for the miners.** A keyword scan of archive_events, history_events and events.json found 2 hits. So the event list was built from news and company sources instead: **15 dated events.**
  - **CCJ (8):**
    - Guidance cuts: Oct 27 2017, Sep 5 2023 (the update came out Sunday Sep 3, before Labor Day), Aug 29 2025.
    - Misses: Feb 8 2024, Apr 30 2024 (EBITDA), Jul 31 2026.
    - Both a miss and a cut: Oct 29 2021, Oct 30 2026.
  - **UUUU (3):** misses Nov 4 2025 and Nov 4 2026; "lower end of guidance" Nov 4 2024 (soft, counted only in the all-events group).
  - **UEC (4):** misses Mar 17 2025 (dated by the Zacks article), Dec 10 2025, Jun 9 2026, Sep 29 2026.
- **Result: the bad news is priced on the day, and nothing reliable follows.**
  - Reaction window (close d-1 to close d+1): -3.8% average, 20% up (t -1.96).
  - Entering after the reaction (close of d+1):
    - All 15 events: +2.3% at 5 sessions (t 1.10), -0.6% at 10, +2.1% at 20 (n 13, t 0.80).
    - Misses only (11): +0.9% at 5, **-5.3% at 10 (t -1.65, 36% up)**, -0.3% at 20 (n 9).
    - Guidance cuts (5, all Cameco): **+5.1% at 5 sessions (t 3.25, 5 of 5 up)**, +4.9% at 10, +2.9% at 20.
  - Entering at the close of the alert day gives the same picture: misses -4.4% at 10 (t -1.48), -2.4% at 20.
  - A Cameco production cut is also a supply cut for the uranium market, which fits the supply_cut card (+3.4% pooled at 20 days). It is not a short signal.
- **Verdict: rejected as a trading trigger.** Miss days don't do reliably worse than the baseline once the day itself is over. Keep the Radar's keywords for explaining a move (cause tagging, as on Oct 30 2026), not for trading.
  - Limits:
    - Only 1 of the 15 events is in 2016-20, so there is no first half and this can't pass the house rules by design.
    - Two UEC misses couldn't be dated (Q3 FY24, Q1 FY25) and were left out rather than guessed.
    - NXE and DNN are developers, so earnings consensus doesn't matter for them.
    - The two newest events don't have a full 20-session window yet.
    - The consensus figures come from news articles, and sources differ (UUUU Q3 2025: -0.05 vs -0.06).
- **Luck check:** family earnings_drift (8 trials in the ledger). This run adds **18 variants**: 3 groups × 3 horizons × 2 entries. N is about 26, so the hurdle is t >= 2.55.
  - Only the guidance-cut 5-session cell clears it (t 3.25). It rests on 5 events, all CCJ, four of them after 2021, and its sign is the opposite of what the question asked, so it is not a result.
  - Logged in research/trials_inbox.json (id hunter-2026-12-01-miner-miss-drift).
- Written: research/hunt/answers.json ("for": "unanswered-9cba67478c"), script research/hunt_miner_miss_drift.py. The 20 source URLs are in the answers entry.
- Possible follow-up, not queued: "a Cameco production-guidance cut is a buy for 5 days" has 5 examples. It could join the supply_cut_news family with Kazatomprom and Paladin/Boss cuts to get more examples, through the pattern queue, if the Night Shift wants it.
- Still open: nothing for this item. Next runs:
  1. unanswered-bf1566fd05 (earnings and guidance headlines catching stock-specific moves);
  2. unanswered-fd4918a971 (analyst upgrades on the fuel names; check the desk fact "News and filings that do NOT predict our stocks" first);
  3. then the thin cards.
  The priority-5 requests still wait for data/daily to finish.

## 2026-11-30 22:30 ET: unanswered-bf1566fd05 (unanswered, priority 3): would per-name earnings and guidance headlines catch the stock-specific moves our company-name searches miss? FINISHED

- Picked it because no priority-5 or -4 work is doable now: data/daily has reached 2025-05 with no _complete, so req-sim-official and req-second-sector-official still wait; req-x-retest waits until Dec 14; the priority-3 requests wait on dates (Dec 2 Oracle, about Dec 10 FERC/PJM, about Dec 14 conferences, Jan 2 claims). The 21:14 run named this one next.
- **Method** (research/hunt_earnings_blindspots.py, results in research/hunt_earnings_blindspots.json):
  - Re-ran the radar's own blind-spot rule (radar.find_spots: |move vs SPY| >= max(6%, 2.5 x the name's usual gap)) on official prices (data/candles15 closes, core 10 + SPY, 2016-01 to 2026-11). Dropped 41 group days (3+ names the same way). That leaves **407 stock-specific big moves**.
  - "Caught by company-name searches" means a headline for that ticker in the co_* search archives (memory/history/headlines for 2008-18, memory/archive/headlines for 2019-26) or a 6+ feed headline, on the day or the day before. This is radar.explained()'s window.
  - Built a **results calendar**: research/hunt_results_calendar.json has 227 dated results releases for CCJ, DNN, NXE, UEC, UUUU (2016-26) and LEU 2019-20. They come from company releases, SEC 6-K/8-K/10-Q indexes and newswires, with source pages listed. NXE before 2024 and the UEC 10-Q days come from the alphaquery aggregator and may be off by a day. The other names use memory/earnings_dates.json and the SEC 8-K item 2.02 days.
- **Result: partly.**
  - **2016-20:** 166 moves had a results calendar nearby. The archives caught 31. Of the 135 misses, **14 (10%)** were on a results day or the session after. Results windows are 3.8% of name-days, so that is 2.7x chance.
  - **2021-26:** 181 moves had a calendar. The archives caught 101. Of the 80 misses, **17 (21%)** were on results windows, against 3.5% of name-days (6x chance). These misses are bigger: average |vs SPY| is 16% on results days and 11% on other days.
  - **Upper bound on what per-name earnings searches could add: 31 of 215 misses, about 14% (21% recently).** About 80% of misses are not on results days.
  - Some results-day misses are coincidences: UEC 2020-03-12, UUUU 2020-03-17 and LEU 2020-03-25 were COVID-crash days, and UEC's 10-Q days had no release.
  - **By name:** LEU 10, CCJ 6, UUUU 5, UEC 4, BWXT 3. NXE and DNN results almost never move the stock (developers).
- **The live radar is where it bites.** Of the 5 single-name blind spots in Oct-Nov 2026:
  - 3 were results days: CCJ Oct 30, VST Nov 6, CEG Nov 9.
  - LEU Nov 6 came two sessions after its results (analyst upgrades).
  - That is earnings season, so this share won't hold all year.
- **Fix proposal (for the bot's team, not a trading rule):** use the calendar the bot already has.
  - When a spot lands on a known results day (d or d+1 in memory/earnings_dates.json), label it "results day" and explain it from the company's own release or its 8-K/6-K, instead of spending a Radar Scout lookup.
  - Run the trial earnings and guidance searches (e.g. "Constellation Energy earnings guidance raised") only in results weeks.
  - Guidance updates outside results days still need the press-release feed. Cameco's production cuts (Sep 3 2023, Aug 29 2025) are examples.
- **Limits:**
  - 60 moves had no calendar nearby: BWXT/VST 2019-20 and early 2016. They were left out.
  - Release times are often unknown, so the window is d and d+1. Widening it to d-1..d+1 adds 2 misses.
  - "Caught" means a headline existed that day, not that it named the right cause.
  - The archives are thin before 2021 (UEC had 4 headlines in 2019).
  - OKLO, SMR and NNE have no archive and were left out.
- **Luck check:** none needed. This is a coverage count: no rule variants were tested and nothing was added to the trial inbox.
- **Written:** research/hunt/answers.json ("for": "unanswered-bf1566fd05"), research/hunt_results_calendar.json, research/hunt_earnings_blindspots.py and .json.
- **Still open:** nothing for this item. The results calendar can also fill memory/earnings_dates.json "past" for the miners, which is empty for NXE and DNN and holds 1-8 days for UUUU, UEC and CCJ. That file is the bot's to change.
- **Next runs:**
  1. unanswered-fd4918a971 (analyst upgrades on the fuel names; check the desk fact "News and filings that do NOT predict our stocks" first).
  2. Then the thin cards.
  3. req-bigtech-transcripts run 2 once Oracle's date notice is out (about Dec 2).
  - The priority-5 requests still wait for data/daily.

## 2026-11-30 23:20 ET: req-sim-official (request, priority 5): rebuild the whole-account simulator's data on official prices. FINISHED (one rerun left once DGS3MO lands)
- Picked it because data/daily now has `_complete: true` (updated 2026-11-30 22:09, 669 tickers, 2016-01 to 2026-11), so the highest-priority request is doable. Requests go before queue items at equal priority.
- **Built** research/round64_data_official.py. It writes the same four /tmp files from officialdaily.load(), with no Yahoo and no network:
  - daily_max.pkl: total-return prices from the official `ret`, anchored to the last traded close like Yahoo's auto_adjust. Open/High/Low are scaled the same way. Volume = traded dollar volume / adjusted close, so the $5M liquidity test uses real traded dollars.
  - cross.pkl: kept under the Yahoo names so old scripts run. ^VIX = Cboe. ^TNX = DGS10, NG=F = HENRYHUB and CL=F = WTI. The last two are EIA SPOT prices, not futures.
  - wide.pkl: split-adjusted only, like Yahoo's "unadjusted" Close. It found 21 clean splits (AAPL, NVDA x2, TSLA x2, GOOGL, AMZN, AVGO, WMT, NFLX ...). Spin-offs stay as raw moves, as on Yahoo.
  - sso.pkl: SPY, SSO adjusted. ^IRX = DGS3MO.
  - Left out, with no official daily source here: HG=F, KAP.L, SRUUF. No live rule reads them. The only cross.pkl reader that uses one is research/round3_calendar_tests.py (KAP.L, an old calendar study).
  - SQ ends 2025-01-17 (renamed XYZ). I appended XYZ to research/official_universe.json, and the builder splices it onto SQ once fetched. X ends 2025-06-17 and MDC ends 2024-04-18, as on Yahoo.
- **Changed** research/round64_darwin_sweep.py, keeping the old behaviour for 2008 data:
  - On official data it starts 2016-10-17, the first day with an S&P 200-day average. START= overrides this.
  - **The sweep's halves are now 2016-20 and 2021-26.** Sub-periods are 16-18 / 19-22 / 23-26.
  - YROUT= saves yearly returns.
  - The first line of round64_data.py now says it is retired and points to the official builder.
- **Result, live settings** (WIDE=1 RES=0.1 SLOTSWAP=sharp GMIN=0.06 MUT=psize=0.75), from 2016-10-17 to 2026-11-30:
  - **36.2%/yr: 2016-20 29.4%, 2021-26 41.7%. Worst drop -32.9% (2016-20).**
  - Sub-periods: 16-18 26.5, 19-22 38.3, 23-26 40.3.
  - Years: 2017 +59.5, 2018 -8.7, 2019 +23.7, 2020 +42.4, 2021 +84.6, 2022 +12.3, 2023 +27.7, 2024 +59.4, 2025 +60.3, 2026 YTD +13.8.
  - Full JSON: research/round64_official_results.json.
- **Leave one rule out** (cagr / 2016-20 / 2021-26):

  | Rule left out | cagr | 2016-20 | 2021-26 |
  |---|---|---|---|
  | sharp | 29.1 | 23.7 | 33.7 |
  | panic | 31.9 | 29.3 | 34.1 |
  | ai | 33.1 | 26.5 | 38.4 |
  | comeback | 33.4 | 27.0 | 38.6 |
  | fear | 34.9 | 28.7 | 39.9 |
  | year-end | 35.8 | 29.6 | 41.0 |
  | Thanksgiving | 36.3 | 29.5 | 41.7 |

  - The conclusions are the same as on Yahoo: every rule but year-end and Thanksgiving earns its place, and those two add about nothing.
  - Panic now looks better than on Yahoo. That is because the 2008-18 half, where it hurt, is gone; in 2016-20 it is neutral.
  - The 3/4 panic size still beats full size in both halves: 29.4 / 41.7 vs 28.4 / 41.3.
- **Compared with the Yahoo-era results over the same years.** Same settings on Yahoo: 19-22 36.5 and 23-26 38.3 (round64, Nov 29); 34.2 and 39.9 (round86 baseline, Nov 30). Official: 38.3 and 40.3, about 1-2 points higher. What explains it, and what doesn't:
  1. **Yahoo's own reruns already moved 19-22 by about 2 points between downloads one day apart** (36.5 vs 34.2). A gap of this size is within Yahoo's own noise.
  2. **Start year (2016 vs 2008)** changes the account's path and the 25% drawdown brake's peak. Starting on 2019-01-02 instead gives 19-22 37.6 (vs 38.3), so about 0.7 point.
  3. **T-bills earn 0 here** (DGS3MO not saved yet). This pushes the official numbers DOWN, so it can't explain them being higher. Hard upper bound on the effect: under 0.9%/yr (SPY below its 200-day on 16% of days, 81% of 2022).
  4. **Tier-2 dividends:** total-return instead of split-only gives 36.1% vs 36.2%. Nothing.
  5. **Per rule, per buy day, 2019-26** (official vs registry/Yahoo):

     | Rule | Official | Yahoo |
     |---|---|---|
     | panic | +3.63% (59 days) | +3.55% (56) |
     | fear | +12.34% (9) | +12.74% (9) |
     | year-end | +4.09% (6) | +4.08% (6) |
     | Thanksgiving | +0.78% (8) | +0.06% (7) |
     | ai | +2.81% (47, 75 trades) | +2.63% (48, 85 trades) |
     | sharp | +1.36% (378) | +1.15% (359) |
     | comeback | +12.15% (22) | +8.48% (25) |

     - Thanksgiving: without the 2026-11-24 day, which the Yahoo yardstick predates, official is +0.04%.
     - Sharp: 19 more buy days and +0.21. Not traced to one cause in this run. Candidates are the dollar-volume definition at the $5M edge and small-name adjustment differences.
     - Comeback: sd 36, so this is noise.
     - Panic, fear, year-end and Thanksgiving match closely.
  - **Verdict:** the official rebuild reproduces the Yahoo-era conclusions. The whole-account numbers over the same years are 1-2 points higher, which is inside the spread Yahoo's own reruns showed.
- **For the other researchers:** research/round64_data_official.py now exists, so "simulator pending" no longer applies. Run it first in a fresh environment. Expect a 2016-26 record, not 2008-26.
- **Luck check:** none. This is a rebuild, not a new test (the request says so). The 10 runs here were a reproduction and its checks, with no rule variants. Nothing was added to the trial inbox.
- **Still open (small):**
  - Once data/daily has DGS3MO (the Treasury refill waits for the 6:40 AM push and the 5:50 PM top-up writes the rows), rerun `python3 research/round64_data_official.py --force` and the live sweep. Then update round64_official_results.json and this log with the T-bill numbers.
  - Next runs: skip this until DGS3MO is in data/daily.
  - Optional for the bot's team: the registry yardsticks in signals_registry.json live_rules are still Yahoo-era. The official ones are in the results JSON, and the bot's team decides whether to swap them.
- **Next run:** req-second-sector-official (priority 4) is now doable: data/daily is complete, and check 3 can use the official simulator.

## 2026-12-01 00:20 ET: req-second-sector-official (request, priority 4): second sector on official data, how candidates did on uranium's worst days, then the machine's checks. FINISHED
- **Why this one:** the highest-priority open item. req-sim-official is done (only a rerun once DGS3MO lands), req-x-retest waits until Dec 14, and the 23:20 run named this one next. data/daily is complete (_complete true, 2016-01 to 2026-11).
- **Done:**
  - Script: research/next_sector/round100_second_sector_official.py. It reads the old baskets from the round 66-82 scripts with a parser, never running them. Results: round100_results.json.
  - New section in candidates.md: "Second sector on official data", with the table Faudel asked for.
  - Desk fact, status rejected.
  - Trials inbox entry: family next_sector, n 84.
- **(1) The nuclear core basket on official data:**
  - Return: 26.1%/yr in 2016-20, 34.3%/yr in 2021-26.
  - Worst 5% of days: average -5.3% (138 days).
  - Crashes of 25%+: 2017-02-14 to 10-30 (-25%), 2019-04-10 to 2020-03-18 (-43%), 2021-11-12 to 2022-01-27 (-33%), 2024-05-28 to 08-05 (-26%), 2025-01-23 to 04-04 (-40%), 2025-10-15 to 11-21 (-26%), 2026-01-28 to 11-20 (-54%).
  - The last five match round 86 (Yahoo). Apr-May 2022 is under 25% here. 2017 and 2019-20 appear only because the official record starts in 2016.
- **(2) Worst days and crashes, 45 Sector Scout baskets plus about 100 round-86 funds:**
  - Every stock basket fell on 70-94% of uranium's worst days, and none gained in more than 3 of the 7 crashes.
  - Least hit (about -1 to -2% on those days, against the basket's -5%): gold royalty, regional banks, China ADRs, homebuilders. Correlation +0.2 to +0.45.
  - Only hedges rise on those days: SH, BTAL, VIXY, TAIL, BIL, and long Treasuries a little in 2016-20.
- **(3) Ranking on both "doesn't crash with uranium" and "trades like ours" (sharp drops per name per year):**
  - The least-hit groups rarely crash: royalty 0.4, banks 0.6, homebuilders 0.7 sharp drops per name per year.
  - Only China ADRs (1.9-2.6) and the cancer/RNA biotech baskets (1.9-2.8) rank in the top third on both.
  - Shortlist: China ADR core (16), China ADR small/mid (8), oncology/RNA biotech (17), mRNA/cell/gene (14), gold majors (10). Check 2 on China new names (26) and biotech small/mid (12).
- **(4) Check 1, the round-70 screen (0.2% costs, t on days):** nothing clears t >= 3.7.
  - Oncology/RNA sharp: +1.89% per buy day, t 2.9 vs SPY (2016-20 +2.1, 2021-26 +1.7); +1.43%, t 2.4 vs the other names; next-close entry t 2.7.
  - mRNA panic: +3.53%, t 3.4 vs SPY, but +0.98% vs the other names, and mostly from 2016-20.
  - China core sharp: +1.34%, t 1.5 (+0.38% vs the other names: a group bounce).
  - Gold majors sharp: +2.77% vs SPY but -0.04% vs GDX.
  - China new names panic: +1.79%, t 1.9 vs SPY; +1.92%, t 3.0 vs the other names.
  - Check 3 (the whole-account simulator) was skipped because nothing passed check 1. Round 82 already failed China ADRs at check 3.
- **Verdict: no second sector passes on official data.**
  - Nothing we can trade the same way avoids uranium's worst days.
  - The groups that fall least are slow movers the machine rarely triggers on. The fast crash-and-rebound groups fall with uranium on most of its worst days.
  - Diversification has to come from cash, hedges or a different machine. This matches round 86.
- **Luck check:** family next_sector, 84 variants (7 baskets x 2 rules x 2 entries x 3 benchmarks), about 980 with this round, so the bar is t >= 3.7. The 45-basket and 100-fund screen was descriptive, with no rule tuned.
- **Sources:** officialdaily (data/daily, Alpaca). No web sources needed.
- **Still open:**
  - Optional, Faudel's call: run the oncology/RNA basket in the official simulator as context only (it can't pass, since check 1 failed the luck bar).
  - Otherwise finished. Next run: no priority-4 or -5 work is open (req-x-retest after Dec 14; req-sim-official waits for DGS3MO), so the priority-3 items come next.

## 2026-12-01 01:25 ET: unanswered-fd4918a971 (unanswered, priority 3): do analyst upgrades on the fuel names (LEU, CCJ, NXE, UEC) give a multi-day edge after costs? FINISHED
- **Why this one:** no priority-5 or -4 work is doable (req-x-retest waits until Dec 14; req-sim-official waits for DGS3MO). The priority-3 requests are all waiting on dates (req-conference-calendar ~Dec 14, req-bigtech-transcripts for Oracle's notice ~Dec 2, req-calendar-history ~Dec 10, req-claims-log is a standing job until the Jan grading), and the 22:30 run named this item next.
- **Events (12 dated broker upgrades, 2016-26):** CCJ 2017-01-12 BofA, 2017-02-14 BMO, 2018-07-26 TD, 2018-09-27 BMO, 2021-11-03 BofA, 2022-03-31 BMO, 2026-07-27 UBS (new, web); LEU 2021-12-21 Roth, 2022-08-08 Roth, 2026-11-06 Roth + Canaccord (one day); NXE 2022-04-11 RBC 09:01 ET (new, web), 2026-11-16 Morgans. None dated for UEC. Read from memory/analyst_grades.json and analyst_actions.json (files only, no Yahoo call) plus the web.
  - 14 MarketBeat / The Fly pages checked one by one: only 5 were true broker upgrades. Five "analyst upgrade" headlines were price-target raises only (CCJ 2025-06-11, 2025-06-23, 2026-03-09; NXE 2025-09-26, 2025-10-14), one was a quant screen (Wall Street Zen, CCJ 2025-10-06), three were Zacks-labelled "strong-buy" with no prior rating (UEC Goldman 2025-08-12, CCJ Truist 2026-07-13, LEU Northland 2025-07-07), left out. **Lesson for the radar: a MarketBeat "upgrade" headline is not an upgrade.**
  - Three true upgrades had no date on the page (CCJ Cantor Hold->Buy, CCJ TD Buy->Action List Buy, UEC Canaccord Spec Buy->Buy); left out rather than guessed.
- **Test** (research/round103_hunt_fuel_upgrades.py, official daily data; entry at the action-day close, 0.2% cost, t on days, 2016-20 / 2021-26):
  - Day 0 (not tradeable, most upgrades come before the open): +6.4% vs SPY (4 days) / +6.6% (8 days, t 2.9).
  - After: 5 sessions vs SPY -2.5% (t -0.65) / -4.4% (t -2.22, 1 of 8 up); 10 vs URA +0.8% / -3.8% (t -2.1); 20 vs SPY -8.6% / -5.2%.
  - Independent check, other core names (UUUU, BWXT, CEG, VST, TLN, OKLO, SMR, NNE; 10 / 20 days): day 0 +1.2% / +4.4% (t 4.4); 5d vs SPY -1.2% / +0.2%; 20d vs URA -3.0% / +4.0% (halves flip).
  - Luck check: family analyst_actions (new), 12 variants, bar 2.23. Nothing clears it in both halves, buying or fading. Trials inbox entry hunter-2026-12-01-fuel-upgrades.
- **Verdict: rejected.** An upgrade on a fuel name is a day-0 event; don't let the radar treat it as a multi-day buy trigger. Matches the desk fact "News and filings that do NOT predict our stocks". Caveat: LEU 2026-11-06 was also its results day.
- **Data gap (not new, no free fix found):** Canadian brokers' rating changes on NXE, UEC and DNN are missing from every free history we hold (Benzinga via Alpaca keeps ~7 months; the older table has almost no Canadian firms). No official source exists for broker ratings; the only routes are paid feeds, so nothing was added to sources.json.
- Sources: https://quantisnow.com/insight/nexgen-energy-upgraded-by-rbc-capital-mkts-2703340, https://www.marketbeat.com/instant-alerts/cameco-tsecco-upgraded-to-buy-at-ubs-group-2026-07-27/, https://www.cnbc.com/2021/11/03/uranium-name-cameco-a-bet-on-nuclear-power-jumps-after-bank-of-america-upgrade.html, https://www.tipranks.com/news/the-fly/cameco-upgraded-to-buy-from-hold-at-cantor-fitzgerald, https://www.tipranks.com/news/the-fly/cameco-upgraded-to-action-list-buy-from-buy-at-td-securities, https://www.tipranks.com/news/the-fly/uranium-energy-upgraded-to-buy-from-speculative-buy-at-canaccord-thefly, https://www.marketbeat.com/instant-alerts/cameco-nyseccj-trading-up-61-on-analyst-upgrade-2026-03-09/, https://www.marketbeat.com/instant-alerts/nexgen-energy-tsenxe-shares-up-17-on-analyst-upgrade-2025-09-26, https://stockanalysis.com/stocks/uec/ratings, https://benzinga.com/quote/UEC/analyst-ratings, https://benzinga.com/quote/NXE/analyst-ratings
- **Still open:** nothing for this item. Next runs: the thin cards (priority 3), then req-bigtech-transcripts run 2 once Oracle's date notice is out (~Dec 2).

## 2026-12-01 02:16 ET: thin_card-02c729a484 (thin_card, priority 3): index additions and removals for the core names. FINISHED for this pass (12 examples, card had 0)
- **Why this one:** nothing at priority 5 or 4 is doable (req-sim-official waits for DGS3MO, still not in data/daily at 02:10; req-x-retest waits until Dec 14). The priority-3 requests are waiting on dates (see the 01:25 entry), so the thin cards came next, as that run said. index_change was the thinnest that matters to every core name: 0 examples, thin for all 10. events.json was empty before this run.
- **Added 12 events to events.json** (card index_change; first-public date, evening releases counted from the next session):
  - VST 2024-05-06: joins S&P 500 (from MidCap 400). Announced 2024-05-03 18:04 ET.
  - VST 2024-11-04: joins the Dow Jones Utility Average. Announced 2024-11-01, time not printed (after the close inferred).
  - TLN 2025-05-27: on Russell's preliminary Russell 3000 additions list, posted 2025-05-23 after the close (May 26 holiday).
  - TLN 2025-08-26: joins S&P MidCap 400. Announced 2025-08-25 17:18 ET.
  - LEU 2026-07-02: joins S&P SmallCap 600. Public by 09:47 ET the same day (intraday release, so r0 is partly pre-news).
  - CEG 2022-01-27: joins S&P 500 on the Exelon spin-off. About 18:44 ET Jan 26 (inferred from the wire id). CEG has no regular-way prices before Feb 2, so expect no r0.
  - DNN 2021-03-15 and NXE 2021-03-15: added to the S&P/TSX Composite (review out Fri Mar 12 after the close).
  - NXE 2019-09-16: DELETED from the S&P/TSX Composite (review Fri Sep 13). The only removal found.
  - NXE 2025-12-05: added to the S&P/ASX 200 (ASX line; low weight for us).
  - UEC 2017-06-19 and UUUU 2018-06-18: Russell 3000 additions. Dates from the lists the companies cite; Russell's first preliminary list came a week earlier each year, so these two first-public dates may be a week late (said in each note).
- **Checked and found nothing to add:**
  - S&P/TSX reviews 2017-09, 2019-09 (TSX 60), 2020-06, 2022-03, 2022-09, 2024-06, 2024-12, 2025-12, 2026-06 and 2026-09: no uranium name added or deleted. The only hits were sub-index style changes (NXE and CCO out of momentum/high-beta sub-indices, Sept 2017), left out.
  - Russell 3000 additions lists 2024-05-24 (prelim) and 2026-11-13: none of our 13 names.
  - MSCI's November 2026 review summary: no names given; nothing usable.
  - S&P US release of 2026-09-04: none of our names.
- **Claims left out as unverified:**
  - "NexGen added to TSX 60" (Kalkine, 2025-07-23): no S&P release found, no date.
  - "Energy Fuels added to TSX SmallCap" (Dec 2025): secondary only.
  - "Energy Fuels removed from several Russell indexes" (Kalkine, July 2026): no list or date.
- **No examples found for CCJ or BWXT since 2016.** CCJ has been in the S&P/TSX 60 throughout. BWXT had no S&P 500 move.
- **Luck check:** none. No rule was tested; the VM computes the moves. Nothing added to the trial inbox.
- **Verdict:** the card goes from 0 to 12 examples (9 additions to big indices, 1 removal, 2 Russell additions). That is still thin per stock (NXE 3, VST 2, TLN 2, others 1), so the card stays thin; the VM can now give it a pooled read.
- **Sources:** the URLs in each events.json entry; also https://www.spglobal.com/spdji/en/documents/indexnews/announcements/20260605-1483742/1483742_2026-06-05compositereview-pr.pdf, https://www.spglobal.com/spdji/en/documents/indexnews/announcements/20260904-1484997/1484997_2026-09-04compositereview-pr.pdf, https://spglobal.com/spdji/en/documents/indexnews/announcements/20220304-1450346/1450346_2022-03-04compositereview-pr.pdf, https://spglobal.com/spdji/en/documents/indexnews/announcements/20241206-1475785/1475785_2024-12-06compositereview-pr.pdf, https://www.lseg.com/content/dam/ftse-russell/en_us/documents/other/ru3000-additions-preliminary-20240524.pdf, https://www.lseg.com/content/dam/ftse-russell/en_us/documents/other/ru3000-additions-20261113.pdf, https://www.msci.com/downloads/web/msci-com/indexes/quarterly-index-review/insights-from-msci-november-2026-index-review.pdf
- **Still open:**
  - More history needs the Russell 1000/2000 move lists (rank-day tier changes) and MSCI's per-name lists, neither of which search surfaces. A later run could look for the companies' own "joins Russell 2000/1000" releases for LEU, UEC, OKLO and SMR (2020-2026).
  - Next run: thin_card-f648a97056 (13D/13G stakes, 18) or thin_card-27100a970e (coverage after an offering, 11), the next thinnest. Or req-bigtech-transcripts run 2 once Oracle's date notice is out (~Dec 2).

## 2026-12-01 03:16 ET: thin_card-d35afdcdc5 (thin_card, priority 3): Sprott trust buying days for the sprott_purchase calendar card. FINISHED for this pass (card 9 -> 18 dated days)
- **Why this one:** nothing at priority 5 or 4 is doable (req-sim-official waits for DGS3MO; req-x-retest waits until Dec 14). The priority-3 requests still wait on dates: Oracle's results-date notice is not out yet (searched: last year's came Dec 2), FERC/PJM ~Dec 10, conferences ~Dec 14, claims grading Jan. Among the thin cards, sprott_purchase was the thinnest that touches every uranium name: 9 dated days in mechanics.hunter_dates(), and memory/intel/sput.json only starts 2026-11-23 with no buying since.
- **Queue note for the VM:** the three calendar cards (sprott_purchase, agency_day, political_day) still say "0 dated days" in queue.json, but mechanics.hunter_dates() already counts agency_day 129, political_day 28 from req-calendar-history entries. Those items can only close when a result names their own id in "for", so the 0 is the count from when they were queued, not today's.
- **Added 17 calendar.json entries ("for": "thin_card-d35afdcdc5"), 9 confirmed with an exact buying day** (script research/hunt_sprott_days_run1.py; the last two were added inline, same format):
  - 2025-10-01: 400,000 lb on Wednesday (mining.com, story dated Oct 2 in the Northern Miner archive). Holdings ~72.4M lb.
  - 2025-10-07: 160,000 lb at US$80/lb, "last Tuesday" (FNArena, Oct 14 2025). Holdings 72.9M lb.
  - 2025-12-09: 100,000 lb at US$77, back in the spot market (FNArena, Dec 16 2025).
  - 2025-12-19: 100,000 lb at US$81 after more capital raising (FNArena, Jan 20 2026, exact date printed).
  - 2025-12-30: 50,000 lb (same page, exact date). Year end 74.8M lb, US$58.9M cash.
  - 2026-01-02: 100,000 lb "on Friday" (mining.com; story dated Jan 5 2026 by the Northern Miner archive and IndexBox). The older req-etf-mechanics entry for this day was unconfirmed for lack of a story date; this one is confirmed.
  - 2026-01-22: final prospectus for up to US$2B over 25 months (FNArena, Jan 27 2026). A financing day, not a buying day; fits the existing Jan 26 US$1.0B ATM entry.
  - 2026-01-27: 500,000 lb on Tuesday (Northern Miner, Jan 28 2026); FNArena/TradeTech says 750,000 lb in eight deals at US$89-91.37. Day agrees, size disputed (said in the note).
  - 2026-01-29: about 1.4M lb at US$101-101.50 on Thursday (FNArena, Feb 3 2026, TradeTech); 2.5M lb that week; spot back above US$100.
  - **8 week-only reports, confirmed false** (mechanics ignores them; kept for context): weeks ended 2022-02-25 (>1.5M lb) and 2022-04-22 (500k lb, cash running short), 2024-04-12 (100k at US$88), 2024-10-18 (200k), 2024-11-07 (one deal, size not given), 2025-08-28 (50k), 2025-12-31 (100k at US$81.70), 2026-02-04 (250k; Q1 2026 buying 3.65M lb, holdings 78.4M lb).
- **Checked and found no exact buying day:** S&P Global Apr 26 2022 (weeks only); FNArena Feb 14 2023 ("again active", no day); mutualfundguide Oct 2 2023 (sponsored, no day); Sprott's Uranium Update video Jan 2024 (only "four million pounds" in 2023, ~20M in 2022); sprottetfs Sep 2023 monthly report; Sprott's Dec 2022 investor deck; mining.com Sep 8 2021 (no day); Trackinsight "resumes buying spree" (no year on the page); marketscreener "Uranium Week: Contango" Oct 3 2022 (1M lb in September 2022, no day); the Northern Miner archive page 2 (no dates). etftrends failed to load.
- **Useful context, not calendar days:** Sprott agreed with its regulator in early January 2024 to buy no more than 9M lb a year in the spot market for 2024-25 (Ciampaglia, https://sprott.com/insights/sprott-uranium-update-2024/). May 12 2025: US$25.55M private placement for running costs, not for buying (https://sprott.com/investor-relations/press-releases/sprott-physical-uranium-trust-raises-us-2555-million-through-non-brokered-private-placement/).
- **Luck check:** none. No rule was tested; the VM computes the moves. Nothing added to the trial inbox.
- **Verdict:** the card goes from 9 to 18 confirmed days. 13 of the 18 fall in Jun 2025 - Feb 2026, so any read is mostly one buying cycle. 2022-2024 is still the hole: trade press reports those years by week or month, not by day.
- **Still open:**
  - The real fix for history is Sprott's own daily holdings: the SPUT page publishes pounds held every day, and memory/intel/sput.json has logged it only since 2026-11-23. A past series would need an archive of that page (e.g. the Wayback Machine's snapshots, read through search results only) or the annual/interim reports (totals only). Not tried this run.
  - Next run: thin_card-f648a97056 (13D/13G stakes, 18) or thin_card-27100a970e (coverage after an offering, 11). Or req-bigtech-transcripts run 2 once Oracle's date notice is out (~Dec 2).
- **Sources:** https://www.mining.com/?p=1189732, https://fnarena.com/2025/10/14/uranium-week-price-frenzy-fades/, https://fnarena.com/index.php/2025/12/16/uranium-week-sprott-buying-asx-upgrades/, https://fnarena.com/index.php/2026/01/20/uranium-week-2026-off-to-the-races/, https://www.mining.com/sprott-kicks-off-year-with-100000-lb-uranium-buy/, https://fnarena.com/index.php/2026/01/27/uranium-week-no-shortage-of-bullish-sentiment/, https://www.northernminer.com/news/sprott-soars-on-500000-lb-uranium-buy/1003886971/, https://fnarena.com/2026/02/03/uranium-week-back-above-us100lb/, https://secure.northernminer.com/company/sprott-physical-uranium-trust/, https://www.spglobal.com/market-intelligence/en/news-insights/articles/2022/4/uranium-prices-slump-14-on-slowdown-in-purchases-by-canadian-trust-69966241, https://fnarena.com/index.php/2024/04/16/uranium-week-much-to-discuss/, https://fnarena.com/2024/10/22/uranium-week-battle-royal-shorts-versus-sprott/, https://fnarena.com/2024/11/12/uranium-week-trump-cameco-nextdc/, https://www.mining.com/sprott-buys-50000-lb-for-5b-uranium-trust, https://www.mining.com/sprott-uranium-buying-hits-milestone-but-spot-price-falls
