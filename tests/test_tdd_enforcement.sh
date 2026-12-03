#!/usr/bin/env bash
# Verifies the portable TDD policy, provider entrypoints, and installer mapping.
# Maps to openspec/specs/tdd-enforcement-rules scenarios.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMMON="$ROOT/template/common"
RULE="$COMMON/.claude/rules/tdd-enforcement.md"
fail=0

ok()  { printf '  ok   %s\n' "$1"; }
bad() { printf '  FAIL %s\n' "$1"; fail=1; }

expect_present() {
  local pattern="$1" file="$2" label="$3"
  grep -Fq "$pattern" "$file" 2>/dev/null && ok "$label" || bad "$label"
}

# Scratch install proves managed policy + native rule delivery.
TARGET="$(mktemp -d)"
trap 'rm -rf "$TARGET"' EXIT
( cd "$TARGET" && git init -q )
bash "$ROOT/scripts/skills/install.sh" --target "$TARGET" >/dev/null 2>&1

cmp -s "$COMMON/docs/openspec-workflow.md" "$TARGET/docs/openspec-workflow.md" \
  && ok "OpenSpec playbook installed exactly" || bad "OpenSpec playbook installed exactly"
# A re-install must refresh this playbook, not treat it as a seed document.
printf 'stale playbook\n' > "$TARGET/docs/openspec-workflow.md"
bash "$ROOT/scripts/skills/install.sh" --target "$TARGET" >/dev/null 2>&1
cmp -s "$COMMON/docs/openspec-workflow.md" "$TARGET/docs/openspec-workflow.md" \
  && ok "OpenSpec playbook refreshed on reinstall" || bad "OpenSpec playbook refreshed on reinstall"
cmp -s "$RULE" "$TARGET/.claude/rules/tdd-enforcement.md" \
  && ok "Claude receives thin entrypoint" || bad "Claude receives thin entrypoint"
cmp -s "$RULE" "$TARGET/.agents/rules/tdd-enforcement.md" \
  && ok "Antigravity receives identical thin entrypoint" || bad "Antigravity receives identical thin entrypoint"
expect_present "docs/agent-protocol.md" "$TARGET/AGENTS.md" "installed AGENTS.md keeps portable pointer"
[[ ! -d "$TARGET/.codex/rules" ]] \
  && ok "installer does not invent .codex/rules" || bad "installer does not invent .codex/rules"

echo
[[ $fail -eq 0 ]] && { echo "PASS"; exit 0; } || { echo "FAIL"; exit 1; }
