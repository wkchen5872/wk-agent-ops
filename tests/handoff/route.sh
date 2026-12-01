#!/usr/bin/env bash
# Handoff test section "route". Run: bash tests/test_agent_handoff.sh route
# shellcheck source=tests/handoff/lib.sh
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

# ---------------------------------------------------------------- routing hook
  printf 'routing hook\n'
  source "$KV"

  A="$tmp/route-a"; new_loop "$A"; use_project "$A"; fresh_state r1
  route_in "$A"
  [[ "$(created)" == 0 && -z "$(msgs)" && -z "$(notes)" ]]; check "no record: nothing is sent"

  B0="$tmp/route-noloop"; new_repo "$B0"; hw "$B0" --role implement --status done --head HEAD
  route_in "$B0"
  [[ "$(created)" == 0 && -z "$(msgs)" ]]; check "record without loop.yaml: nothing is sent"

  commit_in "$A" one; X="$(git -C "$A" rev-parse HEAD)"; hw "$A" --role implement --status done --head HEAD
  route_in "$A"
  loop="$A/.agent-handoff/add-export/loop.yaml"
  [[ "$(created)" == 1 ]] && jq -e --arg w "$A" '.worktreePath==$w and .customName=="codex - review - add-export" and .agent.agentName=="codex" and .agent.options.model=="gpt-6.1-sol" and .agent.options.reasoning_effort=="high"' "$FAKE_XIRP_DIR/create-1.json" >/dev/null \
    && [[ "$(kv_get "$loop" reviewer.session)" == "sess-1" && "$(kv_get "$loop" reviewer.worktree)" == "$A" ]]; check "first implement handoff opens the reviewer in the shared worktree and records it"
  jq -r .goal "$FAKE_XIRP_DIR/create-1.json" 2>/dev/null | grep -q "commit $X round 1"; check "reviewer prompt names the handed-over commit and round"
  g="$(jq -r .goal "$FAKE_XIRP_DIR/create-1.json" 2>/dev/null)"
  grep -qF '啟動時的工具是 Codex、範本 model 是 gpt-6.1-sol' <<<"$g" && grep -qF '以寫入當下所知的 model 為準' <<<"$g" && ! grep -q '{author}' <<<"$g" \
    && ! grep -qE 'handoff-author|SESSION-ID|## Author|author_file' <<<"$g"; check "reviewer prompt names its launch tool and template model, not handoff-author"
  [[ "$(sed -n 's/^\([a-z_]*\):.*/\1/p' "$A/.agent-handoff/add-export/01-implement.yaml" 2>/dev/null | tr '\n' ' ')" == 'change round role status head note at ' ]]; check "the implement record keeps its fields"
  grep -qE 'action=reviewer:opened:sess-1 session=[^ ]+ .*model=' "$A/.agent-handoff/add-export/routing.log" 2>/dev/null; check "the routing log keeps its action, session and model fields"
  grep -q 'action=reviewer:opened:sess-1 .*model=' "$A/.agent-handoff/add-export/routing.log" 2>/dev/null; check "routing log records the action and the session's model"
  grep -q 'action=reviewer:opened:sess-1 session=chirp-1 ' "$A/.agent-handoff/add-export/routing.log" 2>/dev/null; check "outside herdr the routing log names the Xirp session"
  route_in "$A"
  [[ "$(created)" == 1 ]]; check "the same record is routed only once"
  HE="$tmp/route-herdr-env"; new_loop "$HE"; use_project "$HE"; fresh_state r12; hw "$HE" --role implement --status done --head HEAD
  (export HERDR_ENV=1; T_SID=chirp-inherited route_in "$HE")
  [[ "$(created)" == 1 ]] && grep -q 'action=reviewer:opened' "$HE/.agent-handoff/add-export/routing.log" && ! grep -q 'chirp-inherited' "$HE/.agent-handoff/add-export/routing.log"; check "inside a herdr pane the routing log does not name an inherited Xirp session" || printf '       %s\n' "($(cat "$HE/.agent-handoff/add-export/routing.log" 2>/dev/null))"

  printf 'SECRET-FINDING detail\n' > "$A/report-r1.md"; mkdir -p "$A/.git/info"; printf '/report-*.md\n' >> "$A/.git/info/exclude"
  hw "$A" --role review --status done --verdict changes-required --head HEAD --report report-r1.md
  route_in "$A"
  msgs | grep -q $'^impl-1\t' && msgs | grep -q "$A/report-r1.md" && msgs | grep -q "$X" && ! msgs | grep -q SECRET-FINDING; check "changes-required asks the implementer with the absolute report path and no report content"

  commit_in "$A" two; Y="$(git -C "$A" rev-parse HEAD)"; hw "$A" --role implement --status done --head HEAD
  route_in "$A"
  [[ "$(created)" == 1 ]] && msgs | grep -q $'^sess-1\t.*'"$Y"; check "later implement handoffs message the same reviewer"
  ! grep -q 'host' "$loop" && msgs | grep -q $'^sess-1\t'; check "a loop.yaml without host fields is routed through Xirp"

  before="$(msgs | wc -l)"
  hw "$A" --role review --status blocked --verdict changes-required --head HEAD --report report-r1.md --note "reply timed out"
  route_in "$A"
  [[ "$(msgs | wc -l)" == "$before" ]] && notes | grep -q 'reply timed out'; check "a blocked review only notifies the user"
  notes | grep -q '^event=handoff action_required=unset ' && ! notes | grep -q 'action_required=true'; check "handoff notices use the handoff event without an environment override"

  A2="$tmp/route-limit"; new_loop "$A2" shared ask 2; use_project "$A2"; fresh_state r2
  printf 'r\n' > "$A2/r.md"; mkdir -p "$A2/.git/info"; printf '/r.md\n' >> "$A2/.git/info/exclude"
  hw "$A2" --role implement --status done --head HEAD; hw "$A2" --role review --status done --verdict changes-required --head HEAD --report r.md
  hw "$A2" --role implement --status done --head HEAD; hw "$A2" --role review --status done --verdict changes-required --head HEAD --report r.md
  route_in "$A2"
  [[ -z "$(msgs)" ]] && notes | grep -q '2 輪上限'; check "round limit stops automatic repair and notifies the user"

  A3="$tmp/route-pass"; new_loop "$A3" shared ask; use_project "$A3"; fresh_state r3
  printf 'r\n' > "$A3/r.md"; mkdir -p "$A3/.git/info"; printf '/r.md\n' >> "$A3/.git/info/exclude"
  hw "$A3" --role implement --status done --head HEAD; hw "$A3" --role review --status done --verdict pass --head HEAD --report r.md
  route_in "$A3"
  [[ "$(created)" == 0 ]] && notes | grep -q 'handoff-finish add-export'; check "pass with trigger ask only notifies the user"

  A4="$tmp/route-auto"; new_loop "$A4" shared auto; use_project "$A4"; fresh_state r4
  printf 'r\n' > "$A4/r.md"; mkdir -p "$A4/.git/info"; printf '/r.md\n' >> "$A4/.git/info/exclude"
  hw "$A4" --role implement --status done --head HEAD; hw "$A4" --role review --status done --verdict pass --head HEAD --report r.md
  route_in "$A4"
  [[ "$(created)" == 1 ]] && jq -e '.customName=="codex - finish - add-export" and .agent.options.model=="gpt-5.6-terra"' "$FAKE_XIRP_DIR/create-1.json" >/dev/null \
    && [[ "$(kv_get "$A4/.agent-handoff/add-export/loop.yaml" finish.session)" == "sess-1" ]]; check "pass with trigger auto opens the finish session"
  hw "$A4" --role finish --status done --head HEAD
  before="$(created)"; route_in "$A4"
  [[ "$(created)" == "$before" ]] && notes | grep -q '收尾結束'; check "a finish record only notifies the user"
  for state in clean dirty; do
    BF="$tmp/route-finish-blocked-$state"; new_loop "$BF"; use_project "$BF"; fresh_state "r11-$state"
    hw "$BF" --role finish --status blocked --head HEAD --note "step 5: doc-updater stopped"
    [[ "$state" == clean ]] || printf 'partial docs\n' > "$BF/partial-docs.md"
    route_in "$BF"
    jt '.kind=="attention" and (.detail|contains("step 5: doc-updater stopped"))
      and (.next|contains("尚未封存") and contains("handoff-finish add-export")
      and contains("已封存") and contains("handoff-cleanup add-export --abandon"))'; check "a blocked finish notice in a $state worktree gives the reason and both next steps" || notes
  done

  for field in delivery prompt delivery-with-missing-host; do
    L="$tmp/route-legacy-$field"; new_loop "$L" shared auto; use_project "$L"; fresh_state "r-legacy-$field"; rpt "$L"
    legacy_loop="$L/.agent-handoff/add-export/loop.yaml"
    lset "$legacy_loop" finish_template.worktree new
    case "$field" in
      delivery|delivery-with-missing-host) lset "$legacy_loop" finish.delivery local; expected=finish.delivery ;;
      prompt) lset "$legacy_loop" finish_template.prompt '$openspec-commit {change} {delivery}'; expected='{delivery}' ;;
    esac
    if [[ "$field" == delivery-with-missing-host ]]; then lset "$legacy_loop" finish_template.host herdr; fi
    hw "$L" --role implement --status done --head HEAD; hw "$L" --role review --status done --verdict pass --head HEAD --report r.md
    before="$(cat "$legacy_loop")"
    if [[ "$field" == delivery-with-missing-host ]]; then
      (cd "$L" && PATH="$(path_without herdr)" HANDOFF_NOTIFY="$FAKES/notify.sh" HANDOFF_ROUTE_WAIT=1 "$ROUTE" </dev/null)
    else
      route_in "$L"
    fi
    rc=$?
    [[ "$rc" == 0 && "$(created)" == 0 && -z "$(msgs)" && ! -d "$L-finish" && "$(cat "$legacy_loop")" == "$before" ]] \
      && grep -qF '02-review.yaml action=user:finish-refused' "$L/.agent-handoff/add-export/routing.log" \
      && jt --arg expected "$expected" '.kind=="attention" and (.detail|contains($expected))'; check "auto finish refuses a legacy $field and records the stop while the hook exits 0" || notes
  done

  LA="$tmp/route-legacy-implementer"; new_loop "$LA" new auto; use_project "$LA"; fresh_state r-legacy-implementer
  LB="$LA-review"; impl_loop="$LA/.agent-handoff/add-export/loop.yaml"; review_loop="$LB/.agent-handoff/add-export/loop.yaml"
  lset "$impl_loop" finish_template.worktree new
  hw "$LA" --role implement --status done --head HEAD; route_in "$LA"
  wrpt "$LB"; hw "$LB" --role review --status done --verdict pass --head HEAD --report r.md
  lset "$impl_loop" finish.delivery local
  impl_before="$(cat "$impl_loop")"; review_before="$(cat "$review_loop")"
  route_in "$LB"; rc=$?
  [[ "$rc" == 0 && "$(created)" == 1 && -z "$(msgs)" && ! -d "$LA-finish" \
    && "$(git -C "$LA" branch --show-current)" == feature/add-export \
    && "$(cat "$impl_loop")" == "$impl_before" && "$(cat "$review_loop")" == "$review_before" ]] \
    && ! kv_get "$review_loop" finish.delivery >/dev/null 2>&1 \
    && grep -qF '02-review.yaml action=user:finish-refused' "$LB/.agent-handoff/add-export/routing.log" \
    && jt --arg loop "$impl_loop" '.kind=="attention" and (.detail|contains($loop) and contains("finish.delivery"))'; check "auto finish from a separate review worktree refuses the legacy key in the implementer loop without changing either copy" || notes

  A5="$tmp/route-stale-auto"; new_loop "$A5" shared auto; use_project "$A5"; fresh_state r5
  printf 'r\n' > "$A5/r.md"; mkdir -p "$A5/.git/info"; printf '/r.md\n' >> "$A5/.git/info/exclude"
  hw "$A5" --role implement --status done --head HEAD; hw "$A5" --role review --status done --verdict pass --head HEAD --report r.md
  printf 'x\n' > "$A5/dirty.txt"; git -C "$A5" add dirty.txt
  route_in "$A5"
  [[ "$(created)" == 0 ]] && notes | grep -q 'add-export'; check "auto finish refuses an unclean pass"

  A6="$tmp/route-unclean"; new_loop "$A6"; use_project "$A6"; fresh_state r6
  hw "$A6" --role implement --status done --head HEAD; printf 'wip\n' > "$A6/wip.txt"
  route_in "$A6"
  [[ "$(created)" == 0 ]] && notes | grep -q '未提交'; check "uncommitted changes stop the handoff"

  A7="$tmp/route-head"; new_loop "$A7"; use_project "$A7"; fresh_state r7
  hw "$A7" --role implement --status done --head HEAD; commit_in "$A7" moved
  route_in "$A7"
  [[ "$(created)" == 0 ]] && notes | grep -q 'HEAD'; check "a moved HEAD stops the handoff"

  A8="$tmp/route-noxirp"; new_loop "$A8"; fresh_state r8; hw "$A8" --role implement --status done --head HEAD
  (cd "$A8" && PATH="/usr/bin:/bin" HANDOFF_NOTIFY="$FAKES/notify.sh" "$ROUTE" --foreground </dev/null); rc=$?
  [[ "$rc" == 0 && "$(created)" == 0 && -z "$(notes)" && ! -e "$A8/.agent-handoff/add-export/.routed" ]]; check "without xirp the hook does nothing and exits 0"

  # Separate review worktree: two rounds A -> B -> A -> B.
  WA="$tmp/route-sep"; new_loop "$WA" new ask; use_project "$WA"; fresh_state r9
  WB="${WA}-review"
  commit_in "$WA" first; X="$(git -C "$WA" rev-parse HEAD)"; hw "$WA" --role implement --status done --head HEAD
  route_in "$WA"
  lb="$WB/.agent-handoff/add-export/loop.yaml"
  [[ -d "$WB" && "$(git -C "$WB" rev-parse HEAD)" == "$X" && -f "$lb" ]] \
    && [[ "$(kv_get "$lb" reviewer.worktree)" == "$WB" && "$(kv_get "$loop" reviewer.worktree 2>/dev/null)" != "x" ]] \
    && [[ "$(kv_get "$WA/.agent-handoff/add-export/loop.yaml" reviewer.worktree)" == "$WB" ]] \
    && jq -e --arg w "$WB" '.worktreePath==$w' "$FAKE_XIRP_DIR/create-1.json" >/dev/null \
    && [[ "$(kv_get "$lb" reviewer.session)" == "sess-1" && "$(kv_get "$WA/.agent-handoff/add-export/loop.yaml" reviewer.session)" == "sess-1" ]]; check "new review worktree is created at the head and both loop copies list it"
  mkdir -p "$WB/reviews"; printf 'finding\n' > "$WB/reviews/r1.md"; mkdir -p "$(git -C "$WB" rev-parse --path-format=absolute --git-common-dir)/info"; printf '/reviews/\n' >> "$(git -C "$WB" rev-parse --path-format=absolute --git-common-dir)/info/exclude"
  hw "$WB" --role review --status done --verdict changes-required --head HEAD --report reviews/r1.md
  route_in "$WB"
  [[ -f "$WB/.agent-handoff/add-export/02-review.yaml" ]] && msgs | grep -q $'^impl-1\t.*'"$WB/reviews/r1.md"; check "review in B is numbered 02 and the implementer gets B's absolute report path"
  commit_in "$WA" second; Y="$(git -C "$WA" rev-parse HEAD)"; hw "$WA" --role implement --status done --head HEAD
  route_in "$WA"
  [[ -f "$WA/.agent-handoff/add-export/03-implement.yaml" && "$(git -C "$WB" rev-parse HEAD)" == "$Y" ]] && msgs | grep -q $'^sess-1\t.*'"$Y"; check "round 2 moves B to the new head before messaging the reviewer"
  hw "$WB" --role review --status done --verdict pass --head HEAD --report reviews/r1.md
  route_in "$WB"
  [[ -f "$WB/.agent-handoff/add-export/04-review.yaml" ]] && notes | grep -q 'handoff-finish add-export'; check "pass in B is numbered 04 and notifies the user"
  commit_in "$WA" third; hw "$WA" --role implement --status done --head HEAD
  printf 'leftover\n' > "$WB/leftover.txt"; before="$(msgs | wc -l)"
  route_in "$WA"
  [[ "$(git -C "$WB" rev-parse HEAD)" == "$Y" && "$(msgs | wc -l)" == "$before" ]] && notes | grep -q '審查 worktree'; check "an unclean review worktree is not moved and the reviewer is not messaged"

  AH="$tmp/route-bg"; new_loop "$AH"; use_project "$AH"; fresh_state r10; hw "$AH" --role implement --status done --head HEAD
  start=$SECONDS
  (cd "$AH" && printf '{"hook_event_name":"Stop"}' | PATH="$FAKES:$PATH" HANDOFF_NOTIFY="$FAKES/notify.sh" HANDOFF_CREATE_WAIT=2 "$ROUTE"); rc=$?
  quick=$(( SECONDS - start ))
  for _ in 1 2 3 4 5 6 7 8 9 10; do [[ -s "$AH/.agent-handoff/add-export/.routed" ]] && break; sleep 0.5; done
  [[ "$rc" == 0 && "$quick" -le 1 && "$(created)" == 1 ]]; check "hook mode returns at once and routes in the background"

  # Reviewer messages carry the report directory and the previous report; a replaced reviewer gets them from the template.
  RR="$tmp/route-reports"; new_loop "$RR"; use_project "$RR"; fresh_state r13; RD="$RR/.agent-handoff/add-export/reviews"
  commit_in "$RR" one; hw "$RR" --role implement --status done --head HEAD; route_in "$RR"
  g1="$(jq -r .goal "$FAKE_XIRP_DIR/create-1.json" 2>/dev/null)"
  mkdir -p "$RD"; printf 'R1-FINDING\n' > "$RD/r1.md"
  hw "$RR" --role review --status done --verdict changes-required --head HEAD --report .agent-handoff/add-export/reviews/r1.md; route_in "$RR"
  commit_in "$RR" two; Y="$(git -C "$RR" rev-parse HEAD)"; hw "$RR" --role implement --status done --head HEAD; route_in "$RR"
  m2="$(msgs | grep $'^sess-1\t' | tail -1)"
  grep -qF '.agent-handoff/add-export/reviews/' <<<"$g1" && grep -qF "第 2 輪" <<<"$m2" && grep -qF "$Y" <<<"$m2" && grep -qF "$RD/" <<<"$m2" \
    && grep -qF "$RD/r1.md" <<<"$m2" && grep -qF '.agents/skills/agent-handoff/scripts/handoff-write' <<<"$m2" && grep -qF '交接迴圈' <<<"$m2"; check "round 2 to the open reviewer names the report directory of round 1, the writer and the round 1 report's absolute path" || printf '       %s\n' "$m2"
  ! grep -q 'R1-FINDING' <<<"$m2" && ! grep -q 'PR' <<<"$m2"; check "the reviewer message copies no report content and does not mention a PR"
  grep -qF 'change-impl-review' <<<"$m2" && ! grep -qE '(^|[^-])change-review' <<<"$m2"; check "the reviewer message names change-impl-review"
  printf 'r2\n' > "$RD/r2.md"
  hw "$RR" --role review --status done --verdict changes-required --head HEAD --report .agent-handoff/add-export/reviews/r2.md; route_in "$RR"
  commit_in "$RR" three; Z="$(git -C "$RR" rev-parse HEAD)"; hw "$RR" --role implement --status done --head HEAD; route_in "$RR"
  out="$(role_in "$RR" add-export review claude:opus:high --worktree new --replace 2>&1)"; rc=$?
  g3="$(jq -r .goal "$FAKE_XIRP_DIR/create-2.json" 2>/dev/null)"
  [[ "$rc" == 0 ]] && jq -e --arg w "$RR-review" '.worktreePath==$w and .agent.agentName=="claude"' "$FAKE_XIRP_DIR/create-2.json" >/dev/null 2>&1 \
    && grep -qF "commit $Z round 3" <<<"$g3" && grep -qF "previous $RD/r2.md" <<<"$g3" && [[ -r "$RD/r2.md" ]] && ! grep -q 'PR' <<<"$g3"; check "a reviewer replaced with another tool opens from the template with round 3, its commit and the round 2 report in another worktree" || { printf '       %s\n' "$out" "$g3"; }
  RM="$tmp/route-report-gone"; new_loop "$RM"; use_project "$RM"; fresh_state r14; RMD="$RM/.agent-handoff/add-export/reviews"
  commit_in "$RM" one; hw "$RM" --role implement --status done --head HEAD; route_in "$RM"
  mkdir -p "$RMD"; printf 'r1\n' > "$RMD/r1.md"
  hw "$RM" --role review --status done --verdict changes-required --head HEAD --report .agent-handoff/add-export/reviews/r1.md; route_in "$RM"
  commit_in "$RM" two; hw "$RM" --role implement --status done --head HEAD; route_in "$RM"; rm -f "$RMD/r1.md"
  out="$(role_in "$RM" add-export review claude:opus:high --replace 2>&1)"; rc=$?
  g="$(jq -r .goal "$FAKE_XIRP_DIR/create-2.json" 2>/dev/null)"
  [[ "$rc" == 0 ]] && grep -qF 'round 2' <<<"$g" && grep -qF "$RMD/r1.md" <<<"$g" && grep -qF '無法取得' <<<"$g"; check "when the previous report no longer exists the prompt says it is unavailable" || { printf '       %s\n' "$out" "$g"; }

  # codex-split-change-review-r01/F-03: a report path is passed verbatim, and an unreadable report is named as such.
  RL="$tmp/route-literal"; new_loop "$RL"; use_project "$RL"; fresh_state r15; RLD="$RL/.agent-handoff/add-export/reviews"
  commit_in "$RL" one; hw "$RL" --role implement --status done --head HEAD; route_in "$RL"
  mkdir -p "$RLD"; printf 'r1\n' > "$RLD/round {delivery} {handoff_write}.md"
  hw "$RL" --role review --status done --verdict changes-required --head HEAD --report '.agent-handoff/add-export/reviews/round {delivery} {handoff_write}.md'; route_in "$RL"
  commit_in "$RL" two; hw "$RL" --role implement --status done --head HEAD; route_in "$RL"
  ml="$(msgs | grep $'^sess-1\t' | tail -1)"
  grep -qF "$RLD/round {delivery} {handoff_write}.md" <<<"$ml"; check "the open reviewer gets a report path with literal placeholders verbatim" || printf '       %s\n' "$ml"
  out="$(role_in "$RL" add-export review claude:opus:high --worktree new --replace 2>&1)"
  gl="$(jq -r .goal "$FAKE_XIRP_DIR/create-2.json" 2>/dev/null)"
  grep -qF "previous $RLD/round {delivery} {handoff_write}.md " <<<"$gl"; check "a replaced reviewer gets the same path verbatim from the template" || printf '       %s\n' "$out" "$gl"
  RU="$tmp/route-unreadable"; new_loop "$RU"; use_project "$RU"; fresh_state r16; RUD="$RU/.agent-handoff/add-export/reviews"
  commit_in "$RU" one; hw "$RU" --role implement --status done --head HEAD; route_in "$RU"
  mkdir -p "$RUD"; printf 'r1\n' > "$RUD/r1.md"
  hw "$RU" --role review --status done --verdict changes-required --head HEAD --report .agent-handoff/add-export/reviews/r1.md; route_in "$RU"
  chmod 000 "$RUD/r1.md"; commit_in "$RU" two; hw "$RU" --role implement --status done --head HEAD; route_in "$RU"
  mu="$(msgs | grep $'^sess-1\t' | tail -1)"
  grep -qF '無法讀取' <<<"$mu" && grep -qF '首輪' <<<"$mu"; check "an unreadable previous report is named unreadable and the round is reviewed as a first round" || printf '       %s\n' "$mu"
  out="$(role_in "$RU" add-export review claude:opus:high --replace 2>&1)"; chmod 644 "$RUD/r1.md"
  gu="$(jq -r .goal "$FAKE_XIRP_DIR/create-2.json" 2>/dev/null)"
  grep -qF '無法讀取' <<<"$gu"; check "a replaced reviewer is told the previous report is unreadable" || printf '       %s\n' "$out" "$gu"

  [[ ! -e "$tmp/state-r1/gh-called" && ! -e "$tmp/state-r9/gh-called" ]] && ! compgen -G "$tmp/state-*/gh-called" >/dev/null; check "routing never calls gh"

finish_section route
