#!/usr/bin/env bash
# Automated tests for the notification hook using TELEGRAM_DRY_RUN=true.
# No real Telegram connection needed. The notify-test-harness scenarios are in scripts/notify/tests/;
# this script keeps the groups that have no Python test yet. tests/test_notify.sh runs both.
# Usage: bash scripts/notify/telegram/test.sh
# Exit 0 if all tests pass; exit 1 if any fail.

set -uo pipefail
# Registry tests install the Pi extension under a temporary HOME; never the caller's Pi directory.
unset PI_CODING_AGENT_DIR

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# NOTIFY_HOOK_IMPL selects the hook under test; only python remains.
NOTIFY_HOOK_IMPL="${NOTIFY_HOOK_IMPL:-python}"
[[ "${NOTIFY_HOOK_IMPL}" == python ]] || { echo "NOTIFY_HOOK_IMPL must be python" >&2; exit 2; }
HOOK="${SCRIPT_DIR}/hook.py"
HOOK_RUN=python3
TEST_TMP_ROOT="$(mktemp -d)"

cleanup() {
  [[ -n "${TEST_TMP_ROOT:-}" && -d "${TEST_TMP_ROOT}" ]] && rm -rf -- "${TEST_TMP_ROOT}"
}
trap cleanup EXIT

PASS_COUNT=0
FAIL_COUNT=0

# ── Test helpers ───────────────────────────────────────────────────────────────

# run_test <name> <expected_pattern> <command...>
# Runs command with TELEGRAM_DRY_RUN=true; passes if output matches pattern.
run_test() {
  local name="$1"
  local expected_pattern="$2"
  shift 2
  local output
  output="$(env HOME="${TEST_TMP_ROOT}/default-home" TELEGRAM_DRY_RUN=true "$@" 2>/dev/null)"
  if echo "${output}" | grep -q "${expected_pattern}"; then
    echo "  ✓ PASS: ${name}"
    PASS_COUNT=$((PASS_COUNT + 1))
  else
    echo "  ✗ FAIL: ${name}"
    echo "    expected pattern: ${expected_pattern}"
    echo "    actual output:    ${output:-<empty>}"
    FAIL_COUNT=$((FAIL_COUNT + 1))
  fi
}

# run_test_absent <name> <absent_pattern> <command...>
# Passes if output does NOT contain the pattern.
run_test_absent() {
  local name="$1"
  local absent_pattern="$2"
  shift 2
  local output
  output="$(env HOME="${TEST_TMP_ROOT}/default-home" TELEGRAM_DRY_RUN=true "$@" 2>/dev/null)"
  if ! echo "${output}" | grep -q "${absent_pattern}"; then
    echo "  ✓ PASS: ${name}"
    PASS_COUNT=$((PASS_COUNT + 1))
  else
    echo "  ✗ FAIL: ${name} (unexpected match)"
    echo "    absent pattern: ${absent_pattern}"
    echo "    actual output:  ${output}"
    FAIL_COUNT=$((FAIL_COUNT + 1))
  fi
}

# run_test_empty <name> <command...>
# Passes if output is empty (command produced no output or exited early).
run_test_empty() {
  local name="$1"
  shift 1
  local output
  output="$(env HOME="${TEST_TMP_ROOT}/default-home" TELEGRAM_DRY_RUN=true "$@" 2>/dev/null)"
  if [[ -z "${output}" ]]; then
    echo "  ✓ PASS: ${name}"
    PASS_COUNT=$((PASS_COUNT + 1))
  else
    echo "  ✗ FAIL: ${name} (expected empty output)"
    echo "    actual output: ${output}"
    FAIL_COUNT=$((FAIL_COUNT + 1))
  fi
}

# run_test_exact <name> <expected> <command...>
# Runs without dry-run injection; used for native hook control responses.
run_test_exact() {
  local name="$1"
  local expected="$2"
  shift 2
  local output
  output="$(env HOME="${TEST_TMP_ROOT}/default-home" "$@" 2>/dev/null)"
  if [[ "${output}" == "${expected}" ]]; then
    echo "  ✓ PASS: ${name}"
    PASS_COUNT=$((PASS_COUNT + 1))
  else
    echo "  ✗ FAIL: ${name}"
    echo "    expected: ${expected}"
    echo "    actual:   ${output:-<empty>}"
    FAIL_COUNT=$((FAIL_COUNT + 1))
  fi
}

assert_equal() {
  local name="$1"
  local expected="$2"
  local actual="$3"
  if [[ "${actual}" == "${expected}" ]]; then
    echo "  ✓ PASS: ${name}"
    PASS_COUNT=$((PASS_COUNT + 1))
  else
    echo "  ✗ FAIL: ${name}"
    echo "    expected: ${expected}"
    echo "    actual:   ${actual:-<empty>}"
    FAIL_COUNT=$((FAIL_COUNT + 1))
  fi
}

# Setup uses the real interpreter. Its optional venv setup must stay offline.
SETUP_PYTHON="$(python3 -I -B -c 'import sys; print(sys.executable)')"
SETUP_BIN="${TEST_TMP_ROOT}/setup-bin"
mkdir -p "${SETUP_BIN}"
printf '%s\n' '#!/bin/sh' '[ "$1 $2" = "-m venv" ] && exit 1' \
  "exec $(printf '%q' "${SETUP_PYTHON}") \"\$@\"" > "${SETUP_BIN}/python3"
chmod +x "${SETUP_BIN}/python3"

notify_setup() (
  cd "${FIX_REPO}" || exit 1
  PATH="${SETUP_BIN}:${PATH}" "${SETUP_PYTHON}" "${SCRIPT_DIR}/setup.py" "$@"
)

# notify_registry <hook (empty for no argument)> <operation...>
notify_registry() {
  "${SETUP_PYTHON}" -I -B -c '
import sys
sys.path.insert(0, sys.argv[1])
from notify_runtime import hosts

hook, *operations = sys.argv[2:]
for operation in operations:
    getattr(hosts, operation)(*([hook] if hook else []))
' "${SCRIPT_DIR}/.." "$@"
}

# hook_layout <dir> <name> — copy the hook as <dir>/<name>.py with notify_runtime/ beside it;
# prints its path.
hook_layout() {
  cp "${SCRIPT_DIR}/hook.py" "$1/$2.py"
  cp -R "${SCRIPT_DIR}/../notify_runtime" "$1/notify_runtime"
  printf '%s\n' "$1/$2.py"
}

# For fixtures that must detect hosts only by their configuration directories.
NO_HOSTS_BIN="${TEST_TMP_ROOT}/no-hosts-bin"
mkdir -p "${NO_HOSTS_BIN}"
ln -s "$(command -v git)" "${NO_HOSTS_BIN}/git"

# ── Tests ─────────────────────────────────────────────────────────────────────

echo ""
echo "── hook Tests ──"
echo ""

# [BUG-03] Legacy Gemini environment must not affect generic host or project fallback.
run_test_absent \
  "BUG-03: GEMINI_PROJECT_DIR is ignored" \
  "legacy-gemini-project" \
  env GEMINI_PROJECT_DIR=/tmp/legacy-gemini-project ${HOOK_RUN} "${HOOK}" stop

run_test \
  "BUG-03: missing payload and Claude path falls back to PWD" \
  "$(basename "${PWD}")" \
  env GEMINI_PROJECT_DIR=/tmp/legacy-gemini-project ${HOOK_RUN} "${HOOK}" stop

run_test \
  "BUG-03: missing explicit tool name stays generic" \
  "AI CLI" \
  env GEMINI_PROJECT_DIR=/tmp/legacy-gemini-project ${HOOK_RUN} "${HOOK}" stop

# Fixtures shared by the cases below; the hook cases that defined them run in tests/test_harness_cases.py.
CODEX_STOP_PAYLOAD='{"hook_event_name":"Stop","session_id":"a1b2c3d4-e5f6-7890-abcd-ef1234567890","cwd":"/tmp/codex-project"}'
# A HOME without Telegram settings, for native responses.
NATIVE_HOME="${TEST_TMP_ROOT}/native-home"
mkdir -p "${NATIVE_HOME}"
AGY_ERROR_PAYLOAD='{"terminationReason":"error","error":"token leaked at /private/secret","fullyIdle":true,"conversationId":"agy-error","workspacePaths":["/tmp/agy-project"]}'

# ── Template rendering ─────────────────────────────────────────────────────────

echo ""
echo "── template Tests ──"
echo ""

# render_text <template text> [name=value...] — renders with the given values only.
render_text() {
  python3 -I -B -c 'import sys; sys.path.insert(0, sys.argv[1]); from notify_runtime import render
sys.stdout.write(render.render_text(sys.argv[2], dict(pair.split("=", 1) for pair in sys.argv[3:])))' \
    "${SCRIPT_DIR}/.." "$@" 2>&1
}

assert_equal "TPL-01: placeholder is replaced" \
  "📂 fio-pv-twin done" "$(render_text '📂 {project} done' project=fio-pv-twin)"
assert_equal "TPL-02: values are escaped for Telegram Markdown" \
  '**Title** a\_b \*c\* \`d\` \[e' "$(render_text '**Title** {message}' 'message=a_b *c* `d` [e')"
assert_equal "TPL-03: a line holding only empty placeholders is removed" \
  "$(printf 'top\nbottom')" "$(render_text "$(printf 'top\n{message}\nbottom')")"
assert_equal "TPL-03: a line with text around an empty value is kept" \
  "$(printf 'top\nx  y\nbottom')" "$(render_text "$(printf 'top\nx {message} y\nbottom')")"
assert_equal "TPL-04: unknown placeholder is left unchanged" \
  "keep {nope} here" "$(render_text 'keep {nope} here')"
assert_equal "TPL-04: a value is not substituted again" \
  'a {tool} b' "$(render_text 'a {message} b' 'message={tool}' tool=Codex)"
TPL_MARKER="${TEST_TMP_ROOT}/template-executed"
assert_equal "TPL-05: shell syntax is delivered literally" \
  "\$(touch ${TPL_MARKER}) \`touch ${TPL_MARKER}\` \${HOME}" \
  "$(render_text "\$(touch ${TPL_MARKER}) \`touch ${TPL_MARKER}\` \${HOME}")"
assert_equal "TPL-05: template content is never executed" \
  "false" "$([[ -e "${TPL_MARKER}" ]] && echo true || echo false)"
for TPL_NAME in completion stopped question action-required generic; do
  assert_equal "TPL-06: built-in template ${TPL_NAME} exists" \
    "true" "$([[ -s "${SCRIPT_DIR}/templates/${TPL_NAME}.md" ]] && echo true || echo false)"
done

# ── Event table ────────────────────────────────────────────────────────────────

echo ""
echo "── event table Tests ──"
echo ""

# A copy of the deployed layout whose table can be edited without touching the repo.
TABLE_ROOT="${TEST_TMP_ROOT}/table-layout"
mkdir -p "${TABLE_ROOT}/hooks"
TABLE_HOOK="$(hook_layout "${TABLE_ROOT}/hooks" telegram-notify)"
cp -R "${SCRIPT_DIR}/templates" "${TABLE_ROOT}/hooks/templates" 2>/dev/null || mkdir -p "${TABLE_ROOT}/hooks/templates"
cp "${SCRIPT_DIR}/events.tsv" "${TABLE_ROOT}/hooks/events.tsv" 2>/dev/null || : > "${TABLE_ROOT}/hooks/events.tsv"

assert_equal "TABLE-01: repository ships the event table" \
  "true" "$([[ -s "${SCRIPT_DIR}/events.tsv" ]] && echo true || echo false)"
sed -i.bak 's/^codex-stop	completion	completion/codex-stop	completion	generic/' "${TABLE_ROOT}/hooks/events.tsv"
run_test "TABLE-02: a known event resolves its template through the table" \
  "AI CLI Event" \
  bash -c "printf '%s' '${CODEX_STOP_PAYLOAD}' | ${HOOK_RUN} '${TABLE_HOOK}' codex-stop Codex"
run_test_empty "TABLE-02: the table category drives the switch" \
  env NOTIFY_COMPLETION=false bash -c "printf '%s' '${CODEX_STOP_PAYLOAD}' | ${HOOK_RUN} '${TABLE_HOOK}' codex-stop Codex"
printf 'custom-event\tfailure\tcustom\n' >> "${TABLE_ROOT}/hooks/events.tsv"
printf '🧪 custom {project}{title_suffix}\n' > "${TABLE_ROOT}/hooks/templates/custom.md"
run_test "TABLE-03: a new kind needs only a table row and a template" \
  "🧪 custom codex-project (#a1b2c3d4)" \
  bash -c "printf '%s' '${CODEX_STOP_PAYLOAD}' | ${HOOK_RUN} '${TABLE_HOOK}' custom-event Codex"
run_test_empty "TABLE-03: the new kind follows its category switch" \
  env NOTIFY_FAILURE=false bash -c "printf '%s' '${CODEX_STOP_PAYLOAD}' | ${HOOK_RUN} '${TABLE_HOOK}' custom-event Codex"
run_test "TABLE-04: an event absent from the table keeps the generic message" \
  "AI CLI Event" \
  bash -c "printf '%s' '${CODEX_STOP_PAYLOAD}' | ${HOOK_RUN} '${TABLE_HOOK}' not-in-table Codex"

# ── Claude Code notification types ─────────────────────────────────────────────

echo ""
echo "── Claude notification type Tests ──"
echo ""

claude_notification() {  # <type or empty> → payload
  if [[ -n "$1" ]]; then
    printf '{"hook_event_name":"Notification","notification_type":"%s","message":"Claude says %s","cwd":"/tmp/p"}' "$1" "$1"
  else
    printf '{"hook_event_name":"Notification","message":"Claude says untyped","cwd":"/tmp/p"}'
  fi
}
for CLAUDE_TYPE in idle_prompt agent_needs_input elicitation_dialog elicitation_url_dialog; do
  run_test "CLAUDE-TYPE-01: ${CLAUDE_TYPE} is sent at once as waiting for response" \
    "Claude says ${CLAUDE_TYPE//_/\\\\_}" \
    bash -c "printf '%s' '$(claude_notification "${CLAUDE_TYPE}")' | ${HOOK_RUN} '${HOOK}' notification 'Claude Code'"
  run_test_empty "CLAUDE-TYPE-01: ${CLAUDE_TYPE} follows the user-input switch" \
    env NOTIFY_USER_INPUT=false bash -c "printf '%s' '$(claude_notification "${CLAUDE_TYPE}")' | ${HOOK_RUN} '${HOOK}' notification 'Claude Code'"
done
run_test "CLAUDE-TYPE-02: a notification without a type is waiting for response" \
  "Claude says untyped" \
  bash -c "printf '%s' '$(claude_notification '')' | ${HOOK_RUN} '${HOOK}' notification 'Claude Code'"
CLAUDE_TYPE_HOME="${TEST_TMP_ROOT}/claude-type-home"
mkdir -p "${CLAUDE_TYPE_HOME}/.config/ai-notify"
printf '%s\n' 'NOTIFY_USER_INPUT=false' > "${CLAUDE_TYPE_HOME}/.config/ai-notify/config"
assert_equal "CLAUDE-TYPE-02: untyped notification with NOTIFY_ACTION_REQUIRED=true in the environment is still sent" \
  "true" \
  "$(printf '%s' "$(claude_notification '')" | env HOME="${CLAUDE_TYPE_HOME}" TELEGRAM_DRY_RUN=true NOTIFY_ACTION_REQUIRED=true ${HOOK_RUN} "${HOOK}" notification 'Claude Code' | grep -q 'Claude says untyped' && echo true || echo false)"
for CLAUDE_TYPE in auth_success agent_completed quota_auto_resume_scheduled plugin_notification; do
  run_test_empty "CLAUDE-TYPE-03: informational ${CLAUDE_TYPE} is not sent" \
    bash -c "printf '%s' '$(claude_notification "${CLAUDE_TYPE}")' | ${HOOK_RUN} '${HOOK}' notification 'Claude Code'"
done
run_test_empty "CLAUDE-TYPE-04: permission_prompt follows the authorization switch" \
  env NOTIFY_AUTHORIZATION=false NOTIFY_AUTHORIZATION_DELAY_SECONDS=0 bash -c "printf '%s' '$(claude_notification permission_prompt)' | ${HOOK_RUN} '${HOOK}' notification 'Claude Code'"
# This payload has no transcript_path, so the wait cannot be confirmed (review codex-01a1ee38-r02/F-02).
run_test "CLAUDE-TYPE-04: permission_prompt is an authorization notice" \
  "Approval Status Unknown" \
  env NOTIFY_AUTHORIZATION_DELAY_SECONDS=0 bash -c "printf '%s' '$(claude_notification permission_prompt)' | ${HOOK_RUN} '${HOOK}' notification 'Claude Code'"

# ── Antigravity termination reasons ────────────────────────────────────────────

echo ""
echo "── Antigravity termination reason Tests ──"
echo ""

agy_stop() {  # <reason> [fullyIdle] → payload with a private error text
  printf '{"terminationReason":"%s","error":"PRIVATE-ERROR-TEXT","fullyIdle":%s,"conversationId":"agy-reason","workspacePaths":["/tmp/agy-project"]}' "$1" "${2:-true}"
}
for AGY_REASON in NO_TOOL_CALL no_tool_call model_stop MODEL_STOP; do
  run_test "AGY-REASON-01: ${AGY_REASON} with fullyIdle is Task Complete" \
    "Task Complete" \
    bash -c "printf '%s' '$(agy_stop "${AGY_REASON}")' | ${HOOK_RUN} '${HOOK}' antigravity-stop 'Antigravity CLI'"
done
run_test_empty "AGY-REASON-02: NO_TOOL_CALL while background work runs sends nothing" \
  bash -c "printf '%s' '$(agy_stop NO_TOOL_CALL false)' | ${HOOK_RUN} '${HOOK}' antigravity-stop 'Antigravity CLI'"
for AGY_REASON in USER_CANCELED user_canceled; do
  run_test_empty "AGY-REASON-03: ${AGY_REASON} sends nothing" \
    bash -c "printf '%s' '$(agy_stop "${AGY_REASON}")' | ${HOOK_RUN} '${HOOK}' antigravity-stop 'Antigravity CLI'"
done
run_test_exact "AGY-REASON-03: a cancelled stop still lets Antigravity stop" \
  '{"decision":"stop"}' \
  env HOME="${NATIVE_HOME}" bash -c "printf '%s' '$(agy_stop USER_CANCELED)' | ${HOOK_RUN} '${HOOK}' antigravity-stop 'Antigravity CLI'"
for AGY_CASE in "ERROR|Execution ended: error" "MAX_INVOCATIONS|Execution ended: max invocations reached" \
                "MAX_TOKEN_BUDGET_EXCEEDED|Execution ended: token budget exceeded" \
                "MAX_FORCED_INVOCATIONS|Execution ended: max forced invocations reached" \
                "TERMINAL_STEP_TYPE|Execution ended: terminal step" \
                "SOMETHING_NEW|Execution ended: execution stopped"; do
  AGY_REASON="${AGY_CASE%%|*}"
  AGY_OUTPUT="$(printf '%s' "$(agy_stop "${AGY_REASON}")" | env HOME="${TEST_TMP_ROOT}/default-home" TELEGRAM_DRY_RUN=true ${HOOK_RUN} "${HOOK}" antigravity-stop 'Antigravity CLI' 2>/dev/null)"
  assert_equal "AGY-REASON-04: ${AGY_REASON} is Task Stopped with its fixed label" \
    "true true false false" \
    "$(grep -q 'Task Stopped' <<<"${AGY_OUTPUT}" && echo true || echo false) $(grep -qF "${AGY_CASE#*|} #" <<<"${AGY_OUTPUT}" && echo true || echo false) $(grep -q 'Task Complete' <<<"${AGY_OUTPUT}" && echo true || echo false) $(grep -q 'PRIVATE-ERROR-TEXT' <<<"${AGY_OUTPUT}" && echo true || echo false)"
done

# ── Re-arm boundary (review codex-01a1ee38-r02/F-06) ──────────────────────────

echo ""
echo "── re-arm boundary Tests ──"
echo ""

REARM_MARKER="${TEST_TMP_ROOT}/rearm.pending"
printf '%s\n' 'id=w-test' 'ided=0' 'started=50' 'notified=100' 'tool=a tool' > "${REARM_MARKER}"
rearm_decide() {  # <now> → new|same for a notice at 100 and an interval of 600
  python3 -I -B -c 'import sys; sys.path.insert(0, sys.argv[1]); from pathlib import Path
from notify_runtime import authwait; print(authwait.decide(Path(sys.argv[2]), "", 600, int(sys.argv[3])))' \
    "${SCRIPT_DIR}/.." "${REARM_MARKER}" "$1"
}
assert_equal "REARM-01: a signal exactly at the interval begins a new wait" "new" "$(rearm_decide 700)"
assert_equal "REARM-01: a signal one second short is merged" "same" "$(rearm_decide 699)"
printf '%s\n' 'id=w-test' 'ided=0' 'started=50' 'notified=0' 'tool=a tool' > "${REARM_MARKER}"
assert_equal "REARM-02: a wait not yet notified never re-arms" "same" "$(rearm_decide 99999)"

# ── Registry tests (isolated HOME/repository) ──────────────────────────────────

echo ""
echo "── Host registry Tests ──"
echo ""

REGISTRY_HOME="${TEST_TMP_ROOT}/registry-home"
FAKE_HOOK="${REGISTRY_HOME}/.config/ai-notify/hooks/telegram-notify.py"
mkdir -p "$(dirname "${FAKE_HOOK}")" "${REGISTRY_HOME}/.codex" "${REGISTRY_HOME}/.gemini/config" "${REGISTRY_HOME}/.gemini/antigravity-cli"
touch "${FAKE_HOOK}"

# [REG-CODEX-01] Register twice and preserve unrelated JSON.
printf '%s\n' '{"unrelated":{"keep":true},"hooks":{"Stop":[{"hooks":[{"type":"command","command":"other-stop"}]}]}}' > "${REGISTRY_HOME}/.codex/hooks.json"
HOME="${REGISTRY_HOME}" notify_registry "${FAKE_HOOK}" register_hook_codex register_hook_codex >/dev/null 2>&1 || true

CODEX_STOP_PREFIX="python3 \"${FAKE_HOOK}\" codex-stop"
CODEX_PERMISSION_PREFIX="python3 \"${FAKE_HOOK}\" codex-permission"
CODEX_STOP_COUNT="$(jq --arg prefix "${CODEX_STOP_PREFIX}" '[.. | objects | .command? // empty | select(startswith($prefix))] | length' "${REGISTRY_HOME}/.codex/hooks.json")"
CODEX_PERMISSION_COUNT="$(jq --arg prefix "${CODEX_PERMISSION_PREFIX}" '[.. | objects | .command? // empty | select(startswith($prefix))] | length' "${REGISTRY_HOME}/.codex/hooks.json")"
assert_equal "REG-CODEX-01: Stop registered once" "1" "${CODEX_STOP_COUNT}"
assert_equal "REG-CODEX-01: PermissionRequest registered once" "1" "${CODEX_PERMISSION_COUNT}"
assert_equal "REG-CODEX-01: unrelated JSON preserved" "true" "$(jq -r '.unrelated.keep' "${REGISTRY_HOME}/.codex/hooks.json")"

HOME="${REGISTRY_HOME}" notify_registry "${FAKE_HOOK}" unregister_hook_codex >/dev/null 2>&1 || true
assert_equal "REG-CODEX-01: owned hooks removed" "0" "$(jq '[.. | objects | .command? // empty | select(contains("'"${FAKE_HOOK}"'"))] | length' "${REGISTRY_HOME}/.codex/hooks.json")"
assert_equal "REG-CODEX-01: unrelated hook survives unregister" "other-stop" "$(jq -r '.hooks.Stop[0].hooks[0].command' "${REGISTRY_HOME}/.codex/hooks.json")"

# [REG-CODEX-NAME] Owned Codex handlers carry display names; existing ones are filled in place.
NAME_HOME="${TEST_TMP_ROOT}/codex-name-home"
NAME_HOOK="${NAME_HOME}/.config/ai-notify/hooks/telegram-notify.py"
NAME_FILE="${NAME_HOME}/.codex/hooks.json"
mkdir -p "$(dirname "${NAME_HOOK}")" "${NAME_HOME}/.codex"
touch "${NAME_HOOK}"
NAME_STOP="python3 \"${NAME_HOOK}\" codex-stop \"Codex\""
NAME_PERMISSION="python3 \"${NAME_HOOK}\" codex-permission \"Codex\""
NAME_QUESTION="python3 \"${NAME_HOOK}\" codex-question \"Codex\""
NAME_ASYNC="python3 \"${NAME_HOOK}\" codex-async-question \"Codex\""
name_of() { jq -r --arg cmd "$2" "[.hooks.$1[]?.hooks[]? | select(.command == \$cmd) | .statusMessage] | join(\"|\")" "${NAME_FILE}"; }
count_of() { jq --arg cmd "$2" "[.hooks.$1[]?.hooks[]? | select(.command == \$cmd)] | length" "${NAME_FILE}"; }
without_names() { jq -S 'walk(if type == "object" then del(.statusMessage) else . end)' "$1"; }
register_codex_names() { HOME="${NAME_HOME}" notify_registry "${NAME_HOOK}" register_hook_codex >/dev/null 2>&1 || true; }

printf '%s\n' '{}' > "${NAME_FILE}"
register_codex_names
assert_equal "REG-CODEX-NAME: new Stop is named" "Telegram 完成通知" "$(name_of Stop "${NAME_STOP}")"
assert_equal "REG-CODEX-NAME: new PermissionRequest is named" "Telegram 操作確認與等待檢查" "$(name_of PermissionRequest "${NAME_PERMISSION}")"
assert_equal "REG-CODEX-NAME: new question PreToolUse is named" "Telegram 同步問題等待檢查" "$(name_of PreToolUse "${NAME_QUESTION}")"
assert_equal "REG-CODEX-NAME: new async PostToolUse is named" "Telegram 非同步問題通知" "$(name_of PostToolUse "${NAME_ASYNC}")"

# absent (Stop, shared group with a third-party handler), null, empty and whitespace-only names.
jq -n --arg stop "${NAME_STOP}" --arg perm "${NAME_PERMISSION}" --arg q "${NAME_QUESTION}" --arg aq "${NAME_ASYNC}" '{
  unrelated: {keep: true},
  hooks: {
    Stop: [{hooks: [
      {type: "command", command: "other-stop", statusMessage: "第三方"},
      {type: "command", command: $stop, timeout: 5, extra: "keep"}
    ], extra_group: "keep"}],
    PermissionRequest: [{hooks: [{type: "command", command: $perm, timeout: 5, statusMessage: null}]}],
    PreToolUse: [{matcher: "^(request_user_input|request_user_input_async)$", hooks: [{type: "command", command: $q, timeout: 5, statusMessage: ""}]}],
    PostToolUse: [{matcher: "^request_user_input_async$", hooks: [{type: "command", command: $aq, timeout: 5, statusMessage: "   "}]}]
  }
}' > "${NAME_FILE}"
cp "${NAME_FILE}" "${NAME_HOME}/before.json"
register_codex_names
assert_equal "REG-CODEX-NAME: absent Stop name is filled" "Telegram 完成通知" "$(name_of Stop "${NAME_STOP}")"
assert_equal "REG-CODEX-NAME: null PermissionRequest name is filled" "Telegram 操作確認與等待檢查" "$(name_of PermissionRequest "${NAME_PERMISSION}")"
assert_equal "REG-CODEX-NAME: empty PreToolUse name is filled" "Telegram 同步問題等待檢查" "$(name_of PreToolUse "${NAME_QUESTION}")"
assert_equal "REG-CODEX-NAME: whitespace PostToolUse name is filled" "Telegram 非同步問題通知" "$(name_of PostToolUse "${NAME_ASYNC}")"
assert_equal "REG-CODEX-NAME: each owned handler stays single" "1 1 1 1" \
  "$(count_of Stop "${NAME_STOP}") $(count_of PermissionRequest "${NAME_PERMISSION}") $(count_of PreToolUse "${NAME_QUESTION}") $(count_of PostToolUse "${NAME_ASYNC}")"
assert_equal "REG-CODEX-NAME: third-party name in the same group is kept" "第三方" "$(name_of Stop other-stop)"
assert_equal "REG-CODEX-NAME: only statusMessage changed" "$(without_names "${NAME_HOME}/before.json")" "$(without_names "${NAME_FILE}")"
jq -S . "${NAME_FILE}" > "${NAME_HOME}/first.json"
register_codex_names
assert_equal "REG-CODEX-NAME: rerun leaves JSON unchanged" "$(cat "${NAME_HOME}/first.json")" "$(jq -S . "${NAME_FILE}")"

jq -n --arg stop "${NAME_STOP}" '{hooks: {Stop: [{hooks: [{type: "command", command: $stop, timeout: 5, statusMessage: "我的完成提醒"}]}]}}' > "${NAME_FILE}"
register_codex_names
register_codex_names
assert_equal "REG-CODEX-NAME: custom name survives repeated registration" "我的完成提醒" "$(name_of Stop "${NAME_STOP}")"
assert_equal "REG-CODEX-NAME: custom-named handler is not duplicated" "1" "$(count_of Stop "${NAME_STOP}")"

# [REG-AGY-01] Named Stop hook is idempotent and ownership-scoped.
printf '%s\n' '{"other-hook":{"Stop":[{"type":"command","command":"other-stop"}]}}' > "${REGISTRY_HOME}/.gemini/config/hooks.json"
HOME="${REGISTRY_HOME}" notify_registry "${FAKE_HOOK}" register_hook_antigravity register_hook_antigravity >/dev/null 2>&1 || true
assert_equal "REG-AGY-01: named Stop registered once" "1" "$(jq '.["telegram-notify"].Stop | length' "${REGISTRY_HOME}/.gemini/config/hooks.json")"
assert_equal "REG-AGY-01: unrelated named hook preserved" "other-stop" "$(jq -r '.["other-hook"].Stop[0].command' "${REGISTRY_HOME}/.gemini/config/hooks.json")"

HOME="${REGISTRY_HOME}" notify_registry "${FAKE_HOOK}" unregister_hook_antigravity >/dev/null 2>&1 || true
assert_equal "REG-AGY-01: owned named hook removed" "false" "$(jq 'has("telegram-notify")' "${REGISTRY_HOME}/.gemini/config/hooks.json")"
assert_equal "REG-AGY-01: unrelated named hook survives unregister" "true" "$(jq 'has("other-hook")' "${REGISTRY_HOME}/.gemini/config/hooks.json")"

# [REG-AGY-02] Status line registration refuses an existing different command.
printf '%s\n' '{"theme":"dark","statusLine":{"type":"command","command":"/existing/status.sh"}}' > "${REGISTRY_HOME}/.gemini/antigravity-cli/settings.json"
HOME="${REGISTRY_HOME}" notify_registry "${FAKE_HOOK}" register_hook_antigravity_statusline >/dev/null 2>&1 || true
assert_equal "REG-AGY-02: existing status line remains unchanged" "/existing/status.sh" "$(jq -r '.statusLine.command' "${REGISTRY_HOME}/.gemini/antigravity-cli/settings.json")"

printf '%s\n' '{"theme":"dark"}' > "${REGISTRY_HOME}/.gemini/antigravity-cli/settings.json"
HOME="${REGISTRY_HOME}" notify_registry "${FAKE_HOOK}" register_hook_antigravity_statusline register_hook_antigravity_statusline >/dev/null 2>&1 || true
assert_equal "REG-AGY-02: owned status line registered" "python3 \"${FAKE_HOOK}\" antigravity-statusline \"Antigravity CLI\"" "$(jq -r '.statusLine.command' "${REGISTRY_HOME}/.gemini/antigravity-cli/settings.json")"
HOME="${REGISTRY_HOME}" notify_registry "${FAKE_HOOK}" unregister_hook_antigravity_statusline >/dev/null 2>&1 || true
assert_equal "REG-AGY-02: owned status line removed" "false" "$(jq 'has("statusLine")' "${REGISTRY_HOME}/.gemini/antigravity-cli/settings.json")"
assert_equal "REG-AGY-02: unrelated settings preserved" "dark" "$(jq -r '.theme' "${REGISTRY_HOME}/.gemini/antigravity-cli/settings.json")"

# ── Setup lifecycle tests ──────────────────────────────────────────────────────

echo ""
echo "── setup lifecycle Tests ──"
echo ""

STATUS_HOME="${TEST_TMP_ROOT}/status-home"
STATUS_HOOK="${STATUS_HOME}/.config/ai-notify/hooks/telegram-notify.py"
mkdir -p "$(dirname "${STATUS_HOOK}")" "${STATUS_HOME}/.codex" "${STATUS_HOME}/.gemini/antigravity-cli"
touch "${STATUS_HOOK}"
printf '%s\n' 'TELEGRAM_ENABLED=true' 'TELEGRAM_BOT_TOKEN="never-print-this-token"' 'TELEGRAM_CHAT_ID="12345"' > "${STATUS_HOME}/.config/ai-notify/config"

HOME="${STATUS_HOME}" notify_registry "${STATUS_HOOK}" register_hook_codex register_hook_antigravity register_hook_antigravity_statusline >/dev/null
STATUS_OUTPUT="$(HOME="${STATUS_HOME}" notify_registry "${STATUS_HOOK}" show_hook_status 2>&1 || true)"
if printf '%s\n' "${STATUS_OUTPUT}" | grep -q "Codex: registered" &&
   printf '%s\n' "${STATUS_OUTPUT}" | grep -q "Antigravity completion: registered" &&
   printf '%s\n' "${STATUS_OUTPUT}" | grep -q "Antigravity approval: registered"; then
  echo "  ✓ PASS: LIFE-STATUS-01: provider coverage is reported"
  PASS_COUNT=$((PASS_COUNT + 1))
else
  echo "  ✗ FAIL: LIFE-STATUS-01: provider coverage report missing"
  echo "    actual output: ${STATUS_OUTPUT:-<empty>}"
  FAIL_COUNT=$((FAIL_COUNT + 1))
fi

if ! printf '%s\n' "${STATUS_OUTPUT}" | grep -q "never-print-this-token"; then
  echo "  ✓ PASS: LIFE-STATUS-01: status does not expose credentials"
  PASS_COUNT=$((PASS_COUNT + 1))
else
  echo "  ✗ FAIL: LIFE-STATUS-01: status exposed credentials"
  FAIL_COUNT=$((FAIL_COUNT + 1))
fi

mkdir -p "${STATUS_HOME}/.config/ai-notify/state"
touch "${STATUS_HOME}/.config/ai-notify/state/antigravity-owned.pending"
touch "${STATUS_HOME}/.config/ai-notify/state/unrelated.pending"
HOME="${STATUS_HOME}" notify_registry '' clear_antigravity_notify_state >/dev/null 2>&1 || true
assert_equal "LIFE-UNINSTALL-01: owned Antigravity state removed" "false" "$([[ -f "${STATUS_HOME}/.config/ai-notify/state/antigravity-owned.pending" ]] && echo true || echo false)"
assert_equal "LIFE-UNINSTALL-01: unrelated state preserved" "true" "$([[ -f "${STATUS_HOME}/.config/ai-notify/state/unrelated.pending" ]] && echo true || echo false)"

FIX_HOME="${TEST_TMP_ROOT}/fix-hooks-home"
FIX_REPO="${TEST_TMP_ROOT}/fix-hooks-repo"
FIX_HOOK="${FIX_HOME}/.config/ai-notify/hooks/telegram-notify.py"
mkdir -p "$(dirname "${FIX_HOOK}")" "${FIX_HOME}/.gemini/antigravity-cli" "${FIX_REPO}"
touch "${FIX_HOOK}"
git -C "${FIX_REPO}" init -q
printf '%s\n' '{"statusLine":{"type":"command","command":"/existing/status.sh"}}' > "${FIX_HOME}/.gemini/antigravity-cli/settings.json"
HOME="${FIX_HOME}" notify_setup update fix-hooks >/dev/null 2>&1 || true
assert_equal \
  "LIFE-UPDATE-02: fix-hooks preserves a conflicting status line" \
  "/existing/status.sh" \
  "$(jq -r '.statusLine.command' "${FIX_HOME}/.gemini/antigravity-cli/settings.json")"
printf '%s\n' '{}' > "${FIX_HOME}/.gemini/antigravity-cli/settings.json"
HOME="${FIX_HOME}" notify_setup update fix-hooks >/dev/null 2>&1 || true
assert_equal \
  "LIFE-UPDATE-02: fix-hooks retries automatic approval observation" \
  "python3 \"${FIX_HOOK}\" antigravity-statusline \"Antigravity CLI\"" \
  "$(jq -r '.statusLine.command // empty' "${FIX_HOME}/.gemini/antigravity-cli/settings.json")"

# [LIFE-UPDATE-03] fix-hooks rebuilds owned Codex handlers with default names.
FIXN_HOME="${TEST_TMP_ROOT}/fix-names-home"
FIXN_HOOK="${FIXN_HOME}/.config/ai-notify/hooks/telegram-notify.py"
FIXN_SHELL="${FIXN_HOOK%.py}.sh"  # the previous bash-form hook beside it
FIXN_FILE="${FIXN_HOME}/.codex/hooks.json"
mkdir -p "$(dirname "${FIXN_HOOK}")" "${FIXN_HOME}/.codex"
touch "${FIXN_HOOK}"
printf '%s\n' '[hooks.state]' 'trusted = "keep"' > "${FIXN_HOME}/.codex/config.toml"
jq -n --arg stop "bash \"${FIXN_SHELL}\" codex-stop \"Codex\"" '{keep: 1, hooks: {Stop: [{hooks: [
  {type: "command", command: "other-stop", statusMessage: "第三方"},
  {type: "command", command: $stop, timeout: 5, statusMessage: "我的完成提醒"}
]}]}}' > "${FIXN_FILE}"
HOME="${FIXN_HOME}" notify_setup update fix-hooks >/dev/null 2>&1 || true
assert_equal \
  "LIFE-UPDATE-03: fix-hooks restores the four default Codex names" \
  "Telegram 完成通知|Telegram 操作確認與等待檢查|Telegram 同步問題等待檢查|Telegram 非同步問題通知" \
  "$(jq -r --arg p "python3 \"${FIXN_HOOK}\" codex-" '[.hooks.Stop, .hooks.PermissionRequest, .hooks.PreToolUse, .hooks.PostToolUse | [.[]?.hooks[]? | select(.command | startswith($p)) | .statusMessage] | join(",")] | join("|")' "${FIXN_FILE}")"
assert_equal "LIFE-UPDATE-03: fix-hooks keeps third-party Codex hooks" "第三方 1" "$(jq -r '"\([.. | objects | select(.command? == "other-stop") | .statusMessage] | join(",")) \(.keep)"' "${FIXN_FILE}")"
assert_equal "LIFE-UPDATE-03: fix-hooks leaves Codex trust state alone" "$(printf '%s\n' '[hooks.state]' 'trusted = "keep"')" "$(cat "${FIXN_HOME}/.codex/config.toml")"

# [LIFE-TPL-01] Built-in templates deploy with the hook; user templates are never touched.
TPLD_HOME="${TEST_TMP_ROOT}/template-deploy-home"
TPLD_ROOT="${TPLD_HOME}/.config/ai-notify"
TPLD_USER="${TPLD_ROOT}/templates"
mkdir -p "${TPLD_ROOT}/hooks" "${TPLD_USER}"
touch "${TPLD_ROOT}/hooks/telegram-notify.sh"
printf '%s\n' 'TELEGRAM_ENABLED=true' 'TELEGRAM_BOT_TOKEN="t"' 'TELEGRAM_CHAT_ID="1"' > "${TPLD_ROOT}/config"
printf '🧪 mine {project}{title_suffix}\n' > "${TPLD_USER}/completion.md"
: > "${TPLD_USER}/stopped.md"
printf 'unreadable {project}\n' > "${TPLD_USER}/question.md"
printf 'extra file\n' > "${TPLD_USER}/notes.txt"
tpl_digest() { (cd "${TPLD_USER}" && ls -lT && cat completion.md stopped.md notes.txt) | shasum; }
TPLD_BEFORE="$(tpl_digest)"
HOME="${TPLD_HOME}" notify_setup update fix-hooks >/dev/null 2>&1 || true
HOME="${TPLD_HOME}" notify_setup update fix-hooks >/dev/null 2>&1 || true
assert_equal "LIFE-TPL-01: update deploys built-in templates, table, and renderer" \
  "true true true" \
  "$([[ -s "${TPLD_ROOT}/hooks/templates/completion.md" ]] && echo true || echo false) $([[ -s "${TPLD_ROOT}/hooks/events.tsv" ]] && echo true || echo false) $([[ -s "${TPLD_ROOT}/hooks/notify_runtime/render.py" ]] && echo true || echo false)"
assert_equal "LIFE-TPL-01: update leaves user templates byte-identical" "${TPLD_BEFORE}" "$(tpl_digest)"
assert_equal "LIFE-TPL-01: update deploys the delayed-authorization library" \
  "true" "$([[ -s "${TPLD_ROOT}/hooks/notify_runtime/authwait.py" ]] && echo true || echo false)"
assert_equal "LIFE-TPL-01: rerunning the update leaves exactly the built-in template set" \
  "$(cd "${SCRIPT_DIR}/templates" && ls)" "$(cd "${TPLD_ROOT}/hooks/templates" && ls)"
printf '%s\n' 'NOTIFY_AUTHORIZATION_DELAY_SECONDS=45' >> "${TPLD_ROOT}/config"
TPLD_STATUS="$(HOME="${TPLD_HOME}" notify_setup update status 2>&1 || true)"
assert_equal "LIFE-STATUS-02: status shows the authorization delay" \
  "true" "$(grep -q '授權延遲：45 秒' <<<"${TPLD_STATUS}" && echo true || echo false)"
assert_equal "LIFE-STATUS-02: status lists only the user templates in use" \
  "使用者範本：completion, question" "$(grep '使用者範本：' <<<"${TPLD_STATUS}")"
assert_equal "LIFE-STATUS-02: status does not print credentials" \
  "false" "$(grep -q 'TELEGRAM_BOT_TOKEN\|="t"' <<<"${TPLD_STATUS}" && echo true || echo false)"
TPLD_HOOK="${TPLD_ROOT}/hooks/telegram-notify.py"
run_test "LIFE-TPL-02: a user template overrides the built-in one" \
  "🧪 mine codex-project (#a1b2c3d4)" \
  env HOME="${TPLD_HOME}" bash -c "printf '%s' '${CODEX_STOP_PAYLOAD}' | python3 '${TPLD_HOOK}' codex-stop Codex"
run_test "LIFE-TPL-03: an empty user template falls back to the built-in one" \
  "Task Stopped" \
  env HOME="${TPLD_HOME}" bash -c "printf '%s' '${AGY_ERROR_PAYLOAD}' | python3 '${TPLD_HOOK}' antigravity-stop 'Antigravity CLI'"
TPLD_QMODE="$(stat -f %Lp "${TPLD_USER}/question.md")"
chmod 000 "${TPLD_USER}/question.md"
run_test "LIFE-TPL-03: an unreadable user template falls back to the built-in one" \
  "Waiting for Your Response" \
  env HOME="${TPLD_HOME}" NOTIFY_CODEX_USER_INPUT=true bash -c "printf '%s' '{\"cwd\":\"/tmp/p\"}' | python3 '${TPLD_HOOK}' codex-user-input Codex"
chmod "${TPLD_QMODE}" "${TPLD_USER}/question.md"
printf 'y\nn\n' | HOME="${TPLD_HOME}" notify_setup uninstall >/dev/null 2>&1 || true
assert_equal "LIFE-TPL-04: uninstall leaves user templates byte-identical" "${TPLD_BEFORE}" "$(tpl_digest)"
assert_equal "LIFE-TPL-04: uninstall removes the built-in templates and table" \
  "false false" \
  "$([[ -e "${TPLD_ROOT}/hooks/templates" ]] && echo true || echo false) $([[ -e "${TPLD_ROOT}/hooks/events.tsv" ]] && echo true || echo false)"

# [LIFE-DETECT-01] Antigravity's ~/.gemini directory is not Gemini CLI evidence.
DETECT_HOME="${TEST_TMP_ROOT}/detect-home"
DETECT_HOOK="${DETECT_HOME}/.config/ai-notify/hooks/telegram-notify.py"
mkdir -p "$(dirname "${DETECT_HOOK}")" "${DETECT_HOME}/.gemini/antigravity-cli"
touch "${DETECT_HOOK}"
HOME="${DETECT_HOME}" PATH="${NO_HOSTS_BIN}" notify_registry "${DETECT_HOOK}" register_hook >/dev/null 2>&1 || true
assert_equal "LIFE-DETECT-01: Antigravity completion is registered" "true" "$([[ -f "${DETECT_HOME}/.gemini/config/hooks.json" ]] && echo true || echo false)"
assert_equal "LIFE-DETECT-01: Antigravity-only HOME does not create Gemini settings" "false" "$([[ -f "${DETECT_HOME}/.gemini/settings.json" ]] && echo true || echo false)"

# ── Handoff events (add-handoff-notifications) ─────────────────────────────────

echo ""
echo "── Handoff event Tests ──"
echo ""

# handoff_payload <kind> [verdict] [agent] [detail] → one handoff event as the handoff hook sends it
handoff_payload() {
  jq -nc --arg k "$1" --arg v "${2:-}" --arg a "${3-Claude / claude-opus-5-5 / high}" --arg d "${4:-}" \
    '{kind:$k, change:"add-export", round:"2", verdict:$v, commit:"3f2a91c", next:"已請審查者審查第 2 輪",
      detail:$d, agent:$a, session_id:"6ec9b3e2-cf84-4574-923c-b58a23964d1b", cwd:"/tmp/handoff-project"}'
}
handoff_out() {  # <payload> [VAR=value...] → dry-run output of the source hook
  local payload="$1"; shift
  printf '%s' "${payload}" | env -i PATH="${PATH}" HOME="${TEST_TMP_ROOT}/default-home" TELEGRAM_DRY_RUN=true "$@" ${HOOK_RUN} "${HOOK}" handoff 2>/dev/null
}
has() { grep -qF -- "$2" <<<"$1" && echo true || echo false; }

HO_OUT="$(handoff_out "$(handoff_payload implement)")"
assert_equal "HO-TPL-01: implementation title carries the agent and the session label" \
  "true" "$(has "${HO_OUT}" '實作完成** · Agent Handoff (Claude / claude-opus-5-5 / high) (#6ec9b3e2)')"
assert_equal "HO-TPL-01: implementation shows change, round, short commit and the next step" \
  "true true true true" \
  "$(has "${HO_OUT}" 'add-export') $(has "${HO_OUT}" '第 2 輪') $(has "${HO_OUT}" '3f2a91c') $(has "${HO_OUT}" '已請審查者審查第 2 輪')"
assert_equal "HO-TPL-02: changes-required review is titled as a review asking for changes" \
  "true" "$(has "$(handoff_out "$(handoff_payload review changes-required)")" '審查退回')"
assert_equal "HO-TPL-02: passing review is titled as a pass" \
  "true" "$(has "$(handoff_out "$(handoff_payload review pass)")" '審查通過')"
assert_equal "HO-TPL-03: finish event is titled as finish completed" \
  "true" "$(has "$(handoff_out "$(handoff_payload finish)")" '收尾完成')"
HO_OUT="$(handoff_out "$(handoff_payload attention '' 'Claude / claude-opus-5-5 / high' 'reply timed out')")"
assert_equal "HO-TPL-04: attention event is titled as needing the user and shows the detail" \
  "true true" "$(has "${HO_OUT}" '需要你處理') $(has "${HO_OUT}" 'reply timed out')"
assert_equal "HO-TPL-05: an unknown effort is left out of the agent label" \
  "true" "$(has "$(handoff_out "$(handoff_payload implement '' 'Codex / gpt-6.1-sol')")" 'Agent Handoff (Codex / gpt-6.1-sol) (#6ec9b3e2)')"
HO_OUT="$(handoff_out "$(handoff_payload implement '' '')")"
assert_equal "HO-TPL-05: with no agent part known the label is Agent Handoff" \
  "true false" "$(has "${HO_OUT}" '· Agent Handoff (#6ec9b3e2)') $(has "${HO_OUT}" 'Agent Handoff ()')"
assert_equal "HO-TPL-06: formatting characters in agent values are escaped" \
  "true" "$(has "$(handoff_out "$(handoff_payload implement '' 'Codex / gpt_6*x / x_high')")" 'Codex / gpt\_6\*x / x\_high')"
for HO_KIND in implement review finish attention; do
  HO_OUT="$(handoff_out "$(handoff_payload "${HO_KIND}" pass)")"
  assert_equal "HO-TPL-07: ${HO_KIND} does not use the waiting-for-response or generic template" \
    "false false" "$(has "${HO_OUT}" 'Waiting for Your Response') $(has "${HO_OUT}" 'AI CLI Event')"
done

# Switches: a missing key is on; each switch covers only its own kind.
assert_equal "HO-SW-01: with no handoff keys every progress kind is sent" \
  "true true true" \
  "$(has "$(handoff_out "$(handoff_payload implement)")" '實作完成') $(has "$(handoff_out "$(handoff_payload review pass)")" '審查通過') $(has "$(handoff_out "$(handoff_payload finish)")" '收尾完成')"
assert_equal "HO-SW-02: NOTIFY_HANDOFF_FINISH=false silences finish only" \
  "| true true" \
  "|$(handoff_out "$(handoff_payload finish)" NOTIFY_HANDOFF_FINISH=false) $(has "$(handoff_out "$(handoff_payload implement)" NOTIFY_HANDOFF_FINISH=false)" '實作完成') $(has "$(handoff_out "$(handoff_payload review pass)" NOTIFY_HANDOFF_FINISH=false)" '審查通過')"
assert_equal "HO-SW-03: NOTIFY_HANDOFF_IMPLEMENT=false silences implementation only" \
  "| true true" \
  "|$(handoff_out "$(handoff_payload implement)" NOTIFY_HANDOFF_IMPLEMENT=false) $(has "$(handoff_out "$(handoff_payload review changes-required)" NOTIFY_HANDOFF_IMPLEMENT=false)" '審查退回') $(has "$(handoff_out "$(handoff_payload finish)" NOTIFY_HANDOFF_IMPLEMENT=false)" '收尾完成')"
assert_equal "HO-SW-04: NOTIFY_HANDOFF_REVIEW=false silences reviews only" \
  "| true" \
  "|$(handoff_out "$(handoff_payload review pass)" NOTIFY_HANDOFF_REVIEW=false) $(has "$(handoff_out "$(handoff_payload implement)" NOTIFY_HANDOFF_REVIEW=false)" '實作完成')"
HO_SW_HOME="${TEST_TMP_ROOT}/handoff-switch-home"
mkdir -p "${HO_SW_HOME}/.config/ai-notify"
printf '%s\n' 'NOTIFY_HANDOFF_REVIEW=false' > "${HO_SW_HOME}/.config/ai-notify/config"
assert_equal "HO-SW-05: a switch in the config file is honored" \
  "" "$(printf '%s' "$(handoff_payload review pass)" | env -i PATH="${PATH}" HOME="${HO_SW_HOME}" TELEGRAM_DRY_RUN=true ${HOOK_RUN} "${HOOK}" handoff 2>/dev/null)"
assert_equal "HO-SW-06: attention is sent with every switch and category off" \
  "true" \
  "$(has "$(handoff_out "$(handoff_payload attention)" NOTIFY_HANDOFF_IMPLEMENT=false NOTIFY_HANDOFF_REVIEW=false NOTIFY_HANDOFF_FINISH=false \
      NOTIFY_COMPLETION=false NOTIFY_AUTHORIZATION=false NOTIFY_USER_INPUT=false NOTIFY_FAILURE=false NOTIFY_LEVEL=attention_required)" '需要你處理')"

# Telegram delivery: observed through a fake curl, never the network.
HO_TG_HOME="${TEST_TMP_ROOT}/handoff-telegram-home"
HO_TG_BIN="${TEST_TMP_ROOT}/handoff-telegram-bin"
mkdir -p "${HO_TG_HOME}/.config/ai-notify" "${HO_TG_BIN}"
printf '#!/usr/bin/env bash\ntouch "%s/curl-called"\n' "${HO_TG_HOME}" > "${HO_TG_BIN}/curl"
chmod +x "${HO_TG_BIN}/curl"
ho_telegram() {  # <enabled> → whether curl was called for an attention event
  rm -f "${HO_TG_HOME}/curl-called"
  printf '%s\n' "TELEGRAM_ENABLED=$1" 'TELEGRAM_BOT_TOKEN="t"' 'TELEGRAM_CHAT_ID="1"' > "${HO_TG_HOME}/.config/ai-notify/config"
  printf '%s' "$(handoff_payload attention)" | env -i PATH="${HO_TG_BIN}:${PATH}" HOME="${HO_TG_HOME}" ${HOOK_RUN} "${HOOK}" handoff >/dev/null 2>&1
  [[ -e "${HO_TG_HOME}/curl-called" ]] && echo sent || echo none
}
assert_equal "HO-SW-07: attention is delivered when Telegram is enabled" "sent" "$(ho_telegram true)"
assert_equal "HO-SW-07: attention is not delivered when Telegram is disabled" "none" "$(ho_telegram false)"

# A partial deployment without the attention row or template still sends attention.
HO_PART="${TEST_TMP_ROOT}/handoff-partial"
mkdir -p "${HO_PART}/telegram"
HO_PART_HOOK="$(hook_layout "${HO_PART}/telegram" hook)"
grep -v '^handoff:attention' "${SCRIPT_DIR}/events.tsv" > "${HO_PART}/telegram/events.tsv"
cp -R "${SCRIPT_DIR}/templates" "${HO_PART}/telegram/templates"
rm -f "${HO_PART}/telegram/templates/handoff-attention.md"
HO_OUT="$(printf '%s' "$(handoff_payload attention '' '' 'push rejected')" | env -i PATH="${PATH}" HOME="${TEST_TMP_ROOT}/default-home" TELEGRAM_DRY_RUN=true ${HOOK_RUN} "${HO_PART_HOOK}" handoff 2>/dev/null)"
assert_equal "HO-FB-01: attention without its row or template uses the built-in text with change, detail and next step" \
  "true true true" "$(has "${HO_OUT}" 'add-export') $(has "${HO_OUT}" 'push rejected') $(has "${HO_OUT}" '已請審查者審查第 2 輪')"

# ── Pi events (add-pi-notify-hook) ─────────────────────────────────────────────

echo ""
echo "── Pi event Tests ──"
echo ""

# pi_payload <hook_event_name> [stop_reason] [model] → an event as the Pi extension sends it,
# plus private fields the extension never sends, to prove they cannot leak.
pi_payload() {
  jq -nc --arg e "$1" --arg r "${2:-}" --arg m "${3:-}" \
    '{hook_event_name:$e, session_id:"c0ffee12-3456-7890-abcd-ef1234567890", cwd:"/tmp/pi-project",
      message:"PRIVATE-PI-MESSAGE", errorMessage:"PRIVATE-PI-ERROR at /secret/path: 500 upstream"}
     + (if $r == "" then {} else {stop_reason:$r} end) + (if $m == "" then {} else {model:$m} end)'
}
pi_out() {  # <event> <payload> [VAR=value...] → dry-run output for tool Pi
  local event="$1" payload="$2"; shift 2
  printf '%s' "${payload}" | env -i PATH="${PATH}" HOME="${TEST_TMP_ROOT}/default-home" TELEGRAM_DRY_RUN=true "$@" ${HOOK_RUN} "${HOOK}" "${event}" Pi 2>/dev/null
}
PI_DONE="$(pi_payload Stop completed)"
PI_ERROR="$(pi_payload Stop error)"
PI_QUESTION="$(pi_payload UserInputWaiting)"

PI_OUT="$(pi_out pi-stop "${PI_DONE}")"
assert_equal "PI-EVT-01: completed is Task Complete for Pi with the session label" \
  "true true true" \
  "$(has "${PI_OUT}" 'Task Complete') $(has "${PI_OUT}" '(#c0ffee12)') $(has "${PI_OUT}" '🤖 Pi')"
PI_OUT="$(pi_out pi-stop "${PI_ERROR}")"
assert_equal "PI-EVT-02: error is Task Stopped with reason error and no private text" \
  "true true false false false" \
  "$(has "${PI_OUT}" 'Task Stopped') $(has "${PI_OUT}" 'Execution ended: error #Stop') $(has "${PI_OUT}" 'Task Complete') $(has "${PI_OUT}" 'PRIVATE-PI') $(has "${PI_OUT}" '/secret/path')"
assert_equal "PI-EVT-03: aborted sends nothing" "" "$(pi_out pi-stop "$(pi_payload Stop aborted)")"
assert_equal "PI-EVT-03: an unknown stop reason sends nothing" "" "$(pi_out pi-stop "$(pi_payload Stop length)")"
assert_equal "PI-EVT-03: a missing stop reason sends nothing" "" "$(pi_out pi-stop "$(pi_payload Stop)")"
PI_OUT="$(pi_out pi-question "${PI_QUESTION}")"
assert_equal "PI-EVT-04: question is Waiting for Your Response for Pi with the session label" \
  "true true false" \
  "$(has "${PI_OUT}" 'Waiting for Your Response') $(has "${PI_OUT}" '(#c0ffee12)') $(has "${PI_OUT}" 'PRIVATE-PI')"
assert_equal "PI-EVT-05: completion carries no private text" "false" "$(has "$(pi_out pi-stop "${PI_DONE}")" 'PRIVATE-PI')"

# Switches and level act on Pi events like on every other tool.
assert_equal "PI-SW-01: NOTIFY_COMPLETION=false silences completed" "" "$(pi_out pi-stop "${PI_DONE}" NOTIFY_COMPLETION=false)"
assert_equal "PI-SW-02: NOTIFY_FAILURE=false silences error" "" "$(pi_out pi-stop "${PI_ERROR}" NOTIFY_FAILURE=false)"
assert_equal "PI-SW-03: NOTIFY_USER_INPUT=false silences question" "" "$(pi_out pi-question "${PI_QUESTION}" NOTIFY_USER_INPUT=false)"
assert_equal "PI-SW-04: attention_required silences completed" "" "$(pi_out pi-stop "${PI_DONE}" NOTIFY_LEVEL=attention_required)"
assert_equal "PI-SW-04: attention_required keeps error and question" "true true" \
  "$(has "$(pi_out pi-stop "${PI_ERROR}" NOTIFY_LEVEL=attention_required)" 'Task Stopped') $(has "$(pi_out pi-question "${PI_QUESTION}" NOTIFY_LEVEL=attention_required)" 'Waiting for Your Response')"
pi_telegram() {  # <enabled> <event> <payload> → whether curl was called
  rm -f "${HO_TG_HOME}/curl-called"
  printf '%s\n' "TELEGRAM_ENABLED=$1" 'TELEGRAM_BOT_TOKEN="t"' 'TELEGRAM_CHAT_ID="1"' > "${HO_TG_HOME}/.config/ai-notify/config"
  printf '%s' "$3" | env -i PATH="${HO_TG_BIN}:${PATH}" HOME="${HO_TG_HOME}" ${HOOK_RUN} "${HOOK}" "$2" Pi >/dev/null 2>&1
  [[ -e "${HO_TG_HOME}/curl-called" ]] && echo sent || echo none
}
assert_equal "PI-SW-05: TELEGRAM_ENABLED=false sends nothing for any Pi event" "none none none" \
  "$(pi_telegram false pi-stop "${PI_DONE}") $(pi_telegram false pi-stop "${PI_ERROR}") $(pi_telegram false pi-question "${PI_QUESTION}")"
assert_equal "PI-SW-05: an enabled Telegram delivers a Pi completion" "sent" "$(pi_telegram true pi-stop "${PI_DONE}")"

# ── Model on the tool line (design decision 6) ─────────────────────────────────

echo ""
echo "── model label Tests ──"
echo ""

# tool_line <event> <tool> <payload> [VAR=value...] → the message's tool line (line 3)
tool_line() {
  local event="$1" tool="$2" payload="$3"; shift 3
  printf '%s' "${payload}" | env -i PATH="${PATH}" HOME="${TEST_TMP_ROOT}/default-home" TELEGRAM_DRY_RUN=true "$@" \
    ${HOOK_RUN} "${HOOK}" "${event}" "${tool}" 2>/dev/null | sed -n 3p
}
codex_model() { jq -nc --arg m "$1" '{hook_event_name:"Stop", session_id:"s", cwd:"/tmp/p", model:$m}'; }
MODEL_DIR="${TEST_TMP_ROOT}/model-records"
mkdir -p "${MODEL_DIR}"
# claude_record <file> <model...> → a session record whose assistant entries use these models in order
claude_record() {
  local file="${MODEL_DIR}/$1" m; shift
  : > "${file}"
  for m in "$@"; do
    jq -nc --arg m "${m}" '{type:"assistant", message:{role:"assistant", model:$m, content:[{type:"text", text:"hi"}]}}' >> "${file}"
    jq -nc '{type:"user", message:{role:"user", content:"next"}}' >> "${file}"
  done
  printf '%s' "${file}"
}
claude_stop() { jq -nc --arg t "$1" '{hook_event_name:"Stop", session_id:"s", cwd:"/tmp/p", transcript_path:$t}'; }

assert_equal "MODEL-01: Codex payload model is shown as is" \
  "🤖 Codex (gpt-6.1-terra)" "$(tool_line codex-stop Codex "$(codex_model gpt-6.1-terra)")"
assert_equal "MODEL-02: Pi on a GPT model" \
  "🤖 Pi (gpt-6.1-sol)" "$(tool_line pi-stop Pi "$(pi_payload Stop completed gpt-6.1-sol)")"
assert_equal "MODEL-02: Pi on a Claude model" \
  "🤖 Pi (Opus 5.5)" "$(tool_line pi-stop Pi "$(pi_payload Stop completed claude-opus-5-5)")"
assert_equal "MODEL-02: Pi question carries the model too" \
  "🤖 Pi (gpt-6.1-sol)" "$(tool_line pi-question Pi "$(pi_payload UserInputWaiting '' gpt-6.1-sol)")"
assert_equal "MODEL-03: Claude Code model comes from the session record" \
  "🤖 Claude Code (Opus 5.5)" "$(tool_line stop 'Claude Code' "$(claude_stop "$(claude_record plain.jsonl claude-sonnet-4-5 claude-opus-5-5)")")"
assert_equal "MODEL-04: a synthetic newest entry is skipped" \
  "🤖 Claude Code (Fable 5.2)" "$(tool_line stop 'Claude Code' "$(claude_stop "$(claude_record synthetic.jsonl claude-fable-5-2 '<synthetic>')")")"
assert_equal "MODEL-05: payload model wins over the session record" \
  "🤖 Claude Code (Sonnet 4.5)" \
  "$(tool_line stop 'Claude Code' "$(jq -nc --arg t "${MODEL_DIR}/plain.jsonl" '{hook_event_name:"Stop", cwd:"/tmp/p", transcript_path:$t, model:"claude-sonnet-4-5"}')")"
assert_equal "MODEL-06: only Claude Code reads the session record" \
  "🤖 Codex" "$(tool_line codex-stop Codex "$(claude_stop "${MODEL_DIR}/plain.jsonl")")"
assert_equal "MODEL-07: no model shows the tool name alone" \
  "🤖 Claude Code" "$(tool_line stop 'Claude Code' '{"hook_event_name":"Stop","cwd":"/tmp/p"}')"
assert_equal "MODEL-07: an unreadable session record shows the tool name alone" \
  "🤖 Claude Code" "$(tool_line stop 'Claude Code' "$(claude_stop "${MODEL_DIR}/missing.jsonl")")"
assert_equal "MODEL-07: a non-string model is ignored" \
  "🤖 Codex" "$(tool_line codex-stop Codex '{"hook_event_name":"Stop","cwd":"/tmp/p","model":{"id":"x"}}')"
assert_equal "MODEL-08: context-size suffix is removed" \
  "🤖 Claude Code (Opus 5.5)" "$(tool_line stop 'Claude Code' "$(codex_model 'claude-opus-5-5[1m]')")"
assert_equal "MODEL-08: backticks and spaces are dropped" \
  "🤖 Codex (gpt-6x)" "$(tool_line codex-stop Codex "$(codex_model 'gpt-6 `x`')")"
assert_equal "MODEL-08: a model made only of unsafe characters counts as none" \
  "🤖 Codex" "$(tool_line codex-stop Codex "$(codex_model '` `')")"
for MODEL_CASE in "claude-sonnet-4-5-20250929|Sonnet 4.5" "claude-opus-4-20250514|Opus 4" \
                  "claude-3-5-sonnet-20241022|Sonnet 3.5" "opus|Opus" "claude-haiku-4-5|Haiku 4.5" \
                  "gemini-3.1-pro|gemini-3.1-pro" "us.anthropic.claude-opus-5-5|us.anthropic.claude-opus-5-5"; do
  assert_equal "MODEL-09: ${MODEL_CASE%%|*} is shown as ${MODEL_CASE#*|}" \
    "🤖 Codex (${MODEL_CASE#*|})" "$(tool_line codex-stop Codex "$(codex_model "${MODEL_CASE%%|*}")")"
done
assert_equal "MODEL-10: a long model is cut to 64 characters" \
  "🤖 Codex ($(printf 'a%.0s' $(seq 1 64)))" "$(tool_line codex-stop Codex "$(codex_model "$(printf 'a%.0s' $(seq 1 80))")")"

# Every built-in template with a tool line shows the model after the tool name.
for TPL_NAME in completion question stopped action-required authorization authorization-unconfirmed generic; do
  TPL_TEXT="$(cat "${SCRIPT_DIR}/templates/${TPL_NAME}.md")"
  assert_equal "MODEL-TPL-01: ${TPL_NAME} shows the model on the tool line" \
    "🤖 Codex (Opus 5.5)" "$(render_text "${TPL_TEXT}" tool=Codex 'model_suffix= (Opus 5.5)' | sed -n 3p)"
  assert_equal "MODEL-TPL-01: ${TPL_NAME} without a model keeps the plain tool line" \
    "🤖 Codex" "$(render_text "${TPL_TEXT}" tool=Codex | sed -n 3p)"
done
assert_equal "MODEL-TPL-02: handoff templates do not show the tool model" \
  "0" "$(cat "${SCRIPT_DIR}"/templates/handoff-*.md | grep -c 'model_')"
MODEL_USER_HOME="${TEST_TMP_ROOT}/model-user-home"
mkdir -p "${MODEL_USER_HOME}/.config/ai-notify/templates"
printf '%s\n' '🟢 done{title_suffix}' '' '🤖 {tool}{model_family_suffix}' > "${MODEL_USER_HOME}/.config/ai-notify/templates/completion.md"
assert_equal "MODEL-TPL-03: a user template can drop the version" \
  "🤖 Claude Code (Opus)" \
  "$(printf '%s' "$(codex_model claude-opus-5-5)" | env -i PATH="${PATH}" HOME="${MODEL_USER_HOME}" TELEGRAM_DRY_RUN=true ${HOOK_RUN} "${HOOK}" stop 'Claude Code' 2>/dev/null | sed -n 3p)"
assert_equal "MODEL-TPL-03: the family label of a GPT model is the model itself" \
  "🤖 Codex (gpt-6.1-terra)" \
  "$(printf '%s' "$(codex_model gpt-6.1-terra)" | env -i PATH="${PATH}" HOME="${MODEL_USER_HOME}" TELEGRAM_DRY_RUN=true ${HOOK_RUN} "${HOOK}" codex-stop Codex 2>/dev/null | sed -n 3p)"

# ── Pi extension install ─────────────────────────────────────────

echo ""
echo "── Pi extension registry Tests ──"
echo ""

PI_SOURCE="${SCRIPT_DIR}/../pi/ai-notify.ts"
PI_MARKER="// managed by wk-agent-ops ai-notify"
# pi_registry <home> <all|no-pi> <operation...>
pi_registry() {
  local home="$1" detection="$2" path="${PATH}"
  shift 2
  [[ "${detection}" == no-pi ]] && path="${NO_HOSTS_BIN}"
  HOME="${home}" PATH="${path}" notify_registry "${home}/.config/ai-notify/hooks/telegram-notify.py" "$@"
}
pi_home() {  # <name> [with-agent-dir] → a fresh HOME with a deployed hook
  local home="${TEST_TMP_ROOT}/pi-reg-$1"
  mkdir -p "${home}/.config/ai-notify/hooks"
  touch "${home}/.config/ai-notify/hooks/telegram-notify.py"
  [[ -n "${2:-}" ]] && mkdir -p "${home}/.pi/agent"
  printf '%s' "${home}"
}
same_file() { cmp -s "$1" "$2" && echo true || echo false; }

assert_equal "PI-REG-00: the extension source starts with the ownership marker" \
  "${PI_MARKER}" "$(head -n 1 "${PI_SOURCE}" 2>/dev/null)"

PI_HOME_A="$(pi_home installed agent)"
pi_registry "${PI_HOME_A}" no-pi register_hook register_hook >/dev/null 2>&1
PI_EXT_A="${PI_HOME_A}/.pi/agent/extensions/ai-notify.ts"
assert_equal "PI-REG-01: Pi agent directory alone triggers one installed copy identical to the source" \
  "true 1" "$(same_file "${PI_SOURCE}" "${PI_EXT_A}") $(ls "${PI_HOME_A}/.pi/agent/extensions" 2>/dev/null | grep -c 'ai-notify')"
PI_STATUS="$(pi_registry "${PI_HOME_A}" all show_hook_status 2>&1)"
assert_equal "PI-STATUS-01: an installed extension is reported registered" "Pi: registered" "$(grep '^Pi:' <<<"${PI_STATUS}")"

PI_HOME_CMD="$(pi_home command-only)"
if command -v pi >/dev/null 2>&1; then
  pi_registry "${PI_HOME_CMD}" all register_hook >/dev/null 2>&1
  assert_equal "PI-REG-02: the pi command alone installs into the default directory" \
    "true" "$(same_file "${PI_SOURCE}" "${PI_HOME_CMD}/.pi/agent/extensions/ai-notify.ts")"
fi

PI_HOME_NONE="$(pi_home none)"
pi_registry "${PI_HOME_NONE}" no-pi register_hook >/dev/null 2>&1
assert_equal "PI-REG-03: without Pi no Pi directory or file is created" \
  "false" "$([[ -e "${PI_HOME_NONE}/.pi" ]] && echo true || echo false)"
PI_STATUS="$(pi_registry "${PI_HOME_NONE}" no-pi show_hook_status 2>&1)"
assert_equal "PI-STATUS-02: status says Pi is not detected" "Pi: not detected" "$(grep '^Pi:' <<<"${PI_STATUS}")"

PI_HOME_CONFLICT="$(pi_home conflict agent)"
mkdir -p "${PI_HOME_CONFLICT}/.pi/agent/extensions"
printf '%s\n' '// my own notifier' > "${PI_HOME_CONFLICT}/.pi/agent/extensions/ai-notify.ts"
PI_CONFLICT_ERR="$(pi_registry "${PI_HOME_CONFLICT}" no-pi register_hook 2>&1 >/dev/null)"
assert_equal "PI-REG-04: a same-named file without the marker is left unchanged" \
  "// my own notifier" "$(cat "${PI_HOME_CONFLICT}/.pi/agent/extensions/ai-notify.ts")"
assert_equal "PI-REG-04: the conflict is reported on stderr" \
  "true" "$(grep -q 'Pi' <<<"${PI_CONFLICT_ERR}" && grep -q 'ai-notify.ts' <<<"${PI_CONFLICT_ERR}" && echo true || echo false)"
pi_registry "${PI_HOME_CONFLICT}" no-pi unregister_hook >/dev/null 2>&1
assert_equal "PI-REG-04: unregister keeps a file without the marker" \
  "// my own notifier" "$(cat "${PI_HOME_CONFLICT}/.pi/agent/extensions/ai-notify.ts")"

printf '%s\n' 'TELEGRAM_ENABLED=true' 'TELEGRAM_BOT_TOKEN="never-print-pi-token"' 'TELEGRAM_CHAT_ID="98765"' > "${PI_HOME_CONFLICT}/.config/ai-notify/config"
PI_STATUS="$(HOME="${PI_HOME_CONFLICT}" notify_setup update status 2>&1 || true)"
assert_equal "PI-STATUS-03: update status reports the conflict without credentials" \
  "true false false" \
  "$(grep -q '^Pi: unavailable' <<<"${PI_STATUS}" && echo true || echo false) $(grep -q 'never-print-pi-token' <<<"${PI_STATUS}" && echo true || echo false) $(grep -q '98765' <<<"${PI_STATUS}" && echo true || echo false)"

printf '%s\n' 'export default function () {}' > "${PI_HOME_A}/.pi/agent/extensions/other.ts"
pi_registry "${PI_HOME_A}" no-pi unregister_hook >/dev/null 2>&1
assert_equal "PI-REG-05: unregister removes the owned file and keeps other extensions" \
  "false true" "$([[ -e "${PI_EXT_A}" ]] && echo true || echo false) $([[ -e "${PI_HOME_A}/.pi/agent/extensions/other.ts" ]] && echo true || echo false)"

PI_HOME_CUSTOM="$(pi_home custom)"
mkdir -p "${PI_HOME_CUSTOM}/custom-agent"
PI_CODING_AGENT_DIR="${PI_HOME_CUSTOM}/custom-agent" pi_registry "${PI_HOME_CUSTOM}" no-pi register_hook >/dev/null 2>&1
assert_equal "PI-REG-06: PI_CODING_AGENT_DIR chooses the extension directory" \
  "true false" \
  "$(same_file "${PI_SOURCE}" "${PI_HOME_CUSTOM}/custom-agent/extensions/ai-notify.ts") $([[ -e "${PI_HOME_CUSTOM}/.pi" ]] && echo true || echo false)"

PI_FIX_HOME="$(pi_home fix agent)"
HOME="${PI_FIX_HOME}" notify_setup update fix-hooks >/dev/null 2>&1 || true
assert_equal "PI-REG-07: fix-hooks installs the extension" \
  "true" "$(same_file "${PI_SOURCE}" "${PI_FIX_HOME}/.pi/agent/extensions/ai-notify.ts")"
PI_FIX_OUT="$(HOME="${PI_FIX_HOME}" notify_setup update fix-hooks 2>&1 || true)"
assert_equal "PI-REG-07: setup tells open Pi sessions to /reload" "true" "$(grep -q '/reload' <<<"${PI_FIX_OUT}" && echo true || echo false)"
assert_equal "PI-REG-07: fix-hooks twice leaves one copy" \
  "1" "$(ls "${PI_FIX_HOME}/.pi/agent/extensions" | grep -c 'ai-notify')"

# [PI-REG-08] An owned regular file with stale content is refreshed (review pi-notify-review01-r01/F-02).
PI_HOME_STALE="$(pi_home stale agent)"
mkdir -p "${PI_HOME_STALE}/.pi/agent/extensions"
printf '%s\n' "${PI_MARKER}" '// old version' > "${PI_HOME_STALE}/.pi/agent/extensions/ai-notify.ts"
pi_registry "${PI_HOME_STALE}" no-pi register_hook >/dev/null 2>&1
assert_equal "PI-REG-08: an owned file is updated to the source" \
  "true" "$(same_file "${PI_SOURCE}" "${PI_HOME_STALE}/.pi/agent/extensions/ai-notify.ts")"

# [PI-REG-09] A symbolic link, broken or not, is never managed (review pi-notify-review01-r01/F-02).
PI_HOME_LINK="$(pi_home broken-link agent)"
mkdir -p "${PI_HOME_LINK}/.pi/agent/extensions"
ln -s "${PI_HOME_LINK}/outside/target.ts" "${PI_HOME_LINK}/.pi/agent/extensions/ai-notify.ts"
PI_LINK_ERR="$(pi_registry "${PI_HOME_LINK}" no-pi register_hook 2>&1 >/dev/null)"
assert_equal "PI-REG-09: a broken link is reported and nothing is written through it" \
  "true ${PI_HOME_LINK}/outside/target.ts false" \
  "$(grep -q 'ai-notify.ts' <<<"${PI_LINK_ERR}" && echo true || echo false) $(readlink "${PI_HOME_LINK}/.pi/agent/extensions/ai-notify.ts") $([[ -e "${PI_HOME_LINK}/outside/target.ts" ]] && echo true || echo false)"
assert_equal "PI-STATUS-04: status reports a broken link as unavailable" \
  "true" "$(grep -q '^Pi: unavailable' <<<"$(pi_registry "${PI_HOME_LINK}" no-pi show_hook_status 2>&1)" && echo true || echo false)"

PI_HOME_MLINK="$(pi_home marker-link agent)"
mkdir -p "${PI_HOME_MLINK}/.pi/agent/extensions" "${PI_HOME_MLINK}/mine"
printf '%s\n' "${PI_MARKER}" '// a file the user keeps elsewhere' > "${PI_HOME_MLINK}/mine/notify.ts"
ln -s "${PI_HOME_MLINK}/mine/notify.ts" "${PI_HOME_MLINK}/.pi/agent/extensions/ai-notify.ts"
PI_MLINK_ERR="$(pi_registry "${PI_HOME_MLINK}" no-pi register_hook 2>&1 >/dev/null)"
assert_equal "PI-REG-09: a link to a marker file is reported and its target is not overwritten" \
  "true // a file the user keeps elsewhere" \
  "$(grep -q 'ai-notify.ts' <<<"${PI_MLINK_ERR}" && echo true || echo false) $(sed -n 2p "${PI_HOME_MLINK}/mine/notify.ts")"
assert_equal "PI-STATUS-04: status reports a link to a marker file as unavailable" \
  "true" "$(grep -q '^Pi: unavailable' <<<"$(pi_registry "${PI_HOME_MLINK}" no-pi show_hook_status 2>&1)" && echo true || echo false)"
pi_registry "${PI_HOME_MLINK}" no-pi unregister_hook >/dev/null 2>&1
assert_equal "PI-REG-09: unregister keeps the link and its target" \
  "true true" \
  "$([[ -L "${PI_HOME_MLINK}/.pi/agent/extensions/ai-notify.ts" ]] && echo true || echo false) $([[ -f "${PI_HOME_MLINK}/mine/notify.ts" ]] && echo true || echo false)"

# ── Pi extension behavior (driven under Node with a fake Pi API) ──────────────

echo ""
echo "── Pi extension behavior Tests ──"
echo ""

# The real extension file runs under Node's type stripping with a recorded fake hook in a temporary HOME.
# A Node without type stripping cannot run them: they are reported as not run, never as passing.
PI_EXT_SKIPPED=""
pi_node_imports_ts() {
  command -v node >/dev/null 2>&1 || return 1
  printf 'const value: number = 1;\nexport default value;\n' > "${TEST_TMP_ROOT}/ts-probe.ts"
  printf 'const m = await import(process.argv[2]);\nif (m.default !== 1) process.exit(1);\n' > "${TEST_TMP_ROOT}/ts-probe.mjs"
  node "${TEST_TMP_ROOT}/ts-probe.mjs" "${TEST_TMP_ROOT}/ts-probe.ts" >/dev/null 2>&1
}
if pi_node_imports_ts; then
  PI_DRIVER="${TEST_TMP_ROOT}/pi-driver.mjs"
  cat > "${PI_DRIVER}" <<'JS'
const [ext, mode, scenario] = process.argv.slice(2);
const { default: register } = await import(ext);
const on = {};
register({ on: (name, fn) => { on[name] = fn; } });
const ctx = {
  mode, hasUI: mode === "tui" || mode === "rpc", cwd: "/tmp/pi-project",
  model: { id: "gpt-6.1-sol", provider: "openai-codex" },
  sessionManager: { getSessionId: () => "c0ffee12-3456-7890-abcd-ef1234567890" },
};
const prompt = { reason: "ui_prompt", kind: "select", title: "PRIVATE-PROMPT-TITLE" };
const reply = (stopReason) => ({ messages: [{ role: "user" }, { role: "assistant", stopReason, errorMessage: "PRIVATE-ERROR" }] });
if (scenario === "idle-prompt") { await on.ui_prompt_start(prompt, ctx); process.exit(0); }
await on.agent_start({}, ctx);
if (scenario === "turn") await on.ui_prompt_start(prompt, ctx);
if (scenario === "retry-ok") { await on.agent_end(reply("error"), ctx); await on.agent_start({}, ctx); }
await on.agent_end(reply(scenario === "error" ? "error" : "stop"), ctx);
await on.agent_settled({ aborted: scenario === "abort" }, ctx);
JS
  # pi_drive <mode> <scenario> [subagent] → recorded hook calls, one per line: "<event> <tool> <stdin>".
  # A driver that fails prints DRIVER-FAILED, so no assertion (not even an expected silence) can pass.
  pi_drive() {
    local home="${TEST_TMP_ROOT}/pi-drive-$1-$2-${3:-main}" log rc
    log="${home}/calls"
    mkdir -p "${home}/.config/ai-notify/hooks"
    printf 'import sys\nwith open(%s, "a") as f: f.write(" ".join(sys.argv[1:3]) + " " + sys.stdin.read() + "\\n")\n' \
      "'${log}'" > "${home}/.config/ai-notify/hooks/telegram-notify.py"
    env -u PI_SUBAGENT_PARENT_SESSION HOME="${home}" ${3:+PI_SUBAGENT_PARENT_SESSION=parent} \
      node "${PI_DRIVER}" "$(cd "${SCRIPT_DIR}/../pi" && pwd)/ai-notify.ts" "$1" "$2" >/dev/null 2>"${home}/driver.err"
    rc=$?
    if [[ ${rc} -ne 0 ]]; then
      printf 'DRIVER-FAILED exit=%s: %s\n' "${rc}" "$(head -n 1 "${home}/driver.err")"
      return 0
    fi
    sleep 1  # the hook runs detached; give it time to record
    cat "${log}" 2>/dev/null
  }
  PI_CALLS="$(pi_drive tui turn)"
  assert_equal "PI-EXT-01: a TUI turn sends one question and one completion with the model" \
    "2 true true true" \
    "$(grep -c . <<<"${PI_CALLS}") $(grep -q '^pi-question Pi .*"hook_event_name":"UserInputWaiting"' <<<"${PI_CALLS}" && echo true || echo false) $(grep -q '^pi-stop Pi .*"stop_reason":"completed"' <<<"${PI_CALLS}" && echo true || echo false) $(grep -q '"model":"gpt-6.1-sol"' <<<"${PI_CALLS}" && echo true || echo false)"
  assert_equal "PI-EXT-01: the prompt title and error text never reach the hook" \
    "false false" "$(grep -q 'DRIVER-FAILED' <<<"${PI_CALLS}" && echo true || echo false) $(grep -q 'PRIVATE-' <<<"${PI_CALLS}" && echo true || echo false)"
  for PI_MODE in rpc print json; do
    assert_equal "PI-EXT-02: ${PI_MODE} mode sends nothing" "" "$(pi_drive "${PI_MODE}" turn)"
  done
  assert_equal "PI-EXT-02: a subagent TUI sends nothing" "" "$(pi_drive tui turn subagent)"
  assert_equal "PI-EXT-03: an error settles as stop_reason error" \
    "true" "$(grep -q '^pi-stop Pi .*"stop_reason":"error"' <<<"$(pi_drive tui error)" && echo true || echo false)"
  assert_equal "PI-EXT-03: a retry that succeeds settles as completed only" \
    "1 true" "$(PI_CALLS="$(pi_drive tui retry-ok)"; printf '%s %s' "$(grep -c . <<<"${PI_CALLS}")" "$(grep -q '"stop_reason":"completed"' <<<"${PI_CALLS}" && echo true || echo false)")"
  assert_equal "PI-EXT-03: an abort settles as stop_reason aborted" \
    "true" "$(grep -q '"stop_reason":"aborted"' <<<"$(pi_drive tui abort)" && echo true || echo false)"
  assert_equal "PI-EXT-04: a prompt opened while idle sends nothing" "" "$(pi_drive tui idle-prompt)"
else
  PI_EXT_SKIPPED="Pi extension behavior tests (PI-EXT-*) NOT RUN: $(node --version 2>/dev/null || echo 'node not found') cannot import TypeScript; use Node 22.18+ or 23.6+ (type stripping)"
  echo "  - SKIP: ${PI_EXT_SKIPPED}"
fi

# [SEC-ARGV] Telegram credentials never reach curl's command line (other users can read it with ps).
# The fake curl logs its arguments and, only when told to read its config from stdin, that config.
SEC_HOME="${TEST_TMP_ROOT}/sec-argv-home"
SEC_BIN="${TEST_TMP_ROOT}/sec-argv-bin"
mkdir -p "${SEC_HOME}/.config/ai-notify" "${SEC_BIN}"
cat > "${SEC_BIN}/curl" <<EOF
#!/usr/bin/env bash
printf '%s\n' "\$@" >> "${SEC_HOME}/curl-args"
for a in "\$@"; do [[ "\$a" == - ]] && cat >> "${SEC_HOME}/curl-stdin"; done
echo '{"ok":true,"result":[{"message":{"chat":{"id":12345}}}]}'
EOF
chmod +x "${SEC_BIN}/curl"
sec_reset() { rm -f "${SEC_HOME}/curl-args" "${SEC_HOME}/curl-stdin"; }
sec_args() {  # → not-called | leaked | clean, for token 123:abcDEF and chat 12345
  [[ -s "${SEC_HOME}/curl-args" ]] || { echo not-called; return; }
  grep -q -e '123:abcDEF' -e '12345' "${SEC_HOME}/curl-args" && echo leaked || echo clean
}
sec_deliver() {  # <token> → the hook's exit code for one Claude Code completion
  sec_reset
  printf '%s\n' 'TELEGRAM_ENABLED=true' "TELEGRAM_BOT_TOKEN='$1'" 'TELEGRAM_CHAT_ID="12345"' 'NOTIFY_LEVEL=all' \
    > "${SEC_HOME}/.config/ai-notify/config"
  printf '%s' '{"hook_event_name":"Stop","session_id":"abc","cwd":"/tmp/sec"}' \
    | env -i PATH="${SEC_BIN}:${PATH}" HOME="${SEC_HOME}" ${HOOK_RUN} "${HOOK}" stop "Claude Code" >/dev/null 2>&1
  echo $?
}
sec_deliver '123:abcDEF' >/dev/null
assert_equal "SEC-ARGV-01: delivery keeps the token and chat ID off curl's arguments" "clean" "$(sec_args)"
assert_equal "SEC-ARGV-01: curl reads the sendMessage URL and chat ID from stdin" \
  'url = "https://api.telegram.org/bot123:abcDEF/sendMessage"|data = "chat_id=12345"' \
  "$(grep -E '^(url|data) = ' "${SEC_HOME}/curl-stdin" 2>/dev/null | paste -sd'|' -)"
assert_equal "SEC-ARGV-01: the rest of the request is unchanged" "yes" \
  "$(grep -qx 'parse_mode=Markdown' "${SEC_HOME}/curl-args" 2>/dev/null && grep -q '^text=.*Task Complete' "${SEC_HOME}/curl-args" && echo yes || echo no)"
assert_equal "SEC-ARGV-02: a token holding a quote is not sent and the hook still succeeds" "0 not-called" \
  "$(sec_deliver '123:ab"c') $(sec_args)"

# [SEC-ARGV-03] The setup wizard's getMe, getUpdates and test message keep the token off the command line.
SEC_INSTALL_HOME="${TEST_TMP_ROOT}/sec-install-home"
mkdir -p "${SEC_INSTALL_HOME}/.gemini/antigravity-cli"
sec_reset
printf '%s\n' '123:abcDEF' '' 'attention_required' 'all' 'n' 'n' \
  | HOME="${SEC_INSTALL_HOME}" PATH="${SEC_BIN}:${PATH}" notify_setup install >/dev/null 2>&1 || true
assert_equal "SEC-ARGV-03: the setup wizard keeps the token and chat ID off curl's arguments" "clean" "$(sec_args)"
assert_equal "SEC-ARGV-03: the setup wizard still saves the token" "123:abcDEF" \
  "$(bash -c 'source "$1" 2>/dev/null; printf "%s" "${TELEGRAM_BOT_TOKEN:-}"' _ "${SEC_INSTALL_HOME}/.config/ai-notify/config")"

# [DELIVERY-LOG] With NOTIFY_DELIVERY_LOG=true each Telegram call leaves one line: Telegram's answer,
# never the message text or credentials.
DL_HOME="${TEST_TMP_ROOT}/delivery-log-home"
DL_BIN="${TEST_TMP_ROOT}/delivery-log-bin"
DLOG="${DL_HOME}/.config/ai-notify/state/deliveries.log"
mkdir -p "${DL_HOME}/.config/ai-notify" "${DL_BIN}"
cat > "${DL_BIN}/curl" <<EOF
#!/usr/bin/env bash
cat >/dev/null
[[ -f "${DL_HOME}/curl-rc" ]] && exit "\$(cat "${DL_HOME}/curl-rc")"
cat "${DL_HOME}/curl-reply"
EOF
chmod +x "${DL_BIN}/curl"
dl_send() {  # <NOTIFY_DELIVERY_LOG value or ""> [dry] — one Claude Code completion
  printf '%s\n' 'TELEGRAM_ENABLED=true' 'TELEGRAM_BOT_TOKEN="123:abcDEF"' 'TELEGRAM_CHAT_ID="12345"' 'NOTIFY_LEVEL=all' \
    ${1:+"NOTIFY_DELIVERY_LOG=$1"} > "${DL_HOME}/.config/ai-notify/config"
  printf '%s' '{"hook_event_name":"Stop","session_id":"abc","cwd":"/tmp/dl"}' \
    | env -i PATH="${DL_BIN}:${PATH}" HOME="${DL_HOME}" ${2:+TELEGRAM_DRY_RUN=true} ${HOOK_RUN} "${HOOK}" stop "Claude Code" >/dev/null 2>&1
}
printf '%s' '{"ok":true,"result":{"message_id":42}}' > "${DL_HOME}/curl-reply"
dl_send true
assert_equal "DELIVERY-LOG-01: an accepted delivery adds one line with Telegram's answer" \
  "1 yes" \
  "$(wc -l < "${DLOG}" 2>/dev/null | tr -d ' ') $(grep -q 'event=stop template=completion ok=true message_id=42$' "${DLOG}" 2>/dev/null && echo yes || echo no)"
assert_equal "DELIVERY-LOG-01: the line holds no message text, token or chat ID" "clean" \
  "$([[ -s "${DLOG}" ]] || { echo missing; exit; }; grep -q -F -e '123:abcDEF' -e '12345' -e 'Task Complete' "${DLOG}" && echo leaked || echo clean)"
printf '%s' '{"ok":false,"description":"Bad Request"}' > "${DL_HOME}/curl-reply"
dl_send true
assert_equal "DELIVERY-LOG-02: a rejected delivery is logged as ok=false" "ok=false message_id=-" \
  "$(tail -n 1 "${DLOG}" 2>/dev/null | grep -oE 'ok=[a-z]+ message_id=[0-9-]+')"
printf '7\n' > "${DL_HOME}/curl-rc"; dl_send true; rm -f "${DL_HOME}/curl-rc"
assert_equal "DELIVERY-LOG-02: a failed curl call is logged as ok=false" "3 ok=false message_id=-" \
  "$(wc -l < "${DLOG}" 2>/dev/null | tr -d ' ') $(tail -n 1 "${DLOG}" 2>/dev/null | grep -oE 'ok=[a-z]+ message_id=[0-9-]+')"
rm -f "${DLOG}"; printf '%s' '{"ok":true,"result":{"message_id":43}}' > "${DL_HOME}/curl-reply"
dl_send ""
assert_equal "DELIVERY-LOG-03: no log without NOTIFY_DELIVERY_LOG" "absent" "$([[ -e "${DLOG}" ]] && echo present || echo absent)"
dl_send true dry
assert_equal "DELIVERY-LOG-03: no log in dry-run" "absent" "$([[ -e "${DLOG}" ]] && echo present || echo absent)"
mkdir -p "$(dirname "${DLOG}")"; seq 1 500 | sed 's/^/old /' > "${DLOG}"
dl_send true
assert_equal "DELIVERY-LOG-04: the log keeps its newest 500 lines" "500 old 2 yes" \
  "$(wc -l < "${DLOG}" | tr -d ' ') $(head -n 1 "${DLOG}") $(tail -n 1 "${DLOG}" | grep -q 'message_id=43$' && echo yes || echo no)"

# ── Summary ────────────────────────────────────────────────────────────────────

echo ""
TOTAL=$((PASS_COUNT + FAIL_COUNT))
echo "── Results: ${PASS_COUNT}/${TOTAL} passed ──"
[[ -n "${PI_EXT_SKIPPED}" ]] && echo "── Skipped: ${PI_EXT_SKIPPED} ──"
echo ""

if [[ "${FAIL_COUNT}" -gt 0 ]]; then
  exit 1
fi
exit 0
