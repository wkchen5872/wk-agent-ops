#!/usr/bin/env bash
# Verifies that the installer retires acceptance-bank copies from installed skills, and only those.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# Skills whose retired acceptance-cases.md the installer removes, whatever its content (simplify-retired-cleanup).
RETIRED_SKILLS="openspec-commit git-commit-writer"
fail=0
ok()  { printf '  ok   %s\n' "$1"; }
bad() { printf '  FAIL %s\n' "$1"; fail=1; }

TMPROOT="$(mktemp -d)" || exit 1
trap 'rm -rf "$TMPROOT"' EXIT

# ── 3 Installer retires bank copies, and only those ──────────────────────────
echo "3 installer retirement"
new_target() { local d; d="$(mktemp -d "$TMPROOT/t.XXXXXX")"; mkdir -p "$d/repo"; git init -q -b main "$d/repo"; printf '%s\n' "$d/repo"; }
run_install() { bash "$ROOT/scripts/skills/install.sh" --target "$1" > "$1/../install.log" 2>&1; }
log_of() { cat "$1/../install.log" 2>/dev/null; }
# bank <file>: a copy of a retired bank; its content does not matter to the installer.
bank() { mkdir -p "$(dirname "$1")"; printf '### OC-1 local case\n' > "$1"; }
T="$(new_target)"; run_install "$T"
left=0; for r in .claude/skills .agents/skills; do for s in $RETIRED_SKILLS; do
  [[ -e "$T/$r/$s/references/acceptance-cases.md" ]] && left=$((left+1)); done; done
[[ "$left" == 0 ]] && ok "fresh install ships no bank copy in either skills directory" || bad "fresh install ships no bank copy ($left found)"

T="$(new_target)"; run_install "$T"
for r in .claude/skills .agents/skills; do for s in $RETIRED_SKILLS; do
  bank "$T/$r/$s/references/acceptance-cases.md"; done; done
printf 'local\n' > "$T/.claude/skills/openspec-commit/references/notes.md"
mkdir -p "$T/.claude/skills/third-party/references"; printf 'third\n' > "$T/.claude/skills/third-party/references/acceptance-cases.md"
run_install "$T"
left=0; for r in .claude/skills .agents/skills; do for s in $RETIRED_SKILLS; do
  [[ -e "$T/$r/$s/references/acceptance-cases.md" ]] && left=$((left+1)); done; done
[[ "$left" == 0 ]] && ok "reinstall removes every copy" || bad "reinstall removes every copy ($left left)"
log_of "$T" | grep -qF 'removed retired .claude/skills/openspec-commit/references/acceptance-cases.md' \
  && ok "the removal is reported" || bad "the removal is reported"
[[ "$(cat "$T/.claude/skills/openspec-commit/references/notes.md" 2>/dev/null)" == local ]] \
  && ok "other files beside a retired copy are untouched" || bad "other files beside a retired copy are untouched"
[[ -d "$T/.claude/skills/openspec-commit/references" ]] && ok "a references directory with other files stays" || bad "a references directory with other files stays"
[[ ! -e "$T/.claude/skills/git-commit-writer/references" ]] \
  && ok "a references directory left empty is removed" || bad "a references directory left empty is removed"
[[ "$(cat "$T/.claude/skills/third-party/references/acceptance-cases.md" 2>/dev/null)" == third ]] \
  && ok "a same-named file in an unlisted skill is untouched" || bad "a same-named file in an unlisted skill is untouched"
run_install "$T"
log_of "$T" | grep -qF 'removed retired' && bad "a second run removes nothing more" || ok "a second run removes nothing more"

T="$(new_target)"; run_install "$T"
mkdir -p "$T/.claude/skills/openspec-commit/references"
bank "$T/.claude/skills/openspec-commit/references/acceptance-cases.md"
printf 'outside\n' > "$TMPROOT/outside.md"
mkdir -p "$T/.agents/skills/git-commit-writer/references"; ln -s "$TMPROOT/outside.md" "$T/.agents/skills/git-commit-writer/references/acceptance-cases.md"
run_install "$T"
[[ ! -e "$T/.claude/skills/openspec-commit/references/acceptance-cases.md" ]] \
  && ok "a copy beside a symlinked one is removed" || bad "a copy beside a symlinked one is removed"
[[ -L "$T/.agents/skills/git-commit-writer/references/acceptance-cases.md" ]] && ok "a symlink is kept" || bad "a symlink is kept"
log_of "$T" | grep -qF 'left .agents/skills/git-commit-writer/references/acceptance-cases.md in place' \
  && ok "a kept symlink is reported" || bad "a kept symlink is reported"
[[ "$(cat "$TMPROOT/outside.md")" == outside ]] && ok "a symlink target is untouched" || bad "a symlink target is untouched"

# codex-implementation-r01/F-01: a symlinked ancestor must not let the step reach
# files outside the project. Both the references directory and the skills root.
T="$(new_target)"; run_install "$T"
OUT1="$TMPROOT/outside-refs"; bank "$OUT1/acceptance-cases.md"
rm -rf "$T/.claude/skills/git-commit-writer/references"; ln -s "$OUT1" "$T/.claude/skills/git-commit-writer/references"
OUT2="$TMPROOT/outside-skills"; bank "$OUT2/git-commit-writer/references/acceptance-cases.md"
rm -rf "$T/.agents/skills"; ln -s "$OUT2" "$T/.agents/skills"
sum_before1="$(shasum "$OUT1/acceptance-cases.md" | awk '{print $1}')"; sum_before2="$(shasum "$OUT2/git-commit-writer/references/acceptance-cases.md" | awk '{print $1}')"
run_install "$T"; install_rc=$?
[[ "$install_rc" == 0 ]] && ok "installer completes with symlinked ancestors" || bad "installer completes with symlinked ancestors ($install_rc)"
[[ -f "$OUT1/acceptance-cases.md" && "$(shasum "$OUT1/acceptance-cases.md" | awk '{print $1}')" == "$sum_before1" ]] \
  && ok "a file behind a symlinked references directory is untouched" || bad "a file behind a symlinked references directory is untouched"
[[ -L "$T/.claude/skills/git-commit-writer/references" ]] && ok "the symlinked references directory is kept" || bad "the symlinked references directory is kept"
log_of "$T" | grep -qF 'left .claude/skills/git-commit-writer/references/acceptance-cases.md in place' \
  && ok "a symlinked references directory is reported" || bad "a symlinked references directory is reported"
[[ -f "$OUT2/git-commit-writer/references/acceptance-cases.md" && "$(shasum "$OUT2/git-commit-writer/references/acceptance-cases.md" | awk '{print $1}')" == "$sum_before2" ]] \
  && ok "a file behind a symlinked skills root is untouched" || bad "a file behind a symlinked skills root is untouched"
[[ -L "$T/.agents/skills" ]] && ok "the symlinked skills root is kept" || bad "the symlinked skills root is kept"
log_of "$T" | grep -qF 'left .agents/skills/git-commit-writer/references/acceptance-cases.md in place' \
  && ok "a symlinked skills root is reported" || bad "a symlinked skills root is reported"

echo
[[ $fail -eq 0 ]] && { echo "PASS"; exit 0; } || { echo "FAIL"; exit 1; }
