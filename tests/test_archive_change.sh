#!/usr/bin/env bash
# Behavior test for openspec-commit/scripts/archive-change, using the real OpenSpec CLI.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SCRIPT="$ROOT/template/common/skills/openspec-commit/scripts/archive-change"
scratch="$(mktemp -d)"
trap 'rm -rf "$scratch"' EXIT
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null LC_ALL=C
unset CLAUDE_PROJECT_DIR
failures=0

pass() { printf 'PASS %s\n' "$1"; }
fail() { printf 'FAIL %s\n' "$1" >&2; failures=$((failures + 1)); }

requirement() {  # name, verb
  printf '### Requirement: %s\nThe system SHALL %s.\n\n#### Scenario: %s works\n- **WHEN** used\n- **THEN** it %ss\n\n' "$1" "$2" "$1" "$2"
}

# make_repo <dir> <tasks-line> <delta-spec-content or empty>
make_repo() {
  local dir="$1" task="$2" delta="$3"
  mkdir -p "$dir/openspec/specs/cap" "$dir/openspec/changes/demo"
  git -C "$dir" init -q -b main
  {
    printf '# cap Specification\n\n## Purpose\nFixture capability.\n\n## Requirements\n\n'
    requirement Keep keep
    requirement Old 'do the old thing'
    requirement Gone vanish
  } > "$dir/openspec/specs/cap/spec.md"
  printf '## Why\nFixture.\n\n## What Changes\n- Fixture.\n' > "$dir/openspec/changes/demo/proposal.md"
  printf '## 1. Work\n\n%s 1.1 Do it\n' "$task" > "$dir/openspec/changes/demo/tasks.md"
  if [[ -n "$delta" ]]; then
    mkdir -p "$dir/openspec/changes/demo/specs/cap"
    printf '%s' "$delta" > "$dir/openspec/changes/demo/specs/cap/spec.md"
  fi
  git -C "$dir" add -A
  git -C "$dir" -c user.name=F -c user.email=f@example.test -c commit.gpgsign=false commit -qm baseline
}

FULL_DELTA="$(
  printf '## ADDED Requirements\n\n'; requirement New 'do the new thing'
  printf '## MODIFIED Requirements\n\n'; requirement Old 'do the improved thing'
  printf '## REMOVED Requirements\n\n### Requirement: Gone\n**Reason**: Obsolete.\n**Migration**: None.\n'
)"

# run <dir> [args...] → sets out, rc
run() {
  local dir="$1"; shift
  rc=0
  out="$(cd "$dir" && "$SCRIPT" "$@" 2>"$scratch/stderr")" || rc=$?
}

expect() {  # name, expected rc, expected output
  if [[ "$rc" == "$2" && "$out" == "$3" ]]; then pass "$1"; else
    fail "$1 (exit $rc, expected $2)"
    diff -u <(printf '%s\n' "$3") <(printf '%s\n' "$out") >&2 || true
    cat "$scratch/stderr" >&2
  fi
}

archive_dir="openspec/changes/archive/$(date +%Y-%m-%d)-demo"

# Synced: ADDED + MODIFIED + REMOVED, identical to a direct CLI archive.
make_repo "$scratch/sync" '- [x]' "$FULL_DELTA"
cp -R "$scratch/sync" "$scratch/direct"
run "$scratch/sync" demo
expect 'delta specs are synced' 0 "status=ok
change=demo
archive_path=$archive_dir
specs=synced
added=1
modified=1
removed=1
renamed=0"
(cd "$scratch/direct" && openspec archive demo -y >/dev/null 2>&1)
diff -r "$scratch/sync/openspec" "$scratch/direct/openspec" >/dev/null \
  && pass 'result matches a direct openspec archive' || fail 'result matches a direct openspec archive'

# No delta specs.
make_repo "$scratch/none" '- [x]' ''
run "$scratch/none" demo
expect 'no delta specs' 0 "status=ok
change=demo
archive_path=$archive_dir
specs=none"

# Delta already in the main specs: archive the synced repo's change again from its pre-archive copy.
make_repo "$scratch/again" '- [x]' "$FULL_DELTA"
cp "$scratch/direct/openspec/specs/cap/spec.md" "$scratch/again/openspec/specs/cap/spec.md"
git -C "$scratch/again" -c user.name=F -c user.email=f@example.test -c commit.gpgsign=false commit -qam synced
run "$scratch/again" demo
expect 'delta already synced' 0 "status=ok
change=demo
archive_path=$archive_dir
specs=already-synced
added=0
modified=0
removed=0
renamed=0"

# Incomplete tasks: stop before archive, nothing changes.
make_repo "$scratch/tasks" '- [ ]' "$FULL_DELTA"
run "$scratch/tasks" demo
expect 'incomplete tasks stop' 3 "status=stopped
reason=incomplete-tasks
change=demo
incomplete=1"
[[ -z "$(git -C "$scratch/tasks" status --porcelain)" ]] \
  && pass 'incomplete tasks leave the tree untouched' || fail 'incomplete tasks leave the tree untouched'

# Invalid delta spec: CLI validation fails.
make_repo "$scratch/invalid" '- [x]' $'## ADDED Requirements\n\n### Requirement: Bad\nno normative keyword here\n'
run "$scratch/invalid" demo
[[ "$rc" == 3 && "$out" == *$'status=stopped\nreason=archive-failed\nchange=demo\ncode=archive_validation_failed\nmessage='* ]] \
  && pass 'validation failure stops' || { fail "validation failure stops (exit $rc)"; printf '%s\n' "$out" >&2; }

# ADDED requirement already exists with different content.
make_repo "$scratch/conflict" '- [x]' "$(printf '## ADDED Requirements\n\n'; requirement Keep 'keep differently')"
run "$scratch/conflict" demo
[[ "$rc" == 3 && "$out" == *$'reason=archive-failed\nchange=demo\ncode=archive_spec_update_failed\n'* ]] \
  && pass 'conflicting delta stops' || { fail "conflicting delta stops (exit $rc)"; printf '%s\n' "$out" >&2; }
[[ -z "$(git -C "$scratch/conflict" status --porcelain)" ]] \
  && pass 'conflicting delta leaves the tree untouched' || fail 'conflicting delta leaves the tree untouched'

# Usage.
run "$scratch/none"
expect 'missing argument' 64 ''
run "$scratch/none" a b
expect 'extra argument' 64 ''

[[ "$failures" == 0 ]] && { echo PASS; exit 0; } || { echo "FAIL ($failures)"; exit 1; }
