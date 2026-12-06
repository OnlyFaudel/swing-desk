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
- **Pushing:** follow PUSHING.md (tests, then pushcheck; no code or config pushes 9:25 AM-4:05 PM on trading days, none
  while the VM's data jobs run).
- **History:** if `.history_rewrite.json` is at the top of the repo, the public history was rewritten on purpose; the full
  old history is in the private repo's `backup-public-history-*` branch.
