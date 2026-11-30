# X test: would reading X beat our sources? (for: req-x-test)

Status: DONE (run 1: 2026-11-29 22:40 ET; run 2: 2026-11-29 23:40 ET). 12 cases, 6 inside the 8-week window; verdict at the bottom.

## Method

1. Find news stories from the last 8 weeks (Oct 5 - Nov 30, 2026) that cite an X post about our stocks or the sector.
2. Take the post's time from its ID where the story links it: `ms = (id >> 22) + 1288834974657` (UTC). X itself is never opened.
3. Compare with the first time our sources had the same story:
   - `state.json news_feed` (minute stamps, only Nov 25-30), `memory/intel/items.json` (publication times, from Nov 17),
   - `memory/archive/headlines/*.json` (day stamps, back to 2019; the earliest our Google News layer could have had it).
   - `data/vault/*.jsonl.gz` `seen` times: the folder does not exist in the repo copy yet, and `news_latency` in state.json is empty, so minute-level "seen" comparisons are only possible from Nov 25 on.
4. Count, per account, how often it was first and by how long. Shortlist = accounts first 3+ times.

Search engines used here don't index x.com posts (site:x.com returns news pages, not posts; one stray post surfaced). So the only route is news stories that quote posts, and most quote them without a link or ID.

## Cases so far

| # | Story | X post (account, time) | How we know the post time | Our first record | Who was first |
|---|-------|------------------------|---------------------------|------------------|---------------|
| 1 | Hinojosa says new data centers stay paused until Texans have protections; Musk tie-up "on our terms" (VST, NRG, CEG, TLN) | Sawyer Merritt clip of the CNN interview, 2026-11-06 01:15 UTC (20:15 ET Nov 5); Kobeissi Letter, ~01:30 UTC Nov 6 | FourWeekMBA live page (no link or ID) | Archive Nov 5: The Hill, Reuters, Data Center Dynamics ("promises continued data center moratorium") | **Us**, by hours. The X posts relayed CNN after the wires had the pledge |
| 2 | Hinojosa campaign video promising a moratorium on all data-center approvals | Hinojosa's own post, 2026-10-22 (day only) | Texas Tribune via FourWeekMBA (no link) | Archive Oct 19 (Texas Monthly, Texas Tribune) and Oct 22 (San Antonio Report) already had the data-center fight and the Abbott pause | **Tie / no edge**. Her stance was public before the video |
| 3 | Musk: "Data centers in space looking pretty appealing right now" after the midterms | Musk post, ~Nov 4-5 (no link) | ROIC.ai, IBTimes, Daily Wire quote it without a link | Archive Nov 4: CNBC "AI data center stocks and Musk's SpaceX decline as Texas governor result raises risks" | **Not tradeable**. A reaction to a move that had already happened, not news |
| 4 | Rep. Jeff Hurd's post on the congressional visit to Energy Fuels' White Mesa mill (UUUU) | Hurd post (no link, no time) | Stocktwits story; its byline date (Mar 2026) conflicts with its body, so it falls outside the 8-week window | n/a | **Out of window**, kept as an example of the kind of post that can move UUUU (politician visit before any release) |
| 5 | Sam Altman congratulates Oklo on Groves reaching criticality (OKLO) | @sama, **2026-08-07 16:29:18 UTC** | Post ID 2085765236876046500, linked by Newsquawk (feed 16:30 UTC) | Archive Aug 6: Bloomberg "US Says Oklo's Small Nuclear Reactor Reaches 'Criticality'", Canary Media | **Us**, by about a day. Out of window (Aug) |
| 6 | Musk on the SpaceX Q3 call: AI is limited by power and cooling, not chips (BE, CEG, VST, TLN, OKLO) | @StockSavvyShay (Shay Boloor), **2026-10-21 00:19:42 UTC** (20:19 ET Oct 20), again 09:04:56 UTC | Post IDs 2112700319079809076 and 2112832498447392791, linked by Stocktwits (21:23 ET Oct 20) | Archive Oct 22 (TIKR, "Musk says AI is short on power") | **X, by about 1-1.5 days**, but as a relay of a public earnings call that our sources don't cover. Oct 21: BE +7.1%, CEG +4.6%, VST +3.9%, TLN +2.9% (shared with case 7) |
| 7 | Trump: big data centers are "mandated by me to make their own electricity" and should pay neighbors a "dividend" (CEG, VST, TLN, BE, GEV) | **Truth Social, not X**: @realDonaldTrump, **2026-10-21 05:37:08 UTC** | Truth Social post ID 117477279556215047 (Mastodon-style ID, ms = id >> 16); Newsquawk feed 05:38 UTC | **Nothing** in our archive, intel or feed | **Truth Social; we missed it.** Same day as case 6, so the Oct 21 rally can't be split between the two |
| 8 | Trump: towns that reject data centers "kill the Golden Goose" | Truth Social, Aug 31 2026; relayed on X by @KobeissiLetter the same day | Longbridge (no IDs) | Nothing in our archive | Truth Social; we missed it, but prices barely moved (CEG -0.7%, BE -2.1%). Out of window |
| 9 | DOE's $200M push with Oklo, X-energy, Microsoft and Nvidia (Bloomberg, internal document) | @KobeissiLetter, 2026-07-21 22:12:00 UTC (a China-has-39-reactors context post) | Post ID 2079690884300296389, linked by Stocktwits | Nothing Jul 21-22 (we missed the Bloomberg story; our next Oklo item is Jul 23) | **Bloomberg**, not X. Kobeissi added context after the story. Out of window |
| 10 | Energy Secretary Chris Wright on X: "you're going to truly see the launch of the nuclear renaissance" | Wright's own post, Jul 14 2025 (time not given; Investing.com story at 14:22, zone not shown) | Investing.com, quoted without a link | Nothing in our archive that day | **X, original official post.** OKLO +11.3%, SMR +12.4%, CCJ +3.4% that day (SPY +0.2%). Out of window (2025) |
| 11 | Holtec pulls its IPO; TEPCO Kashiwazaki-Kariwa (embeds in a zerohedge piece) | Unknown accounts, 2026-09-29 16:06 UTC and 2026-09-30 03:12 UTC | Embed IDs 2104965952286736693 and 2105133743639769241 | We never had the Holtec IPO story (no headline at all) | **Wires** (Bloomberg/BGov, S&P, Semafor Sept 22-24), not X. Out of window |
| 12 | "Nuclear stocks finally soaring" | @zerohedge, 2026-11-06 19:43:17 UTC | Post ID 2118791350808437002 | Moves were on our prices the same day | **Not tradeable**: commentary on a move in progress |

Checked and found no X citation: Northern Miner "Uranium stocks rally as Huang returns to Nvidia" (Nov 23; driver was Nvidia's 8-K press release, which our intel had at 15:11 UTC), Newsweek "Texas hits brakes on data centers" (Nov 6), 24/7 Wall St. Energy Fuels 1M-lb campaign (Nov 23; driver was the PR Newswire release, which our intel had at 11:18 UTC), Sri Lanka Guardian short-seller piece (Aug, out of window). Not readable: tech-insider.org (client error), zerohedge uprate piece (redirect loop).

Checked in run 2 with no X citation (or none with a time): Stocktwits on Oklo's Groves-1 DOE clearance (Nov 11), the House Ratepayers Protection Act rally (Sept 17), the NSTM-3 space-reactor memo (Apr 16), TIKR on Mistral's CEO (Nov 9), XTB's nuclear sell-off note (Sept 22), Protos on the Vistra loan (Oct 5), and zerohedge's term-price piece.

**Tally.** Inside the window (Oct 5 - Nov 30; cases 1, 2, 3, 6, 7, 12): X first 1 time (a relay); us first 1; tie 1; not tradeable 2; Truth Social post we missed 1. All 12 cases: X first 2 times (1 original official post, 1 relay); us or the wires first 4; tie 1; not tradeable 2; Truth Social posts we missed 2; undated and out of window 1.

Beats per account (all 12): @StockSavvyShay 1 (relay of an earnings call), Chris Wright 1 (original, 2025), @KobeissiLetter 0 (2 relays, both after the wires), @sama 0, Sawyer Merritt 0, @zerohedge 0. **No account is first 3+ times.**

## What it would cost (official X API price page, read 2026-11-29)

- X moved to pay-per-use with no subscriptions: **$0.005 per post read**, $0.010 per user lookup, capped at 3 million post reads per month (more needs Enterprise, price on request). A post already charged isn't charged again within the same UTC day, so polling a timeline every few minutes costs about the same as reading each new post once.
- Cost formula for a shortlist: accounts × posts per day × 30 × $0.005. Example: 10 accounts averaging 15 posts a day = 4,500 posts ≈ **$22.50 a month**; 25 busy accounts at 40 a day = 30,000 posts ≈ $150 a month.
- No free read tier is listed (only a one-time $20 credit after a first purchase). Any spend needs Faudel's OK under the money rule; nothing has been signed up for.
- Source: https://docs.x.com/x-api/getting-started/pricing

## What the cases say

- The X accounts that news stories cite are relays (Kobeissi, Sawyer Merritt, Shay Boloor, zerohedge). They repost TV, wires and calls, usually after our sources have the story.
- X was first, with a real price move, only when **an official posted the news himself** (Wright, Jul 14 2025: OKLO +11%, SMR +12%). Or when it relayed **an event our sources don't watch**, the SpaceX earnings call (Oct 20-21, 2026).
- The biggest official post in the window wasn't on X at all. Trump's Oct 21 "make their own electricity" order went up on **Truth Social** at 05:37 UTC, before a day when CEG rose 4.6% and VST 3.9%. We had nothing on it. The X API can't read Truth Social.
- Our real gaps are the same as in the inbox test: official channels and events, not X personalities. They are (1) Truth Social posts by the President, (2) earnings-call remarks by big power buyers (SpaceX, Tesla, Nvidia, the hyperscalers) and (3) the Bloomberg stories we miss (the $200M DOE document, Holtec's IPO).

## Optional cheap version (only if Faudel wants a hedge)

An officials-only X list: the Energy Secretary, DOE, NRC, the White House and the Interior Secretary, plus @StockSavvyShay as a fast call relay. That's about 6 accounts at about 8 posts a day, so about 1,400 posts a month, or **about $7 a month** at $0.005 a post. The handles need confirming from DOE/NRC/White House pages, not from X. It would have caught 1 of the 3 market-moving official posts we found (Wright), and none of the Truth Social ones. Money rule: needs Faudel's yes.

VERDICT: not worth paying for yet. No X account beat our sources 3+ times in 12 cases (6 in the window); the one time X was first in the window it was relaying a SpaceX earnings call. Shortlist: none qualifies. The only version worth considering is an officials-only list (Energy Secretary, DOE, NRC, White House, Interior, plus @StockSavvyShay), about 6 accounts and ~45 posts/day, about $7/month. Fix first, free: Truth Social coverage and megacap earnings-call remarks (see sources.json). Re-test after Dec 13 with the vault's seen times.
