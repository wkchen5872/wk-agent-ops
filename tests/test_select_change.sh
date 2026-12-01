#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SELECTOR="$ROOT/template/common/skills/openspec-commit/scripts/select-change"
scratch="$(mktemp -d)"
trap 'rm -rf "$scratch"' EXIT
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null LC_ALL=C
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE CLAUDE_PROJECT_DIR

failures=0

index_checksum() {
  local index
  index="$(git rev-parse --path-format=absolute --git-path index 2>/dev/null)" || return 0
  if [[ -f "$index" ]]; then
    shasum -a 256 "$index"
  fi
}

check() {
  local name="$1" expected_rc="$2" expected="$3"
  shift 3
  local rc=0 actual before_index before_stash
  before_index="$(index_checksum)"
  before_stash="$(git stash list 2>/dev/null || true)"
  actual="$("$SELECTOR" "$@" 2>"$scratch/stderr")" || rc=$?
  if [[ "$rc" != "$expected_rc" || "$actual" != "$expected" ]]; then
    printf 'FAIL %s (expected exit %s, actual %s)\n' "$name" "$expected_rc" "$rc" >&2
    diff -u <(printf '%s\n' "$expected") <(printf '%s\n' "$actual") >&2 || true
    cat "$scratch/stderr" >&2
    failures=$((failures + 1))
  elif [[ "$before_index" != "$(index_checksum)" || "$before_stash" != "$(git stash list 2>/dev/null || true)" ]]; then
    printf 'FAIL %s (index or stash changed)\n' "$name" >&2
    failures=$((failures + 1))
  else
    printf 'PASS %s\n' "$name"
  fi
}

cd "$scratch"
check 'outside Git' 3 $'status=none\nreason=not-git-worktree'
check 'extra arguments' 64 '' alpha beta

mkdir "$scratch/project"
cd "$scratch/project"
git init -q -b main
git config user.name Fixture
git config user.email fixture@example.test
git config commit.gpgsign false
git config core.hooksPath /dev/null
printf '/.agent-handoff/\n' > .gitignore
printf 'initial\n' > tracked
git add -A
git commit -qm baseline
printf 'existing stash\n' > tracked
git stash push -q -m fixture

check 'no changes directory' 3 $'status=none\nreason=no-changes-directory'
mkdir -p openspec/changes/{archive/2026-12-01-previous,beta,alpha}
: > openspec/changes/beta/.openspec.yaml
git add -A
git commit -qm 'add registered change'

check 'explicit active change' 0 $'status=ok\nchange=beta' beta
check 'mixed candidates sorted' 3 $'status=choose\ncandidate=alpha\ncandidate=beta'
check 'unknown name with candidates' 3 $'status=none\nreason=not-unarchived\nchange=missing' missing
check 'archive dated name refused' 3 $'status=none\nreason=not-unarchived\nchange=2026-12-01-previous' 2026-12-01-previous
check 'archive directory refused' 3 $'status=none\nreason=not-unarchived\nchange=archive' archive

rmdir openspec/changes/alpha
check 'only registered change' 0 $'status=ok\nchange=beta'
mkdir openspec/changes/alpha
git rm -q openspec/changes/beta/.openspec.yaml
git commit -qm 'remove registered change'
check 'only unregistered change' 0 $'status=ok\nchange=alpha'

printf 'edited\n' > tracked
check 'unstaged path' 3 $'status=dirty\nchange=alpha\npath=tracked'
git add tracked
check 'staged path' 3 $'status=dirty\nchange=alpha\npath=tracked'
git restore --source HEAD --staged --worktree -- tracked
mkdir -p 'untracked files'
: > 'untracked files/a.txt'
check 'untracked nested path' 3 $'status=dirty\nchange=alpha\npath="untracked files/a.txt"'
rm 'untracked files/a.txt'

mkdir .agent-handoff
: > .agent-handoff/loop.yaml
check 'ignored content' 0 $'status=ok\nchange=alpha'
touch -t 200001010000 tracked
check 'mtime-only change' 0 $'status=ok\nchange=alpha'

launch="$scratch/project"
finish="$scratch/finish"
git worktree add -q --detach "$finish" HEAD
mkdir -p "$finish/openspec/changes/alpha"
cd "$finish"
CLAUDE_PROJECT_DIR="$finish" check 'matching finish worktree is clean' 0 $'status=ok\nchange=alpha' alpha
CLAUDE_PROJECT_DIR="$scratch/missing" check 'unresolvable project directory stops' 3 \
  $'status=none\nreason=invalid-project-directory' alpha
for state in untracked unstaged staged; do
  case "$state" in
    untracked)
      printf 'private\n' > private-edits.txt
      path=private-edits.txt ;;
    unstaged)
      printf 'private\n' > tracked
      path=tracked ;;
    staged)
      git add tracked
      path=tracked ;;
  esac
  CLAUDE_PROJECT_DIR="$launch" check "different linked worktree cannot hide $state content" 3 \
    $'status=none\nreason=worktree-mismatch' alpha
  CLAUDE_PROJECT_DIR="$finish" check "matching finish worktree detects $state content" 3 \
    "$(printf 'status=dirty\nchange=alpha\npath=%s' "$path")" alpha
  [[ "$state" != untracked ]] || rm private-edits.txt
done
cd "$launch"

rmdir openspec/changes/alpha
: > openspec/changes/archive/2026-12-01-previous/tasks.md
check 'archived leftovers are not resumed' 3 $'status=none\nreason=no-unarchived-change'

init_filter_repo() {
  mkdir "$1"
  cd "$1"
  git init -q -b main
  git config user.name Fixture
  git config user.email fixture@example.test
  git config commit.gpgsign false
  git config core.hooksPath /dev/null
  mkdir -p openspec/changes/alpha
}

repo_snapshot() {
  find . -type f -exec shasum -a 256 {} + | sort
}

assert_snapshot() {
  if ! repo_snapshot | cmp -s "$scratch/before" -; then
    printf 'FAIL %s (worktree or Git metadata changed)\n' "$1" >&2
    failures=$((failures + 1))
  fi
}

init_filter_repo "$scratch/filters"
git config filter.probe.clean 'touch filter-was-run && cat'
printf 'filtered filter=probe\n' > .gitattributes
printf 'original\n' > filtered
touch -t 200001010000 filtered
git add .gitattributes filtered
git commit -qm 'add filtered file'
rm -f filter-was-run
repo_snapshot > "$scratch/before"
check 'cached clean filtered file is accepted' 0 $'status=ok\nchange=alpha' alpha
assert_snapshot 'cached clean filtered file'

touch -t 200101010000 filtered
repo_snapshot > "$scratch/before"
check 'filtered mtime-only change stops without running clean filter' 3 $'status=none\nreason=git-status-failed' alpha
assert_snapshot 'marker filter'
rm -f filter-was-run

printf 'modified\n' > filtered
repo_snapshot > "$scratch/before"
check 'same-size filtered content change stops without running clean filter' 3 $'status=none\nreason=git-status-failed' alpha
assert_snapshot 'same-size filtered content'

init_filter_repo "$scratch/parent"
git -c protocol.file.allow=always submodule add -q "$scratch/filters" child
git add .gitmodules child
git commit -qm 'add child worktree'
printf 'untracked\n' > child/untracked
check 'untracked submodule content is still dirty' 3 $'status=dirty\nchange=alpha\npath=child' alpha
rm child/untracked
git -C child config filter.probe.clean 'touch child-filter-was-run && cat'
touch -t 200201010000 child/filtered
repo_snapshot > "$scratch/before"
check 'submodule filter cannot run during status' 3 $'status=none\nreason=git-status-failed' alpha
assert_snapshot 'submodule marker filter'

if git lfs version >/dev/null 2>&1; then
  init_filter_repo "$scratch/lfs"
  git lfs install --local --skip-repo >/dev/null
  git lfs track '*.bin' >/dev/null
  printf '1111\n' > sample.bin
  git add .gitattributes sample.bin
  git commit -qm 'add LFS content'
  printf '2222\n' > sample.bin
  repo_snapshot > "$scratch/before"
  check 'same-size LFS content change stops without writing objects' 3 $'status=none\nreason=git-status-failed' alpha
  assert_snapshot 'LFS object set and Git index'
else
  printf 'SKIP same-size LFS content (git-lfs unavailable)\n'
fi

if [[ "$failures" != 0 ]]; then
  exit 1
fi
