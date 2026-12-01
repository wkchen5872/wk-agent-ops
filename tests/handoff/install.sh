#!/usr/bin/env bash
# Handoff test section "install". Run: bash tests/test_agent_handoff.sh install
# shellcheck source=tests/handoff/lib.sh
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

# ---------------------------------------------------------------- installer (project level)
  printf 'installer\n'
  target="$tmp/install-target"; git init -q -b main "$target"
  printf 'node_modules/\n' > "$target/.gitignore"
  bash "$ROOT/scripts/skills/install.sh" --target "$target" >/dev/null 2>&1
  bash "$ROOT/scripts/skills/install.sh" --target "$target" >/dev/null 2>&1
  [[ "$(grep -cx '/.agent-handoff/' "$target/.gitignore")" == "1" ]]; check "adds /.agent-handoff/ to .gitignore exactly once"
  grep -qx 'node_modules/' "$target/.gitignore"; check "keeps existing ignore rules"
  git -C "$target" check-ignore -q .agent-handoff/roles.yaml \
    && git -C "$target" check-ignore -q .agent-handoff/add-export/01-implement.yaml; check "handoff files are ignored by effect"
  [[ -f "$target/.agent-handoff/roles.yaml" ]] && cmp -s "$SKILL/roles.example.yaml" "$target/.agent-handoff/roles.yaml"; check "seeds roles.yaml from the example when missing"
  printf '# my edits\n' >> "$target/.agent-handoff/roles.yaml"
  edited="$(cat "$target/.agent-handoff/roles.yaml" 2>/dev/null)"
  bash "$ROOT/scripts/skills/install.sh" --target "$target" >/dev/null 2>&1
  [[ -n "$edited" && "$(cat "$target/.agent-handoff/roles.yaml")" == "$edited" ]]; check "never overwrites an existing roles.yaml"
  [[ -x "$target/.agents/skills/agent-handoff/scripts/handoff-write" && -x "$target/.claude/skills/agent-handoff/scripts/handoff-write" ]]; check "installs handoff-write under .agents/ and .claude/ skills"

  conflict="$tmp/install-conflict"; git init -q -b main "$conflict"
  printf '/.agent-handoff/**\n!/.agent-handoff/roles.yaml\n' > "$conflict/.gitignore"
  out="$(bash "$ROOT/scripts/skills/install.sh" --target "$conflict" 2>&1)"
  grep -q 'agent-handoff' <<<"$out" && grep -qi 'not ignored' <<<"$out" \
    && [[ "$(head -2 "$conflict/.gitignore")" == $'/.agent-handoff/**\n!/.agent-handoff/roles.yaml' ]] \
    && [[ "$(grep -c 'agent-handoff' "$conflict/.gitignore")" == "2" ]]; check "reports a negation that un-ignores handoff files and leaves it unchanged"

  # simplify-post-format-and-trailers 6.2: unsupported upgrade states are warned about, never blocked.
  si() { local h="$1" tgt="$2"; HOME="$h" bash "$ROOT/scripts/skills/install.sh" --target "$tgt" 2>&1; }
  old_rt() { mkdir -p "$1/.config/wk-workflow/handoff/lib"; printf 'ho_author() { echo handoff-author; }\n' > "$1/.config/wk-workflow/handoff/lib/handoff.sh"; }
  new_rt() { mkdir -p "$1/.config/wk-workflow/handoff/lib"; cp "$ROOT/scripts/handoff/lib/handoff.sh" "$1/.config/wk-workflow/handoff/lib/handoff.sh"; }
  H1="$tmp/si-home-old"; old_rt "$H1"
  fresh="$tmp/si-fresh"; git init -q -b main "$fresh"
  out="$(si "$H1" "$fresh")"; rc=$?
  [[ "$rc" == 0 ]] && grep -q 'handoff runtime' <<<"$out" && grep -qF 'scripts/handoff/install.sh' <<<"$out"; check "first install with an old runtime warns and exits 0" || printf '       %s\n' "($out)"
  out="$(si "$H1" "$target")"; rc=$?
  [[ "$rc" == 0 ]] && grep -q 'handoff runtime' <<<"$out"; check "reinstall with an old runtime warns and exits 0"
  mkdir -p "$target/.agents/skills/agent-handoff/scripts"; printf '#!/bin/sh\n' > "$target/.agents/skills/agent-handoff/scripts/handoff-author"
  H2="$tmp/si-home-new"; new_rt "$H2"
  out="$(si "$H2" "$target")"; rc=$?
  [[ "$rc" == 0 ]] && ! grep -q 'handoff runtime' <<<"$out" && ! grep -q 'loop is in progress' <<<"$out"; check "a current runtime and no loop give no warning" || printf '       %s\n' "($out)"
  [[ -f "$target/.agents/skills/agent-handoff/scripts/handoff-author" ]]; check "an installed handoff-author copy is not deleted"
  # split-change-review 5.2: a runtime whose review message still names change-review is too old.
  H5="$tmp/si-home-oldroute"; new_rt "$H5"
  printf 'msg="請以 change-review 審查 commit"\n' > "$H5/.config/wk-workflow/handoff/handoff-route"
  out="$(si "$H5" "$target")"; rc=$?
  [[ "$rc" == 0 ]] && grep -q 'handoff runtime' <<<"$out" && grep -qF 'change-impl-review' <<<"$out"; check "a runtime whose review message names change-review warns" || printf '       %s\n' "($out)"
  H6="$tmp/si-home-newroute"; new_rt "$H6"; cp "$ROOT/scripts/handoff/handoff-route" "$H6/.config/wk-workflow/handoff/handoff-route"
  out="$(si "$H6" "$target")"; rc=$?
  [[ "$rc" == 0 ]] && ! grep -q 'handoff runtime' <<<"$out"; check "a runtime whose review message names change-impl-review gives no warning" || printf '       %s\n' "($out)"
  H3="$tmp/si-home-none"; mkdir -p "$H3"
  out="$(si "$H3" "$target")"; rc=$?
  [[ "$rc" == 0 ]] && ! grep -q 'handoff runtime' <<<"$out"; check "no installed runtime gives no runtime warning"
  mkdir -p "$target/.agent-handoff/add-export"; printf 'change: add-export\n' > "$target/.agent-handoff/add-export/loop.yaml"
  out="$(si "$H2" "$target")"; rc=$?
  [[ "$rc" == 0 ]] && grep -q 'loop is in progress' <<<"$out" && grep -qF "$target" <<<"$out"; check "a loop in the target warns and names its worktree" || printf '       %s\n' "($out)"
  rm -rf "$target/.agent-handoff/add-export"
  git -C "$target" commit -q --allow-empty -m init; linked="$tmp/si-linked"; git -C "$target" worktree add -q -b feature/add-export "$linked"
  mkdir -p "$linked/.agent-handoff/add-export"; printf 'change: add-export\n' > "$linked/.agent-handoff/add-export/loop.yaml"
  out="$(si "$H2" "$target")"; rc=$?
  linked_real="$(cd "$linked" && pwd -P)"
  [[ "$rc" == 0 ]] && grep -q 'loop is in progress' <<<"$out" && { grep -qF "$linked" <<<"$out" || grep -qF "$linked_real" <<<"$out"; }; check "a loop only in a linked worktree warns from the main worktree and names it" || printf '       %s\n' "($out)"
  # codex-trailers-r01/F-02: a worktree path with a newline is still found.
  nl_path="$tmp/si-linked"$'\n'"nl"
  git -C "$target" worktree move "$linked" "$nl_path" 2>/dev/null
  out="$(si "$H2" "$target")"; rc=$?
  [[ -f "$nl_path/.agent-handoff/add-export/loop.yaml" && "$rc" == 0 ]] && grep -q 'loop is in progress' <<<"$out" && grep -q 'change add-export' <<<"$out"; check "a loop in a worktree whose path has a newline still warns and names the change" || printf '       %s\n' "($out)"
  # codex-trailers-r02/F-04: an older Git without `worktree list -z` still gets the loop warning,
  # and a failed worktree scan is reported instead of passing silently.
  real_git="$(command -v git)"; shim="$tmp/si-oldgit"; mkdir -p "$shim"
  printf '#!/usr/bin/env bash\nfor a in "$@"; do [[ "$a" == -z && " $* " == *" worktree list "* ]] && { echo "error: unknown switch z" >&2; exit 129; }; done\nexec "%s" "$@"\n' "$real_git" > "$shim/git"
  chmod +x "$shim/git"
  mkdir -p "$target/.agent-handoff/add-export"; printf 'change: add-export\n' > "$target/.agent-handoff/add-export/loop.yaml"
  out="$(PATH="$shim:$PATH" si "$H2" "$target")"; rc=$?
  [[ "$rc" == 0 ]] && grep -q 'loop is in progress' <<<"$out" && grep -q 'change add-export' <<<"$out" && grep -q 'newline are not checked' <<<"$out"; check "an older Git without worktree list -z still warns and states the scan limit" || printf '       %s\n' "($out)"
  broken="$tmp/si-nogitwt"; mkdir -p "$broken"
  printf '#!/usr/bin/env bash\n[[ " $* " == *" worktree list "* ]] && { echo "fatal: broken" >&2; exit 128; }\nexec "%s" "$@"\n' "$real_git" > "$broken/git"
  chmod +x "$broken/git"
  out="$(PATH="$broken:$PATH" si "$H2" "$target")"; rc=$?
  [[ "$rc" == 0 ]] && grep -q 'were not checked' <<<"$out"; check "a failed worktree scan is reported and the install still completes" || printf '       %s\n' "($out)"
  # codex-trailers-r02/F-04 (round 3): the listing that is parsed is the one whose result is checked.
  # flaky_git <dir> <reject-z>: each `worktree list` format succeeds on its first call and fails (exit 128)
  # on any later call; with reject-z=1 the NUL format is always refused (exit 129, an older Git).
  flaky_git() {
    mkdir -p "$1"; rm -f "$1"/count.*
    cat > "$1/git" <<SHIM
#!/usr/bin/env bash
if [[ " \$* " == *" worktree list "* ]]; then
  fmt=nl; [[ " \$* " == *" -z "* ]] && fmt=z
  [[ "\$fmt" == z && "$2" == 1 ]] && { echo "error: unknown switch z" >&2; exit 129; }
  n=\$(( \$(cat "$1/count.\$fmt" 2>/dev/null || echo 0) + 1 )); echo "\$n" > "$1/count.\$fmt"
  (( n > 1 )) && { echo "fatal: listing failed" >&2; exit 128; }
fi
exec "$real_git" "\$@"
SHIM
    chmod +x "$1/git"
  }
  flaky_git "$tmp/si-flaky-z" 0
  out="$(PATH="$tmp/si-flaky-z:$PATH" si "$H2" "$target")"; rc=$?
  [[ "$rc" == 0 ]] && grep -q 'change add-export' <<<"$out"; check "the NUL listing that is read is the one checked (a later listing failure cannot hide the loop)" || printf '       %s\n' "($out)"
  flaky_git "$tmp/si-flaky-nl" 1
  out="$(PATH="$tmp/si-flaky-nl:$PATH" si "$H2" "$target")"; rc=$?
  [[ "$rc" == 0 ]] && grep -q 'change add-export' <<<"$out" && grep -q 'newline are not checked' <<<"$out"; check "on an older Git the line listing that is read is the one checked" || printf '       %s\n' "($out)"
  zfail="$tmp/si-zfail"; mkdir -p "$zfail"
  printf '#!/usr/bin/env bash\n[[ " $* " == *" worktree list "* && " $* " == *" -z "* ]] && { printf "worktree /partial\\0"; exit 128; }\nexec "%s" "$@"\n' "$real_git" > "$zfail/git"; chmod +x "$zfail/git"
  out="$(PATH="$zfail:$PATH" si "$H2" "$target")"; rc=$?
  [[ "$rc" == 0 ]] && grep -q 'change add-export' <<<"$out"; check "a failed NUL listing is not trusted; the line listing is used instead" || printf '       %s\n' "($out)"
  rm -rf "$target/.agent-handoff/add-export"
  git -C "$target" worktree remove --force "$nl_path" >/dev/null 2>&1
  # codex-trailers-r04/F-06: no usable temporary directory degrades to the same warning, never an abort.
  notmp="$tmp/si-notmp"; git init -q -b main "$notmp"
  mkdir -p "$notmp/.agent-handoff/add-export"; printf 'change: add-export\n' > "$notmp/.agent-handoff/add-export/loop.yaml"
  # A failing mktemp shim stands in for an unusable temporary directory: macOS mktemp falls back
  # to the system directory when TMPDIR is missing, other implementations fail.
  nomk="$tmp/si-nomktemp"; mkdir -p "$nomk"
  printf '#!/usr/bin/env bash\necho "mktemp: mkstemp failed: No such file or directory" >&2\nexit 1\n' > "$nomk/mktemp"; chmod +x "$nomk/mktemp"
  out="$(TMPDIR="$tmp/does-not-exist" PATH="$nomk:$PATH" si "$H2" "$notmp")"; rc=$?
  [[ "$rc" == 0 ]] && grep -q 'were not checked' <<<"$out" && grep -q 'Done. Installed profiles' <<<"$out"; check "an unusable temporary directory reports the loop check as skipped and the install still completes" || printf '       %s\n' "(rc=$rc) ($out)"
  # neutralize-repo-skills 2.3: earlier entry names in roles.yaml and in the runtime are warned about, never edited.
  rt_oldname() { new_rt "$1"; sed -i.bak 's/repo-pr update/github-pr update/' "$1/.config/wk-workflow/handoff/lib/handoff.sh"; rm -f "$1/.config/wk-workflow/handoff/lib/handoff.sh.bak"; }
  rp="$tmp/si-roles"; git init -q -b main "$rp"; mkdir -p "$rp/.agent-handoff"
  sed 's/repo-pr update/github-pr update/' "$SKILL/roles.example.yaml" > "$rp/.agent-handoff/roles.yaml"
  grep -q 'github-pr update' "$rp/.agent-handoff/roles.yaml"; check "fixture: roles.yaml names github-pr update"
  rsum="$(shasum "$rp/.agent-handoff/roles.yaml")"
  out="$(si "$H2" "$rp")"; rc=$?
  [[ "$rc" == 0 ]] && grep -F '.agent-handoff/roles.yaml' <<<"$out" | grep -qF 'repo-pr' && [[ "$(shasum "$rp/.agent-handoff/roles.yaml")" == "$rsum" ]]
  check "roles.yaml naming github-pr warns with the new name, is left byte-identical, and the install exits 0" || printf '       %s\n' "(rc=$rc) ($out)"
  cp "$SKILL/roles.example.yaml" "$rp/.agent-handoff/roles.yaml"; rsum="$(shasum "$rp/.agent-handoff/roles.yaml")"
  out="$(si "$H2" "$rp")"; rc=$?
  [[ "$rc" == 0 ]] && ! grep -qF '.agent-handoff/roles.yaml names' <<<"$out" && [[ "$(shasum "$rp/.agent-handoff/roles.yaml")" == "$rsum" ]]
  check "roles.yaml with the new names gives no warning" || printf '       %s\n' "($out)"
  nr="$tmp/si-noroles"; git init -q -b main "$nr"
  out="$(si "$H2" "$nr")"; rc=$?
  [[ "$rc" == 0 ]] && ! grep -qF '.agent-handoff/roles.yaml names' <<<"$out"; check "no roles.yaml gives no warning" || printf '       %s\n' "($out)"
  H5="$tmp/si-home-oldname"; rt_oldname "$H5"
  grep -q 'github-pr update' "$H5/.config/wk-workflow/handoff/lib/handoff.sh" && ! grep -q 'handoff-author' "$H5/.config/wk-workflow/handoff/lib/handoff.sh"; check "fixture: runtime names github-pr but not handoff-author"
  out="$(si "$H5" "$nr")"; rc=$?
  [[ "$rc" == 0 ]] && grep -q 'handoff runtime' <<<"$out" && grep -qF 'github-pr' <<<"$out" && grep -qF 'scripts/handoff/install.sh' <<<"$out"
  check "a runtime still naming github-pr warns and names the upgrade command" || printf '       %s\n' "(rc=$rc) ($out)"
  out="$(si "$H2" "$nr")"; rc=$?
  [[ "$rc" == 0 ]] && ! grep -q 'handoff runtime' <<<"$out"; check "a runtime naming repo-pr gives no runtime warning" || printf '       %s\n' "($out)"
  out="$(si "$H3" "$nr")"; rc=$?
  [[ "$rc" == 0 ]] && ! grep -q 'handoff runtime' <<<"$out"; check "no installed runtime still gives no runtime warning" || printf '       %s\n' "($out)"

  # Upgrade in the documented order: old runtime and old skills → runtime installer → project installer.
  H4="$tmp/si-home-upgrade"; old_rt "$H4"; up="$tmp/si-upgrade"; git init -q -b main "$up"
  mkdir -p "$up/.claude/agents"; printf -- '---\nname: github-pr-agent\n---\nauthor_file=<old>\n' > "$up/.claude/agents/github-pr-agent.md"
  HOME="$H4" bash "$ROOT/scripts/handoff/install.sh" >/dev/null 2>&1
  out="$(si "$H4" "$up")"; rc=$?
  rendered="$(HOME="$H4" bash -c 'source "$HOME/.config/wk-workflow/handoff/lib/handoff.sh" && ho_render "p {author}" c h 1 r local codex gpt-6.1-sol' 2>/dev/null)"
  agents_ok=1
  for f in "$up/.claude/agents/repo-pr-agent.md" "$up/.claude/agents/repo-issue-agent.md" \
           "$up/.codex/agents/repo-pr-agent.toml" "$up/.codex/agents/repo-issue-agent.toml"; do
    grep -qF 'tool=<' "$f" 2>/dev/null && grep -qF 'model=<' "$f" && ! grep -q 'author_file' "$f" || agents_ok=0
  done
  [[ "$rc" == 0 ]] && ! grep -qE 'handoff runtime|loop is in progress' <<<"$out" \
    && grep -qF '啟動時的工具是 Codex、範本 model 是 gpt-6.1-sol' <<<"$rendered" && ! grep -q 'handoff-author' <<<"$rendered" \
    && [[ "$agents_ok" == 1 ]]; check "upgrading the runtime and then the skills gives no warning, the new prompt and the tool/model agents" || printf '       %s\n' "($out)" "($rendered)"

  # roles.example.yaml carries the confirmed defaults and parses.
  ex="$SKILL/roles.example.yaml"
  [[ -f "$ex" ]] && source "$KV" && [[ "$(kv_get "$ex" review.worktree)" == "shared" && "$(kv_get "$ex" finish.worktree)" == "shared" \
    && "$(kv_get "$ex" finish.trigger)" == "ask" && "$(kv_get "$ex" finish.delivery)" == "local" && "$(kv_get "$ex" max_rounds)" == "3" ]]; check "example templates default to shared worktrees, ask, local and 3 rounds"
  missing=""
  for role in implement review finish; do
    for k in harness model effort name prompt; do kv_get "$ex" "$role.$k" >/dev/null 2>&1 || missing="$missing $role.$k"; done
  done
  [[ -z "$missing" ]]; check "every role template sets harness, model, effort, name and prompt" || printf '       %s\n' "(missing:$missing)"
  n_author="$(grep -c '^  prompt: .*{author}' "$SKILL/roles.example.yaml")"
  [[ "$n_author" == 3 ]]; check "every example role prompt asks for the Author identity" || printf '       %s\n' "($n_author/3)"
  grep -q 'profile: handoff-net' "$SKILL/roles.example.yaml" && grep -q 'delivery: pr' "$SKILL/roles.example.yaml"; check "the example explains the Codex network profile for PR delivery"
  grep -q '^  prompt: .*最終版 Review' "$SKILL/roles.example.yaml" && grep -q '^  prompt: .*Closure' "$SKILL/roles.example.yaml"; check "the example finish prompt says PR delivery covers the final-version review and the Closure"
  grep -q '^  prompt: "\$openspec-commit.*直接同步主規格' "$SKILL/roles.example.yaml"; check "the example finish prompt says to sync main specs without asking"
  rp="$(grep '^  prompt: "\$change-impl-review' "$SKILL/roles.example.yaml")"
  grep -qF '交接迴圈第 {round} 輪' <<<"$rp" && grep -qF 'commit {head}' <<<"$rp" && grep -qF '.agent-handoff/{change}/reviews/' <<<"$rp" \
    && grep -qF '{report}' <<<"$rp" && grep -qF '{handoff_write} --change {change} --role review' <<<"$rp" && grep -q '由 handoff hook 通知' <<<"$rp" \
    && grep -q '不要自己傳訊' <<<"$rp" && ! grep -q 'PR' <<<"$rp"; check "the example review prompt names the loop round, commit, report directory, previous report and writer, sends no message and names no PR"
  prp="$(grep '^#   prompt: "/skill:change-impl-review' "$SKILL/roles.example.yaml")"
  [[ -n "$prp" && "${prp#'#   prompt: "/skill:'}" == "${rp#'  prompt: "$'}" ]]; check "the Pi review example says the same as the Codex one"
  # record-delegated-agent-attribution 3.1: implementers commit through git-commit-writer.
  ip="$(grep '^  prompt: "/openspec-apply-change' "$SKILL/roles.example.yaml")"
  grep -qF '/git-commit-writer' <<<"$ip" && grep -qF 'subject=feat({change}): <摘要>' <<<"$ip" \
    && grep -qF 'subject=fix({change}): address <review-id>' <<<"$ip" && ! grep -qF '本機 commit' <<<"$ip"
  check "the example implement prompt commits through /git-commit-writer with a subject, not a direct commit"
  pip="$(grep '^#   prompt: "/skill:openspec-apply-change' "$SKILL/roles.example.yaml")"
  [[ -z "$pip" ]] || { grep -qF '/skill:git-commit-writer' <<<"$pip" && ! grep -qF '本機 commit' <<<"$pip"; }
  check "a commented Pi implement example, if any, commits through /skill:git-commit-writer"
  # codex-rda-r01/F-01: a tool override rewrites the embedded commit skill call too, keeping both subjects.
  for ov in 'codex:gpt-x:high|$' 'pi:openai-codex/gpt-6.2-sol:high:subscription|/skill:'; do
    rf="$(mktemp)"; cp "$SKILL/roles.example.yaml" "$rf"
    op="$( (source "$ROOT/scripts/handoff/lib/handoff.sh" && ho_apply_override "$rf" implement "${ov%%|*}" && kv_get "$rf" implement.prompt) 2>&1)"
    sp="${ov#*|}"
    [[ "$op" == "${sp}openspec-apply-change "* ]] && grep -qF " ${sp}git-commit-writer " <<<"$op" && ! grep -qF ' /git-commit-writer ' <<<"$op" \
      && grep -qF 'subject=feat({change}): <摘要>' <<<"$op" && grep -qF 'subject=fix({change}): address <review-id>' <<<"$op"
    check "an implement override to ${ov%%:*} rewrites both skill calls to ${sp}<skill> and keeps the subjects" || printf '       %s\n' "($op)"
    rm -f "$rf"
  done
  # codex-rda-r02/F-01: only the recognized embedded skill switches; literal paths and variables stay.
  rt() { (source "$ROOT/scripts/handoff/lib/handoff.sh" && ho_retool "$@"); }
  out="$(rt claude codex prompt '/openspec-apply-change {change}。請先讀 /tmp 的報告與 /workspace，再用 /git-commit-writer 提交。')"
  [[ "$out" == '$openspec-apply-change {change}。請先讀 /tmp 的報告與 /workspace，再用 $git-commit-writer 提交。' ]]
  check "a tool switch keeps /tmp and /workspace and switches only the embedded commit skill" || printf '       %s\n' "($out)"
  out="$(rt codex claude prompt '$change-impl-review {change}：比對 $branch 與 $HOME 後，用 $git-commit-writer 提交。')"
  [[ "$out" == '/change-impl-review {change}：比對 $branch 與 $HOME 後，用 /git-commit-writer 提交。' ]]
  check "a tool switch keeps \$branch and switches only the embedded commit skill" || printf '       %s\n' "($out)"

finish_section install
