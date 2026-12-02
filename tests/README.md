# Tests

Every change to the bot's code passes these before it is pushed (Faudel, Dec 1 2026: ship on paper only when all tests
pass, outside market hours).

    bash tests/run.sh            # the working tree as it is now
    bash tests/run.sh HEAD       # a commit
    bash tests/run.sh HEAD t43   # plus a new test

`run.sh` copies the code to a temp folder and runs each test in `SUITE` there, with the committed `state.json` restored
before each one. It never runs in the bot's live folder.

Rules for tests:

- Fake network only. `run.sh` sets `DESK_MOCK=1` and points every proxy at a dead port, so a request that slips past
  `fakenet.py` fails instead of going out.
- No keys. Tests start with an empty environment. A test about keys uses obviously fake values
  (`tg_FAKE_...`), never a real one.
- Temp files go in a temp folder or under the test's working copy, never in `/tmp/sd_test` or the live folder.
- A new check for a change goes in a new or existing test, and a new test file goes in `SUITE`.
