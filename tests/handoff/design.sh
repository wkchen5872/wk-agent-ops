#!/usr/bin/env bash
# Handoff test section "design": the design review loop (handoff-start --design). Run: bash tests/test_agent_handoff.sh design
# shellcheck source=tests/handoff/lib.sh
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

  printf 'design review loop\n'
  source "$KV"
  froute() { (cd "$1" && PATH="$FAKES:$PATH" HANDOFF_NOTIFY="$FAKES/notify.py" HANDOFF_CREATE_WAIT=2 "$ROUTE" --foreground </dev/null); }
  # nothing_written <dir>: no loop files and no session opened
  nothing_written() { [[ -z "$(ls -A "$1/.agent-handoff/add-export" 2>/dev/null)" && -z "$(happ_do space.new)$(happ_do tab.new)" ]]; }
  DL() { printf '%s' "$1/.agent-handoff/add-export/loop.yaml"; }

  # 2.2 one command starts the review
  D="$tmp/design"; design_project "$D"; fresh_state d1; author_term tA claude "$D"
  out="$(dstart "$D" 2>&1)"; rc=$?; L="$(DL "$D")"
  [[ "$rc" == 0 && "$(kv_get "$L" phase)" == design && "$(kv_get "$L" implementer.session)" == tA && "$(kv_get "$L" implementer.adopted)" == true \
    && "$(kv_get "$L" implementer.worktree)" == "$D" && "$(kv_get "$L" implement_template.host)" == herdr-app && "$(kv_get "$L" implement_template.harness)" == claude \
    && "$(kv_get "$L" reviewer.worktree)" == "$D" && "$(kv_get "$L" review_template.harness)" == codex && "$(kv_get "$L" review_template.host)" == herdr-app ]] \
    && kv_get "$L" review_template.prompt | grep -q 'change-design-review' && ! grep -q '^finish' "$L" && [[ ! -e "$D-add-export" ]]
  check "design start records phase design, the adopted Claude author in its checkout, the design review template and no finish" || { printf '       %s\n' "$out"; cat "$L"; }
  c="$(happ_do space.new)"; head="$(git -C "$D" rev-parse HEAD)"
  [[ "$(kv_get "$D/.agent-handoff/add-export/01-implement.yaml" head)" == "$head" && "$(kv_get "$D/.agent-handoff/add-export/01-implement.yaml" round)" == 1 \
    && "$(happ_opt "$c" folder)" == "$D" && "$(kv_get "$L" reviewer.session)" == t1 ]] && happ_opt "$c" task | grep -q "change-design-review add-export.*$head.*reviews/" \
    && routed "$D" 01-implement.yaml && [[ -z "$(happ_do tab.new)" ]]
  check "01-implement.yaml names HEAD and one reviewer opens in the author's checkout with a design review prompt" || { printf '       %s\n' "$out" "$c"; }

  # 2.2 refusals change nothing
  refuse() {  # refuse <name> <dir> <grep pattern> <dstart args...>
    local name="$1" d="$2" pat="$3"; shift 3; out="$(dstart "$d" "$@" 2>&1)"; rc=$?
    [[ "$rc" != 0 ]] && nothing_written "$d" && grep -q -- "$pat" <<<"$out"; check "$name" || { printf '       %s\n' "$out"; }
  }
  R="$tmp/design-refuse"; design_project "$R"; fresh_state d2; author_term tA claude "$R"
  AUTHOR="" refuse "design start outside every host refuses" "$R" "author's own session"
  author_term tA pi "$R"; refuse "design start refuses a Pi author and names it" "$R" "agent pi"; author_term tA claude "$R"
  git -C "$R" switch -q main; refuse "design start on main names feature/add-export" "$R" "feature/add-export"; git -C "$R" switch -q feature/add-export
  printf 'x\n' > "$R/openspec/changes/add-export/design.md"; refuse "design start with uncommitted artifacts asks to commit them" "$R" "commit"
  rm "$R/openspec/changes/add-export/design.md"
  refuse "--design --worktree here is refused by name" "$R" "--worktree" --worktree here
  refuse "--design --impl is refused by name" "$R" "--impl" --impl claude:opus:high
  refuse "--design --finish is refused by name" "$R" "--finish" --finish auto
  cp "$R/.agent-handoff/roles.yaml" "$tmp/roles.bak"
  sed -i.x '/^design_review:/,/^$/d' "$R/.agent-handoff/roles.yaml"; refuse "design start without design_review names the section and the example" "$R" "design_review.*roles.example.yaml"
  cp "$tmp/roles.bak" "$R/.agent-handoff/roles.yaml"; sed -i.x '/^design_review:/,/^$/s/worktree: shared/worktree: new/' "$R/.agent-handoff/roles.yaml"
  refuse "a design_review with worktree: new is refused" "$R" "shared"
  cp "$tmp/roles.bak" "$R/.agent-handoff/roles.yaml"; rm -f "$tmp/roles.bak" "$R/.agent-handoff/roles.yaml.x"
  N="$tmp/design-nochange"; new_repo "$N"; git -C "$N" switch -q -c feature/add-export; mkdir -p "$N/.agent-handoff"; cp "$R/.agent-handoff/roles.yaml" "$N/.agent-handoff/"
  author_term tA claude "$N"; refuse "design start without the change at HEAD refuses" "$N" "openspec/changes/add-export"

  # 2.2 a start that stops part way
  P="$tmp/design-partial"; design_project "$P"; fresh_state d3; author_term tA claude "$P"; W="$P/.agents/skills/agent-handoff/scripts/handoff-write"
  printf '#!/usr/bin/env bash\necho broken >&2; exit 1\n' > "$W"; git -C "$P" commit -qam broken
  out="$(dstart "$P" 2>&1)"; rc=$?
  [[ "$rc" != 0 ]] && nothing_written "$P"; check "a failed handoff-write leaves no loop file and opens nothing" || { printf '       %s\n' "$out"; ls -A "$P/.agent-handoff/add-export"; }
  cp "$WRITE" "$W"; git -C "$P" commit -qam fixed; out="$(dstart "$P" 2>&1)"; rc=$?
  [[ "$rc" == 0 && "$(kv_get "$P/.agent-handoff/add-export/01-implement.yaml" round)" == 1 && ! -e "$P/.agent-handoff/add-export/02-implement.yaml" ]]
  check "after the fix design start runs again from round 1" || { printf '       %s\n' "$out"; }
  Q="$tmp/design-open"; design_project "$Q"; fresh_state d4; author_term tA claude "$Q"; touch "$(HA)/open-fail"
  out="$(dstart "$Q" 2>&1)"; rc=$?
  [[ -f "$Q/.agent-handoff/add-export/01-implement.yaml" && -f "$(DL "$Q")" ]] && ! routed "$Q" 01-implement.yaml && [[ "$(ncount)" == 1 ]] && kinds | grep -q attention
  check "a reviewer that cannot open keeps the loop and 01-implement.yaml unprocessed with one attention notice" || { printf '       %s\n' "$out"; notes; }
  out="$(dstart "$Q" 2>&1)"; rc=$?
  [[ "$rc" != 0 && ! -e "$Q/.agent-handoff/add-export/02-implement.yaml" ]] && grep -q 'handoff-route --foreground' <<<"$out" && grep -q 'handoff-cleanup add-export --abandon' <<<"$out"
  check "design start run again refuses, writes no record, and names the retry and --abandon" || { printf '       %s\n' "$out"; }
  rm -f "$(HA)/open-fail"; froute "$Q" >/dev/null 2>&1
  [[ "$(grep -c . "$(HA)/spaces")" == 1 && "$(kv_get "$(DL "$Q")" reviewer.session)" == t1 ]] && routed "$Q" 01-implement.yaml
  check "handoff-route --foreground opens exactly one reviewer for round 1" || { happ_do space.new; cat "$(DL "$Q")"; }

  # 2.3 a reused reviewer must be the design review tool, in the author's checkout, and not the author
  # with_host <dir> <host>: design_review runs on that host
  with_host() { awk -v h="$2" '{print} /^design_review:/{print "  host: " h}' "$1/.agent-handoff/roles.yaml" > "$tmp/r.tmp" && mv "$tmp/r.tmp" "$1/.agent-handoff/roles.yaml"; }
  V="$tmp/design-rev"; design_project "$V"; fresh_state d5; author_term tA claude "$V"
  author_term tC claude "$V"; refuse "a reused reviewer running Claude Code when the tool is Codex is refused naming claude" "$V" "claude" --reviewer-session tC
  author_term tN codex "$V"; touch "$(HC)/finished-tN"; refuse "a reused reviewer whose agent is not reported is refused" "$V" "(none)" --reviewer-session tN
  author_term tA codex "$V"; refuse "the author's own Herdr app terminal is refused as reviewer" "$V" "author" --reviewer-session tA; author_term tA claude "$V"
  author_term tO codex "$tmp/elsewhere"; refuse "a reused reviewer in another worktree is refused naming both directories" "$V" "$tmp/elsewhere.*$V\|$V.*$tmp/elsewhere" --reviewer-session tO
  X="$tmp/design-xirp"; design_project "$X"; with_host "$X" xirp; fresh_state d6; printf '{"currentAgent":"codex","worktreePath":"%s"}\n' "$X" > "$FAKE_XIRP_DIR/session.json"
  AUTHOR="" T_CHIRP=x-1 refuse "the author's own Xirp session is refused as reviewer" "$X" "author" --reviewer-session x-1
  H="$tmp/design-herdr"; design_project "$H"; with_host "$H" herdr; fresh_state d7; author_term tA claude "$H"; printf 'codex\n' > "$(HS)/pane-w1:p1"
  refuse "a reused herdr reviewer whose directory herdr does not report is refused" "$H" "w1:p1" --reviewer-session w1:p1
  author_term tR codex "$V"; out="$(dstart "$V" --reviewer-session tR 2>&1)"; rc=$?; L="$(DL "$V")"; s="$(hc_sends | grep $'^tR\t')"
  [[ "$rc" == 0 && "$(kv_get "$L" reviewer.session)" == tR && "$(kv_get "$L" reviewer.adopted)" == true && -z "$(happ_do space.new)" ]] \
    && grep -q 'change-design-review' <<<"$s" && grep -q "$(git -C "$V" rev-parse HEAD)" <<<"$s" && grep -q 'reviews/' <<<"$s" && grep -q 'handoff-write' <<<"$s" && routed "$V" 01-implement.yaml
  check "a reused Codex reviewer in the author's checkout gets a round 1 design review message naming commit, reports and handoff-write" || { printf '       %s\n' "$out" "$s"; }
  rpt "$V"; hw "$V" --role review --status done --verdict changes-required --head HEAD --report r.md; route_in "$V"
  hc_sends | grep -q $'^tA\t.*changes-required' && routed "$V" 02-review.yaml
  check "the reused reviewer's record in the author's checkout is routed to the author" || { hc_sends; }

  # 3.1 messages and rounds. rv <dir> <verdict>: the reviewer's record; au <dir> <status> [note]: the author commits and hands over
  rv() { wrpt "$1"; hw "$1" --role review --status done --verdict "$2" --head HEAD --report r.md; route_in "$1"; }
  au() { commit_in "$1" "a$RANDOM"; if [[ -n "${3:-}" ]]; then hw "$1" --role implement --status "$2" --head HEAD --note "$3"; else hw "$1" --role implement --status "$2" --head HEAD; fi; route_in "$1"; }
  to_rev() { hc_sends | grep -c $'^t1\t'; }
  to_author() { hc_sends | grep -c $'^tA\t'; }
  actions() { sed 's/.* action=\([^ ]*\).*/\1/' "$1/.agent-handoff/add-export/routing.log" | paste -sd' ' -; }
  # loop_at <dir> <state> [max]: a design loop started with the reviewer opened for round 1
  loop_at() { design_project "$1"; [[ -n "${3:-}" ]] && sed -i.x "s/^max_rounds: 3/max_rounds: $3/" "$1/.agent-handoff/roles.yaml" && rm -f "$1/.agent-handoff/roles.yaml.x"
    fresh_state "$2"; author_term tA claude "$1"; dstart "$1" >/dev/null 2>&1; }
  M="$tmp/design-msg"; loop_at "$M" d8; rv "$M" changes-required; a="$(hc_sends | grep $'^tA\t')"
  grep -qF "$M/r.md" <<<"$a" && grep -qF "$M/.agents/skills/agent-handoff/scripts/handoff-write" <<<"$a" && grep -q -- '--role implement' <<<"$a" && grep -q -- '--status blocked' <<<"$a"
  check "changes-required gives the author the report's absolute path and both handoff-write commands" || { printf '       %s\n' "$a"; }
  au "$M" done; r="$(hc_sends | grep $'^t1\t')"
  grep -q 'change-design-review' <<<"$r" && grep -q '第 2 輪' <<<"$r" && grep -qF "$M/r.md" <<<"$r"
  check "the second design review names change-design-review, round 2 and the previous report" || { printf '       %s\n' "$r"; }
  rv "$M" pass; n="$(hc_sends | wc -l | tr -d ' ')"
  [[ "$(actions "$M" | awk '{print $NF}')" == user:design-pass && "$(grep -c . "$(HA)/spaces")" == 1 ]] && jt '.kind == "attention"' \
    && jl | tail -1 | grep -q 'handoff-cleanup add-export --yes' && jl | tail -1 | grep -q -- '--worktree here' && [[ "$n" == 2 ]]
  check "a design pass only notifies the user with the cleanup and --worktree here commands" || { actions "$M"; jl | tail -1; }
  S1="$tmp/design-r1"; loop_at "$S1" d9; rv "$S1" changes-required; au "$S1" done; rv "$S1" changes-required; au "$S1" done; rv "$S1" changes-required
  [[ "$(to_rev)" == 2 && "$(to_author)" == 2 ]] && hc_sends | grep $'^t1\t' | sed -n 2p | grep -q '第 3 輪' && actions "$S1" | grep -q 'user:round-limit$'
  check "rounds without blocked: reviews of rounds 1, 2, 3, then the limit stops for the user" || { actions "$S1"; hc_sends; }
  S2="$tmp/design-r2"; loop_at "$S2" d10; rv "$S2" changes-required; au "$S2" blocked "need a decision"
  [[ "$(to_rev)" == 0 ]] && jl | tail -1 | grep -q 'need a decision'; check "a blocked author notifies the user with the note and messages no reviewer" || { jl | tail -1; }
  au "$S2" done; hc_sends | grep $'^t1\t' | grep -q '第 3 輪'; check "after blocked the author's next record is reviewed as round 3"
  rv "$S2" changes-required; [[ "$(to_rev)" == 1 && "$(to_author)" == 1 ]] && actions "$S2" | grep -q 'user:round-limit$'
  check "rounds with one blocked: two reviews, then the limit stops for the user" || { actions "$S2"; }
  S3="$tmp/design-r3"; loop_at "$S3" d11 4; rv "$S3" changes-required; au "$S3" blocked x; au "$S3" done; rv "$S3" changes-required
  [[ "$(to_author)" == 2 ]]; check "with max_rounds 4 the same sequence returns round 3 to the author" || { actions "$S3"; }
  S4="$tmp/design-r4"; loop_at "$S4" d12; rv "$S4" changes-required; au "$S4" done; rv "$S4" changes-required; au "$S4" blocked x
  [[ "$(to_rev)" == 1 ]] && actions "$S4" | grep -q 'user:blocked$'; check "a blocked round 3 stops for the user" || { actions "$S4"; }
  au "$S4" done; hc_sends | grep $'^t1\t' | tail -1 | grep -q '第 4 輪'; check "after the user decides, round 4 is sent for a third review"
  rv "$S4" changes-required; [[ "$(to_author)" == 2 ]] && actions "$S4" | grep -q 'user:round-limit$'
  check "a changes-required review of round 4 stops for the user and the author gets no message" || { actions "$S4"; }

  # 4.1 cleanup. linked <main> <state> [dstart args...]: the main worktree on main and the author in a linked worktree $1-wt
  linked() { local m="$1" st="$2"; shift 2; design_project "$m"; git -C "$m" switch -q main; git -C "$m" worktree add -q "$m-wt" feature/add-export
    fresh_state "$st"; author_term tA claude "$m-wt"; dstart "$m-wt" "$@" >/dev/null 2>&1; }
  ARC() { printf '%s' "$1/.agent-handoff/archive/add-export"; }
  removed() { grep -qx "$1" "$(HC)/removed" 2>/dev/null; }
  C="$tmp/design-clean"; linked "$C" d13; CW="$C-wt"; rv "$CW" changes-required
  out="$(hclean "$CW" add-export --yes 2>&1)"; rc=$?
  [[ "$rc" != 0 && ! -e "$(ARC "$C")" ]] && grep -q '02-review.yaml' <<<"$out"; check "cleanup refuses a design loop whose newest review is changes-required" || { printf '       %s\n' "$out"; }
  wrpt "$CW"; hw "$CW" --role review --status blocked --verdict pass --head HEAD --report r.md --note x
  out="$(hclean "$CW" add-export --yes 2>&1)"; rc=$?
  [[ "$rc" != 0 && ! -e "$(ARC "$C")" ]] && grep -q '03-review.yaml' <<<"$out"; check "cleanup refuses a design loop whose newest review is blocked with pass" || { printf '       %s\n' "$out"; }
  au "$CW" done; rv "$CW" pass; printf 'x\n' > "$CW/stray.txt"; out="$(hclean "$CW" add-export --yes 2>&1)"; rc=$?
  [[ "$rc" != 0 && ! -e "$(ARC "$C")" && -z "$(happ_do space.close)$(happ_do tab.close)" && ! -s "$(HC)/removed" ]] && grep -qF "$CW" <<<"$out"
  check "cleanup refuses an unclean author checkout, archives nothing and closes nothing" || { printf '       %s\n' "$out"; }
  rm "$CW/stray.txt"; out="$(hclean "$CW" add-export --yes 2>&1)"; rc=$?; A1="$(ARC "$C")/design-01/$(basename "$CW")"
  [[ "$rc" == 0 && -d "$CW" && -f "$(HC)/term-tA" ]] && git -C "$C" worktree list | grep -qF "$CW" && ! removed tA && removed t1 \
    && [[ -f "$A1/01-implement.yaml" && -f "$A1/05-review.yaml" && -f "$A1/r.md" && ! -e "$CW/.agent-handoff/add-export" ]]
  check "a passed design loop is cleaned up: author worktree and terminal kept, reviewer closed, records in design-01" || { printf '       %s\n' "$out"; ls -R "$(ARC "$C")" 2>/dev/null | head; }
  cp -R "$(ARC "$C")/design-01" "$tmp/design-01.before"
  dstart "$CW" >/dev/null 2>&1; rv "$CW" pass; out="$(hclean "$CW" add-export --yes 2>&1)"; rc=$?; A2="$(ARC "$C")/design-02/$(basename "$CW")"
  [[ "$rc" == 0 && -f "$A2/01-implement.yaml" && -f "$A2/02-review.yaml" && ! -e "$A2/05-review.yaml" ]] && diff -r "$tmp/design-01.before" "$(ARC "$C")/design-01" >/dev/null
  check "a second design loop archives to design-02 and leaves design-01 unchanged" || { printf '       %s\n' "$out"; ls -R "$(ARC "$C")" | head -30; }
  U="$tmp/design-reuse"; design_project "$U"; fresh_state d14; author_term tA claude "$U"; author_term tR codex "$U"; dstart "$U" --reviewer-session tR >/dev/null 2>&1
  rv "$U" pass; out="$(hclean "$U" add-export --yes 2>&1)"; rc=$?
  [[ "$rc" == 0 && -f "$(HC)/term-tR" && -f "$(HC)/term-tA" ]] && ! removed tR && ! removed tA && [[ -f "$(ARC "$U")/design-01/$(basename "$U")/01-implement.yaml" ]]
  check "cleanup keeps a reused reviewer and the author" || { printf '       %s\n' "$out"; }
  B="$tmp/design-abandon"; linked "$B" d15; rv "$B-wt" changes-required; out="$(hclean "$B-wt" add-export --abandon --yes 2>&1)"; rc=$?
  [[ "$rc" == 0 && -d "$B-wt" ]] && removed t1 && ! removed tA && git -C "$B" rev-parse -q --verify feature/add-export >/dev/null
  check "--abandon --yes closes only the reviewer the loop opened and keeps the checkout and branch" || { printf '       %s\n' "$out"; }

  # 5.1 other commands on a design loop change nothing
  O="$tmp/design-other"; design_project "$O"; fresh_state d16; author_term tA claude "$O"; dstart "$O" >/dev/null 2>&1
  sum() { cksum < "$(DL "$O")"; }; before="$(sum)"; opened() { printf '%s %s %s' "$(grep -c . "$(HA)/spaces")" "$(created)" "$(wc -l < "$(HC)/sends" 2>/dev/null | tr -d ' ')"; }; o0="$(opened)"
  unchanged() { [[ "$(sum)" == "$before" && "$(opened)" == "$o0" && -z "$(happ_do space.close)$(happ_do tab.close)" ]]; }
  out="$(start_in "$O" add-export --worktree here 2>&1)"; rc=$?
  [[ "$rc" != 0 ]] && unchanged && grep -q 'design loop' <<<"$out" && grep -q 'handoff-cleanup add-export' <<<"$out"; check "an implementation start during a design loop refuses and suggests handoff-cleanup" || { printf '       %s\n' "$out"; }
  out="$(finish_in "$O" add-export 2>&1)"; rc=$?
  [[ "$rc" != 0 ]] && unchanged && grep -q 'design loop' <<<"$out"; check "handoff-finish refuses a design loop" || { printf '       %s\n' "$out"; }
  for args in "review codex:gpt-6.2-sol:high" "review codex:gpt-6.2-sol:high --replace" "finish codex:gpt-6.2-sol:high"; do
    # shellcheck disable=SC2086
    out="$(role_in "$O" add-export $args 2>&1)"; rc=$?
    [[ "$rc" != 0 ]] && unchanged && grep -q 'design loop' <<<"$out"; check "handoff-role $args refuses a design loop" || { printf '       %s\n' "$out"; }
  done
  out="$(doctor_in "$O" 2>&1)"; grep -q '^ok role design_review' <<<"$out"; check "handoff-doctor checks design_review when roles.yaml has it" || { printf '       %s\n' "$out"; }
  out="$(doctor_in "$O" add-export 2>&1)"; rc=$?
  [[ "$rc" == 0 ]] && grep -q '^ok role review' <<<"$out" && ! grep -q 'finish\|implement' <<<"$out"; check "handoff-doctor <change> on a design loop checks only the review role" || { printf '       %s\n' "$out"; }

  NR="$tmp/design-noreview"; new_project "$NR"; use_project "$NR"; sed -i.x '/^design_review:/,/^$/d' "$NR/.agent-handoff/roles.yaml"; rm -f "$NR/.agent-handoff/roles.yaml.x"
  [[ "$(doctor_in "$NR" 2>&1)" == "$(pf "$NR" "$NR/.agent-handoff/roles.yaml" implement review finish 2>&1)" ]] && ! grep -q design_review "$NR/.agent-handoff/roles.yaml"
  check "handoff-doctor without design_review prints what the three-role check prints"

  # r01/F-01: the repair commands run as given in a checkout whose path has a space
  SP="$tmp/Author Checkout"; loop_at "$SP" d18; rv "$SP" changes-required; a="$(hc_sends | grep $'^tA\t' | cut -f2-)"; commit_in "$SP" fix
  donecmd="$(grep -o "'[^']*/handoff-write' --change add-export --role implement --status done --head HEAD" <<<"$a")"
  (cd "$SP" && bash -c "$donecmd" >/dev/null 2>&1); [[ -n "$donecmd" && "$(kv_get "$SP/.agent-handoff/add-export/03-implement.yaml" head)" == "$(git -C "$SP" rev-parse HEAD)" ]]
  check "in a checkout with a space, the done command in the repair message writes the author's record (r01/F-01)" || { printf '       %s\n' "$a"; }
  blkcmd="$(grep -o "'[^']*/handoff-write' --change add-export --role implement --status blocked --head HEAD --note \"[^\"]*\"" <<<"$a" | sed 's/--note "[^"]*"/--note "pick option B or C"/')"
  (cd "$SP" && bash -c "$blkcmd" >/dev/null 2>&1); [[ -n "$blkcmd" && "$(kv_get "$SP/.agent-handoff/add-export/04-implement.yaml" note)" == "pick option B or C" ]] && grep -qF "$SP/r.md" <<<"$a"
  check "the blocked command writes a record with the full note, and the report path is absolute (r01/F-01)" || { printf '       %s\n' "$a"; }
  # r01/F-02: Work Items of the kept author checkout stay where they are
  WK="$tmp/design-wi"; linked "$WK" d19; wexc="$(git -C "$WK" rev-parse --path-format=absolute --git-common-dir)/info/exclude"; mkdir -p "$(dirname "$wexc")"; printf '/work-items/WI-*/\n' >> "$wexc"
  mkdir -p "$WK-wt/work-items/WI-unrelated"; printf 'x\n' > "$WK-wt/work-items/WI-unrelated/README.md"; rv "$WK-wt" pass
  plan="$(hclean "$WK-wt" add-export 2>&1)"; out="$(hclean "$WK-wt" add-export --yes 2>&1)"; rc=$?
  [[ "$rc" == 0 && -f "$WK-wt/work-items/WI-unrelated/README.md" && -z "$(find "$(ARC "$WK")" -path '*work-items*' 2>/dev/null)" ]] && ! grep -q 'WI-unrelated' <<<"$plan"
  check "design cleanup neither lists nor archives Work Items of the kept author checkout (r01/F-02)" || { printf '       %s\n' "$plan" "$out"; }
  # r01/F-03: a roles.yaml without design_review is named with --review too; --review overrides one loop only
  OV="$tmp/design-ov"; design_project "$OV"; fresh_state d20; author_term tA claude "$OV"; sed -i.x '/^design_review:/,/^$/d' "$OV/.agent-handoff/roles.yaml"; rm -f "$OV/.agent-handoff/roles.yaml.x"
  refuse "without design_review, --review still names the section and the example (r01/F-03)" "$OV" "design_review.*roles.example.yaml" --review claude:opus:high
  OW="$tmp/design-ow"; design_project "$OW"; fresh_state d21; author_term tA claude "$OW"; rsum="$(cksum < "$OW/.agent-handoff/roles.yaml")"
  out="$(dstart "$OW" --review claude:opus:high 2>&1)"; rc=$?; L="$(DL "$OW")"
  [[ "$rc" == 0 && "$(kv_get "$L" review_template.harness)" == claude && "$(kv_get "$L" review_template.model)" == opus && "$(cksum < "$OW/.agent-handoff/roles.yaml")" == "$rsum" ]] \
    && kv_get "$L" review_template.prompt | grep -q '^/change-design-review'
  check "--review overrides design_review for this loop only, switching the skill call" || { printf '       %s\n' "$out"; }

finish_section design
