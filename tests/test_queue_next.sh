#!/usr/bin/env bash
# Offline contract tests for template/common/skills/repo-issue/scripts/queue-next
# Verifies stdin/stdout JSON fixtures, numeric ordering, completeness evidence,
# malformed input handling, and strict read-only / no-external-tool execution.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SCRIPT="$ROOT/template/common/skills/repo-issue/scripts/queue-next"
FIX="$ROOT/tests/fixtures/queue-next"

fail=0
ok()  { printf '  ok   %s\n' "$1"; }
bad() { printf '  FAIL %s\n' "$1"; fail=1; }

TMPROOT="$(mktemp -d)"
trap 'rm -rf "$TMPROOT"' EXIT

WORK="$TMPROOT/work"
FAKEBIN="$TMPROOT/fakebin"
MARK="$TMPROOT/invoked"
mkdir -p "$WORK" "$FAKEBIN"
for cmd in gh git curl ssh; do
  printf '#!/bin/sh\necho %s >> "%s"\nexit 99\n' "$cmd" "$MARK" > "$FAKEBIN/$cmd"
  chmod +x "$FAKEBIN/$cmd"
done
# Keep python3 available on PATH alongside the trap fakes.
PY3="$(command -v python3)"
ln -s "$PY3" "$FAKEBIN/python3"

snap_work() { (cd "$WORK" && find . -print | LC_ALL=C sort); }

run_qn() {
  local infile="$1"
  rm -f "$MARK"
  local before after
  before="$(snap_work)"
  OUT_FILE="$TMPROOT/stdout"
  ERR_FILE="$TMPROOT/stderr"
  ( cd "$WORK" && PATH="$FAKEBIN:/usr/bin:/bin" "$SCRIPT" < "$infile" > "$OUT_FILE" 2> "$ERR_FILE" )
  RC=$?
  after="$(snap_work)"
  if [[ "$before" != "$after" ]]; then
    bad "side-effect check ($infile): working directory changed"
  fi
  if [[ -e "$MARK" ]]; then
    bad "side-effect check ($infile): invoked external tool $(tr '\n' ' ' < "$MARK")"
  fi
}

echo "QN-0 executable presence"
[[ -x "$SCRIPT" ]] && ok "queue-next exists and is executable" || bad "queue-next exists and is executable"

echo "QN-1 fixture: sorting (2 vs 10), regular labels, double triage, bot, open/closed blockers, reason counts"
if [[ -x "$SCRIPT" ]]; then
  run_qn "$FIX/complete-mixed.in.json"
  if [[ "$RC" == 0 ]]; then
    if "$PY3" - "$FIX/complete-mixed.out.json" "$OUT_FILE" <<'PY'
import json, sys
want = json.load(open(sys.argv[1]))
got = json.load(open(sys.argv[2]))
assert got == want, f"\nwant={json.dumps(want, indent=2)}\ngot={json.dumps(got, indent=2)}"
PY
    then
      ok "complete-mixed matches expected JSON contract"
    else
      bad "complete-mixed matches expected JSON contract"
    fi
  else
    bad "complete-mixed exited $RC (stderr: $(cat "$ERR_FILE"))"
  fi

  echo "QN-2 fixture: incomplete labels/assignees/blockers, missing state, total_count mismatch, triage_answers"
  run_qn "$FIX/incomplete-fields.in.json"
  if [[ "$RC" == 0 ]]; then
    if "$PY3" - "$FIX/incomplete-fields.out.json" "$OUT_FILE" <<'PY'
import json, sys
want = json.load(open(sys.argv[1]))
got = json.load(open(sys.argv[2]))
assert got == want, f"\nwant={json.dumps(want, indent=2)}\ngot={json.dumps(got, indent=2)}"
PY
    then
      ok "incomplete-fields matches expected JSON contract"
    else
      bad "incomplete-fields matches expected JSON contract"
    fi
  else
    bad "incomplete-fields exited $RC (stderr: $(cat "$ERR_FILE"))"
  fi

  echo "QN-3 fixture: interrupted outer pagination with zero candidates"
  run_qn "$FIX/partial-empty.in.json"
  if [[ "$RC" == 0 ]]; then
    if "$PY3" - "$FIX/partial-empty.out.json" "$OUT_FILE" <<'PY'
import json, sys
want = json.load(open(sys.argv[1]))
got = json.load(open(sys.argv[2]))
assert got == want, f"\nwant={json.dumps(want, indent=2)}\ngot={json.dumps(got, indent=2)}"
PY
    then
      ok "partial-empty reports list_complete=false with empty takeable list"
    else
      bad "partial-empty reports list_complete=false with empty takeable list"
    fi
  else
    bad "partial-empty exited $RC (stderr: $(cat "$ERR_FILE"))"
  fi

  echo "QN-4 gh and MCP equivalent observations produce identical output"
  run_qn "$FIX/equiv-gh.in.json"; RC_GH=$RC; cp "$OUT_FILE" "$TMPROOT/gh.out"
  run_qn "$FIX/equiv-mcp.in.json"; RC_MCP=$RC; cp "$OUT_FILE" "$TMPROOT/mcp.out"
  if [[ "$RC_GH" == 0 && "$RC_MCP" == 0 ]] && cmp -s "$TMPROOT/gh.out" "$TMPROOT/mcp.out"; then
    ok "gh and MCP equivalent observations yield byte-identical output"
  else
    bad "gh and MCP equivalent observations yield byte-identical output (rc_gh=$RC_GH rc_mcp=$RC_MCP)"
  fi

  echo "QN-5 malformed inputs fail cleanly with non-zero exit and no writes"
  for bad_in in \
    'not json' \
    '[]' \
    '{"issues": []}' \
    '{"list_complete": "yes", "issues": []}' \
    '{"list_complete": true}' \
    '{"list_complete": true, "issues": [{"number": "2", "title": "t", "url": "u", "state": "OPEN"}]}'; do
    printf '%s\n' "$bad_in" > "$TMPROOT/bad.json"
    run_qn "$TMPROOT/bad.json"
    if [[ "$RC" -ne 0 && ! -s "$OUT_FILE" && -s "$ERR_FILE" ]]; then
      ok "malformed input rejected: ${bad_in:0:45}"
    else
      bad "malformed input rejected: ${bad_in:0:45} (rc=$RC out=$(wc -c < "$OUT_FILE") err=$(wc -c < "$ERR_FILE"))"
    fi
  done
else
  bad "skipped fixture execution because queue-next is missing"
fi

echo
[[ $fail -eq 0 ]] && { echo "PASS"; exit 0; } || { echo "FAIL"; exit 1; }
