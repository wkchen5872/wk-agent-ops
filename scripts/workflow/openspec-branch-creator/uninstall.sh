#!/usr/bin/env bash
# uninstall.sh — Remove openspec-branch-creator hook from all supported AI CLI
#                tools and delete the deployed script. Idempotent.
#
# Usage:
#   bash scripts/workflow/openspec-branch-creator/uninstall.sh

set -euo pipefail

# shellcheck source=../lib.sh
source "$(dirname "${BASH_SOURCE[0]}")/../lib.sh"

HOOK_DST="$HOME/.config/wk-workflow/hooks/openspec-branch-creator.sh"
HOOK_CMD="bash \"$HOOK_DST\""
CLAUDE_SETTINGS="$HOME/.claude/settings.json"
CODEX_HOOKS="$HOME/.codex/hooks.json"
# The Copilot hook file lives at the repository root, wherever this is run from; outside a repository, here.
REPO=$(git rev-parse --show-toplevel 2>/dev/null || true)
COPILOT_HOOKS_FILE="${REPO:-.}/.github/hooks/openspec-branch-creator.json"

_remove_settings_hook "$CLAUDE_SETTINGS" "PostToolUse" "$HOOK_CMD"
_remove_settings_hook "$CODEX_HOOKS" "PostToolUse" "$HOOK_CMD"

if [[ -f "$COPILOT_HOOKS_FILE" ]]; then
  rm -f "$COPILOT_HOOKS_FILE"
  echo "  ✓ Deleted $COPILOT_HOOKS_FILE"
fi

if [[ -f "$HOOK_DST" ]]; then
  rm -f "$HOOK_DST"
  echo "  ✓ Deleted $HOOK_DST"
fi

echo "✅ openspec-branch-creator uninstalled"
