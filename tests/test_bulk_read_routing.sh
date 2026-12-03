#!/usr/bin/env bash
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TEMPLATE="$ROOT/template/user/bulk-read-routing"
SKILL="$TEMPLATE/skill/SKILL.md"
CLAUDE_AGENT="$TEMPLATE/claude/bulk-reader-agent.md"
CODEX_AGENT="$TEMPLATE/codex/bulk-reader-agent.toml"
INSTALLER="$ROOT/scripts/user/install-bulk-read-routing.sh"
fail=0

ok() { printf '  ok   %s\n' "$1"; }
bad() { printf '  FAIL %s\n' "$1"; fail=1; }

if [[ -f "$INSTALLER" ]]; then
  TMP="$(mktemp -d)"
  trap 'rm -rf "$TMP"' EXIT
  CLAUDE_ROOT="$TMP/claude"
  CODEX_ROOT="$TMP/codex"
  mkdir -p "$CLAUDE_ROOT/agents" "$CODEX_ROOT/agents"
  printf 'keep\n' > "$CLAUDE_ROOT/agents/unrelated.md"
  printf 'keep\n' > "$CODEX_ROOT/agents/unrelated.toml"

  if bash "$INSTALLER" --claude-root "$CLAUDE_ROOT" --codex-root "$CODEX_ROOT" claude codex >/dev/null; then
    ok "both-provider install succeeds"
  else
    bad "both-provider install succeeds"
  fi
  bash "$INSTALLER" --claude-root "$CLAUDE_ROOT" --codex-root "$CODEX_ROOT" claude codex >/dev/null 2>&1 \
    && ok "installer is idempotent" || bad "installer is idempotent"

  cmp -s "$SKILL" "$CLAUDE_ROOT/skills/bulk-read-routing/SKILL.md" \
    && ok "Claude skill copied exactly" || bad "Claude skill copied exactly"
  cmp -s "$CLAUDE_AGENT" "$CLAUDE_ROOT/agents/bulk-reader-agent.md" \
    && ok "Claude agent copied exactly" || bad "Claude agent copied exactly"
  cmp -s "$SKILL" "$CODEX_ROOT/skills/bulk-read-routing/SKILL.md" \
    && ok "Codex skill copied exactly" || bad "Codex skill copied exactly"
  cmp -s "$CODEX_AGENT" "$CODEX_ROOT/agents/bulk-reader-agent.toml" \
    && ok "Codex agent copied exactly" || bad "Codex agent copied exactly"
  [[ "$(cat "$CLAUDE_ROOT/agents/unrelated.md")" == keep \
    && "$(cat "$CODEX_ROOT/agents/unrelated.toml")" == keep ]] \
    && ok "unrelated user files preserved" || bad "unrelated user files preserved"

  ONLY="$TMP/only"
  bash "$INSTALLER" --claude-root "$ONLY/claude" --codex-root "$ONLY/codex" claude >/dev/null 2>&1
  [[ -f "$ONLY/claude/agents/bulk-reader-agent.md" && ! -e "$ONLY/codex" ]] \
    && ok "Claude-only selection is isolated" || bad "Claude-only selection is isolated"

  if bash "$INSTALLER" --claude-root "$TMP/bad-claude" --codex-root "$TMP/bad-codex" unknown >/dev/null 2>&1; then
    bad "unknown provider rejected"
  else
    ok "unknown provider rejected"
  fi
fi

printf '\n'
[[ $fail -eq 0 ]] && { echo PASS; exit 0; } || { echo FAIL; exit 1; }
