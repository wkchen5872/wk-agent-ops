#!/usr/bin/env bash
# Handoff test section "mixed". Run: bash tests/test_agent_handoff.sh mixed
# shellcheck source=tests/handoff/lib.sh
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

# ---------------------------------------------------------------- mixed deployments (real installers, dry-run notifier)
  printf 'mixed deployments\n'
  source "$KV"
  install_handoff() { HOME="$1" bash "$ROOT/scripts/handoff/install.sh" >/dev/null 2>&1; }
  install_notify() {
    HOME="$1" python3 -I -B -c 'import sys; sys.path.insert(0, sys.argv[1]); from notify_runtime.deploy import deploy_notify_files; deploy_notify_files()' \
      "$ROOT/scripts/notify" >/dev/null 2>&1
  }
  # leftover_shell <home> <marker>: only a telegram-notify.sh that records each run, with or without the
  # handoff-events marker the transition hook declared; no telegram-notify.py
  leftover_shell() {
    local hooks="$1/.config/ai-notify/hooks"
    rm -f "$hooks/telegram-notify.py"
    { printf '#!/usr/bin/env bash\n'; [[ "$2" == marked ]] && printf '# ai-notify-capability: handoff-events\n'
      printf 'echo "$*" >> "%s/shell-calls"; echo "Action Required shell"\n' "$1"; } > "$hooks/telegram-notify.sh"
    chmod +x "$hooks/telegram-notify.sh"
  }
  route_real() { (cd "$1" && env -u HANDOFF_NOTIFY HOME="$2" TELEGRAM_DRY_RUN=true PATH="$FAKES:$PATH" HANDOFF_CREATE_WAIT=2 CHIRP_SESSION_ID=chirp-1 \
    "$2/.config/wk-workflow/handoff/handoff-route" --foreground </dev/null 2>/dev/null); }
  # three_cases <home> <tag>: sets OUT_ASK, OUT_BLOCKED, OUT_IMPL and checks routing of each
  three_cases() {
    one_record "$tmp/m-$2-ask" "m-$2-ask" --role review --status done --verdict pass --head HEAD --report r.md; OUT_ASK="$(route_real "$tmp/m-$2-ask" "$1")"
    one_record "$tmp/m-$2-blk" "m-$2-blk" --role implement --status blocked --head HEAD --note "needs-decision-$2"; OUT_BLOCKED="$(route_real "$tmp/m-$2-blk" "$1")"
    one_record "$tmp/m-$2-impl" "m-$2-impl" --role implement --status done --head HEAD; OUT_IMPL="$(route_real "$tmp/m-$2-impl" "$1")"
    routed "$tmp/m-$2-ask" 01-review.yaml && routed "$tmp/m-$2-blk" 01-implement.yaml && routed "$tmp/m-$2-impl" 01-implement.yaml && [[ "$(created)" == 1 ]]
  }
  handoff_case() {  # <label> <home> <tag>
    three_cases "$2" "$3" && grep -q '需要你處理' <<<"$OUT_ASK" && grep -q 'handoff-finish add-export' <<<"$OUT_ASK" \
      && grep -q '需要你處理' <<<"$OUT_BLOCKED" && grep -q "needs-decision-$3" <<<"$OUT_BLOCKED" && grep -q '實作完成' <<<"$OUT_IMPL"; check "$1" || { printf '       ask: %s\n       blocked: %s\n       impl: %s\n' "$OUT_ASK" "$OUT_BLOCKED" "$OUT_IMPL"; }
  }

  H2="$tmp/m-home-nh"; install_notify "$H2"; install_handoff "$H2"
  handoff_case "both updated, notifier first: handoff events with their own titles" "$H2" nh
  H3="$tmp/m-home-hn"; install_handoff "$H3"; install_notify "$H3"
  handoff_case "both updated, handoff side first: handoff events with their own titles" "$H3" hn
  H7="$tmp/m-home-py"; install_notify "$H7"; install_handoff "$H7"
  handoff_case "only telegram-notify.py installed: handoff events with their own titles" "$H7" py
  # The send boundary: dry-run off and fake credentials; a fake curl records the Telegram request.
  H8="$tmp/m-home-send"; install_notify "$H8"; install_handoff "$H8"
  printf 'TELEGRAM_ENABLED=true\nTELEGRAM_BOT_TOKEN=123:fake-token\nTELEGRAM_CHAT_ID=42\n' > "$H8/.config/ai-notify/config"
  CURL_DIR="$tmp/m-curl"; mkdir -p "$CURL_DIR"
  cat > "$CURL_DIR/curl" <<'CURL'
#!/usr/bin/env bash
{ printf 'argv %s\n' "$*"; cat; } >> "$(dirname "$0")/calls"
printf '%s' '{"ok":true,"result":{"message_id":1}}'
CURL
  chmod +x "$CURL_DIR/curl"
  one_record "$tmp/m-send" m-send --role implement --status done --head HEAD
  (cd "$tmp/m-send" && env -u HANDOFF_NOTIFY -u TELEGRAM_DRY_RUN HOME="$H8" PATH="$CURL_DIR:$FAKES:$PATH" HANDOFF_CREATE_WAIT=2 CHIRP_SESSION_ID=chirp-1 \
    "$H8/.config/wk-workflow/handoff/handoff-route" --foreground </dev/null >/dev/null 2>&1)
  calls="$(cat "$CURL_DIR/calls" 2>/dev/null)"
  routed "$tmp/m-send" 01-implement.yaml && [[ "$(created)" == 1 && "$(grep -c '^argv ' <<<"$calls")" == 1 ]] \
    && grep -q 'bot123:fake-token/sendMessage' <<<"$calls" && grep -q '實作完成' <<<"$calls"
  check "with dry-run off, a routed implement record reaches Telegram through telegram-notify.py" || printf '       %s\n' "($calls)"
  H6="$tmp/m-home-none"; install_handoff "$H6"
  three_cases "$H6" none && [[ -z "$OUT_ASK$OUT_BLOCKED$OUT_IMPL" ]]; check "never installed notifier: nothing is sent and routing is unchanged"
  for marker in unmarked marked; do
    H9="$tmp/m-home-sh-$marker"; install_notify "$H9"; install_handoff "$H9"; leftover_shell "$H9" "$marker"
    three_cases "$H9" "sh-$marker" && [[ -z "$OUT_ASK$OUT_BLOCKED$OUT_IMPL" && ! -e "$H9/shell-calls" ]]
    check "only a leftover $marker telegram-notify.sh: the shell hook is not run, nothing is sent and routing is unchanged" \
      || printf '       ask: %s\n       blocked: %s\n       impl: %s\n       calls: %s\n' "$OUT_ASK" "$OUT_BLOCKED" "$OUT_IMPL" "$(cat "$H9/shell-calls" 2>/dev/null)"
  done
  hc="$(jq -r '[.hooks.Stop[]?.hooks[]?.command | select(test("handoff-route"))] | join("|")' "$H2/.claude/settings.json" "$H2/.codex/hooks.json" | paste -sd'|' -)"
  [[ "$hc" == "bash \"$H2/.config/wk-workflow/handoff/handoff-route\"|bash \"$H2/.config/wk-workflow/handoff/handoff-route\"" ]]; check "the registered hook command is unchanged for Claude Code and Codex" || printf '       %s\n' "($hc)"

finish_section mixed
