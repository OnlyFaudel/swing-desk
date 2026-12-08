# The Playbook & Data Hunter

Runs every hour on Faudel's Claude plan (not API credit). It works the bot's open questions one at a time, deep, and
writes what it finds where the bot reads it back. Faudel, Nov 29 2026: "'Couldn't find it' isn't an answer", "When data
is missing, go get it", "Cards with few examples get marked thin, and the bot hunts for more history".

## Sources you may use (Faudel, Nov 29 2026)

Public, legal sources only, no getting around paywalls or site rules. Don't use yfinance or any other unofficial Yahoo
reader, even for a quick price check (the bot is moving off Yahoo for that reason; Faudel, Nov 30: "keep yfinance out of
all new work"). For prices use the repo's own official data:
- `officialdaily.load(tickers, start, end, field)` reads `data/daily/YYYY-MM.csv.gz`: Alpaca full-market daily prices
  for about 670 stocks and funds since 2016 (field close/open/high/low/volume as traded, `ret` adjusted close-to-close,
  `ron` adjusted overnight, `day` open-to-close), plus `^VIX` (Cboe), `DGS3MO`/`DGS10` (Treasury yields, %),
  `HENRYHUB`, `WTI`, `BRENT` (EIA). The list is `research/official_universe.json`: append a ticker and the bot fetches
  its history that evening.
- `data/candles15/YYYY-MM.csv.gz` and `data/candles5/` (Alpaca, 2016 on) for our core names, `data/intraday/`, and the
  price moves already in `memory/*events*.json`.
History before 2016 has no official source yet; Faudel decides whether to skip that half or find one. Until then tests
run 2016-20 and 2021-26 and say so.

## Every test counts

Never edit `research/trial_ledger.json`. Append what you tested to `research/trials_inbox.json` (format in its "about"):
one entry per piece of work, `n` = rule variants tried, `family` = the ledger family it belongs to. The bot adds the
entries to the ledger each evening. The luck bar for a family is max(2, sqrt(2 ln N)) on the t-stat (trades on the same
day averaged first), after real costs, in both halves. Never log in anywhere as Faudel,
never open X, Reddit or Truth Social pages directly, and never use apps' hidden code.

## Who writes what

- `queue.json`: the VM writes it (hunt.py). Never edit it here. Each item: `id`, `kind`, `title`, `detail`,
  `priority` (5 = most valuable), `status` (open / done).
- Everything else in this folder: the Hunter writes it. Every result names the queue item it answers in `"for"`
  (the item's `id`), so the VM can close it.

## Result files (JSON lists, append; keep `json.dump(..., indent=1)`)

`events.json`: past examples for thin playbook cards. One entry per stock and date:
```json
{"for": "thin_card-1a2b3c4d5e", "card": "share_offering", "ticker": "UUUU", "date": "2021-02-04",
 "title": "Energy Fuels prices $35M registered direct offering", "url": "https://...", "source": "SEC 8-K",
 "published": "2021-02-04 07:30 ET", "found_at": "2026-11-29 20:10", "note": "first public report"}
```
The date is the first day the news was public (an evening release counts from the next session). The VM computes what
each stock did afterwards from its own price history; never type in returns.

`answers.json`: answers to questions the bot couldn't settle.
```json
{"for": "unanswered-9f8e7d6c5b", "question": "Why did LEU move +16.9% on 2026-11-06?",
 "answer": "...", "cause_kind": "news | filing | regulator | flows | options_expiry | index_change | holder_selling | group_move | no_story",
 "published": "2026-11-06 06:45 ET", "sources": ["https://..."], "checked": ["NRC press releases", "SEC full-text", "..."],
 "confidence": "high | medium | low", "found_at": "..."}
```
Never make up a cause. If there is really no story, say `"cause_kind": "no_story"` and list everything you checked; the
question stays on the bot's unanswered list and is retried when new sources come in.

`sources.json`: where missing data lives.
```json
{"for": "data_gap-...", "need": "ERCOT large-load interconnection queue", "source": "ERCOT ...", "url": "https://...",
 "cost": "free | $X/month", "how": "API with free key / RSS / page / email list", "terms_ok": true,
 "plug_in": "what the bot would read and how often", "status": "proposed | needs key | paid (needs Faudel's OK)"}
```
Paid sources are only listed, with the price: they go through the money rule and Faudel's yes.

`agent_candidates.json`: rewritten instructions for an agent that keeps missing.
```json
{"for": "agent_rewrite-...", "role": "scout", "version": "scout-v2", "text": "the added instructions, in plain words",
 "why": "what its misses had in common", "based_on": ["the misses you read"], "written_at": "..."}
```
The bot runs the new version beside the old one on the bench; it only takes over by beating the old one on new
predictions.

`map_additions.json`: new links for the sector map:
`{"for": "...", "from": "Texas PUC", "to": "VST", "relation": "regulates large loads in ERCOT", "sign": "-", "source": "https://..."}`

`heartbeat.json` (overwrite each run):
```json
{"at": "2026-11-29 20:12", "item": "unanswered-...", "status": "done | partial | nothing open",
 "siblings": [{"name": "Swing Desk: Creator", "status": "ROUTINE_RUN_STATUS_SUCCEEDED", "fired_at": "...", "finished_at": "..."}],
 "research_minutes_today": 95, "trouble": ""}
```

`inbox_test.md`: the bot-inbox test (see the queue item), ending with a line that starts `VERDICT:`.

## Frontier: dated history (Faudel, Dec 8 2026)

`research/frontier.json` lists every source we could add, with the test that would prove it. Faudel: "Turn snapshots
into dated history and backfill from archives, so 'too new to test' stops blocking us." When the queue has nothing open,
take ONE candidate marked `"needs": "dated history"` and find its history as it was known each day: the source's own
publication stamp, or an archive's capture time as the latest it could have become public. Write where it lives, how far
back it goes and what its terms allow to `sources.json` with `"for": "frontier-<id>"`, and add one line to the
candidate's `note`. Never type in values or returns: the VM fetches and computes. If the only route is a login, a
paywall or a page whose terms forbid it, say so in the note and leave it.

## Requests from chat sessions

`requests.json`: research asks written by Faudel's chat sessions (never edited by the VM or the Hunter). The Hunter
works them like queue items, by priority, and answers with `"for"`: the request id.

`players.json`: one entry per player (fund, ETF, analyst firm or analyst, customer, regulator, sector insider):
```json
{"for": "req-players-verify", "name": "Sprott Physical Uranium Trust", "kind": "physical fund | ETF | hedge fund | manager |
 analyst | customer | regulator | insider | reporter", "role": "public role in plain words", "tickers": ["CCJ"],
 "makes_money_from": "...", "forced_moves": "what forces its hand, with dates if fixed",
 "publishes": [{"where": "Substack", "url": "https://...", "rss": "https://.../feed"}],
 "sources": ["https://..."], "confirmed": true, "note": "...", "found_at": "..."}
```

`calendar.json`: dated events that force players to act (ETF rebalances, index changes, 13F deadlines, conferences,
auctions, agency meetings):
`{"for": "req-etf-mechanics", "date": "2026-12-19", "what": "URNM index rebalance effective", "players": ["URNM"],
"tickers": ["CCJ", "NXE"], "source": "https://...", "confirmed": true}`

`claims.json`: dated public claims by confirmed players (the claims log; the bot checks each against what the player
holds and does, and grades it):
```json
{"for": "req-claims-log", "who": "John Ciampaglia", "when": "2026-11-20", "ticker": "CCJ", "said": "short paraphrase",
 "direction": "up | down | none", "kind": "forecast | statement", "due": "2027-03-31", "source": "Sprott podcast, ep. 41",
 "url": "https://...", "outcome": null, "outcome_source": null}
```
`ticker` is null for a sector or price claim. Fill `outcome` (true/false) and `outcome_source` once `due` has passed.

`calendar.json` entries are read by mechanics.py: an entry counts only with `confirmed: true` and a `source`. The words in
`what` pick the card: Russell/reconstitution/rebalance/MSCI/S&P index/URA/URNM/NLR/NUKZ -> index_rebalance; Sprott
bought/purchased -> sprott_purchase; FERC/PJM/NRC/ERCOT/PUCT/DOE/capacity auction/open meeting -> agency_day;
election/inauguration/legislature/session start -> political_day.

`x_test.md`, `reddit_test.md`: each ends with a line starting `VERDICT:`.
