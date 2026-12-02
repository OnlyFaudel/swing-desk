# Data-use audit

Faudel, Dec 1 2026: "Every week, list the data we collect that no decision uses yet (the vault, options chains, 1-minute
history, players, the licensing calendar, grid data, filings) and test whether it would have improved our calls. Wire in
what helps and bench what doesn't."

The Improver keeps this table each weekend: one or two datasets tested per weekend with the house rules and the luck bar
(trials in research/trials_inbox.json). "Reads it today" comes from searching the code for the dataset's path or module.
"Decision use" means something that changes a trade (entry, size, exit or veto); agents' context only nudges.

First pass: Dec 1 2026 (chat session, inventory only, nothing tested yet).

| Dataset | Where it lives | Reads it today | Decision use | Test to run | Verdict |
|---|---|---|---|---|---|
| News and filings vault | data/vault/ (news.py, radar.py, social.py, pages.py save into it) | nothing in the trading path; vault.stats for the page; vault.search exists but nothing calls it | none: storage only | Does a burst of first-seen headlines about one stock (vs its usual count) predict the next 1-5 days, after costs, both halves? | untested |
| Option chains after the close | data/options/, data/options_summary/ (options_rec.record, put_call_snapshot) | run.py records them; optspec.py prices live puts for the put book | live quotes only; the saved history feeds nothing | Do big put or call open-interest walls near the price, or the put/call skew, predict next week's move or its size? | untested |
| 1-minute and 5-minute history | bigdata (1-minute, VM), data/candles5, data/candles15, data/intraday | daytrade.py and daytrade_concepts.py (nightly research), misses.py (grading skips), spreadlab.py, orbsip.py | research and grading only | The day-trader concepts lab (38 exact rules, family daytrader_concepts) runs nightly: wire in only what clears its bar | testing (nightly) |
| Players: 13F funds, insiders, Congress | players.py, insiders.py, congress.py, house_trades.py (VM-only data stays on the VM) | news queue ranking (players.queue_rank, hold_back); the Saturday report's 13F copy record | ranks news; no trade rule | The 13F copy record (family fund_copy) is scored weekly; insider buying clusters were tested by the Creator (see desk facts) | partly tested |
| Licensing calendar | research/licensing/calendar.json, memory/licensing_*.json | jackpot.py (thesis bets on paper), event_watch alerts, the catalyst calendar | Jackpot paper bets only | Do our stocks drift up in the weeks before a dated NRC or CNSC milestone, and does a milestone done early move them? (event study on official prices) | untested |
| Grid data: EIA, ERCOT, PJM | memory/grid.json (latest only), bigdata/pjm (VM only) | plant.py puts the latest numbers in the agents' context | agents' context only; no history kept for ERCOT | Needs history first: save ERCOT hub day-ahead prices daily (the key is on the VM), then test power prices as a lead for VST, TLN, CEG | data request |
| SEC filings | news.py (source "SEC filing"), the vault ("filing") | the news pipeline (agents judge materiality), earnings_dates.py, bigtech.py (8-K exhibits) | agents' context; earnings dates | Do 8-K item types (e.g. 1.01 material agreements, 8.01 other events) predict 1-3 day moves for our stocks after costs? | untested |
