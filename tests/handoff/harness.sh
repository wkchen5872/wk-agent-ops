#!/usr/bin/env bash
# Handoff test section "harness": the structure check of the harness layer in lib/handoff.sh. Run: bash tests/test_agent_handoff.sh harness
# shellcheck source=tests/handoff/lib.sh
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

# ---------------------------------------------------------------- harness layer
  printf 'harness layer\n'
  # The harness layer's functions are tested in tests/handoff/unit/test_harness.py.
  # Structure: outside the harness layer and Pi's own block (and Pi's trust helper), no code compares a value with a
  # harness name, cases on one, or calls a ho_pi_* function.
  hits="$( { awk '/^# --- /{skip = ($0 ~ /^# --- (harness|Pi roles) /)} !skip {print FILENAME":"FNR": "$0}' "$LIB"
    for f in "$ROOT"/scripts/handoff/handoff-*; do [[ "$f" == */handoff-pi-trust ]] || awk '{print FILENAME":"FNR": "$0}' "$f"; done; } \
    | grep -E '(==|!=) *"?(claude|codex|pi)"?([^A-Za-z0-9_-]|$)|(^|[[:space:](|])(claude|codex|pi)\)|ho_pi_|HANDOFF_PI_' | grep -vE ':[0-9]+: *#')"
  [[ -z "$hits" ]]; check "no code outside the harness layer compares, cases on a harness name or calls Pi's functions" || printf '    %s\n' "$hits"

finish_section harness
