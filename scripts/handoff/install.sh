#!/usr/bin/env bash
# Install the agent handoff loop for the current user:
#   ~/.local/bin/handoff-start, handoff-finish, handoff-cleanup, handoff-set, handoff-doctor
#   ~/.config/wk-workflow/handoff/handoff-route, handoff-write, handoff-pi-trust and handoff_runtime/ (the Python runtime)
#   ~/.pi/agent/extensions/wk-handoff.ts (the Pi trigger)
#   the shared agent package, through scripts/agent/install.sh
# and register handoff-route as a Stop hook for Claude Code, Codex and Antigravity. Idempotent.
set -euo pipefail

require_python() {
  local version problem
  if ! command -v python3 >/dev/null 2>&1; then
    problem="the python3 command was not found"
  elif ! version="$(python3 -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])' 2>/dev/null)" ||
       [[ ! "$version" =~ ^([0-9]+)\.([0-9]+)\.[0-9]+$ ]]; then
    problem="could not determine the python3 version"
  elif (( 10#${BASH_REMATCH[1]} < 3 || (10#${BASH_REMATCH[1]} == 3 && 10#${BASH_REMATCH[2]} < 9) )); then
    problem="found python3 $version"
  else
    return 0
  fi
  printf '❌ Python 3.9 or later is required as python3 (%s)\n' "$problem" >&2
  return 1
}

require_python

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$SRC/../.." && pwd)"
BIN_DIR="$HOME/.local/bin"
HOME_DIR="$HOME/.config/wk-workflow/handoff"
HOOK_CMD="python3 \"$HOME_DIR/handoff-route\""
OLD_HOOK_CMD="bash ${HOOK_CMD#python3 }"

command -v jq >/dev/null 2>&1 || { echo "❌ jq is required" >&2; exit 1; }
# shellcheck source=../workflow/lib.sh
source "$REPO/scripts/workflow/lib.sh"

replace_old_stop_hook() {
  local file="$1" layout="$2" updated tmp
  [[ -f "$file" ]] || return 0
  # Let the existing registrars handle invalid JSON.
  jq empty "$file" 2>/dev/null || return 0
  updated="$(jq -s --arg layout "$layout" --arg old "$OLD_HOOK_CMD" --arg new "$HOOK_CMD" '
    def handlers:
      (if $layout == "agy" then .[] | objects | .Stop | arrays | .[]
       else .hooks | objects | .Stop | arrays | .[] | objects | .hooks | arrays | .[]
       end) | objects | select(.type == "command");
    if length != 1 or (.[0] | type) != "object" then empty else .[0] end
    | [path(handlers | select(.command == $old))] as $legacy
    | if ($legacy | length) == 0 then empty
      else
        [path(handlers | select(.command == $new))] as $current
        | setpath($legacy[0] + ["command"]; $new)
        | delpaths($legacy[1:] + $current)
      end
  ' "$file")"
  [[ -n "$updated" ]] || return 0
  tmp="$(mktemp "$file.XXXXXX")"
  trap 'rm -f "$tmp"' EXIT
  printf '%s\n' "$updated" > "$tmp"
  mv "$tmp" "$file"
  trap - EXIT
}

bash "$REPO/scripts/agent/install.sh"
mkdir -p "$BIN_DIR" "$HOME_DIR"
# Design D12, in this order: the Python runtime, the entries, then the bash runtime's leftovers. A rerun
# converges to a fresh install: handoff_runtime/ is replaced whole, so truncated or stale files do not survive.
rm -rf "$HOME_DIR/handoff_runtime"
(cd "$SRC" && find handoff_runtime -name '*.py') | while IFS= read -r f; do
  mkdir -p "$HOME_DIR/$(dirname "$f")" && install -m 0644 "$SRC/$f" "$HOME_DIR/$f" || exit 1
done
install -m 0755 "$SRC/handoff-start" "$BIN_DIR/handoff-start"
install -m 0755 "$SRC/handoff-finish" "$BIN_DIR/handoff-finish"
install -m 0755 "$SRC/handoff-cleanup" "$BIN_DIR/handoff-cleanup"
install -m 0755 "$SRC/handoff-set" "$BIN_DIR/handoff-set"
# handoff-role was renamed handoff-set, with no alias.
rm -f "$BIN_DIR/handoff-role"
install -m 0755 "$SRC/handoff-doctor" "$BIN_DIR/handoff-doctor"
install -m 0755 "$SRC/handoff-route" "$HOME_DIR/handoff-route"
install -m 0755 "$SRC/handoff-write" "$HOME_DIR/handoff-write"
install -m 0755 "$SRC/handoff-pi-trust" "$HOME_DIR/handoff-pi-trust"
rm -f "$HOME_DIR/lib/handoff.sh" "$HOME_DIR/lib/kv.sh"
rmdir "$HOME_DIR/lib" 2>/dev/null || true
echo "  ✓ Installed handoff-start, handoff-finish, handoff-cleanup, handoff-set and handoff-doctor in $BIN_DIR"
echo "  ✓ Installed handoff-route and handoff-write in $HOME_DIR"
PI_EXT_DIR="$HOME/.pi/agent/extensions"
mkdir -p "$PI_EXT_DIR"
install -m 0644 "$SRC/pi/wk-handoff.ts" "$PI_EXT_DIR/wk-handoff.ts"
echo "  ✓ Installed the Pi trigger $PI_EXT_DIR/wk-handoff.ts"

# Codex profile for roles that need network access. Codex's default
# workspace-write sandbox has no network; this profile is used only when a role names it.
NET_PROFILE="$HOME/.codex/handoff-net.config.toml"
if [[ ! -e "$NET_PROFILE" ]]; then
  mkdir -p "$HOME/.codex"
  cat > "$NET_PROFILE" <<'TOML'
# Created by wk-agent-ops scripts/handoff/install.sh. Selected by "profile: handoff-net"
# in .agent-handoff/roles.yaml; plain Codex sessions do not use it.
sandbox_mode = "workspace-write"

[sandbox_workspace_write]
network_access = true
TOML
  echo "  ✓ Created Codex profile $NET_PROFILE (workspace-write with network)"
fi

replace_old_stop_hook "$HOME/.claude/settings.json" settings
_register_settings_hook "$HOME/.claude/settings.json" "Stop" "" "$HOOK_CMD"
replace_old_stop_hook "$HOME/.codex/hooks.json" settings
_register_settings_hook "$HOME/.codex/hooks.json" "Stop" "" "$HOOK_CMD" "Agent 交接派送"

AGY_HOOKS="$HOME/.gemini/config/hooks.json"
agy_target="$AGY_HOOKS"
if [[ -L "$AGY_HOOKS" ]]; then
  if ! agy_target="$(command -p readlink -f -n -- "$AGY_HOOKS" 2>/dev/null && printf '.')" ||
     [[ ! -f "${agy_target%.}" ]]; then
    echo "Cannot resolve Antigravity hook symlink $AGY_HOOKS to an existing file" >&2
    exit 1
  fi
  agy_target="${agy_target%.}"
fi
replace_old_stop_hook "$agy_target" agy
agy_hooks='{}'
if [[ -e "$agy_target" ]]; then
  agy_hooks="$(cat "$agy_target")"
fi
# Empty output means the file already has a registration, even under a different group name.
agy_updated="$(jq -s --arg cmd "$HOOK_CMD" '
  if length != 1 or (.[0] | type) != "object" then error("expected one hooks object") else .[0] end
  | if any(.[] | objects | .Stop | arrays | .[] | objects | .command | strings; contains("handoff-route")) then empty
    elif has("agent-handoff") and (.["agent-handoff"] | type) != "object" then
      error("agent-handoff must be an object")
    elif (.["agent-handoff"] // {} | has("Stop")) and (.["agent-handoff"].Stop | type) != "array" then
      error("agent-handoff.Stop must be an array")
    else .["agent-handoff"].Stop += [{type:"command", command:$cmd, timeout:10}]
    end
' <<<"$agy_hooks")" || { echo "Cannot register Antigravity Stop hook in $AGY_HOOKS" >&2; exit 1; }
if [[ -z "$agy_updated" ]]; then
  echo "  ✓ Antigravity Stop hook 已登記，未變更"
else
  mkdir -p "$(dirname "$agy_target")"
  agy_tmp="$(mktemp "$agy_target.XXXXXX")"
  trap 'rm -f "$agy_tmp"' EXIT
  printf '%s\n' "$agy_updated" > "$agy_tmp"
  mv "$agy_tmp" "$agy_target"
  trap - EXIT
  echo "  ✓ 已登記 Antigravity Stop hook（群組 agent-handoff）"
fi

cat <<'MSG'

Next steps:
  • Codex: open a new Codex session, find the Stop hook "Agent 交接派送" in /hooks, and
    trust and enable it again whenever it is new or its definition changed (for example, a
    name was added). This installer does not change Codex trust or enable state.
  • Hooks load when a session starts: sessions opened before this install do not route.
    Pi: run /reload (or restart) in Pi sessions opened before this install.
  • Antigravity：之前開的 agy session 不會派送，請開新 session。
  • Pi roles: run /trust in Pi once in the repository's main worktree; handoff worktrees of a
    trusted repository are then trusted automatically, for that session only.
  • Each repository needs the wk-agent-ops project installer (scripts/skills/install.sh)
    for the agent-handoff skill, the /.agent-handoff/ ignore rule and roles.yaml.
MSG
