#!/usr/bin/env bash
# Handoff test section "hookinstall". Run: bash tests/test_agent_handoff.sh hookinstall
# shellcheck source=tests/handoff/lib.sh
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

# ---------------------------------------------------------------- user-level installer and README
  printf 'hook installer\n'
  HH="$tmp/home"; mkdir -p "$HH/.codex"; printf 'keep = true\n' > "$HH/.codex/config.toml"
  out="$(HOME="$HH" bash "$ROOT/scripts/handoff/install.sh" 2>&1)"; rc=$?
  HOME="$HH" bash "$ROOT/scripts/handoff/install.sh" >/dev/null 2>&1
  [[ "$rc" == 0 && -x "$HH/.local/bin/handoff-start" && -x "$HH/.local/bin/handoff-finish" && -x "$HH/.local/bin/handoff-cleanup" && -x "$HH/.local/bin/handoff-role" && -x "$HH/.local/bin/handoff-doctor" && -x "$HH/.config/wk-workflow/handoff/handoff-route" \
    && ! -e "$HH/.config/wk-workflow/handoff/lib/handoff.sh" && ! -e "$HH/.config/wk-workflow/handoff/lib/kv.sh" ]]; check "installs the commands and the hook, without the bash libraries" || { printf '       %s\n' "$out"; }
  diff -r "$ROOT/scripts/handoff/handoff_runtime" "$HH/.config/wk-workflow/handoff/handoff_runtime"; check "installs the Python runtime package handoff_runtime/ beside the hook"

  # Design D12: a rerun converges to a fresh install from any earlier or interrupted state.
  # as_fresh <home>: every entry is the shim, handoff_runtime/ equals the source, there is no lib/, and each tool
  # has exactly one Stop hook; prints what differs.
  HOOK_ENTRIES=(.local/bin/handoff-start .local/bin/handoff-finish .local/bin/handoff-cleanup .local/bin/handoff-role
    .local/bin/handoff-doctor .config/wk-workflow/handoff/handoff-route .config/wk-workflow/handoff/handoff-pi-trust)
  as_fresh() {
    local h="$1" e n bad=""
    for e in "${HOOK_ENTRIES[@]}"; do [[ -x "$h/$e" ]] && cmp -s "$ROOT/scripts/handoff/handoff-shim" "$h/$e" || bad="$bad $e"; done
    diff -r "$ROOT/scripts/handoff/handoff_runtime" "$h/.config/wk-workflow/handoff/handoff_runtime" >/dev/null 2>&1 || bad="$bad handoff_runtime"
    [[ ! -e "$h/.config/wk-workflow/handoff/lib" ]] || bad="$bad lib"
    for e in .claude/settings.json .codex/hooks.json; do
      n="$(jq '[.hooks.Stop[]?.hooks[]? | select(.command | test("handoff-route"))] | length' "$h/$e" 2>/dev/null)"
      [[ "$n" == 1 ]] || bad="$bad $e:$n"
    done
    [[ -z "$bad" ]] || { printf '       differs:%s\n' "$bad"; return 1; }
  }
  # old_layout <home>: what the bash runtime's installer left: bash entries, lib/ and both Stop hooks.
  old_layout() {
    local h="$1" e c="bash \"$1/.config/wk-workflow/handoff/handoff-route\""
    rm -rf "$h"; mkdir -p "$h/.local/bin" "$h/.config/wk-workflow/handoff/lib" "$h/.claude" "$h/.codex"
    for e in "${HOOK_ENTRIES[@]}"; do printf '#!/usr/bin/env bash\nsource "$here/lib/handoff.sh"\n' > "$h/$e"; chmod 0755 "$h/$e"; done
    printf 'kv_set() { :; }\n' > "$h/.config/wk-workflow/handoff/lib/handoff.sh"
    printf 'kv_get() { :; }\n' > "$h/.config/wk-workflow/handoff/lib/kv.sh"
    jq -n --arg c "$c" '{hooks:{Stop:[{matcher:"",hooks:[{type:"command",command:$c,timeout:10}]}]}}' > "$h/.claude/settings.json"
    jq -n --arg c "$c" '{hooks:{Stop:[{matcher:"",hooks:[{type:"command",command:$c,timeout:10,statusMessage:"Agent 交接派送"}]}]}}' > "$h/.codex/hooks.json"
  }
  UH="$tmp/up-home"
  old_layout "$UH"; HOME="$UH" bash "$ROOT/scripts/handoff/install.sh" >/dev/null 2>&1
  as_fresh "$UH"; check "upgrading from the bash runtime (lib/ and bash entries only) ends as a fresh install"
  old_layout "$UH"; cp -R "$ROOT/scripts/handoff/handoff_runtime" "$UH/.config/wk-workflow/handoff/handoff_runtime"
  HOME="$UH" bash "$ROOT/scripts/handoff/install.sh" >/dev/null 2>&1
  as_fresh "$UH"; check "a half-installed runtime (handoff_runtime/ in place, old entries and lib/ still there) ends as a fresh install"
  rm -rf "$UH"; HOME="$UH" bash "$ROOT/scripts/handoff/install.sh" >/dev/null 2>&1
  head -c 40 "$ROOT/scripts/handoff/handoff-shim" > "$UH/.config/wk-workflow/handoff/handoff-route"
  HOME="$UH" bash "$ROOT/scripts/handoff/install.sh" >/dev/null 2>&1
  as_fresh "$UH"; check "an installed entry truncated by an interrupted install is replaced by a rerun"
  head -c 40 "$ROOT/scripts/handoff/handoff_runtime/cli.py" > "$UH/.config/wk-workflow/handoff/handoff_runtime/cli.py"
  HOME="$UH" bash "$ROOT/scripts/handoff/install.sh" >/dev/null 2>&1
  as_fresh "$UH"; check "a truncated file in handoff_runtime/ is replaced by a rerun"
  mkdir -p "$UH/.config/wk-workflow/handoff/handoff_runtime/gone"
  printf 'x = 1\n' > "$UH/.config/wk-workflow/handoff/handoff_runtime/gone/old.py"; printf 'x = 1\n' > "$UH/.config/wk-workflow/handoff/handoff_runtime/old.py"
  HOME="$UH" bash "$ROOT/scripts/handoff/install.sh" >/dev/null 2>&1
  as_fresh "$UH"; check "files in the installed handoff_runtime/ that the source no longer has are removed by a rerun"
  n_claude="$(jq '[.hooks.Stop[]?.hooks[]? | select(.command | test("handoff-route"))] | length' "$HH/.claude/settings.json" 2>/dev/null)"
  n_codex="$(jq '[.hooks.Stop[]?.hooks[]? | select(.command | test("handoff-route"))] | length' "$HH/.codex/hooks.json" 2>/dev/null)"
  [[ "$n_claude" == 1 && "$n_codex" == 1 ]]; check "registers exactly one Stop hook for Claude Code and Codex after two runs" || printf '       %s\n' "($n_claude/$n_codex)"
  NP="$HH/.codex/handoff-net.config.toml"
  [[ -f "$NP" ]] && grep -qx 'sandbox_mode = "workspace-write"' "$NP" && grep -qx 'network_access = true' "$NP"; check "creates the handoff-net Codex profile with network access"
  printf 'model = "mine"\n' > "$NP"; HOME="$HH" bash "$ROOT/scripts/handoff/install.sh" >/dev/null 2>&1
  [[ "$(cat "$NP")" == 'model = "mine"' ]]; check "never overwrites an existing handoff-net profile"
  [[ "$(cat "$HH/.codex/config.toml")" == "keep = true" ]] && grep -qi 'trust' <<<"$out"; check "tells the user to trust the Codex hook and leaves Codex trust state alone"
  (cd "$tmp" && HOME="$HH" "$HH/.local/bin/handoff-start" --help >/dev/null 2>&1); check "installed handoff-start runs with the installed library"

  hname="Agent 交接派送"
  hname_of() { jq -r --arg cmd "$2" '[.hooks.Stop[]?.hooks[]? | select(.command == $cmd) | .statusMessage] | join("|")' "$1"; }
  hcmd="bash \"$HH/.config/wk-workflow/handoff/handoff-route\""
  [[ "$(hname_of "$HH/.codex/hooks.json" "$hcmd")" == "$hname" && "$(jq '[.. | objects | select(has("statusMessage"))] | length' "$HH/.claude/settings.json")" == 0 ]]; check "names the new Codex Stop hook and leaves the Claude Code hook format alone"
  NH="$tmp/name-home"; ncmd="bash \"$NH/.config/wk-workflow/handoff/handoff-route\""; nfail=""
  for blank in absent null '""' '"   "'; do
    rm -rf "$NH"; mkdir -p "$NH/.codex"
    jq -n --arg cmd "$ncmd" --arg blank "$blank" \
      '{hooks:{Stop:[{matcher:"",hooks:[{type:"command",command:$cmd,timeout:10} + (if $blank == "absent" then {} else {statusMessage:($blank|fromjson)} end)]}]}}' > "$NH/.codex/hooks.json"
    HOME="$NH" bash "$ROOT/scripts/handoff/install.sh" >/dev/null 2>&1
    [[ "$(hname_of "$NH/.codex/hooks.json" "$ncmd")" == "$hname" && "$(jq '[.hooks.Stop[]?.hooks[]?] | length' "$NH/.codex/hooks.json")" == 1 ]] || nfail="$nfail $blank"
  done
  [[ -z "$nfail" ]]; check "fills absent, null, empty and whitespace handoff names in place" || printf '       %s\n' "(failed:$nfail)"
  rm -rf "$NH"; mkdir -p "$NH/.codex"; printf 'keep = true\n' > "$NH/.codex/config.toml"
  jq -n --arg cmd "$ncmd" '{top:"keep",hooks:{Stop:[{matcher:"",note:"keep",hooks:[{type:"command",command:"other-stop",statusMessage:"第三方"},{type:"command",command:$cmd,timeout:10,statusMessage:"我的交接"}]}]}}' > "$NH/.codex/hooks.json"
  nbefore="$(jq -S . "$NH/.codex/hooks.json")"
  HOME="$NH" bash "$ROOT/scripts/handoff/install.sh" >/dev/null 2>&1; nfirst="$(jq -S . "$NH/.codex/hooks.json")"
  HOME="$NH" bash "$ROOT/scripts/handoff/install.sh" >/dev/null 2>&1
  [[ "$nbefore" == "$nfirst" && "$nfirst" == "$(jq -S . "$NH/.codex/hooks.json")" && "$(cat "$NH/.codex/config.toml")" == "keep = true" ]]; check "keeps a custom handoff name and a third-party Stop hook unchanged across two runs without touching trust"
  rm -rf "$NH"; mkdir -p "$NH/.codex"
  jq -n --arg cmd "$ncmd" '{hooks:{Stop:[{matcher:"",note:"keep",hooks:[{type:"command",command:"other-stop"},{type:"command",command:$cmd,timeout:10,extra:"keep"}]}]}}' > "$NH/.codex/hooks.json"
  nbefore="$(jq -S . "$NH/.codex/hooks.json")"
  HOME="$NH" bash "$ROOT/scripts/handoff/install.sh" >/dev/null 2>&1
  [[ "$(hname_of "$NH/.codex/hooks.json" "$ncmd")" == "$hname" && "$(hname_of "$NH/.codex/hooks.json" other-stop)" == "" \
    && "$(jq -S 'walk(if type == "object" then del(.statusMessage) else . end)' "$NH/.codex/hooks.json")" == "$nbefore" ]]; check "naming an existing handoff hook changes only its statusMessage"

  readme="$ROOT/docs/agent-handoff/README.md"
  missing=""
  for opt in $( { "$START" --help; "$FINISH" --help; "$ROOT/scripts/handoff/handoff-cleanup" --help; "$ROOT/scripts/handoff/handoff-role" --help; } 2>/dev/null | grep -oE -- '--[a-z][a-z-]+' | sort -u); do
    grep -q -- "$opt" "$readme" 2>/dev/null || missing="$missing $opt"
  done
  [[ -f "$readme" && -z "$missing" ]] && grep -q 'handoff-finish' "$readme" && grep -q 'handoff-role' "$readme" && grep -q 'roles.yaml' "$readme"; check "README documents every command option" || printf '       %s\n' "(missing:$missing)"
  grep -q '^## Session hosts' "$readme" && grep -q 'host: herdr' "$readme" && grep -q 'herdr_session' "$readme" && grep -q 'ghostty + tmux' "$readme" \
    && grep -q '^# host: herdr' "$SKILL/roles.example.yaml" && grep -q '^# herdr_session:' "$SKILL/roles.example.yaml"; check "README and roles.example.yaml document host, herdr_session and the possible ghostty + tmux host"
  grep -q '^### herdr-app' "$readme" && grep -q 'host: herdr-app' "$readme" && grep -q 'herdr-app do space.new' "$readme" && grep -q 'Herdr app' "$ROOT/docs/skills/agent-handoff.md" \
    && grep -q '^# Session host: .*xirp (default), herdr or herdr-app' "$SKILL/roles.example.yaml"; check "README, the skill guide and roles.example.yaml document the herdr-app host"
  grep -qF -- '--replace' "$readme" && grep -qF -- '--worktree new' "$readme" && grep -qF -- '--replace' "$ROOT/docs/skills/agent-handoff.md" && grep -qF -- '--worktree new' "$ROOT/docs/skills/agent-handoff.md"; check "README and the skill guide document handoff-role --replace and --worktree new"
  # Issue #24: tasks the passing review lists as pending final acceptance do not stop the finish role.
  grep '^  prompt: "\$openspec-commit' "$SKILL/roles.example.yaml" | grep -q '尚待最後驗收' \
    && grep '^  prompt: "\$openspec-commit' "$SKILL/roles.example.yaml" | grep -q '保持未勾選' \
    && grep -q '尚待最後驗收' "$ROOT/docs/skills/agent-handoff.md"; check "the example finish prompt and the skill guide archive with tasks pending final acceptance left unticked"
  # simplify-post-format-and-trailers 6.2: the herdr note belonged to handoff-author, which is no longer shipped.
  ! grep -qE 'XIRP-SESSION-ID|handoff-author' "$SKILL/SKILL.md"; check "SKILL.md writes no session field into posts"

  ah="$tmp/agy-home"
  af="$ah/.gemini/config/hooks.json"
  acmd="bash \"$ah/.config/wk-workflow/handoff/handoff-route\""
  ain='已登記 Antigravity Stop hook（群組 agent-handoff）'
  akeep='Antigravity Stop hook 已登記，未變更'
  agy_install() { HOME="$ah" bash "$ROOT/scripts/handoff/install.sh" 2>&1; }
  agy_count() { jq -r '[.[] | .Stop[]? | select(.command | contains("handoff-route"))] | length' "$af"; }

  out="$(agy_install)"; rc=$?
  [[ "$rc" == 0 && -f "$af" && "$(agy_count)" == 1 ]] && grep -qF "$ain" <<<"$out" &&
    grep -qF '之前開的 agy session 不會派送，請開新 session' <<<"$out" &&
    jq -e --arg c "$acmd" '.["agent-handoff"].Stop == [{type:"command",command:$c,timeout:10}]' "$af" >/dev/null
  check "installer creates Antigravity hooks.json with the expanded route command" || printf '       %s\n' "$out"

  mkdir -p "$(dirname "$af")"
  cat > "$af" <<'JSON'
{ "herdr": { "Stop": [{ "command": "herdr-report" }] },
  "telegram-notify": {"Stop":[{"command":"notify"}]},
  "agent-handoff": {"Stop": [{"command":"my-check.sh"}], "PreInvocation": [{"command":"my-pre.sh"}]} }
JSON
  before="$(jq -S . "$af")"
  out="$(agy_install)"; rc=$?
  [[ "$rc" == 0 && "$(agy_count)" == 1 ]] && grep -qF "$ain" <<<"$out" &&
    jq -e --argjson before "$before" --arg c "$acmd" '
      .herdr == $before.herdr and .["telegram-notify"] == $before["telegram-notify"]
      and .["agent-handoff"].PreInvocation == $before["agent-handoff"].PreInvocation
      and .["agent-handoff"].Stop == ($before["agent-handoff"].Stop + [{type:"command",command:$c,timeout:10}])
    ' "$af" >/dev/null
  check "installer appends the Antigravity handler and preserves all existing groups, events and handlers"
  cp "$af" "$tmp/agy-installed.json"
  out="$(agy_install)"; rc=$?
  [[ "$rc" == 0 && "$(agy_count)" == 1 ]] && cmp -s "$af" "$tmp/agy-installed.json" && grep -qF "$akeep" <<<"$out"
  check "reinstall leaves the registered Antigravity file byte-for-byte unchanged"
  jq --arg c "$acmd" '
    .["agent-handoff"].Stop |= map(select(.command != $c))
    | if .["agent-handoff"].Stop == [] then del(.["agent-handoff"].Stop) else . end
    | if .["agent-handoff"] == {} then del(.["agent-handoff"]) else . end
  ' "$af" > "$af.tmp" && mv "$af.tmp" "$af"
  [[ "$(jq -S . "$af")" == "$before" ]]
  check "the documented rollback preserves the preexisting Antigravity hooks"

  for registrations in 1 2; do
    jq -n --argjson n "$registrations" '
      reduce range($n) as $i ({}; .["my-handoff-\($i)"] = {Stop:[{command:"bash handoff-route"}]})
    ' > "$af"
    cp "$af" "$tmp/agy-renamed.json"
    rc=0
    for attempt in 1 2; do
      out="$(agy_install)" && grep -qF "$akeep" <<<"$out" && cmp -s "$af" "$tmp/agy-renamed.json" || rc=1
    done
    [[ "$rc" == 0 && "$(agy_count)" == "$registrations" ]]
    check "installer preserves $registrations Antigravity registration(s) in custom groups across two runs"
  done

  for invalid in '{"agent-handoff":null}' '{"agent-handoff":{"Stop":{}}}'; do
    printf '%s\n' "$invalid" > "$af"
    cp "$af" "$tmp/agy-invalid.json"
    out="$(agy_install)"; rc=$?
    [[ "$rc" != 0 ]] && cmp -s "$af" "$tmp/agy-invalid.json" && grep -q 'agent-handoff' <<<"$out"
    check "installer rejects malformed Antigravity group or Stop list without modifying it" || printf '       %s\n' "$out"
  done

  agy_link='../../dotfiles/hooks.json'
  agy_target="$ah/dotfiles/hooks.json"
  mkdir -p "$(dirname "$agy_target")"
  printf '%s\n' "$before" > "$agy_target"
  rm "$af"
  ln -s "$agy_link" "$af"
  agy_expected="$(jq -S --arg c "$acmd" '
    .["agent-handoff"].Stop += [{type:"command",command:$c,timeout:10}]
  ' <<<"$before")"
  out="$(agy_install)"; rc=$?
  [[ "$rc" == 0 && -L "$af" && "$(readlink "$af")" == "$agy_link" &&
     "$(jq -S . "$agy_target")" == "$agy_expected" && "$(agy_count)" == 1 ]] && grep -qF "$ain" <<<"$out"
  check "installer keeps a relative Antigravity hooks symlink and appends only to the target" ||
    { ls -ld "$af"; printf '       %s\n' "$out"; }
  cp "$agy_target" "$tmp/agy-linked-installed.json"
  out="$(agy_install)"; rc=$?
  [[ "$rc" == 0 && -L "$af" && "$(readlink "$af")" == "$agy_link" && "$(agy_count)" == 1 ]] &&
    cmp -s "$agy_target" "$tmp/agy-linked-installed.json" && grep -qF "$akeep" <<<"$out"
  check "reinstall leaves the Antigravity symlink and its registered target unchanged"

  rm "$af"
  ln -s '../../dotfiles/missing.json' "$af"
  out="$(agy_install)"; rc=$?
  [[ "$rc" != 0 && -L "$af" && "$(readlink "$af")" == '../../dotfiles/missing.json' &&
     ! -e "$ah/dotfiles/missing.json" ]] && grep -qF 'Cannot resolve Antigravity hook symlink' <<<"$out"
  check "installer reports an unresolved Antigravity hook symlink and leaves it in place"

finish_section hookinstall
