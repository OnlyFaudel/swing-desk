# Reddit (and 4chan) test: is the crowd ever first on our stocks? (for: req-reddit-test)

Status: DONE (run 1: 2026-11-30 08:15 ET). Verdict at the bottom.

## Method

1. List the big single-stock moves in our names over the last 8 weeks (Oct 2 - Nov 27, 2026): every day with |move| >= 8%
   in `memory/price_events.json` for CCJ, NXE, UEC, DNN, UUUU, LEU, BWXT, CEG, VST, TLN, OKLO, SMR, NNE (27 moves), plus
   the CCJ -7.9% Oct 30 radar spot.
2. For each move, look for crowd chatter that came BEFORE the move and before our news had the story:
   - ApeWisdom mention counts (WallStreetBets, r/stocks, r/investing, 4chan and more): the bot's own hourly log
     (`data/social/2026-11.csv`, column `reddit_mentions_24h`, from intel.py's free ApeWisdom pull), and ApeWisdom pages
     surfaced by search.
   - Reddit threads that search results surface, with their posting times.
   - News stories that relay Reddit or WallStreetBets posts about our names.
3. Our side: the first record of the story in `memory/events.json` (SEC, NRC, Intel and Google News layers) and in
   `research/hunt/answers.json`.
4. Rules kept: Reddit and 4chan were never opened, nothing was logged into or scraped, and no unofficial reader was used.

## What could be seen, and what couldn't

- **Reddit threads: none surfaced in search.** Four targeted searches, including `site:reddit.com Centrus LEU` and
  `site:reddit.com uranium stocks UEC UUUU November`, returned **zero reddit.com addresses**. They returned only news, IR pages
  and aggregators. So, within Faudel's rules, Reddit post times can't be seen at all for this window.
- **ApeWisdom has no history.** Its public API gives only the current 24 hours plus a "24h ago" figure (fields: rank,
  mentions, mentions_24h_ago, upvotes). It has filters for all-stocks, wallstreetbets, stocks, investing, pennystocks,
  4chan and others, and updates about hourly (oanor.com's description of the ApeWisdom feed; a NexusFi listing says
  "free, no authentication"). ApeWisdom's own pages and terms did not come up in any search, so they weren't read.
  AltIndex shows a 24-hour snapshot too, with no per-ticker history.
- **The bot's own ApeWisdom log only starts Nov 29** (19 hourly snapshots, Nov 29 - Nov 30). So none of the 27 moves can
  be checked against mention counts.
- **What the log does show: our names sit at noise level.**
  - CCJ, DNN, UUUU: 1 mention per 24h in every snapshot.
  - UEC: 1 mention per 24h in 18 of 19 snapshots.
  - SMR: 1 mention per 24h once.
  - LEU, OKLO, NNE, NXE, BWXT, CEG, VST, TLN: never in ApeWisdom's top 500 (intel.py reads pages 1-5).
  - For scale: on Nov 30 AltIndex showed NVDA at 815 mentions per 24h, TSLA 337 and GME 160.
  - Caveat: the constant "1" over 24 hours may be a stale value, so the VM should check it (see the data request).

## Cases

| # | Move | Crowd chatter found (time) | How we know | Our first record | Who was first |
|---|------|----------------------------|-------------|------------------|---------------|
| 1 | CEG +12.3%, TLN +12.4%, VST +10.8%, Oct 6 2026 (Google's power deal with Constellation) | Stocktwits retail sentiment "extremely bullish" for CEG, VST, OKLO "at the time of writing" | Stocktwits article, Oct 6 2026 14:31 ET, written after the jump | VST 8-K Oct 5 (contract_deal); the deal was company news | **News.** No Reddit sign before the move |
| 2 | LEU +17.5%, Oct 6-Nov 6 group moves (LEU, VST Nov 6; LEU, UEC, UUUU, CEG Nov 9) | No Reddit or ApeWisdom record of any kind | Searches return Motley Fool, Nasdaq and Stocktwits pieces only, all after the moves | answers.json: group relief rally after the Nov 4-5 sell-off (medium confidence) | **No crowd signal visible.** It can't be checked without history |
| 3 | VST -13.8%, TLN -8.5%, Nov 4 (midterm result, Texas data-center pause) | None found | Search | answers.json: election-night race calls, Reuters premarket 08:40 ET | **News** (election results) |
| 4 | UUUU -10.0%, Oct 14 (424B5 share offering filed Oct 13) | None found | Search | SEC 424B5 Oct 13 | **Filing** |
| 5 | UUUU -9.5%, Nov 20; UUUU +9.6%, Nov 27 | None found | Search | Intel: $725M US loan pact (Nov 20); World Nuclear News and Mining Journal on White Mesa restarting (Nov 24) | **News** |
| 6 | UEC +10.2%, Nov 23 | None found | Search | Intel Nov 23 had a Wyoming uranium item (Cowboy State Daily: a cyber breach halting operations and stock trading at a Wyoming uranium company), which is not clearly the cause of a +10% day. The cause wasn't checked further | **No crowd signal visible.** The cause is unconfirmed |
| 7 | The other 15 moves (UUUU Oct 7, Nov 5, Nov 16; LEU Oct 14, Oct 16, Nov 2, Nov 20; DNN Oct 15; VST Oct 22; UEC Nov 5; CCJ Oct 30; TLN Nov 23) | None found | Search | Mixed: SEC filings, NRC reactor status, sector sell-offs, or nothing (CCJ Oct 30 and VST Nov 6 are open "unanswered" items) | **No crowd signal visible** |

### Older cases found through news relays (outside the 8-week window, kept as examples)

| # | Story | Crowd chatter (time) | How we know | Who was first |
|---|-------|----------------------|-------------|---------------|
| A | Uranium miners' meme run, Sept 2021 | WallStreetBets piled into uranium miners while the Sprott trust was buying | Fortune, 2021-09-14 | **Sprott's buying** came first; Reddit amplified it |
| B | UUUU +5.95% premarket, Oct 15 2025 (Army microreactor plans) | Tiger says UUUU was "one of the most-discussed stocks" on WallStreetBets, and the buzz "coincides with" the move | Tiger Brokers, 2025-10-15 12:02 UTC | **Tie / unclear.** The story says "coincides", not "before" |
| C | OKLO, Feb 19-20 2026 | r/wallstreetbets post "OKLO Round 3: The Path to $250" pushed Reddit sentiment to 88 | 24/7 Wall St, 2026-02-25 (dates only, no post time) | **No price move tied to it.** OKLO was down 24% that month |
| D | CCJ -6%, Nov 6 2025 | An r/stocks post with 82 upvotes; Reddit sentiment "held firm" at 62-81 | 24/7 Wall St, 2025-11-06 | **After the move** (a reaction, not a lead) |

## Answer

- Over the last 8 weeks, no case shows Reddit or 4chan ahead of a move in our stocks. Every relayed crowd reading came
  after the move or at the same time. In every move with a known cause, a filing, a company release or the election came first.
- I can't fully rule it out for this window, because:
  - search engines here don't surface Reddit threads;
  - ApeWisdom keeps no history;
  - the bot's own mention log only started on Nov 29.
- Signs that it doesn't matter for our names:
  - Our names get about 0-1 mentions per 24h on ApeWisdom, against hundreds for the meme names.
  - The only well-documented "crowd" episode in uranium (Sept 2021) followed Sprott's buying, and the desk already tracks that.
- The only way to settle it is going forward: log every ApeWisdom filter that matters (all-stocks, wallstreetbets and 4chan)
  for all our tickers each hour, and re-test once 8 weeks of history exist. A spike counts only if it comes before both the move and our first news.
  See sources.json (for: req-reddit-test).

VERDICT: no. In the last 8 weeks Reddit/4chan were never shown to be first on our stocks (27 big moves; every known cause was a filing, a company release or the election, and every relayed Reddit reading came after the move), and our names sit at 0-1 ApeWisdom mentions a day. Don't pay for anything, and no Reddit API key is needed. Keep the free ApeWisdom pull, add the 4chan and wallstreetbets filters and all pages to the hourly log, and re-test around 2027-01-25, when 8 weeks of the bot's own history exist.
