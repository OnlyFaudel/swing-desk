#!/bin/bash
# The desk's test suite. Runs on a clean copy of the code in a temp folder, never in the bot's live folder, with a fake
# network (DESK_MOCK=1, and a dead proxy so a request that slips past the fakes fails instead of going out) and an empty
# environment (no keys from the shell reach a test).
#
#   tests/run.sh                 the working tree as it is now (committed or not)
#   tests/run.sh <commit>        that commit
#   tests/run.sh <commit> t43_x  plus extra tests (file names in tests/, without .py)
#
# Exit 0 only when every test passes. One line per test, then "ALL PASSED n" or "FAILED: names".
set -u
REPO=$(cd "$(dirname "$0")/.." && pwd)
REV=${1:-}
shift 2>/dev/null || true
EXTRA="$*"
TREE=""
if [ -z "$REV" ]; then  # the working tree: tracked files as edited, plus new files not ignored
  TREE=1
  REV=$(git -C "$REPO" stash create 2>/dev/null)
  [ -z "$REV" ] && REV=HEAD
fi
WORK=$(mktemp -d /tmp/sdtest.XXXXXX)
trap 'rm -rf "$WORK"' EXIT
git -C "$REPO" archive "$REV" | tar -x -C "$WORK" || { echo "cannot export $REV"; exit 2; }
if [ -n "$TREE" ]; then
  (cd "$REPO" && git ls-files --others --exclude-standard -z | xargs -0 -r cp --parents -t "$WORK")
fi
mkdir -p "$WORK/tests"
for f in "$REPO"/tests/*.py "$REPO"/tests/SUITE; do  # tests not committed yet still run (a new test for the change being checked)
  [ -f "$WORK/tests/$(basename "$f")" ] || cp "$f" "$WORK/tests/"
done
cp "$WORK"/tests/*.py "$WORK"/
# Price files aren't in this repo since Dec 2 2026 (they live in the private data repo; datarepo.py link puts them under
# data/). The tests that replay real candles (t6, t8) read data/candles5 from June 2026 on: copy those months into the
# clean copy, never a link, so no test can write into the real files.
if [ -d "$REPO/data/candles5" ]; then
  mkdir -p "$WORK/data/candles5"
  for f in "$REPO"/data/candles5/*.csv.gz; do
    [ -f "$f" ] || continue
    b=$(basename "$f"); [[ "$b" < "2026-06" ]] || cp "$f" "$WORK/data/candles5/"
  done
else
  echo "note: price files not linked (no data/candles5), so t6 and t8 can't run. Attach OnlyFaudel/swing-desk-data, clone it next to this repo, then: python3 datarepo.py link ../swing-desk-data (see CLAUDE.md)"
fi
[ -f "$WORK/state.json" ] && cp "$WORK/state.json" "$WORK/.state_fixture.json"
mkdir -p "$WORK/.home"
cd "$WORK"
SUITE=$(grep -v '^#' tests/SUITE | tr '\n' ' ')
fail=""; n=0
for t in $SUITE $EXTRA; do
  [ -f "$t.py" ] || { echo "$t MISSING"; fail="$fail $t"; continue; }
  [ -f .state_fixture.json ] && cp .state_fixture.json state.json
  rm -f .rk*.json
  out=$(env -i PATH="$PATH" HOME="$WORK/.home" LANG=C.UTF-8 TZ=America/New_York DESK_MOCK=1 DESK_NO_POOL=1 \
        HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 https_proxy=http://127.0.0.1:9 http_proxy=http://127.0.0.1:9 \
        timeout 600 python3 "$t.py" 2>&1) && rc=0 || rc=$?
  n=$((n + 1))
  echo "$t rc=$rc $(echo "$out" | grep -v '^\[notify\]' | tail -1 | cut -c1-90)"
  if [ $rc -ne 0 ]; then
    fail="$fail $t"
    echo "$out" | grep -v '^\[notify\]' | grep -E "FAIL|Error|error|assert" | head -8 | sed 's/^/    /'
  fi
done
if [ -n "$fail" ] || [ $n -eq 0 ]; then
  echo "FAILED:${fail:- no tests ran}"
  exit 1
fi
echo "ALL PASSED $n"
