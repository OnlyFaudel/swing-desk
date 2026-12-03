# For Claude sessions working in this repo

- **Price files live in the private repo `OnlyFaudel/swing-desk-data`** (since Dec 2 2026: Alpaca's terms don't allow
  sharing their data): `data/daily`, `data/candles5`, `data/candles15`, `data/intraday`, `data/labs`, `data/orbsip`,
  `data/options`, `data/options_summary`, `data/vault`. Before running anything that reads prices (officialdaily.load,
  candles, the vault...): attach that repo with your add-repo tool (read access), clone it next to this one
  (`git clone --depth 1 https://github.com/OnlyFaudel/swing-desk-data ../swing-desk-data`), then run
  `python3 datarepo.py link ../swing-desk-data`. The tests need them linked too (t6 and t8 replay real candles), and
  officialdaily warns when they aren't. If you can't attach or link them, say so in one line of your log entry
  ("price files: not linked, <why>") and skip what needs prices rather than guess. Never copy price files into this
  repo, a page or anything public.
- **Pushing:** follow PUSHING.md (tests, then pushcheck; no code or config pushes 9:25 AM-4:05 PM on trading days, none
  while the VM's data jobs run).
- **History:** if `.history_rewrite.json` is at the top of the repo, the public history was rewritten on purpose; the full
  old history is in the private repo's `backup-public-history-*` branch.
