# Bot inbox test (for: inbox_test-d897816185)

Run: 2026-11-29 19:10-19:35 ET, Playbook & Data Hunter. Free sources only; nothing was signed up for.

## What "our sources" means here

- `data/vault/*.jsonl.gz` does not exist yet (the vault started Nov 29 and has not rolled a day to GitHub). So the
  comparison uses the two records we do have: `memory/intel/items.json` (local + official collector, 1,394 items,
  **starts 2026-11-17**) and `state.json` `news_feed` (255 items, Nov 25-30). `news_radar.spots` has 5 open "cause not
  found" moves, all from Oct 30 - Nov 6, which is before either record starts, so they could not be tested.
- Those records keep each story's **publication** time, not the time we first saw it. "Late" below means the
  earliest copy in our record was published N days after the original story. That's a fair stand-in for feeds polled
  every 15 minutes, but not an exact one. The vault's `seen` field will fix this, so the re-test should use it.
- Usable test window: **Nov 17-29 (13 days)**. Anything earlier is marked "no record" and is not counted.

## Candidates

| Name | What it covers | Free? | Past issues online? | Archive URL |
|---|---|---|---|---|
| Heatmap AM | Daily climate/energy brief: nuclear, data-center power, PJM, Texas | Free (one issue showed a partial paywall) | Yes, each issue is a page with UTC time | https://heatmap.news/am (listing blocked to us; issues reached via search) |
| Canary Media Daily + regional (Midwest/Northeast/Southeast Energy News) | Clean energy, utilities, state policy | Free | Yes, but the Nov 2026 issues could not be read (fetches blocked) | https://www.canarymedia.com/newsletters |
| Megawatt News | Weekly power-sector roundup with links | Free (Buttondown) | Yes | https://buttondown.com/megawatt-news/archive/ |
| Axios Generate | Daily energy newsletter | Free | Per-issue pages only, no listing; no Nov 2026 issue found | (none usable) |
| NEI weekly newsletter | Nuclear industry group | Not stated | Newsroom has no dates, so it can't be tested | https://www.nei.org/news/news-archive |
| DOE Office of Nuclear Energy newsletter (GovDelivery) | DOE-NE news, blogs | Not stated; GovDelivery lists are normally free | Newsletter page last updated Jul 14 2026; NE news page has dated items | https://www.energy.gov/ne/office-nuclear-energy-newsletter |
| FERC eSubscription | Email on every filing or issuance in chosen dockets | No fee mentioned; needs a FERC Online (eRegister) account | Yes: eLibrary + meeting summaries | https://ferc.gov/esubscription |
| ERCOT market notices + TXANS alerts | Grid operator notices: large loads, emergencies, market changes | Free | Yes | https://www.ercot.com/services/comm/mkt_notices/archives |
| PUC of Texas | Large-load rules, open meetings | No email list found | Agency pages would not load for us | (none confirmed) |
| Company IR email alerts (Centrus, Cameco, NexGen, Denison, Energy Fuels, BWXT, Constellation, Vistra, Talen) | Each company's press releases | Free | Yes (IR press-release lists) | e.g. https://investors.bwxt.com/ir-resources/email-alerts, https://ir.talenenergy.com/ir-resources/email-alerts, https://www.nexgenenergy.ca/email-alerts, https://centrusenergy.gcs-web.com/shareholder-services/email-alerts, https://investor.vistracorp.com/email-alerts, https://denisonmines.com/contact/subscribe-for-updates/, https://www.cameco.com/contact-us/subscribe-to-our-mailing-list |

Note for ERCOT: on Nov 12 ERCOT retired its Emergency Alerts email list (notice M-B111226-01). Alerts now go through
TXANS on the Regroup platform (M-A110626-01).

## Comparison, Nov 17-29 (only stories that touch our stocks)

| Date | Story | Seen first in | Our earliest copy | Result |
|---|---|---|---|---|
| Nov 17 | ERCOT opens Large Load portal (M-A111726-01) | ERCOT notices | none | **missed** (VST) |
| Nov 20 | ERCOT: data-center developers can authorize release of their RFI data (M-B112026-01) | ERCOT notices | none | **missed** (VST) |
| Nov 20 | ERCOT: future implementation of 16 TAC 25.58 (M-A112026-01) | ERCOT notices | none | **missed** (VST) |
| Nov 19 and Nov 21 | DOE Sec. 202(c) emergency orders keeping Mid-Atlantic (PJM) plants available | Megawatt News Nov 22 (energy.gov) | none (0 hits for 202(c)/emergency order) | **missed** (CEG, TLN, VST) |
| Nov 20 | Texas Tech chair / Fermi America Project Matador (AP1000s, Amazon 600 MW) | Heatmap AM Nov 23 (Texas Tribune Nov 20) | none (0 "Fermi" hits, even though our Texas Tribune feed is on) | **missed** (CCJ/Westinghouse, VST context) |
| Nov 23 write-up | PUCT staff's standard large-load interconnection agreement, Project 59999 (comments due Dec 14) | law-firm alert (Troutman, Nov 23) | none | **missed** (VST) |
| Nov 18 | NY Governor releases the advanced nuclear master plan (5 GW) | regional press Nov 18; Megawatt News Nov 22 | WNN, Nov 23 10:55 | **~5 days late** (CEG owns NY plants) |
| ~Nov 19-20 | Senate passes the permitting bill 62-33 (nuclear amendments) | Heatmap AM Nov 20 08:31 ET | ANS, Nov 24 13:39 | **~4 days late** |
| ~Nov 20 | PJM proposes one annual study for generation plus large loads | Heatmap AM Nov 23 | E+E Leader, Nov 20 08:00 | we were **3 days earlier** |
| Nov 23 | Energy Fuels targets 1M lb more uranium | IR / PR Newswire | PR Newswire 06:15 | on time |
| Nov 23 | Westinghouse Canada awards BWXT AP1000 qualification contracts | bwxt.com media page | Business Wire 08:00 | on time |
| Nov 24 | NexGen grows high-grade subdomain at PCE | IR | TMX Newsfile / Yahoo 06:30 | on time |
| Nov 25 | NexGen 6th sustainability report | IR | SightLine, Nov 25 12:58 | on time |
| Nov 25 | Constellation completes Calpine PJM divestiture to LS Power | CEG newsroom (Nov 25; time not shown) | Google News/energynews.pro, Nov 26 07:33 | same or next morning (release time unverified) |
| Nov 23-24 | Huang returns to Nvidia; nuclear/uranium stocks rally, then reverse | Heatmap AM Nov 24-25 | Northern Miner, Nov 23 10:11 | on time |
| Nov 17 | Oklo-Centrus HALEU prepay (SEC filing) | Heatmap / IR | TradingView, Nov 17 16:43 | on time |

Also seen in the newsletters but outside the testable window or off our stocks (not counted): Ontario's Darlington
SMR running late and over budget (Heatmap, Nov 11, before our record starts; we had it Nov 20-23), Amazon named as
Fermi's 600 MW tenant (FT, Nov 16), Anthropic's gas-engine order (Nov 14), BWXT Cambridge expansion (Nov 12), Talen's
Guernsey 7-year PJM capacity deal (Nov 11), Google-Quaise geothermal PPA, Southern Co's capex plan, and the FERC Nov 19
meeting (nothing on RM26-4, EL25-49, co-location or PJM capacity).

## What the test says

- **Company news: no gap.** All 7 company releases in the window reached us the same morning through the wires, SEC
  full-text and Yahoo. IR email alerts would only duplicate them.
- **Grid operators, regulators and state policy: real gap.** We had none of the 6 relevant ERCOT/DOE/PUCT items and
  none of the Fermi story, and we were 4-5 days late on the NY nuclear plan and the Senate permitting vote. That's 6
  misses and 2 late in 13 days.
- **But email isn't the fix for most of it.** The ERCOT notices are on a public archive page. The DOE 202(c) orders
  are energy.gov articles. The NY plan and the Senate vote were in regional and political press that Google News
  indexes. The Fermi story was in the Texas Tribune, which we already poll; our query didn't include "Fermi". All of
  these can be plugged in as direct feeds on the VM, the same way as today's sources. That's cheaper than building a
  mail reader and a second account, and it keeps Faudel out of the loop. They are listed in `sources.json` for this
  item.
- **What only email gives us:** a curated daily brief (Heatmap AM caught 2 of the 8 misses/lates, and was 3 days
  behind us on another), and FERC docket alerts (nothing relevant happened in our dockets in the window). One data
  point each isn't enough to justify a new inbox.

VERDICT: not worth it yet. Company IR alerts add nothing, and the gaps we found (ERCOT notices, DOE 202(c) orders,
PUCT large-load rules, NY/state nuclear policy, Fermi/Matador) are on public pages the VM can poll directly; see
sources.json. Re-test in 2 weeks using the vault's `seen` times. If Heatmap AM or FERC eSubscription still beat us
then, the sign-up list for a separate bot Gmail is exactly: (1) Heatmap AM, (2) Canary Media Daily, (3) FERC
eSubscription for dockets RM26-4 and EL25-49 plus the PJM annual-interconnection filing once it is docketed, and (4)
ERCOT TXANS/Regroup alerts.
