#!/usr/bin/env bash
# Runs the notify tests: the Python suite (scripts/notify/tests), then scripts/notify/telegram/test.sh
# for the groups not yet moved to Python. Exits non-zero when either fails.
# Usage: bash tests/test_notify.sh
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
python3 -I -B -m unittest discover -s "$ROOT/scripts/notify/tests" -v; suite=$?
bash "$ROOT/scripts/notify/telegram/test.sh" </dev/null; script=$?
(( suite == 0 && script == 0 ))
