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

case "${1:-all}" in
  environment) check_environment ;;
  create) setup_repo; check_create ;;
  remove) setup_repo; check_create; check_remove ;;
  failure) setup_repo; check_failed_create ;;
  all) check_environment; setup_repo; check_create; check_remove; check_failed_create ;;
  *) fail 'expected environment, create, remove, failure, or all' ;;
esac
