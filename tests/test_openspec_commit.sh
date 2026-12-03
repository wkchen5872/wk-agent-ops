#!/usr/bin/env bash
# Installation test for the project-owned OpenSpec local completion skill.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
fail=0
section="${1:-all}"

ok() { printf '  ok   %s\n' "$1"; }
bad() { printf '  FAIL %s\n' "$1"; fail=1; }

run_section() {
  [[ "$section" == "all" || "$section" == "$1" ]]
}

if run_section install; then
printf '\ninstallation (5.1)\n'
SRC="$ROOT/template/common/skills/openspec-commit"
TI="$(mktemp -d)"; mkdir -p "$TI/repo"; git init -q -b main "$TI/repo"
mkdir -p "$TI/repo/.claude/skills/third-party" "$TI/repo/work-items/WI-20260101-keep"
printf 'third\n' > "$TI/repo/.claude/skills/third-party/SKILL.md"; printf 'keep\n' > "$TI/repo/work-items/WI-20260101-keep/README.md"
bash "$ROOT/scripts/skills/install.sh" --target "$TI/repo" >/dev/null 2>&1
printf 'stale\n' > "$TI/repo/.claude/skills/openspec-commit/references/examples.md" 2>/dev/null
bash "$ROOT/scripts/skills/install.sh" --target "$TI/repo" >/dev/null 2>&1
diff -r "$SRC" "$TI/repo/.claude/skills/openspec-commit" >/dev/null 2>&1 && diff -r "$SRC" "$TI/repo/.agents/skills/openspec-commit" >/dev/null 2>&1 \
  && ok "skill and references reach both skill roots after reinstall" || bad "skill and references reach both skill roots after reinstall"
[[ "$(cat "$TI/repo/.claude/skills/third-party/SKILL.md")" == third && -f "$TI/repo/work-items/WI-20260101-keep/README.md" ]] \
  && ok "third-party skill and Work Item survive" || bad "third-party skill and Work Item survive"
[[ ! -e "$TI/repo/docs/workflow/local-development.md" ]] && ok "personal flow doc is not installed" || bad "personal flow doc is not installed"
rm -rf "$TI"
diff -r "$SRC" "$ROOT/.claude/skills/openspec-commit" >/dev/null 2>&1 && diff -r "$SRC" "$ROOT/.agents/skills/openspec-commit" >/dev/null 2>&1 \
  && ok "repository openspec-commit synchronized" || bad "repository openspec-commit synchronized"
fi

printf '\n'
[[ $fail -eq 0 ]] && { echo "PASS"; exit 0; } || { echo "FAIL"; exit 1; }
