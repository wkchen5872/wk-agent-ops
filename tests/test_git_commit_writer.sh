#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
writer="${1:-$ROOT/template/common/skills/git-commit-writer/scripts/commit-scoped}"
temp="$(mktemp -d)"
trap 'rm -rf -- "$temp"' EXIT
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_OPTIONAL_LOCKS=0

fail() { printf 'FAIL: %s\n' "$*" >&2; exit 1; }

fixture() {
  git init -q -b main "$temp/$1"
  cd "$temp/$1"
  git config user.name Fixture
  git config user.email fixture@example.invalid
  git config core.hooksPath 'hooks with space'
  mkdir docs 'hooks with space'
  printf '/hooks with space/\n' > .gitignore
  printf 'base\n' > docs/guide.md
  printf 'base\n' > docs/remove.md
  printf 'base\n' > staged
  printf 'base\n' > unstaged
  git add -A
  git commit -qm 'test: baseline'
  baseline="$(git rev-parse HEAD)"
  printf 'changed\n' > docs/guide.md
  printf 'new\n' > 'docs/new [file].md'
  rm docs/remove.md
  printf 'staged\n' > staged
  git add -- staged
  printf 'unstaged\n' > unstaged
  printf 'untracked\n' > scratch
  git ls-files --stage -- staged unstaged scratch > "$temp/before-index"
  git status --porcelain -- staged unstaged scratch > "$temp/before-status"
  git hash-object staged unstaged scratch > "$temp/before-files"
}

hook() {
  local name="$1"
  { printf '%s\n' '#!/usr/bin/env bash' 'set -eu'; cat; } > "hooks with space/$name"
  chmod +x "hooks with space/$name"
}

assert_outside_preserved() {
  git ls-files --stage -- staged unstaged scratch | diff - "$temp/before-index"
  git status --porcelain -- staged unstaged scratch | diff - "$temp/before-status"
  git hash-object staged unstaged scratch | diff - "$temp/before-files"
}

commit() {
  "$writer" --stage -- docs/ || return
  "$writer" 'docs: change scoped fixture' -- docs/
}

assert_commit() {
  [[ "$(git rev-parse HEAD^)" == "$baseline" ]] || fail 'one new commit'
  git diff-tree --no-commit-id --name-only -r HEAD |
    diff - <(printf '%s\n' docs/guide.md 'docs/new [file].md' docs/remove.md)
  assert_outside_preserved
}

fixture no-hooks
commit
assert_commit

if [[ ! -x /usr/bin/sandbox-exec ]]; then
  fixture unsupported
  hook pre-commit <<'HOOK'
exit 0
HOOK
  if commit > "$temp/output" 2>&1; then fail 'active hooks ran without isolation'; fi
  grep -Fq 'require the macOS worktree write sandbox' "$temp/output"
  [[ "$(git rev-parse HEAD)" == "$baseline" ]] || fail 'HEAD changed without isolation'
  assert_outside_preserved
  printf 'PASS scoped commits without hooks and fail-closed when isolation is unavailable\n'
  exit 0
fi

for late_hook in pre-commit prepare-commit-msg commit-msg; do
  fixture "$late_hook"
  hook "$late_hook" <<'HOOK'
test "$(git config core.hooksPath)" = 'hooks with space'
git add -A
HOOK
  if commit > "$temp/output" 2>&1; then
    git show --name-only --format= HEAD
    fail "$late_hook staged outside paths and the commit succeeded"
  fi
  grep -Fq 'Outside commit scope:' "$temp/output"
  grep -Fxq '  scratch' "$temp/output"
  grep -Fxq '  staged' "$temp/output"
  grep -Fxq '  unstaged' "$temp/output"
  [[ "$(git rev-parse HEAD)" == "$baseline" ]] || fail 'HEAD changed after rejection'
  assert_outside_preserved
done

fixture normal
export HOOK_RUNS="$temp/normal-runs"
for name in pre-commit prepare-commit-msg commit-msg post-commit; do
  hook "$name" <<'HOOK'
test "$(git config core.hooksPath)" = 'hooks with space'
printf '%s %s\n' "${0##*/}" "$#" >> "$HOOK_RUNS"
HOOK
done
commit
assert_commit
diff - "$HOOK_RUNS" <<'RUNS'
pre-commit 0
prepare-commit-msg 2
commit-msg 1
post-commit 0
RUNS

fixture retry
hook pre-commit <<'HOOK'
if ! grep -qx formatted docs/guide.md; then
  printf 'formatted\n' > docs/guide.md
  exit 1
fi
HOOK
if commit; then fail 'failing pre-commit was skipped'; fi
[[ "$(git rev-parse HEAD)" == "$baseline" ]] || fail 'HEAD changed after hook failed'
assert_outside_preserved
commit
assert_commit
[[ "$(git show HEAD:docs/guide.md)" == formatted ]] || fail 'retry must commit formatted file'

for STAGE_OUTSIDE in yes no; do
  fixture "working-tree-$STAGE_OUTSIDE"
  export STAGE_OUTSIDE
  hook pre-commit <<'HOOK'
if printf 'formatted by hook\n' > unstaged; then :; fi
if [[ "$STAGE_OUTSIDE" == yes ]]; then git add -- unstaged; fi
HOOK
  if commit > "$temp/worktree-output" 2>&1; then
    [[ "$STAGE_OUTSIDE" == no ]] || fail 'commit included a staged outside path'
    assert_commit
  else
    [[ "$STAGE_OUTSIDE" == yes ]] || fail 'guard must preserve the successful hook status'
    grep -Fxq '  unstaged' "$temp/worktree-output"
    [[ "$(git rev-parse HEAD)" == "$baseline" ]] || fail 'HEAD changed after rejection'
  fi
  assert_outside_preserved || fail "hook overwrote the original working tree with staging=$STAGE_OUTSIDE"
done

fixture stage-outside
hook post-index-change <<'HOOK'
if [[ "${STAGING_HOOK_ACTIVE:-}" != yes ]]; then
  export STAGING_HOOK_ACTIVE=yes
  git add -- unstaged
fi
HOOK
if "$writer" --stage -- docs/ > "$temp/stage-output" 2>&1; then
  fail 'post-index-change escaped scoped staging'
fi
grep -Fq 'staging hook changed the index outside' "$temp/stage-output"
[[ "$(git rev-parse HEAD)" == "$baseline" ]] || fail 'HEAD changed after rejected staging'
assert_outside_preserved

if git help --config > "$temp/git-config" && grep -Fxq 'hook.<friendly-name>.event' "$temp/git-config"; then
  for runner in native scoped; do
    fixture "config-$runner"
    export HOOK_RUNS="$temp/config-$runner-runs"
    for name in pre-commit prepare-commit-msg commit-msg post-commit; do
      git config "hook.check-$name.event" "$name"
      git config "hook.check-$name.command" "\"\$(git config core.hooksPath)/configured-$name\""
      hook "configured-$name" <<'HOOK'
printf '%s %s %s\n' "${0##*/}" "$#" "$(git config core.hooksPath)" >> "$HOOK_RUNS"
test "$(git config core.hooksPath)" = 'hooks with space'
HOOK
    done
    if [[ "$runner" == native ]]; then
      git add -A -- docs/
      git commit --cleanup=verbatim -m 'docs: change scoped fixture' -- docs/
    else
      commit
    fi
    assert_commit
  done
  diff "$temp/config-native-runs" "$temp/config-scoped-runs"

  for runner in native scoped; do
    fixture "config-failure-$runner"
    export HOOK_RUNS="$temp/config-failure-$runner-runs"
    git config hook.failure.event pre-commit
    git config hook.failure.command '"$(git config core.hooksPath)/configured-failure"'
    hook configured-failure <<'HOOK'
printf '%s\n' "$(git config core.hooksPath)" > "$HOOK_RUNS"
exit 19
HOOK
    result=0
    if [[ "$runner" == native ]]; then
      git add -A -- docs/
      git commit --cleanup=verbatim -m 'docs: change scoped fixture' -- docs/ || result=$?
    else
      commit || result=$?
    fi
    [[ "$result" == 1 ]] || fail "unexpected commit status: $runner $result"
    [[ "$(git rev-parse HEAD)" == "$baseline" ]] || fail 'HEAD changed after configured hook failed'
    assert_outside_preserved
  done
  diff "$temp/config-failure-native-runs" "$temp/config-failure-scoped-runs"

  fixture configured-outside
  git config hook.restage.event commit-msg
  git config hook.restage.command '"$(git config core.hooksPath)/restage"'
  hook restage <<'HOOK'
git add -- unstaged
HOOK
  if commit > "$temp/config-output" 2>&1; then fail 'configured commit-msg staged outside files'; fi
  grep -Fxq '  unstaged' "$temp/config-output"
  [[ "$(git rev-parse HEAD)" == "$baseline" ]] || fail 'HEAD changed after configured hook'
  assert_outside_preserved
fi

printf 'PASS scoped commits preserve hooks and the outside index and worktree\n'
