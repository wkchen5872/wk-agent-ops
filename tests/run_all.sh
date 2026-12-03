#!/usr/bin/env bash
# Run every tests/test_*.sh in parallel, TEST_JOBS at a time (default: CPU count, at most 8; 1 runs them one by one).
# Prints each file's output in name order, then one line per file with its time and result; exits 1 if any failed.
# Usage: bash tests/run_all.sh
set -u

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# Slowest first (measured 2026-12-03), so the longest file never waits for a free slot; the rest follow by name.
SLOW=(test_notify.sh test_agent_handoff.sh test_repo_handoff.sh test_repo_resolver.sh test_change_impl_review.sh test_work_items.sh)

files=(); launch=()
for f in "$DIR"/test_*.sh; do [[ -e "$f" ]] && files+=("$(basename "$f")"); done
(( ${#files[@]} )) || { printf 'run_all: no test_*.sh in %s\n' "$DIR" >&2; exit 2; }
for s in "${SLOW[@]}"; do [[ -e "$DIR/$s" ]] && launch+=("$s"); done
for f in "${files[@]}"; do [[ " ${SLOW[*]} " == *" $f "* ]] || launch+=("$f"); done

jobs="${TEST_JOBS:-}"
if [[ -z "$jobs" ]]; then jobs="$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo 4)"; (( jobs > 8 )) && jobs=8; fi
# test_agent_handoff.sh runs its own sections in parallel; keep it from taking every CPU from the other files.
export HANDOFF_TEST_JOBS="${HANDOFF_TEST_JOBS:-4}"
logs="$(mktemp -d "${TMPDIR:-/tmp}/wk-run-all.XXXXXX")"; trap 'rm -rf "$logs"' EXIT

start=$SECONDS
# The file name is the last argument, so the paths are passed as they are (no {} substitution).
printf '%s\n' "${launch[@]}" | xargs -n 1 -P "$jobs" bash -c \
  's=$SECONDS; bash "$1/$3" > "$2/$3.log" 2>&1; echo "$? $((SECONDS - s))" > "$2/$3.rc"' _ "$DIR" "$logs"

fail=0; summary=""
for f in "${files[@]}"; do
  printf '=== %s\n' "$f"; cat "$logs/$f.log" 2>/dev/null
  read -r rc secs < "$logs/$f.rc" 2>/dev/null || { rc=missing; secs=?; }
  if [[ "$rc" == 0 ]]; then summary+="$(printf '  ok   %4ss  %s' "$secs" "$f")"$'\n'
  else summary+="$(printf '  FAIL %4ss  %s (exit %s)' "$secs" "$f" "$rc")"$'\n'; fail=1; fi
done
printf '\n=== summary (%s jobs, handoff %s jobs, %ss)\n%s' "$jobs" "$HANDOFF_TEST_JOBS" "$((SECONDS - start))" "$summary"
(( fail )) && { printf 'run_all: FAILED\n'; exit 1; }
printf 'run_all: ok\n'
