#!/usr/bin/env bash
# Handoff test section "skill". Run: bash tests/test_agent_handoff.sh skill
# shellcheck source=tests/handoff/lib.sh
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

# ---------------------------------------------------------------- skill script
  printf 'agent-handoff skill\n'
  [[ -x "$WRITE" ]]; check "handoff-write is executable"

finish_section skill
