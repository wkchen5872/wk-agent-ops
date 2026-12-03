#!/usr/bin/env bash
# Runs the notify tests: the Python suite in scripts/notify/tests, in parallel (NOTIFY_TEST_JOBS, default CPU count,
# at most 8). Exits non-zero when it fails.
# Usage: bash tests/test_notify.sh
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
python3 -I -B "$ROOT/scripts/notify/tests/run.py"
