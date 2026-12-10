#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
helper="$ROOT/tests/acceptance/drill-worktree"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
export TMPDIR="$tmp/scratch"
mkdir "$TMPDIR" "$tmp/not a checkout"

fail() { printf 'FAIL %s\n' "$*" >&2; exit 1; }
reject() {
  local expected="$1" output
  shift
  if output="$("$@" 2>&1)"; then fail "expected rejection: $expected"; fi
  [[ "$output" == *"$expected"* ]] || fail "expected $expected, got $output"
  printf 'ok %s\n' "$expected"
}

check_environment() {
  reject 'HANDOFF_DRILL_DIR is not set' env -u HANDOFF_DRILL_DIR "$helper" create
  reject 'does not exist' env HANDOFF_DRILL_DIR="$tmp/missing" "$helper" create
  reject 'not a Git checkout' env HANDOFF_DRILL_DIR="$tmp/not a checkout" "$helper" create
  [[ -z "$(find "$TMPDIR" -maxdepth 1 -name 'handoff-drill.*' -print)" ]] || fail 'invalid checkout must create nothing'
}

setup_repo() {
  export HANDOFF_DRILL_DIR="$tmp/drill repo"
  git init -q -b main "$HANDOFF_DRILL_DIR"
  git -C "$HANDOFF_DRILL_DIR" -c core.hooksPath=/dev/null -c commit.gpgsign=false \
    -c user.name=Drill -c user.email=drill@example.test \
    commit -q --allow-empty -m 'initial commit'
  git -C "$HANDOFF_DRILL_DIR" remote add origin https://example.test/drill.git
  printf 'keep local work\n' > "$HANDOFF_DRILL_DIR/local.txt"
  original_status="$(git -C "$HANDOFF_DRILL_DIR" status --porcelain)"
  original_head="$(git -C "$HANDOFF_DRILL_DIR" rev-parse HEAD)"
}

check_main_checkout() {
  [[ "$(git -C "$HANDOFF_DRILL_DIR" status --porcelain)" == "$original_status" ]] || fail 'main checkout status changed'
  [[ "$(git -C "$HANDOFF_DRILL_DIR" rev-parse HEAD)" == "$original_head" ]] || fail 'main checkout HEAD changed'
  [[ "$(git -C "$HANDOFF_DRILL_DIR" branch --show-current)" == main ]] || fail 'main checkout branch changed'
  [[ "$(cat "$HANDOFF_DRILL_DIR/local.txt")" == 'keep local work' ]] || fail 'main checkout local file changed'
  [[ ! -e "$HANDOFF_DRILL_DIR/.agent-handoff" ]] || fail 'installer wrote role templates to the main checkout'
}

check_create() {
  path="$("$helper" create 2> "$tmp/install.log")" || { cat "$tmp/install.log" >&2; fail 'create must print a worktree path'; }
  [[ -d "$path" ]] || fail 'stdout must contain only the worktree path'
  [[ -f "$path/.claude/skills/git-commit-writer/SKILL.md" ]] || fail 'create must install the skill'
  [[ "$(git -C "$path" rev-parse HEAD)" == "$original_head" ]] || fail 'worktree must start at the drill HEAD'
  [[ "$(git -C "$path" remote get-url origin)" == https://example.test/drill.git ]] || fail 'worktree must share the drill remote'
  branch="$(git -C "$path" branch --show-current)"
  [[ -n "$branch" && "$branch" != main ]] || fail 'create must use a temporary branch'
  check_main_checkout
  printf 'ok create installs into a new worktree and leaves the main checkout alone\n'
}

check_remove() {
  reject 'not a worktree created by drill-worktree' "$helper" remove "$HANDOFF_DRILL_DIR"
  git -C "$HANDOFF_DRILL_DIR" worktree add -qb manual "$tmp/manual worktree"
  reject 'not a worktree created by drill-worktree' "$helper" remove "$tmp/manual worktree"
  [[ -d "$tmp/manual worktree" ]] || fail 'manual worktree was removed'
  git clone -q --shared "$HANDOFF_DRILL_DIR" "$tmp/other repo"
  reject 'not a worktree created by drill-worktree' env HANDOFF_DRILL_DIR="$tmp/other repo" "$helper" remove "$path"
  printf 'dirty worktree\n' > "$path/local.txt"
  "$helper" remove "$path"
  [[ ! -e "$path" ]] || fail 'worktree still exists'
  if git -C "$HANDOFF_DRILL_DIR" worktree list --porcelain | grep -Fx "worktree $path"; then fail 'worktree registration remains'; fi
  if git -C "$HANDOFF_DRILL_DIR" show-ref --verify --quiet "refs/heads/$branch"; then fail 'temporary branch remains'; fi
  check_main_checkout
  printf 'ok remove cleans up only the worktree created by the helper\n'
}

check_failed_create() {
  mkdir "$tmp/hooks"
  printf '#!/bin/sh\nexit 1\n' > "$tmp/hooks/post-checkout"
  chmod +x "$tmp/hooks/post-checkout"
  git -C "$HANDOFF_DRILL_DIR" config core.hooksPath "$tmp/hooks"
  before="$(git -C "$HANDOFF_DRILL_DIR" worktree list --porcelain)"
  reject 'could not create worktree' "$helper" create
  [[ "$(git -C "$HANDOFF_DRILL_DIR" worktree list --porcelain)" == "$before" ]] || fail 'failed creation left a registered worktree'
  [[ -z "$(git -C "$HANDOFF_DRILL_DIR" branch --list 'handoff-drill.*')" ]] || fail 'failed creation left a temporary branch'
  check_main_checkout
}

readme_block() {
  # LC_ALL=C: BSD awk compares strings by locale collation, where en_US.UTF-8 ranks different Chinese headings equal.
  LC_ALL=C awk -v heading="## $1" '
    $0 == heading { section = 1 }
    section && /^```bash$/ { code = 1; next }
    code && /^```$/ { found = 1; exit }
    code { print }
    END { if (!found) exit 1 }
  ' "$ROOT/tests/acceptance/README.md"
}

check_readme() {
  local index setup baseline candidate
  git -C "$HANDOFF_DRILL_DIR" config user.name Drill
  git -C "$HANDOFF_DRILL_DIR" config user.email drill@example.test
  printf 'staged work\n' > "$HANDOFF_DRILL_DIR/staged.txt"
  git -C "$HANDOFF_DRILL_DIR" add staged.txt
  original_status="$(git -C "$HANDOFF_DRILL_DIR" status --porcelain)"
  index="$(git -C "$HANDOFF_DRILL_DIR" ls-files --stage)"
  baseline="$(readme_block '準備並執行案例')"
  for candidate in '' "$tmp/missing" "$HANDOFF_DRILL_DIR"; do
    if (cd "$HANDOFF_DRILL_DIR" && wt="$candidate" bash -c "$baseline") > "$tmp/baseline.log" 2>&1; then
      fail "README baseline did not reject invalid worktree: ${candidate:-<empty>}"
    fi
    check_main_checkout
    [[ "$(git -C "$HANDOFF_DRILL_DIR" ls-files --stage)" == "$index" ]] || fail 'README changed the main index'
    [[ "$(cat "$HANDOFF_DRILL_DIR/staged.txt")" == 'staged work' ]] || fail 'README changed the staged file'
  done
  setup="$(readme_block '建立場地' | sed '/^export HANDOFF_DRILL_DIR=/d')"
  if (cd "$ROOT" && HANDOFF_DRILL_DIR="$tmp/missing" bash -c "$setup"$'\nprintf "reached the next step\\n"') > "$tmp/setup.log" 2>&1; then
    fail 'README continued after create failed'
  fi
  check_create
  (cd "$HANDOFF_DRILL_DIR" && wt="$path" bash -c "$baseline") > "$tmp/baseline.log" 2>&1 \
    || { cat "$tmp/baseline.log" >&2; fail 'README baseline failed in a real drill worktree'; }
  [[ "$(git -C "$path" log -1 --format=%s)" == 'chore: prepare installed skills for acceptance' ]] || fail 'README did not create the baseline'
  [[ "$(git -C "$path" rev-parse HEAD^)" == "$original_head" ]] || fail 'README baseline has the wrong parent'
  [[ -z "$(git -C "$path" status --porcelain)" ]] || fail 'README baseline left changes in the drill worktree'
  check_main_checkout
  "$helper" remove "$path"
  printf 'ok README stops before Git writes on invalid paths and commits the baseline only in the drill\n'
}

check_retry_remove() {
  local lock parent
  check_create
  parent="${path%/*}"
  lock="$(git -C "$HANDOFF_DRILL_DIR" rev-parse --path-format=absolute --git-path "refs/heads/$branch.lock")"
  : > "$lock"
  reject 'could not finish cleaning up the worktree' "$helper" remove "$path"
  [[ ! -e "$path" ]] || fail 'the worktree should be gone before the injected branch failure'
  git -C "$HANDOFF_DRILL_DIR" show-ref --verify --quiet "refs/heads/$branch" || fail 'the locked branch disappeared'
  rm -- "$lock"
  "$helper" remove "$path" || fail 'retry did not remove the unlocked branch'
  [[ ! -e "$parent" ]] || fail 'retry left the temporary parent'
  [[ -z "$(git -C "$HANDOFF_DRILL_DIR" branch --list 'handoff-drill.*')" ]] || fail 'retry left the temporary branch'
  [[ "$(git -C "$HANDOFF_DRILL_DIR" worktree list --porcelain | grep -c '^worktree ')" == 1 ]] || fail 'retry left a worktree registration'
  check_main_checkout
  printf 'ok remove retries after Git refuses to delete a locked branch\n'
}

check_retry_failed_create() {
  local parent lock output before
  mkdir "$tmp/locked-hooks"
  cat > "$tmp/locked-hooks/post-checkout" <<'EOF'
#!/usr/bin/env bash
set -eu
ref=$(git symbolic-ref HEAD)
lock=$(git rev-parse --path-format=absolute --git-path "$ref.lock")
: > "$lock"
exit 1
EOF
  chmod +x "$tmp/locked-hooks/post-checkout"
  git -C "$HANDOFF_DRILL_DIR" config core.hooksPath "$tmp/locked-hooks"
  before="$(git -C "$HANDOFF_DRILL_DIR" worktree list --porcelain)"
  if output="$("$helper" create 2>&1)"; then fail 'expected create and rollback to fail'; fi
  parent="$(find "$TMPDIR" -maxdepth 1 -type d -name 'handoff-drill.*' -print)"
  [[ -d "$parent" ]] || fail 'rollback did not keep the temporary parent'
  parent="$(cd "$parent" && pwd -P)"
  [[ "$output" == *'could not clean up failed worktree creation'* && "$output" == *"$parent/worktree"* ]] || fail 'rollback did not report its retry path'
  lock="$(git -C "$HANDOFF_DRILL_DIR" rev-parse --path-format=absolute --git-path "refs/heads/${parent##*/}.lock")"
  [[ -f "$lock" ]] || fail 'post-checkout hook did not hold the ref lock'
  [[ ! -e "$parent/worktree" ]] || fail 'rollback did not remove the temporary checkout'
  rm -- "$lock"
  "$helper" remove "$parent/worktree" || fail 'retry could not finish failed create rollback'
  [[ ! -e "$parent" ]] || fail 'failed create retry left the temporary parent'
  [[ -z "$(git -C "$HANDOFF_DRILL_DIR" branch --list 'handoff-drill.*')" ]] || fail 'failed create retry left the temporary branch'
  [[ "$(git -C "$HANDOFF_DRILL_DIR" worktree list --porcelain)" == "$before" ]] || fail 'failed create retry changed registered worktrees'
  check_main_checkout
  printf 'ok remove retries interrupted rollback after a failed checkout\n'
}

block_rmdir() {
  mkdir -p "$tmp/blocked-rmdir"
  cat > "$tmp/blocked-rmdir/rmdir" <<'EOF'
#!/bin/sh
printf 'rmdir: Permission denied\n' >&2
exit 1
EOF
  chmod +x "$tmp/blocked-rmdir/rmdir"
}

check_retry_parent() {
  local parent detail
  check_create
  parent="${path%/*}"
  if [[ "$1" == non-empty ]]; then
    printf 'keep this diagnostic\n' > "$parent/acceptance.log"
    reject 'retry remove with path' "$helper" remove "$path"
    mv "$parent/acceptance.log" "$tmp/acceptance.log"
    [[ "$(cat "$tmp/acceptance.log")" == 'keep this diagnostic' ]] || fail 'cleanup changed the retained diagnostic'
  else
    block_rmdir
    reject 'retry remove with path' env PATH="$tmp/blocked-rmdir:$PATH" "$helper" remove "$path"
  fi
  [[ ! -e "$path" ]] || fail 'failed parent cleanup left the checkout'
  [[ -z "$(git -C "$HANDOFF_DRILL_DIR" branch --list "$branch")" ]] || fail 'failed parent cleanup left the branch'
  "$helper" remove "$path" || fail "retry failed after rmdir error: $1"
  [[ -z "$(find "$TMPDIR" -maxdepth 1 -name "${parent##*/}*" -print)" ]] || fail 'retry left a temporary artifact'
  detail="$(git -C "$HANDOFF_DRILL_DIR" worktree list --porcelain)"
  [[ "$detail" != *"worktree $path"* ]] || fail 'retry left a worktree registration'
  check_main_checkout
  printf 'ok remove retries after rmdir fails (%s)\n' "$1"
}

check_retry_early_create() {
  local repo="$tmp/unborn-drill" scratch="$tmp/unborn-scratch" parent output
  mkdir "$scratch"
  git init -q -b main "$repo"
  block_rmdir
  if output="$(PATH="$tmp/blocked-rmdir:$PATH" HANDOFF_DRILL_DIR="$repo" TMPDIR="$scratch" "$helper" create 2>&1)"; then
    fail 'expected checkout and parent cleanup to fail'
  fi
  parent="$(find "$scratch" -maxdepth 1 -type d -name 'handoff-drill.*' -print)"
  [[ -d "$parent" ]] || fail 'early checkout failure did not leave its temporary parent'
  parent="$(cd "$parent" && pwd -P)"
  [[ "$output" == *'could not clean up failed worktree creation'* && "$output" == *"$parent/worktree"* ]] \
    || fail 'early checkout rollback did not report its retry path'
  HANDOFF_DRILL_DIR="$repo" "$helper" remove "$parent/worktree" || fail 'retry could not clean up early checkout failure'
  [[ -z "$(find "$scratch" -maxdepth 1 -name "${parent##*/}*" -print)" ]] || fail 'retry left an early checkout temporary artifact'
  printf 'ok remove retries parent cleanup after checkout failed before registration\n'
}

check_failed_install() {
  # An installation that exits 1 (here rsync fails) is rolled back: no worktree, no temporary branch, main checkout alone.
  mkdir -p "$tmp/failing-rsync"
  printf '#!/bin/sh\nexit 1\n' > "$tmp/failing-rsync/rsync"
  chmod +x "$tmp/failing-rsync/rsync"
  local worktrees
  worktrees="$(git -C "$HANDOFF_DRILL_DIR" worktree list --porcelain | grep -c '^worktree ')"
  reject 'could not install skills into the worktree' env PATH="$tmp/failing-rsync:$PATH" "$helper" create
  [[ -z "$(find "$TMPDIR" -maxdepth 1 -name 'handoff-drill.*' -print)" ]] || fail 'failed installation left a temporary directory'
  [[ -z "$(git -C "$HANDOFF_DRILL_DIR" for-each-ref --format='%(refname)' 'refs/heads/handoff-drill.*')" ]] \
    || fail 'failed installation left a temporary branch'
  [[ "$(git -C "$HANDOFF_DRILL_DIR" worktree list --porcelain | grep -c '^worktree ')" == "$worktrees" ]] \
    || fail 'failed installation left a registered worktree'
  check_main_checkout
  printf 'ok create removes the worktree when the installation exits 1\n'
}

case "${1:-all}" in
  environment) check_environment ;;
  create) setup_repo; check_create ;;
  remove) setup_repo; check_create; check_remove ;;
  failure) setup_repo; check_failed_create ;;
  failed-install) setup_repo; check_failed_install ;;
  readme) setup_repo; check_readme ;;
  retry-remove) setup_repo; check_retry_remove ;;
  retry-create) setup_repo; check_retry_failed_create ;;
  retry-parent) setup_repo; check_retry_parent "${2:-non-empty}" ;;
  retry-early-create) check_retry_early_create ;;
  all)
    check_environment
    setup_repo
    check_retry_remove
    check_retry_parent non-empty
    check_retry_parent permission-denied
    check_retry_early_create
    check_create; check_remove
    check_failed_create
    check_retry_failed_create
    git -C "$HANDOFF_DRILL_DIR" config --unset core.hooksPath
    check_failed_install
    check_readme
    ;;
  *) fail 'expected environment, create, remove, failure, failed-install, readme, retry-remove, retry-create, retry-parent, retry-early-create, or all' ;;
esac
