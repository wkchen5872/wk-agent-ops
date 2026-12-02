#!/usr/bin/env bash
# Handoff test section "unit": the Python runtime's tests in tests/handoff/unit/. Run: bash tests/test_agent_handoff.sh unit
# shellcheck source=tests/handoff/lib.sh
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

  printf 'python runtime\n'
  python3 -I -B "$ROOT/tests/handoff/unit/run.py" "$ROOT/scripts/handoff" || fail=1

finish_section unit
