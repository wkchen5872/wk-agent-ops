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

check_empty_filters() {
  local checkout="$1" location="$2" kind command
  for kind in clean process; do
    case "$kind" in
      clean) command='touch empty-filter-was-run && cat' ;;
      process) command='touch empty-filter-was-run && git-lfs filter-process' ;;
    esac
    git -C "$checkout" config "filter..$kind" "$command"
    touch -t 200301010000 "$checkout/filtered"
    repo_snapshot > "$scratch/before"
    check "empty-name $kind filter in $location stops verification" 3 \
      $'status=none\nreason=git-status-failed' alpha
    assert_snapshot "empty-name $kind filter in $location"
    rm -f "$checkout/empty-filter-was-run"
    git -C "$checkout" config --unset "filter..$kind"
  done
}

init_filter_repo "$scratch/empty-filter"
printf 'filtered filter=\n' > .gitattributes
printf 'original\n' > filtered
git add .gitattributes filtered
git commit -qm 'add file with an empty filter name'
check_empty_filters . root

init_filter_repo "$scratch/empty-filter-parent"
git -c protocol.file.allow=always submodule add -q "$scratch/empty-filter" child
git add .gitmodules child
git commit -qm 'add child with an empty filter name'
check_empty_filters child submodule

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

init_filter_repo "$scratch/partial-source"
git config uploadpack.allowFilter true
printf 'tracked text\n' > .gitattributes
printf 'original\n' > tracked
git add .gitattributes tracked
git commit -qm 'add index attributes and content'
attributes_oid="$(git rev-parse HEAD:.gitattributes)"
attributes_commit="$(git rev-parse HEAD)"

partial_repo() {
  git -c protocol.file.allow=always clone -q --filter=blob:none --no-checkout \
    "file://$scratch/partial-source" "$scratch/$1"
  cd "$scratch/$1"
  git read-tree HEAD
  mkdir -p openspec/changes/alpha
  if GIT_NO_LAZY_FETCH=1 GIT_ALLOW_PROTOCOL= git cat-file -e "$attributes_oid" 2>/dev/null; then
    printf 'FAIL partial clone fixture already has the attributes blob\n' >&2
    exit 1
  fi
}

check_partial() {
  local label="$1" trace="$scratch/$2.trace"
  repo_snapshot > "$scratch/before"
  GIT_TRACE="$trace" check "$label" 3 $'status=none\nreason=git-status-failed' alpha
  assert_snapshot "$label"
  if grep -Eq '(^|[[:space:]])fetch([[:space:]]|$)|git-upload-pack|git-remote-' "$trace" ||
    GIT_NO_LAZY_FETCH=1 GIT_ALLOW_PROTOCOL= git cat-file -e "$attributes_oid" 2>/dev/null; then
    printf 'FAIL %s (attempted a fetch or obtained the missing blob)\n' "$label" >&2
    failures=$((failures + 1))
  fi
}

partial_repo partial-dirty
printf 'modified\n' > tracked
check_partial 'partial clone stops when index attributes are missing' partial-dirty

partial_repo partial-apparently-clean
git update-index --skip-worktree .gitattributes
printf 'original\n' > tracked
touch -t 200001010000 tracked
check_partial 'partial clone never treats missing attributes as clean' partial-apparently-clean

git -C "$scratch/partial-source" rm -q .gitattributes
git -C "$scratch/partial-source" commit -qm 'remove attributes from the current worktree'
partial_repo partial-other-attributes
git config attr.tree "$attributes_commit"
printf 'original\n' > tracked
touch -t 200001010000 tracked
check_partial 'partial clone stops when its configured attributes tree lacks a blob' partial-other-attributes
git config --unset attr.tree
GIT_ATTR_SOURCE="$attributes_commit" check_partial \
  'partial clone stops when attributes specified in the environment are missing' partial-env-attributes
GIT_ALLOW_PROTOCOL=file git cat-file blob "$attributes_oid" >/dev/null
repo_snapshot > "$scratch/before"
GIT_ATTR_SOURCE="$attributes_commit" check 'partial clone continues when its required attributes are local' 0 \
  $'status=ok\nchange=alpha' alpha
assert_snapshot 'partial clone with local attributes'

init_filter_repo "$scratch/attribute-subtree"
mkdir attributes
printf 'tracked text\n' > attributes/.gitattributes
printf 'original\n' > tracked
git add attributes/.gitattributes tracked
git commit -qm 'add locally available attributes subtree'
git config attr.tree HEAD:attributes
touch -t 200001010000 tracked
[[ "$(git check-attr text -- tracked)" == "tracked: text: set" ]]
repo_snapshot > "$scratch/before"
check 'locally available attributes subtree is accepted' 0 $'status=ok\nchange=alpha' alpha
assert_snapshot 'locally available attributes subtree'

if [[ "$failures" != 0 ]]; then
  exit 1
fi
