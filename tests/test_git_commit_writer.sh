#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
writer="${1:-$ROOT/template/common/skills/git-commit-writer/scripts/commit-scoped}"
temp="$(mktemp -d)"
trap 'rm -rf -- "$temp"' EXIT
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null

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
  GIT_LITERAL_PATHSPECS=1 git add -A -- docs/
  "$writer" 'docs: change scoped fixture' -- docs/
}

assert_commit() {
  [[ "$(git rev-parse HEAD^)" == "$baseline" ]] || fail 'one new commit'
  git diff-tree --no-commit-id --name-only -r HEAD |
    diff - <(printf '%s\n' docs/guide.md 'docs/new [file].md' docs/remove.md)
  assert_outside_preserved
}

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
for name in pre-commit prepare-commit-msg commit-msg post-commit; do
  hook "$name" <<'HOOK'
test "$(git config core.hooksPath)" = 'hooks with space'
printf '%s %s\n' "${0##*/}" "$#" >> 'hooks with space/runs'
HOOK
done
commit
assert_commit
diff - 'hooks with space/runs' <<'RUNS'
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
printf 'PASS scoped commits preserve hooks and the outside index and worktree\n'
