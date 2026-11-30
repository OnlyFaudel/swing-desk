# X test: would reading X beat our sources? (for: req-x-test)

Status: IN PROGRESS (run 1 of ~3, 2026-11-29 22:40 ET). No verdict yet; the closing line is written when the case count is big enough.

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

Checked and found no X citation: Northern Miner "Uranium stocks rally as Huang returns to Nvidia" (Nov 23; driver was Nvidia's 8-K press release, which our intel had at 15:11 UTC), Newsweek "Texas hits brakes on data centers" (Nov 6), 24/7 Wall St. Energy Fuels 1M-lb campaign (Nov 23; driver was the PR Newswire release, which our intel had at 11:18 UTC), Sri Lanka Guardian short-seller piece (Aug, out of window). Not readable: tech-insider.org (client error), zerohedge uprate piece (redirect loop).

Tally after 4 cases: X first 0 times; us first 1; tie 1; not tradeable 1; out of window 1. No account is near 3 beats.

## What it would cost (official X API price page, read 2026-11-29)

- X moved to pay-per-use with no subscriptions: **$0.005 per post read**, $0.010 per user lookup, capped at 3 million post reads per month (more needs Enterprise, price on request). A post already charged isn't charged again within the same UTC day, so polling a timeline every few minutes costs about the same as reading each new post once.
- Cost formula for a shortlist: accounts × posts per day × 30 × $0.005. Example: 10 accounts averaging 15 posts a day = 4,500 posts ≈ **$22.50 a month**; 25 busy accounts at 40 a day = 30,000 posts ≈ $150 a month.
- No free read tier is listed (only a one-time $20 credit after a first purchase). Any spend needs Faudel's OK under the money rule; nothing has been signed up for.
- Source: https://docs.x.com/x-api/getting-started/pricing

## Interim reading (not the verdict)

On the 4 cases found, X relayed stories our wires already had. The accounts that show up in news (Sawyer Merritt, the Kobeissi Letter) are fast relays of TV and wire headlines, not original sources. The place X could beat us is officials and executives posting first (the energy secretary, NRC, company CEOs, members of Congress visiting sites like White Mesa). None of those turned up as a beat in the window yet.

## Next run

- Find 10+ more cases in the window. Searches to run: "said in a post on X" / "wrote on X" with each of Oklo, NuScale, Centrus, Energy Fuels, Cameco, NexGen, Kazatomprom, Sprott, NRC, Chris Wright, Burgum, "data center"; Stocktwits and Benzinga "retail chatter" stories (they often quote X); the X-energy construction-permit story (TechCrunch, Nov 10); Nvidia/Huang Nov 17-23 posts.
- For each, look for an embedded post link (zerohedge and Benzinga embed them) to get the exact ID time.
- Use news_feed / intel minute stamps for anything after Nov 17.
- Then write the closing line with the shortlist and its monthly cost.
