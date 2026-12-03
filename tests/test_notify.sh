#!/usr/bin/env bash
# Runs the notify Python test suite (scripts/notify/tests); exits non-zero when any test fails.
# Usage: bash tests/test_notify.sh
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
exec python3 -I -B -m unittest discover -s "$ROOT/scripts/notify/tests" -v
