#!/usr/bin/env bash
# Handoff test section "doctor". Run: bash tests/test_agent_handoff.sh doctor
# shellcheck source=tests/handoff/lib.sh
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

  printf 'environment checks\n'
  source "$KV"
  D="$tmp/doc-p"; new_project "$D"; use_project "$D"; fresh_state d1; DR="$D/.agent-handoff/roles.yaml"
  out="$(pf "$D" "$DR" implement review finish)"; rc=$?
  [[ "$rc" == 0 ]] && ! grep -qv '^\(ok\|warn\) \(base\|host\|harness\|role\|notify\) ' <<<"$out"; check "a ready machine has only ok and warn lines, each with its area, and passes" || { printf '       %s\n' "$out"; }
  grep -q '^ok role implement: .*opus.*not verified' <<<"$out"; check "a Claude model is ok and marked not verified" || { printf '       %s\n' "$out"; }
  grep -q '^warn harness .*codex.*/hooks' <<<"$out"; check "Codex hook trust is a warning that points to /hooks"
  grep -q '^ok harness .*codex-cli 0.130.0' <<<"$out" && grep -q '^ok host .*xirp' <<<"$out"; check "harness lines show the tool version and the host line names Xirp" || { printf '       %s\n' "$out"; }
  out="$(PF_PATH="$(path_without codex)" pf "$D" "$DR" implement review finish)"; rc=$?
  [[ "$rc" != 0 ]] && grep -q '^fail harness .*review.*codex' <<<"$out"; check "a missing codex is a failed harness check naming the review role" || { printf '       %s\n' "$out"; }
  out="$(FAKE_PROJECT_PATH="$tmp/nowhere" pf "$D" "$DR" implement review finish)"; rc=$?
  [[ "$rc" != 0 ]] && grep -q '^fail host .*xirp project add' <<<"$out"; check "an unregistered Xirp project is a failed host check that shows how to register it" || { printf '       %s\n' "$out"; }
  out="$(PF_NOTIFY="$tmp/no-notifier.sh" pf "$D" "$DR" implement review finish)"; rc=$?
  [[ "$rc" == 0 ]] && grep -q '^warn notify ' <<<"$out"; check "a missing notifier is only a warning" || { printf '       %s\n' "$out"; }
  # notify_home <name> <hook-file>...: a HOME with handoff-route registered and the given default hooks installed;
  # doctor_default runs handoff-doctor there without HANDOFF_NOTIFY, so the default choice is checked.
  notify_home() { NH="$tmp/doc-notify-$1"; shift; hook_home "$NH"; mkdir -p "$NH/.config/ai-notify/hooks"; local f; for f in "$@"; do printf '#!/usr/bin/env bash\n' > "$NH/.config/ai-notify/hooks/$f"; done; }
  doctor_default() { (cd "$D" && env -u HANDOFF_NOTIFY HOME="$NH" PATH="$FAKES:$PATH" "$DOCTOR" </dev/null 2>&1); }
  notify_home py telegram-notify.py; out="$(doctor_default)"; rc=$?
  [[ "$rc" == 0 ]] && grep -qxF "ok notify notifier $NH/.config/ai-notify/hooks/telegram-notify.py" <<<"$out"; check "with only telegram-notify.py installed, an ok notify line names it" || { printf '       %s\n' "$out"; }
  notify_home sh telegram-notify.sh; out="$(doctor_default)"; rc=$?
  line="$(grep '^warn notify ' <<<"$out")"
  [[ "$rc" == 0 ]] && grep -qF "$NH/.config/ai-notify/hooks/telegram-notify.sh" <<<"$line" && grep -q 'does not support handoff events' <<<"$line" \
    && grep -q 'progress notices are skipped' <<<"$line" && grep -q '/notify-setup' <<<"$line"
  check "with only a telegram-notify.sh without handoff events, a warn notify line asks to update the notifier and doctor passes" || { printf '       %s\n' "$out"; }
  DH="$tmp/doc-nohook"; mkdir -p "$DH"
  out="$(HOME="$DH" pf "$D" "$DR" implement)"; rc=$?
  [[ "$rc" != 0 ]] && grep -q '^fail harness .*claude.*settings.json' <<<"$out"; check "a Claude Code Stop hook that is not registered is a failed harness check" || { printf '       %s\n' "$out"; }
  out="$(pf "$D" "$tmp/doc-none.yaml" implement)"; rc=$?
  [[ "$rc" != 0 ]] && grep -q '^fail base .*doc-none.yaml' <<<"$out" && ! grep -q '^\(ok\|fail\) \(host\|harness\|role\)' <<<"$out"; check "a missing template file fails the base check and nothing else is checked" || { printf '       %s\n' "$out"; }
  awk '/^review:/{print; print "  host: tmux"; next} {print}' "$DR" > "$tmp/doc-tmux.yaml"
  out="$(pf "$D" "$tmp/doc-tmux.yaml" implement review finish)"; rc=$?
  [[ "$rc" != 0 ]] && grep -q "^fail role review.*xirp, herdr, herdr-app" <<<"$out"; check "an unknown host fails the role check" || { printf '       %s\n' "$out"; }

  # handoff-doctor
  out="$(doctor_in "$D" 2>&1)"; rc=$?
  [[ "$rc" == 0 ]] && grep -q '^ok role implement' <<<"$out" && grep -q '^ok role review' <<<"$out" && grep -q '^ok role finish' <<<"$out"; check "handoff-doctor passes all three roles from the example roles.yaml" || { printf '       %s\n' "$out"; }
  cp "$DR" "$tmp/doctor-example.yaml"
  for field in delivery prompt; do
    case "$field" in
      delivery) lset "$DR" finish.delivery pr; expected=finish.delivery ;;
      prompt) lset "$DR" finish.prompt "$(kv_get "$DR" finish.prompt) {delivery}"; expected='{delivery}' ;;
    esac
    out="$(doctor_in "$D" 2>&1)"; rc=$?
    [[ "$rc" != 0 ]] && grep '^fail role finish:' <<<"$out" | grep -qF "$expected"; check "doctor fails the finish role with a legacy $field" || printf '       %s\n' "$out"
    cp "$tmp/doctor-example.yaml" "$DR"
  done
  out="$(PF_PATH="$(path_without codex)" doctor_in "$D" 2>&1)"; rc=$?
  [[ "$rc" != 0 ]] && grep -q '^fail harness .*review.*codex' <<<"$out"; check "handoff-doctor exits non-zero on a failed check" || { printf '       %s\n' "$out"; }
  start_in "$D" add-export >/dev/null 2>&1; DA="$D-add-export"; commit_in "$DA" impl; hw "$DA" --role implement --status done --head HEAD
  dl="$DA/.agent-handoff/add-export"; awk '/^review_template:/{print; print "  model: \"gpt-6.1-terra\""; next} {print}' "$dl/loop.yaml" > "$tmp/dl.tmp" && cat "$tmp/dl.tmp" > "$dl/loop.yaml"
  snap="$(cd "$dl" && ls -la && cat ./*)"; ncalls="$(wc -l < "$FAKE_XIRP_DIR/calls")"
  out="$(doctor_in "$DA" add-export 2>&1)"; rc=$?
  [[ "$rc" == 0 ]] && grep -q '^ok role review_template\|^ok role review: .*gpt-6.1-terra' <<<"$out"; check "handoff-doctor <change> checks the roles recorded in that loop's loop.yaml" || { printf '       %s\n' "$out"; }
  [[ "$(cd "$dl" && ls -la && cat ./*)" == "$snap" ]] && ! tail -n +"$((ncalls + 1))" "$FAKE_XIRP_DIR/calls" | grep -q 'api send\|session message\|session delete'; check "handoff-doctor changes no loop file or record and sends nothing to a session"
  # start, role and finish refuse on a failed check and print warnings without stopping
  DS="$tmp/doc-start"; new_project "$DS"; use_project "$DS"; fresh_state d2
  out="$(PF_PATH="$(path_without codex)" start_in "$DS" add-export 2>&1)"; rc=$?
  [[ "$rc" != 0 && "$(created)" == 0 && ! -e "$DS-add-export" ]] && grep -q 'handoff-start: fail harness .*review.*codex' <<<"$out"; check "handoff-start with a missing reviewer tool prints the failed check and opens nothing" || { printf '       %s\n' "$out"; }
  out="$(start_in "$DS" add-export 2>&1)"; rc=$?
  [[ "$rc" == 0 && "$(created)" == 1 ]] && grep -q 'handoff-start: warn notify' <<<"$out" && ! grep -q 'handoff-start: ok ' <<<"$out"; check "handoff-start prints warnings and still opens the implementer" || { printf '       %s\n' "$out"; }
  dsl="$DS-add-export/.agent-handoff/add-export/loop.yaml"; before="$(cat "$dsl")"
  out="$(cd "$DS" && HOME="$(thome)" PATH="$(path_without claude)" "$ROOT/scripts/handoff/handoff-role" add-export review claude:sonnet:high 2>&1)"; rc=$?
  [[ "$rc" != 0 && "$(cat "$dsl")" == "$before" ]] && grep -q 'handoff-role: fail harness .*review.*claude' <<<"$out"; check "handoff-role refuses a role whose tool is missing and keeps loop.yaml" || { printf '       %s\n' "$out"; }
  DF="$tmp/doc-finish"; new_loop "$DF"; use_project "$DF"; fresh_state d3; rpt "$DF"
  hw "$DF" --role implement --status done --head HEAD; hw "$DF" --role review --status done --verdict pass --head HEAD --report r.md
  out="$(PF_PATH="$(path_without codex)" finish_in "$DF" add-export 2>&1)"; rc=$?
  [[ "$rc" != 0 && "$(created)" == 0 ]] && grep -q 'handoff-finish: fail harness .*finish.*codex' <<<"$out"; check "handoff-finish with a missing finish tool prints the failed check and opens nothing" || { printf '       %s\n' "$out"; }
  out="$(doctor_in "$D" no-such-change 2>&1)"; rc=$?
  [[ "$rc" != 0 ]] && grep -q 'no-such-change' <<<"$out"; check "handoff-doctor refuses an unknown change"

  # Python 3.9 or later as python3 (agent-handoff-doctor)
  pyver="$(python3 -I -B -c 'import platform; print(platform.python_version())')"
  use_project "$D"; out="$(doctor_in "$D" 2>&1)"; rc=$?
  [[ "$rc" == 0 && "$(grep -c '^ok base python3 ' <<<"$out")" == 1 ]] && grep -qxF "ok base python3 $pyver" <<<"$out"; check "with Python 3.9 or later, an ok base line shows the Python version" || { printf '       %s\n' "$out"; }
  # Python 不可用時各入口的結果 (design D2): one row per ported entry point, one case per way python3 is unusable;
  # every case also checks the fake python3 was only asked for its version.
  py_label() { case "$1" in missing) echo "no python3" ;; exit-nonzero) echo "a python3 that exits non-zero" ;; no-version) echo "a python3 that prints no version" ;; 3.8) echo "Python 3.8" ;; esac; }
  # py_row <entry> <exit-code> <expect-fn> <command...>: <expect-fn> <condition> <output> checks the output.
  py_row() {
    local entry="$1" want="$2" expect="$3" c name out rc; shift 3
    for c in missing exit-nonzero no-version 3.8; do
      name="$entry with $(py_label "$c") exits $want without starting the runtime"
      py_unusable "$c"; out="$(PF_PATH="$PY_PATH" "$@" 2>&1)"; rc=$?
      [[ "$rc" == "$want" ]] && "$expect" "$c" "$out" && py_only_probed "$c"
      check "$name" || printf '       %s\n' "exit $rc" "$out" "$(cat "$FAKE_PY_DIR/calls" 2>/dev/null)"
    done
  }
  # A fail base line names Python 3.9 or later; for Python 3.8 it also shows the version found.
  fail_base_python() { grep -q '^fail base .*Python 3\.9 or later' <<<"$2" && { [[ "$1" != 3.8 ]] || grep '^fail base ' <<<"$2" | grep -qF 3.8.18; }; }
  py_row "handoff-doctor prints a fail base line naming Python 3.9 or later and" 1 fail_base_python doctor_in "$D"
  # handoff-pi-trust on a handoff worktree it trusts when Python is usable
  PT="$tmp/py-trust"; new_repo "$PT"; git -C "$PT" worktree add -q --detach "$PT-wt"; mkdir -p "$PT-wt/.agent-handoff/add-export"
  printf 'change: add-export\nimplementer:\n  worktree: %s\n' "$PT-wt" > "$PT-wt/.agent-handoff/add-export/loop.yaml"
  PTH="$tmp/py-trust-home"; mkdir -p "$PTH/.pi/agent"; printf '{"%s": true}\n' "$PT" > "$PTH/.pi/agent/trust.json"
  pi_trust_in() { (HOME="$PTH" PATH="${PF_PATH:-$PATH}" bash "$ROOT/scripts/handoff/handoff-pi-trust" "$PT-wt" </dev/null); }
  pi_trust_in >/dev/null 2>&1; check "handoff-pi-trust trusts the handoff worktree when Python is usable"
  py_row "handoff-pi-trust on a handoff worktree it would trust" 1 : pi_trust_in
  # handoff-cleanup gives the explanation on stderr (its stdout is dropped here) and touches nothing.
  cleanup_in() { (cd "$D" && PATH="${PF_PATH:-$PATH}" bash "$ROOT/scripts/handoff/handoff-cleanup" add-export --yes </dev/null 2>&1 >/dev/null); }
  cleanup_python() { grep -q '^handoff-cleanup: Python 3\.9 or later is required' <<<"$2" && { [[ "$1" != 3.8 ]] || grep -qF 3.8.18 <<<"$2"; }; }
  py_row "handoff-cleanup prints on stderr that it needs Python 3.9 or later and" 1 cleanup_python cleanup_in
  # handoff-finish refuses as it refuses a failed check: the fail base line on stderr, after its name; nothing opens.
  finish_python() { grep -q '^handoff-finish: fail base .*Python 3\.9 or later' <<<"$2" && { [[ "$1" != 3.8 ]] || grep -qF 3.8.18 <<<"$2"; } && [[ "$(created)" == 0 ]]; }
  fresh_state d4; py_row "handoff-finish prints the fail base line naming Python 3.9 or later and" 1 finish_python finish_in "$DF" add-export
  # handoff-start (Start without a usable Python): the same refusal; no session, no worktree, no loop.yaml.
  PS="$tmp/py-start"; new_project "$PS"; use_project "$PS"
  start_python() {
    grep -q '^handoff-start: fail base .*Python 3\.9 or later' <<<"$2" && { [[ "$1" != 3.8 ]] || grep -qF 3.8.18 <<<"$2"; } \
      && [[ "$(created)" == 0 && ! -e "$PS-add-export" && -z "$(find "$PS" -name loop.yaml)" ]]
  }
  fresh_state d5; py_row "handoff-start prints the fail base line naming Python 3.9 or later and" 1 start_python start_in "$PS" add-export
  # handoff-role: the same refusal; the loop's loop.yaml is unchanged.
  dsl_before="$(cat "$dsl")"
  role_python() { grep -q '^handoff-role: fail base .*Python 3\.9 or later' <<<"$2" && { [[ "$1" != 3.8 ]] || grep -qF 3.8.18 <<<"$2"; } && [[ "$(cat "$dsl")" == "$dsl_before" ]]; }
  py_row "handoff-role prints the fail base line naming Python 3.9 or later and" 1 role_python role_in "$DS" add-export review claude:sonnet:high
  # handoff-route in its two synchronous modes (hook mode runs the same code in the background): exit 0, and the
  # waiting record is neither routed nor marked, as if the hook were not installed.
  RP="$tmp/py-route"; new_loop "$RP"; use_project "$RP"; hw "$RP" --role implement --status done --head HEAD
  route_fg_in() { (cd "$RP" && PATH="${PF_PATH:-$FAKES:$PATH}" HANDOFF_NOTIFY="$FAKES/notify.sh" HANDOFF_CREATE_WAIT=2 "$ROUTE" --foreground </dev/null); }
  route_wait_in() { (cd "$RP" && PATH="${PF_PATH:-$FAKES:$PATH}" HANDOFF_NOTIFY="$FAKES/notify.sh" HANDOFF_CREATE_WAIT=2 HANDOFF_ROUTE_WAIT=1 "$ROUTE" </dev/null); }
  route_unwritten() {
    local f; for f in .routed .notified routing.log; do [[ ! -e "$RP/.agent-handoff/add-export/$f" ]] || return 1; done
    [[ "$(created)" == 0 && -z "$(notes)" ]]
  }
  fresh_state d6
  py_row "handoff-route --foreground writes nothing and" 0 route_unwritten route_fg_in
  py_row "handoff-route with HANDOFF_ROUTE_WAIT=1 writes nothing and" 0 route_unwritten route_wait_in
  for mode in fg wait; do
    export FAKE_PY_DIR="$tmp/fakepy-route-$mode"; rm -rf "$FAKE_PY_DIR"; mkdir -p "$FAKE_PY_DIR"
    printf '3.11.5\n' > "$FAKE_PY_DIR/version"; printf '1\n' > "$FAKE_PY_DIR/run-rc"
    out="$(PF_PATH="$PYSHIM:$(nopy_path)" "route_${mode}_in" 2>&1)"; rc=$?
    [[ "$rc" == 0 && "$(grep -c '^probe ' "$FAKE_PY_DIR/calls")" == 1 && "$(grep -c '^run .* route' "$FAKE_PY_DIR/calls")" == 1 ]] && route_unwritten
    check "handoff-route ($mode) exits 0 and writes nothing when Python answers its version but the runtime fails" || printf '       %s\n' "exit $rc" "$out" "$(cat "$FAKE_PY_DIR/calls" 2>/dev/null)"
  done
  route_wait_in >/dev/null 2>&1; rc=$?
  [[ "$rc" == 0 && "$(created)" == 1 ]] && routed "$RP" 01-implement.yaml; check "handoff-route routes the same waiting record when Python is usable"

  AG="$tmp/doc-agy"; new_project "$AG"; use_project "$AG"; fresh_state doc-agy
  AR="$AG/.agent-handoff/roles.yaml"
  lset "$AR" implement.harness agy
  lset "$AR" implement.model gemini-4-neon-high
  out="$(doctor_in "$AG" 2>&1)"; rc=$?
  [[ "$rc" != 0 ]] && grep -q '^fail role implement:.*xirp.*herdr.*herdr-app' <<<"$out"
  check "doctor refuses default Xirp for an Antigravity role" || printf '       %s\n' "$out"
  out="$(start_in "$AG" add-export 2>&1)"; rc=$?
  [[ "$rc" != 0 && "$(created)" == 0 && ! -e "$AG-add-export" ]] && grep -q 'xirp.*herdr.*herdr-app' <<<"$out"
  check "start refuses Antigravity on Xirp before opening anything" || printf '       %s\n' "$out"
  lset "$AR" implement.host herdr
  out="$(doctor_in "$AG" 2>&1)"; rc=$?
  [[ "$rc" != 0 ]] && grep -q '^fail harness implement:.*hooks.json.*scripts/handoff/install.sh' <<<"$out"
  check "doctor reports how to install the missing Antigravity Stop hook" || printf '       %s\n' "$out"
  mkdir -p "$(thome)/.gemini/config"
  printf '%s\n' '{"my-handoff":{"Stop":[{"command":"bash handoff-route"}]}}' > "$(thome)/.gemini/config/hooks.json"
  out="$(doctor_in "$AG" 2>&1)"; rc=$?
  [[ "$rc" == 0 ]] && grep -q '^ok harness implement: agy 1.5.22' <<<"$out" &&
    grep -q '^ok harness implement: Antigravity Stop hook registered' <<<"$out" &&
    grep -q '^ok harness implement: herdr antigravity-cli integration installed' <<<"$out"
  check "doctor sees the Antigravity version, renamed hook group and herdr integration" || printf '       %s\n' "$out"

finish_section doctor
