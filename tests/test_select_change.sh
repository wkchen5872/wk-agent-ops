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
  index="$(git -C "${CLAUDE_PROJECT_DIR:-.}" rev-parse --path-format=absolute --git-path index 2>/dev/null)" || return 0
  if [[ -f "$index" ]]; then
    shasum -a 256 "$index"
  fi
}

check() {
  local name="$1" expected_rc="$2" expected="$3"
  shift 3
  local rc=0 actual before_index before_stash
  before_index="$(index_checksum)"
  before_stash="$(git -C "${CLAUDE_PROJECT_DIR:-.}" stash list 2>/dev/null || true)"
  actual="$("$SELECTOR" "$@" 2>"$scratch/stderr")" || rc=$?
  if [[ "$rc" != "$expected_rc" || "$actual" != "$expected" ]]; then
    printf 'FAIL %s (expected exit %s, actual %s)\n' "$name" "$expected_rc" "$rc" >&2
    diff -u <(printf '%s\n' "$expected") <(printf '%s\n' "$actual") >&2 || true
    cat "$scratch/stderr" >&2
    failures=$((failures + 1))
  elif [[ "$before_index" != "$(index_checksum)" || "$before_stash" != "$(git -C "${CLAUDE_PROJECT_DIR:-.}" stash list 2>/dev/null || true)" ]]; then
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

mkdir "$scratch/other-repo"
git -C "$scratch/other-repo" init -q -b main
cd "$scratch/other-repo"
CLAUDE_PROJECT_DIR="$scratch/project" check 'Claude project directory takes precedence' 0 $'status=ok\nchange=alpha'
cd "$scratch/project"

rmdir openspec/changes/alpha
: > openspec/changes/archive/2026-12-01-previous/tasks.md
check 'archived leftovers are not resumed' 3 $'status=none\nreason=no-unarchived-change'

if [[ "$failures" != 0 ]]; then
  exit 1
fi
