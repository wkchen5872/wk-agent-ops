#!/usr/bin/env bash
# Runs the notify tests: the Python suite in scripts/notify/tests. Exits non-zero when it fails.
# Usage: bash tests/test_notify.sh
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
python3 -I -B -m unittest discover -s "$ROOT/scripts/notify/tests" -v
