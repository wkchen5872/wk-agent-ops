#!/usr/bin/env bash
# Install the shared agent package for the current user:
#   ~/.config/wk-workflow/agent/agent_runtime/ (the Python package)
#   ~/.local/bin/agent-start
#   ~/.local/bin/herdr-attach-repo
# scripts/handoff/install.sh runs this first. Idempotent: agent_runtime/ is replaced whole, or left as it was when a copy fails.
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="$HOME/.local/bin"
HOME_DIR="$HOME/.config/wk-workflow/agent"

mkdir -p "$BIN_DIR" "$HOME_DIR"
# Copy into a staging directory first, so a failed copy leaves the installed package (and handoff, which loads it)
# as it was; then swap it in.
stage="$(mktemp -d "$HOME_DIR/.agent_runtime.XXXXXX")"
trap 'rm -rf "$stage"' EXIT
(cd "$SRC" && find agent_runtime -name '*.py') | while IFS= read -r f; do
  mkdir -p "$stage/$(dirname "$f")" && install -m 0644 "$SRC/$f" "$stage/$f" || exit 1
done
# A swap that stopped half-way left the last working package as agent_runtime.old: put it back first.
if [[ ! -e "$HOME_DIR/agent_runtime" && -d "$HOME_DIR/agent_runtime.old" ]]; then
  mv "$HOME_DIR/agent_runtime.old" "$HOME_DIR/agent_runtime"
fi
rm -rf "$HOME_DIR/agent_runtime.old"
if [[ -e "$HOME_DIR/agent_runtime" ]]; then mv "$HOME_DIR/agent_runtime" "$HOME_DIR/agent_runtime.old"; fi
if ! mv "$stage/agent_runtime" "$HOME_DIR/agent_runtime"; then
  if [[ -d "$HOME_DIR/agent_runtime.old" ]]; then mv "$HOME_DIR/agent_runtime.old" "$HOME_DIR/agent_runtime"; fi
  echo "❌ cannot move the new agent_runtime into $HOME_DIR; the installed one is kept" >&2
  exit 1
fi
rm -rf "$HOME_DIR/agent_runtime.old"
install -m 0755 "$SRC/agent-start" "$BIN_DIR/agent-start"
install -m 0755 "$SRC/herdr-attach-repo" "$BIN_DIR/herdr-attach-repo"
echo "  ✓ Installed agent_runtime in $HOME_DIR, agent-start and herdr-attach-repo in $BIN_DIR"
