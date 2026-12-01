#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
RESOLVER="$ROOT/template/common/skills/doc-updater/scripts/resolve-range"
scratch="$(mktemp -d)"
trap 'rm -rf "$scratch"' EXIT

# Keep fixture Git commands independent of a caller's hook and Git configuration.
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null LC_ALL=C
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE

init_repo() {
  mkdir -p "$scratch/$1"
  cd "$scratch/$1"
  git init -q -b main
  git config user.name Fixture
  git config user.email fixture@example.test
  git config commit.gpgsign false
  git config core.hooksPath /dev/null
}

record() {
  git add -A
  git commit -qm "$1"
  git rev-parse HEAD
}

check() {
  local name="$1" expected_rc="$2" expected="$3" rc=0 actual
  shift 3
  actual="$("$RESOLVER" "$@" 2>"$scratch/stderr")" || rc=$?
  if [[ "$rc" != "$expected_rc" || "$actual" != "$expected" ]]; then
    printf '%s failed (expected status %s, actual %s)\n' "$name" "$expected_rc" "$rc" >&2
    diff -u <(printf '%s\n' "$expected") <(printf '%s\n' "$actual") >&2 || true
    cat "$scratch/stderr" >&2
    exit 1
  fi
  printf '✓ %s\n' "$name"
}

check_none() {
  local name="$1" reason="$2" source="$3"
  shift 3
  check "$name" 3 "$(printf 'status=none\nreason=%s\nsource=%s' "$reason" "$source")" "$@"
}

check "scope is required" 64 ""
check "two scopes conflict" 64 "" --change sample --branch main
check "repeated scope conflicts" 64 "" --change sample --change sample
check "base is branch-only" 64 "" --range A..B --base main
check "missing flag value" 64 "" --branch --base main

init_repo changes
weird='a space\backslash'
printf 'first\n' > "$weird"
printf 'removed\n' > removed
first="$(record 'feat(sample): first')"
printf 'unrelated\n' > prefix
record 'feat(sample-extra): prefix scope' >/dev/null
printf 'unrelated\n' > body
git add body
git commit -qm 'chore: unrelated subject' -m 'fix(sample): body only'
mv removed replacement
last="$(record 'fix(sample)!: move old file')"
check "exact, non-contiguous change scope and raw paths" 0 "status=resolved
source=change
commit=$first feat(sample): first
commit=$last fix(sample)!: move old file
path=present $weird
path=absent removed
path=present replacement" --change sample
check_none "missing change" no-commits change --change missing
check_none "invalid change name" invalid-change change --change 'sample_BAD'
printf 'newline\n' > $'two\nlines'
record 'feat(newline): add newline path' >/dev/null
check_none "newline path fails atomically" unsupported-path change --change newline

# Construct exact parent graphs without relying on a merge strategy.
merge_commit() {
  local title="$1" parent
  shift
  local args=()
  for parent in "$@"; do args+=(-p "$parent"); done
  git commit-tree "$merge_tree" "${args[@]}" -m "$title"
}

init_repo branches
printf 'root\n' > root
root="$(record root)"
printf 'merge-only\n' > merge-only
git add merge-only
merge_tree="$(git write-tree)"
git reset -q --hard HEAD
git branch release
printf 'main\n' > main
main="$(record main)"
git switch -q release
printf 'release\n' > release
release="$(record release)"
git switch -qc topic/feature "$root"
printf 'topic\n' > topic
tip="$(record topic)"
git remote add origin "$scratch/offline"
git remote add upstream "$scratch/offline"
git update-ref refs/remotes/origin/topic/feature "$tip"
git update-ref refs/remotes/upstream/topic/feature "$main"

check "local branch wins and main is the default" 0 "status=resolved
source=branch
base=$root
head=$tip
commit=$tip topic
path=present topic" --branch topic/feature
git update-ref refs/remotes/origin/remote-only "$tip"
check "remote-tracking branch" 0 "status=resolved
source=branch
base=$root
head=$tip
commit=$tip topic
path=present topic" --branch remote-only
git update-ref refs/remotes/upstream/remote-only "$tip"
check "equal remote-tracking tips agree" 0 "status=resolved
source=branch
base=$root
head=$tip
commit=$tip topic
path=present topic" --branch remote-only
git update-ref refs/remotes/upstream/remote-only "$main"
check_none "different remote-tracking tips" ambiguous-branch branch --branch remote-only
check_none "branch is missing" branch-not-found branch --branch feature
git remote add team/upstream "$scratch/offline"
git update-ref refs/remotes/team/upstream/topic "$tip"
check "remote name with a slash" 0 "status=resolved
source=branch
base=$root
head=$tip
commit=$tip topic
path=present topic" --branch topic
check_none "remote namespace is not part of the branch name" branch-not-found branch --branch upstream/topic
git remote add mirror "$scratch/offline"
git update-ref refs/remotes/mirror/topic "$root"
check_none "a slash-named remote can disagree with another remote" ambiguous-branch branch --branch topic
git tag refs/heads/phantom "$tip"
check_none "a similarly qualified tag is not a branch" branch-not-found branch --branch phantom
check_none "base is missing" base-not-found branch --branch topic/feature --base missing
git branch no-work "$root"
check_none "branch has no own commits" no-commits branch --branch no-work

main_merge="$(merge_commit 'merge into main' "$main" "$tip")"
release_merge="$(merge_commit 'merge into release' "$release" "$tip")"
git update-ref refs/heads/main "$main_merge"
git update-ref refs/heads/release "$release_merge"
git switch -q main
check "branch merged into main" 0 "status=resolved
source=branch
base=$root
head=$tip
commit=$tip topic
merge=$main_merge merge into main
path=absent topic" --branch topic/feature
check "specified base uses release merge even on main" 0 "status=resolved
source=branch
base=$root
head=$tip
commit=$tip topic
merge=$release_merge merge into release
path=absent topic" --branch topic/feature --base release
twice="$(merge_commit 'merge same tip again' "$main_merge" "$tip")"
git branch twice "$twice"
check_none "multiple landing merges" ambiguous-merge branch --branch topic/feature --base twice

git switch -q topic/feature
printf 'new\n' > added
added="$(record added)"
check "new commits since an earlier merge" 0 "status=resolved
source=branch
base=$tip
head=$added
commit=$added added
path=present added" --branch topic/feature
git switch -qc contains-tip
printf 'extra\n' > extra
record extra >/dev/null
check "topic tip reachable on another branch" 0 "status=resolved
source=branch
base=$tip
head=$added
commit=$added added
path=present added" --branch topic/feature
git switch -q main
check_none "new topic tip unreachable on base" head-not-reachable branch --branch topic/feature

cross_base="$(merge_commit 'merge side into base' "$main_merge" "$release")"
cross_tip="$(merge_commit 'merge side into topic' "$added" "$release")"
git branch cross-base "$cross_base"
git branch cross-topic "$cross_tip"
check_none "unreachable tip takes precedence over multiple merge bases" head-not-reachable branch \
  --branch cross-topic --base cross-base
git switch -q cross-topic
check_none "criss-cross merge bases after an earlier landing" ambiguous-merge-base branch \
  --branch cross-topic --base cross-base

unrelated="$(git commit-tree "$merge_tree" -m unrelated)"
git branch unrelated "$unrelated"
check_none "branch and base have no shared ancestor" no-merge-base branch \
  --branch cross-topic --base unrelated

git branch fast-forward "$added"
check_none "fast-forward has no landing merge" no-commits branch \
  --branch topic/feature --base fast-forward
git switch -q --detach "$main_merge"
check "merge inside branch scope excludes its own paths" 0 "status=resolved
source=branch
base=$main
head=$main_merge
commit=$tip topic
merge=$main_merge merge into main
path=absent topic" --branch main --base "$main"
check "unmerged branch with explicit base" 0 "status=resolved
source=branch
base=$root
head=$main_merge
commit=$main main
commit=$tip topic
merge=$main_merge merge into main
path=absent main
path=absent topic" --branch main --base "$release"

check "explicit range" 0 "status=resolved
source=range
base=$main
head=$main_merge
commit=$tip topic
merge=$main_merge merge into main
path=absent topic" --range "$main..HEAD"
check_none "missing range start" range-start-not-found range --range 'missing..HEAD'
check_none "missing range end" range-end-not-found range --range 'HEAD..missing'
check_none "backward range" range-not-ancestral range --range "HEAD..$main"
check_none "triple-dot is not a range" invalid-range range --range "$main...HEAD"
check_none "equal ends" no-commits range --range 'HEAD..HEAD'
check_none "range end outside checkout" head-not-reachable range --range "$root..$added"
git switch -q --detach "$twice"
check_none "merge-only range" merge-only range --range 'HEAD^1..HEAD'

init_repo dirty
for path in both staged unstaged revived ':(glob)*'; do
  printf 'original\n' > "$path"
done
first="$(record 'feat(dirty): add files')"
git rm -q revived
last="$(record 'fix(dirty): remove revived')"
for path in both staged; do printf 'staged\n' > "$path"; done
git add both staged
git show HEAD:both > both
printf 'unstaged\n' > unstaged
printf 'untracked\n' > revived
printf 'unrelated\n' > untracked
printf 'unrelated\n' > $'new\nline'
git status --porcelain=v1 -z > "$scratch/status"
git for-each-ref > "$scratch/refs"
git config --list > "$scratch/config"
cp "$(git rev-parse --git-path index)" "$scratch/index"
git hash-object both staged unstaged revived untracked $'new\nline' > "$scratch/blobs"
mkdir invocation
cd invocation
check "only touched paths can be dirty and staged changes survive worktree cancellation" 0 "status=resolved
source=change
commit=$first feat(dirty): add files
commit=$last fix(dirty): remove revived
path=present :(glob)*
path=present both
path=absent revived
path=present staged
path=present unstaged
dirty=both
dirty=revived
dirty=staged
dirty=unstaged" --change dirty
cd ..
cmp "$scratch/index" "$(git rev-parse --git-path index)"
git -c core.fsmonitor=false --no-optional-locks status --porcelain=v1 -z | cmp "$scratch/status" -
git for-each-ref | cmp "$scratch/refs" -
git config --list | cmp "$scratch/config" -
git hash-object both staged unstaged revived untracked $'new\nline' | cmp "$scratch/blobs" -
printf '✓ resolver leaves worktree, index, refs and config unchanged\n'

cd "$scratch"
check_none "outside a Git repository" not-a-repository change --change dirty

init_repo filters
git config filter.probe.clean 'touch filter-was-run && cat'
git config filter.probe.required true
printf 'filtered filter=probe\n' > .gitattributes
printf 'original\n' > filtered
first="$(record 'feat(filters): add filtered file')"
rm -f filter-was-run
printf 'modified\n' > filtered
check "modified filtered file is still dirty" 0 "status=resolved
source=change
commit=$first feat(filters): add filtered file
path=present .gitattributes
path=present filtered
dirty=filtered" --change filters
if [[ -e filter-was-run ]]; then
  printf 'configured clean filter ran and wrote to the worktree\n' >&2
  exit 1
fi
printf '✓ configured clean filter was not executed\n'
