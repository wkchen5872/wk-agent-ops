#!/usr/bin/env bash
# This repository's installed agent configuration matches what the installer produces from template/common.
# Catches a template edit committed without re-running scripts/skills/install.sh (AGENTS.md workflow).
# Compares every file the installer writes under .claude/, .agents/ and .codex/agents/, plus its MANAGED_FILES;
# seed files (written only when missing) and third-party content in this repository are not compared.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
fail=0
ok()  { printf '  ok   %s\n' "$1"; }
bad() { printf '  FAIL %s\n' "$1"; fail=1; }
TMPROOT="$(mktemp -d)"; trap 'rm -rf "$TMPROOT"' EXIT

T="$TMPROOT/repo"; git init -q -b main "$T"
if bash "$ROOT/scripts/skills/install.sh" --target "$T" > "$TMPROOT/install.log" 2>&1; then
  ok "installer runs into a fresh target"
else
  bad "installer runs into a fresh target"; cat "$TMPROOT/install.log"
fi

managed="$(awk '/^MANAGED_FILES=\(/{f=1; next} f&&/^\)/{exit} f{print $1}' "$ROOT/scripts/skills/install.sh")"
[[ -n "$managed" ]] && ok "installer MANAGED_FILES list is readable" || bad "installer MANAGED_FILES list is readable"

files="$( (cd "$T" && find .claude .agents .codex/agents -type f 2>/dev/null; printf '%s\n' $managed) | sed 's|^\./||' | LC_ALL=C sort -u)"
count=0; stale=""; modes=""
while IFS= read -r f; do
  [[ -n "$f" && -f "$T/$f" ]] || continue
  count=$((count+1))
  cmp -s "$T/$f" "$ROOT/$f" || stale+=" $f"
  [[ -x "$T/$f" ]] && { [[ -x "$ROOT/$f" ]] || modes+=" $f"; }
done <<<"$files"
[[ "$count" -gt 0 ]] && ok "compared $count installed files" || bad "compared $count installed files"
[[ -z "$stale" ]] && ok "every installed file matches this repository's copy" \
  || bad "installed files differ from this repository's copy (run scripts/skills/install.sh):$stale"
[[ -z "$modes" ]] && ok "installed executables are executable here too" || bad "installed executables lost their mode here:$modes"

echo
[[ $fail -eq 0 ]] && { echo "PASS"; exit 0; } || { echo "FAIL"; exit 1; }
