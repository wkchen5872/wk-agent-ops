#!/usr/bin/env bash
# Handoff test section "skill". Run: bash tests/test_agent_handoff.sh skill
# shellcheck source=tests/handoff/lib.sh
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

# ---------------------------------------------------------------- skill documentation
  printf 'agent-handoff skill\n'
  md="$SKILL/SKILL.md"
  [[ -f "$md" ]] && head -1 "$md" | grep -qx -- '---' && grep -q '^name: agent-handoff$' "$md" && grep -q '^description:' "$md"; check "SKILL.md has name and description frontmatter"
  missing=""
  for field in change round role status head note at verdict report; do
    grep -q "\`$field\`" "$md" 2>/dev/null || missing="$missing $field"
  done
  [[ -z "$missing" ]]; check "SKILL.md documents every record field" || printf '       %s\n' "(missing:$missing)"
  [[ -x "$WRITE" ]]; check "handoff-write is executable"
  # simplify-post-format-and-trailers 6.2: handoff-author is no longer shipped.
  [[ ! -e "$SKILL/scripts/handoff-author" ]]; check "the template ships no handoff-author"
  ! grep -q 'handoff-author' "$SKILL/SKILL.md"; check "SKILL.md does not mention handoff-author"

finish_section skill
