#!/usr/bin/env bash
# Retired entries are removed by the installer whatever their content (simplify-retired-cleanup).
# A path through a symlink, or one a kept symlink still needs, is left in place and reported.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
fail=0
ok()  { printf '  ok   %s\n' "$1"; }
bad() { printf '  FAIL %s\n' "$1"; fail=1; }
TMPROOT="$(mktemp -d)"; trap 'rm -rf "$TMPROOT"' EXIT

new_target() { local d; d="$(mktemp -d "$TMPROOT/t.XXXXXX")"; git init -q -b main "$d/repo" && printf '%s\n' "$d/repo"; }
run_install() { bash "$ROOT/scripts/skills/install.sh" --target "$1" > "$1/../install.log" 2>&1; }
log_of() { cat "$1/../install.log" 2>/dev/null; }
gone() { [[ ! -e "$1" && ! -L "$1" ]]; }
# removed <target> <rel> <replacement text> <label>: the path is gone and its removal names the replacement.
removed() {
  gone "$1/$2" && ok "$4: $2 is removed" || bad "$4: $2 is removed"
  log_of "$1" | grep -F "removed retired $2 (" | grep -qF "$3" \
    && ok "$4: removal of $2 names $3" || bad "$4: removal of $2 names $3"
}
# local_copy <file>: a file no installer version ever shipped, with its executable bit flipped.
local_copy() { mkdir -p "$(dirname "$1")"; printf 'local edit\n' > "$1"; chmod +x "$1"; }

SKILL_DIRS=()
for r in .claude/skills .agents/skills; do for s in github-issue github-pr change-review; do SKILL_DIRS+=("$r/$s"); done; done
AGENTS=(.claude/agents/github-issue-agent.md .claude/agents/github-pr-agent.md
        .codex/agents/github-issue-agent.toml .codex/agents/github-pr-agent.toml)
replacement() {
  case "$1" in
    */change-review) printf 'change-design-review and change-impl-review' ;;
    *github-issue*) printf 'repo-issue' ;;
    *github-pr*) printf 'repo-pr' ;;
  esac
}

echo "SRC-0 a fresh install has no retired entry and reports no removal"
T="$(new_target)"; run_install "$T"
left=""
for p in .claude/skills/{github-issue,github-pr,change-review} .agents/skills/{github-issue,github-pr,change-review} \
         .claude/agents/github-{issue,pr}-agent.md .codex/agents/github-{issue,pr}-agent.toml \
         .{claude,agents}/rules/{github,repo}-handoff.md docs/{github,repo}-handoff.md docs/diagrams/{github,repo}-handoff.svg \
         docs/repo-handoff scripts/github/check-identity.sh \
         .{claude,agents}/skills/{openspec-commit,git-commit-writer}/references/acceptance-cases.md \
         .{claude,agents}/skills/git-commit-writer/scripts/commit-scoped; do
  gone "$T/$p" || left+=" $p"
done
[[ -z "$left" ]] && ok "no retired entry exists" || bad "no retired entry exists:$left"
log_of "$T" | grep -qF 'removed retired' && bad "no removal is reported" || ok "no removal is reported"

echo "SRC-1 modified retired skills and agents are removed"
T="$(new_target)"
for d in "${SKILL_DIRS[@]}"; do
  local_copy "$T/$d/SKILL.md"; mkdir -p "$T/$d/extra"; printf 'never shipped\n' > "$T/$d/extra/note.md"
done
for a in "${AGENTS[@]}"; do local_copy "$T/$a"; done
run_install "$T" && ok "install succeeds over modified retired entries" || bad "install succeeds over modified retired entries"
for p in "${SKILL_DIRS[@]}" "${AGENTS[@]}"; do removed "$T" "$p" "$(replacement "$p")" "modified"; done
for s in repo-issue repo-pr change-design-review change-impl-review; do
  [[ -f "$T/.claude/skills/$s/SKILL.md" && -f "$T/.agents/skills/$s/SKILL.md" ]] \
    && ok "$s is installed beside the removal" || bad "$s is installed beside the removal"
done
run_install "$T"
log_of "$T" | grep -qF 'removed retired' && bad "a second run reports no removal" || ok "a second run reports no removal"

echo "SRC-1 unmodified retired skills from Git history are removed"
# The last revisions that shipped each retired skill: before the rename (33d7c80) and the split (6c45adc).
T="$(new_target)"; have=1
for rev_skill in 33d7c80^:github-issue 33d7c80^:github-pr 6c45adc^:change-review; do
  rev="${rev_skill%%:*}"; s="${rev_skill#*:}"
  for r in .claude/skills .agents/skills; do
    mkdir -p "$T/$r/$s"
    git -C "$ROOT" archive "$rev" "template/common/skills/$s" 2>/dev/null \
      | tar -x -C "$T/$r/$s" --strip-components=4 2>/dev/null || have=0
  done
done
if (( ! have )); then
  echo "  skip unmodified copies: Git history unavailable"
else
  run_install "$T"
  for p in "${SKILL_DIRS[@]}"; do removed "$T" "$p" "$(replacement "$p")" "unmodified"; done
fi

echo "SRC-1 a retired skill linked from the other provider is kept"
T="$(new_target)"
local_copy "$T/.claude/skills/github-pr/SKILL.md"
mkdir -p "$T/.agents/skills"; ln -s ../../.claude/skills/github-pr "$T/.agents/skills/github-pr"
local_copy "$T/.claude/skills/github-issue/SKILL.md"
run_install "$T"
[[ -L "$T/.agents/skills/github-pr" && -f "$T/.agents/skills/github-pr/SKILL.md" ]] \
  && ok "the linked skill and its target are kept" || bad "the linked skill and its target are kept"
log_of "$T" | grep -F 'left .agents/skills/github-pr in place: .agents/skills/github-pr is a symlink' | grep -qF 'repo-pr' \
  && ok "the link is reported with its replacement" || bad "the link is reported with its replacement"
log_of "$T" | grep -F 'left .claude/skills/github-pr in place: it is needed by symlink .agents/skills/github-pr' | grep -qF 'repo-pr' \
  && ok "the link's target is reported with its replacement" || bad "the link's target is reported with its replacement"
removed "$T" .claude/skills/github-issue repo-issue "beside a kept link"

echo "SRC-1 a retired skill under a symlinked skills root is kept"
T="$(new_target)"; outside="$T/../skills-root"
local_copy "$outside/github-pr/SKILL.md"; mkdir -p "$T/.agents"; ln -s "$outside" "$T/.agents/skills"
run_install "$T"
[[ -L "$T/.agents/skills" && -f "$outside/github-pr/SKILL.md" ]] \
  && ok "the skill behind the linked root is kept" || bad "the skill behind the linked root is kept"
log_of "$T" | grep -qF 'left .agents/skills/github-pr in place: .agents/skills is a symlink' \
  && ok "the linked skills root is reported" || bad "the linked skills root is reported"

GUIDANCE=(.claude/rules/github-handoff.md .agents/rules/github-handoff.md
          .claude/rules/repo-handoff.md .agents/rules/repo-handoff.md
          docs/github-handoff.md docs/diagrams/github-handoff.svg docs/repo-handoff.md docs/diagrams/repo-handoff.svg
          docs/repo-handoff/README.md docs/repo-handoff/diagrams/repo-handoff.svg)

echo "SRC-2 modified handoff guidance is removed"
T="$(new_target)"
for p in "${GUIDANCE[@]}"; do local_copy "$T/$p"; done
printf 'team note\n' > "$T/docs/repo-handoff/team.md"
run_install "$T"
for p in "${GUIDANCE[@]}"; do removed "$T" "$p" "handoff guidance is retired" "modified guidance"; done
[[ "$(cat "$T/docs/repo-handoff/team.md" 2>/dev/null)" == 'team note' ]] \
  && ok "a file beside the retired guide is kept" || bad "a file beside the retired guide is kept"
run_install "$T"
log_of "$T" | grep -qF 'removed retired' && bad "a second run reports no guidance removal" || ok "a second run reports no guidance removal"

echo "SRC-2 a symlinked provider rule is kept"
T="$(new_target)"
local_copy "$T/.claude/rules/repo-handoff.md"
outside="$T/../outside-rule.md"; printf 'shared rule\n' > "$outside"
mkdir -p "$T/.agents/rules"; ln -s "$outside" "$T/.agents/rules/repo-handoff.md"
run_install "$T"
removed "$T" .claude/rules/repo-handoff.md "handoff guidance is retired" "beside a linked rule"
[[ -L "$T/.agents/rules/repo-handoff.md" && "$(cat "$outside")" == 'shared rule' ]] \
  && ok "the linked Antigravity rule and its target are kept" || bad "the linked Antigravity rule and its target are kept"
log_of "$T" | grep -F 'left .agents/rules/repo-handoff.md in place: .agents/rules/repo-handoff.md is a symlink' \
  | grep -qF 'handoff guidance is retired' && ok "the linked rule is reported" || bad "the linked rule is reported"

ID=scripts/github/check-identity.sh
echo "SRC-3 a modified identity script is removed with its emptied parents"
T="$(new_target)"; local_copy "$T/$ID"
run_install "$T"
removed "$T" "$ID" "no longer uses it" "modified identity script"
gone "$T/scripts" && ok "the emptied scripts/github and scripts are removed" || bad "the emptied scripts/github and scripts are removed"

echo "SRC-3 parents that hold other files are kept"
T="$(new_target)"; local_copy "$T/$ID"; printf 'own\n' > "$T/scripts/own.sh"
run_install "$T"
gone "$T/$ID" && ok "the identity script is removed" || bad "the identity script is removed"
[[ ! -e "$T/scripts/github" && -f "$T/scripts/own.sh" ]] \
  && ok "only the emptied scripts/github is removed" || bad "only the emptied scripts/github is removed"

CASES=(); SCOPED=()
for r in .claude/skills .agents/skills; do
  for s in openspec-commit git-commit-writer; do CASES+=("$r/$s/references/acceptance-cases.md"); done
  SCOPED+=("$r/git-commit-writer/scripts/commit-scoped")
done
echo "SRC-4 modified acceptance references and commit-scoped helpers are removed"
T="$(new_target)"
for p in "${CASES[@]}" "${SCOPED[@]}"; do local_copy "$T/$p"; done
printf 'own\n' > "$T/.claude/skills/openspec-commit/references/notes.md"
run_install "$T"
for p in "${CASES[@]}"; do removed "$T" "$p" "tests/acceptance/" "modified acceptance reference"; done
for p in "${SCOPED[@]}"; do removed "$T" "$p" "native Git" "modified commit-scoped"; done
T2="$(new_target)"; mkdir -p "$T2/.claude/skills/git-commit-writer"
ln -s "$T2/../outside-refs" "$T2/.claude/skills/git-commit-writer/references"; local_copy "$T2/../outside-refs/acceptance-cases.md"
run_install "$T2"
k="$(log_of "$T2" | grep -F 'left .claude/skills/git-commit-writer/references/acceptance-cases.md in place')"
[[ -n "$k" ]] && ! grep -qF 'can still be triggered' <<<"$k" \
  && ok "a kept acceptance reference is not described as a skill" || bad "a kept acceptance reference is not described as a skill"
[[ -f "$T/.claude/skills/openspec-commit/references/notes.md" ]] \
  && ok "a references directory holding other files is kept" || bad "a references directory holding other files is kept"
gone "$T/.agents/skills/git-commit-writer/references" \
  && ok "an emptied references directory is removed" || bad "an emptied references directory is removed"

# Moved from the former tests/test_acceptance_bank.sh: the cases SRC-0 and SRC-4 do not already cover.
# bank <file>: a copy of a retired acceptance bank; its content does not matter to the installer.
bank() { mkdir -p "$(dirname "$1")"; printf '### OC-1 local case\n' > "$1"; }
echo "SRC-5 acceptance references: scope, repeat runs and symlinks"
T="$(new_target)"; run_install "$T"
for p in "${CASES[@]}"; do bank "$T/$p"; done
mkdir -p "$T/.claude/skills/third-party/references"; printf 'third\n' > "$T/.claude/skills/third-party/references/acceptance-cases.md"
run_install "$T"
[[ "$(cat "$T/.claude/skills/third-party/references/acceptance-cases.md" 2>/dev/null)" == third ]] \
  && ok "a same-named file in an unlisted skill is untouched" || bad "a same-named file in an unlisted skill is untouched"
run_install "$T"
log_of "$T" | grep -qF 'removed retired' && bad "a second run removes nothing more" || ok "a second run removes nothing more"

T="$(new_target)"; run_install "$T"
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
