# For Claude sessions working in this repo

- **Price files live in the private repo `OnlyFaudel/swing-desk-data`** (since Dec 2 2026: Alpaca's terms don't allow
  sharing their data): `data/daily`, `data/candles5`, `data/candles15`, `data/intraday`, `data/labs`, `data/orbsip`,
  `data/options`, `data/options_summary`, `data/vault`. Scheduled runs start with it already cloned at
  `../swing-desk-data`: link it with `python3 datarepo.py link ../swing-desk-data` before anything that reads prices
  (officialdaily.load, candles, the vault...) and before every test run (t6 and t8 replay real candles), and never call
  add_repo (scheduled runs don't have that tool). A chat session without the clone: attach the repo with the add-repo tool
  (read access), `git clone --depth 1 https://github.com/OnlyFaudel/swing-desk-data ../swing-desk-data`, then link it.
  officialdaily warns when the files aren't linked. If you can't link them, say so in one line of your log entry
  ("price files: not linked, <why>") and skip what needs prices rather than guess. Never copy price files into this
  repo, a page or anything public.
- **Scheduled research runs share Faudel's weekly Claude limit with his own chats** (Dec 3 2026). Work one item deep and
  end early when nothing is open: check your inputs first (open owner questions, your queue, what changed since your last
  log entry); if nothing is open, write one log line ("nothing open"), append your run line, push and stop. Stop by your
  time cap (Hunter 25 minutes; Night Shift, Creator, Explorer and Decision-Makers 15; weekly runs 60; the Improver keeps
  its own times) and leave the rest for the next run in your log. Last step of every run: append one line to
  `research/budget/runs.jsonl`: {"task", "start", "end" (New York time, "YYYY-MM-DD HH:MM"), "item", "result":
  "done|partial|nothing open", "changed": [files you changed beyond your own log and heartbeat]}; on a push conflict keep
  both sides.
- **Schedule watch** (Dec 5 2026): the VM tells Faudel when a scheduled run leaves no line in `research/budget/runs.jsonl`
  after its time cap (hunt.overdue). The times it expects are in `research/budget/schedule.json`: whoever changes a task's
  schedule changes its line there in the same push, and every run keeps the task's name in its run line.
- **Outside series come late** (Dec 7 2026; Faudel: "record when each one is really available, and make history tests
  and live rules use exactly that"). In `data/daily` a row dated D says what the value was on D, not that anyone had it
  on D: Cboe's file gets the VIX close after the evening run, EIA's spot prices come about a week late, the Treasury's
  yields the same afternoon. `officialdaily.AVAILABLE` has each series' delay in sessions and `data/daily/_arrivals.json`
  the measurements behind it. A test or rule that mixes ^VIX, DGS3MO, DGS10, HENRYHUB, WTI or BRENT with prices reads
  them with `officialdaily.known()` (not `load()`), and says so. The yields' history (2016 to Oct 2026) was missing from
  the files until the Dec 7 fix; a study from before that which "used" DGS10 or DGS3MO ran on empty columns.
- **Skill is an edge over holding the field** (Dec 7 2026; Faudel: "+189% only counts as skill if it beat holding
  them"). Round 160: as traded, no island beat holding its own field in either half of history. Every history test of
  an island or a child ends with `islandrun.vs_hold(spec, book, curve, data, cfg)`: report what holding the field made
  next to the slice, and judge the rule on timing (the days it picks) and picking (the stocks it picks) against the
  luck bar, by buy day, never on its trades' average alone (in a rising field every rule's trades average up).
- **Breeding code islands** (Dec 7 2026; Faudel: "Yes to breeding new species inside the Improver's and Hunter's runs,
  within the research budget. Breed mostly around new information (insider filings, event cards, power prices, fund
  flows) rather than new settings on the same price features, and track which kind of breeding produces islands that
  pass."). At most one child a run, and only when nothing more urgent is open. Write the child (what it does, why it
  should work, which kind of breeding) BEFORE testing, then `python3 research/galapagos/breed.py child.json`: it runs
  the history test, puts the child next to holding its field, turns copies away, records the trial and keeps the score
  by kind in `research/galapagos/breeding_log.json` (`--log` prints it, `--features` lists what a rule can use). Every
  child tested is a lab trial, born or not: no second version the same day because the first one missed. New
  information starts with the feature, not the rule: the Hunter finds a dated history of the information as it was
  known on each day, the Improver adds it to `pattern_lab.features` with a test, then one child on it.
- **Off Yahoo, call by call** (Dec 7 2026; Faudel: "judge each source on what it can actually have at that moment,
  decide by test which calls move"). `yfshim.GROUPS` (stock and ETF prices, option chains, crypto, the VIX's history)
  each move on their own five clean trading days (memory/sidebyside.json "streaks", counted from `yfshim.FAIR_SINCE`).
  Side sources (earnings dates, analyst actions, insider trades, holders, company numbers, the Asia nowcast, macro
  events) never move by themselves: read their misses, then `yfshim.move("<kind>", why)`. Code that chooses between
  Yahoo and an official replacement asks `yf.mode("<its kind>")`, never `yf.mode() == "official"`. If you change what
  a comparison judges, set FAIR_SINCE to that day: the count starts again. Nothing in the side-by-side log may carry a
  price or a count from Alpaca (it is in the public repo): percentages, dates and bar counts only.
- **Blueprint v2 and the Time Machine** (Dec 8 2026; Faudel: "Any commit shows what the desk knew at that moment. Use it
  to race AIs against each other on the same real days, keep the ones that are really better, and prove they aren't
  lucky."). The plan is Blueprint v2 (https://claude.ai/artifact/SHYi5H7pzyNtQYhBocatnn; v1 holds the map:
  https://claude.ai/artifact/LGUCFukGpYvPxiQbLNoTVr). The build spec is `research/timemachine/README.md`: read it before
  touching `timemachine/` or anything in the private repo. His fixed rules: trade only the 84 and learn from anything;
  proof before money (the luck bar out of sample, real costs, every test and contestant a trial; a test is swapped only
  for a stricter one); no future leaks (a frame holds only what existed before it); paper only, and contestants never
  touch Alpaca or a key; legal routes only, no raw prices in this repo and no private-data jobs in its Actions; spending
  inside the Time Machine workspace's limit; heavy work runs as code on the API credit and servers, never in a chat.
  Rounds are written down in `research/timemachine/rounds/` and committed before they run. Frames, answers and scores
  go to the private repo's `tm` branch, never its `main` (the VM saves price files there). The key is one Actions secret
  in the private repo (`TIME_MACHINE_API_KEY`): it is never asked for, pasted or stored anywhere else.
- **Collect everything; one ideas file** (Dec 8 2026; Faudel: "Collect everything. Information earns weight in decisions
  when the time machine shows it helped."). Nothing we collect overwrites itself; what may trade is still decided by
  proof. `research/frontier.json` lists candidate sources, models, servers and methods; `research/ideas.json` is the one
  ideas file (queued, testing, proven, benched: benched ideas stay, and are retested when new data arrives). Discover on
  the wide set (`research/official_universe.json`), trade only our 84. Free tiers that train on what we send get
  public-record text only (never Benzinga headlines or anything from Alpaca). A fifth of every round comes from outside
  his brief. Every Saturday report ends with "Beyond the brief": what was added that he didn't ask for, what was changed
  or dropped and why, and what's next in the ideas file. An example in an instruction shows the idea, never the answer:
  the AI islands' naming instruction gave one example and all five islands took it.
- **Pushing:** follow PUSHING.md (tests, then pushcheck; no code or config pushes 9:25 AM-4:05 PM on trading days, none
  while the VM's data jobs run).
- **History:** if `.history_rewrite.json` is at the top of the repo, the public history was rewritten on purpose; the full
  old history is in the private repo's `backup-public-history-*` branch.
