#!/usr/bin/env bash
# Verifies the repo unified on plural .agents/ (no singular .agent/ remains live), that
# install.sh lands workflows/rules in .agents/, and that retired managed rules are removed.
# Maps to spec tooling-target-scope "Rules 必須同時送達" scenarios.
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CLAUDE_ENTRYPOINT="$ROOT/template/common/.claude/commands/opsx/commit.md"
ANTIGRAVITY_ENTRYPOINT="$ROOT/template/common/.agents/workflows/opsx-commit.md"
CLAUDE_COMMIT_AGENT="$ROOT/template/common/.claude/agents/git-commit-writer-agent.md"
CLAUDE_DOC_AGENT="$ROOT/template/common/.claude/agents/doc-updater-agent.md"
CODEX_COMMIT_AGENT="$ROOT/template/common/.codex/agents/git-commit-writer-agent.toml"
CODEX_DOC_AGENT="$ROOT/template/common/.codex/agents/doc-updater-agent.toml"
fail=0
ok(){ printf '  ok   %s\n' "$1"; }
bad(){ printf '  FAIL %s\n' "$1"; fail=1; }

# Language profiles now install testland/qa skills. Keep this structural test
# offline; command details are covered by test_mutation_skills.sh.
FAKE_NPX_DIR="$(mktemp -d)"
trap 'rm -rf "$FAKE_NPX_DIR"' EXIT
printf '%s\n' '#!/usr/bin/env bash' 'exit 0' > "$FAKE_NPX_DIR/npx"
chmod +x "$FAKE_NPX_DIR/npx"

# 1.2 — no live singular .agent/ reference ( .agents/ does NOT match \.agent/ )
grep -qE '\.agent/' "$ROOT/scripts/skills/install.sh" && bad "install.sh has no singular .agent/" || ok "install.sh has no singular .agent/"
grep -qE '\.agent/' "$ROOT/AGENTS.md"                  && bad "root AGENTS.md has no singular .agent/" || ok "root AGENTS.md has no singular .agent/"
# Main spec correctness (openspec/specs/tooling-target-scope) is enforced by the delta +
# sync-at-archive, not by this apply-time check.

# 1.1 — install is non-no-op into .agents/
T="$(mktemp -d)"; ( cd "$T" && git init -q )
mkdir -p "$T/.claude/rules" "$T/.agents/rules" \
  "$T/.claude/skills/entropy-check" "$T/.agents/skills/entropy-check" \
  "$T/.claude/agents" "$T/.codex/agents" \
  "$T/.codex/skills/openspec-existing" "$T/openspec"
touch "$T/.claude/rules/openspec-commits.md" "$T/.agents/rules/openspec-commits.md"
touch "$T/.claude/skills/entropy-check/SKILL.md" \
  "$T/.agents/skills/entropy-check/SKILL.md" \
  "$T/.codex/skills/openspec-existing/SKILL.md" "$T/openspec/.entropy-state"
printf 'user-setting = true\n' > "$T/.codex/config.toml"
printf 'legacy\n' > "$T/.claude/agents/git-commit-writer.md"
printf 'legacy\n' > "$T/.claude/agents/doc-updater.md"
printf 'legacy\n' > "$T/.codex/agents/git-commit-writer.toml"
printf 'legacy\n' > "$T/.codex/agents/doc-updater.toml"
printf 'keep-custom\n' > "$T/.claude/agents/custom-agent.md"
printf 'keep-custom\n' > "$T/.codex/agents/custom-agent.toml"
printf 'keep-me\nopenspec/.entropy-state\n' > "$T/.gitignore"
PATH="$FAKE_NPX_DIR:$PATH" bash "$ROOT/scripts/skills/install.sh" --target "$T" python > "$FAKE_NPX_DIR/first.log" 2>&1 \
  && ok "first install succeeds" || bad "first install succeeds"
[[ -n "$(ls -A "$T/.agents/workflows" 2>/dev/null)" ]] && ok ".agents/workflows populated" || bad ".agents/workflows populated"
[[ -n "$(ls -A "$T/.agents/rules" 2>/dev/null)" ]]     && ok ".agents/rules populated"     || bad ".agents/rules populated"
cmp -s "$CLAUDE_ENTRYPOINT" "$T/.claude/commands/opsx/commit.md" \
  && ok "Claude commit entrypoint copied exactly" || bad "Claude commit entrypoint copied exactly"
cmp -s "$ANTIGRAVITY_ENTRYPOINT" "$T/.agents/workflows/opsx-commit.md" \
  && ok "Antigravity commit entrypoint copied exactly" || bad "Antigravity commit entrypoint copied exactly"
[[ ! -d "$T/.agent" ]] && ok "no singular .agent/ dir created" || bad "no singular .agent/ dir created"
cmp -s "$CLAUDE_COMMIT_AGENT" "$T/.claude/agents/git-commit-writer-agent.md" \
  && ok "Claude commit agent copied exactly" || bad "Claude commit agent copied exactly"
cmp -s "$CLAUDE_DOC_AGENT" "$T/.claude/agents/doc-updater-agent.md" \
  && ok "Claude doc agent copied exactly" || bad "Claude doc agent copied exactly"
cmp -s "$CODEX_COMMIT_AGENT" "$T/.codex/agents/git-commit-writer-agent.toml" \
  && ok "Codex commit agent copied exactly" || bad "Codex commit agent copied exactly"
cmp -s "$CODEX_DOC_AGENT" "$T/.codex/agents/doc-updater-agent.toml" \
  && ok "Codex doc agent copied exactly" || bad "Codex doc agent copied exactly"
for agent in "$CODEX_COMMIT_AGENT" "$CODEX_DOC_AGENT"; do
  if grep -q '^name = ' "$agent" \
    && grep -q '^description = ' "$agent" \
    && grep -q '^developer_instructions = ' "$agent"; then
    ok "$(basename "$agent") has required Codex fields"
  else
    bad "$(basename "$agent") has required Codex fields"
  fi
done
grep -q '^name = "git-commit-writer-agent"$' "$CODEX_COMMIT_AGENT" 2>/dev/null \
  && ok "Codex commit agent name matches filename" || bad "Codex commit agent name matches filename"
grep -q '^name = "doc-updater-agent"$' "$CODEX_DOC_AGENT" 2>/dev/null \
  && ok "Codex doc agent name matches filename" || bad "Codex doc agent name matches filename"
grep -q '^model = "gpt-5.6-luna"$' "$CODEX_COMMIT_AGENT" 2>/dev/null \
  && grep -q '^model_reasoning_effort = "medium"$' "$CODEX_COMMIT_AGENT" 2>/dev/null \
  && ok "Codex commit agent model configured" || bad "Codex commit agent model configured"
grep -q '^model = "gpt-5.6-terra"$' "$CODEX_DOC_AGENT" 2>/dev/null \
  && grep -q '^model_reasoning_effort = "medium"$' "$CODEX_DOC_AGENT" 2>/dev/null \
  && ok "Codex doc agent model configured" || bad "Codex doc agent model configured"
if [[ "$(cat "$T/.codex/config.toml")" == "user-setting = true" \
  && -f "$T/.codex/skills/openspec-existing/SKILL.md" ]]; then
  ok "unrelated Codex content preserved"
else
  bad "unrelated Codex content preserved"
fi
if [[ ! -e "$T/.claude/agents/git-commit-writer.md" \
  && ! -e "$T/.claude/agents/doc-updater.md" \
  && ! -e "$T/.codex/agents/git-commit-writer.toml" \
  && ! -e "$T/.codex/agents/doc-updater.toml" ]]; then
  ok "obsolete managed agent names removed"
else
  bad "obsolete managed agent names removed"
fi
if [[ "$(cat "$T/.claude/agents/custom-agent.md")" == "keep-custom" \
  && "$(cat "$T/.codex/agents/custom-agent.toml")" == "keep-custom" ]]; then
  ok "unrelated custom agents preserved"
else
  bad "unrelated custom agents preserved"
fi
[[ ! -e "$T/.claude/rules/openspec-commits.md" && ! -e "$T/.agents/rules/openspec-commits.md" ]] \
  && ok "retired openspec commit rule removed" || bad "retired openspec commit rule removed"
if [[ ! -e "$T/.claude/skills/entropy-check" \
  && ! -e "$T/.agents/skills/entropy-check" \
  && ! -e "$T/openspec/.entropy-state" ]]; then
  ok "retired entropy artifacts removed"
else
  bad "retired entropy artifacts removed"
fi
# .gitignore is checked property by property. The installer both removes the retired
# entropy rule and appends the Work Item records rule, so an exact-equality assertion
# on the whole file would fail even when every required property holds.
if grep -qxF 'keep-me' "$T/.gitignore" \
  && ! grep -qxF 'openspec/.entropy-state' "$T/.gitignore" \
  && [[ "$(grep -cxF '/work-items/WI-*/' "$T/.gitignore" | tr -d ' ')" == 1 ]]; then
  ok "unrelated ignore kept, retired rule removed, Work Item rule added once"
else
  bad "unrelated ignore kept, retired rule removed, Work Item rule added once"
fi
if git -C "$T" check-ignore -q --no-index -- 'work-items/WI-20260101-x/README.md' \
  && ! git -C "$T" check-ignore -q --no-index -- 'work-items/AGENTS.md'; then
  ok "records effectively ignored and convention trackable"
else
  bad "records effectively ignored and convention trackable"
fi
PATH="$FAKE_NPX_DIR:$PATH" bash "$ROOT/scripts/skills/install.sh" --target "$T" python > "$FAKE_NPX_DIR/second.log" 2>&1 \
  && ok "second install succeeds" || bad "second install succeeds"
if ! grep -Fq 'removed retired ' "$FAKE_NPX_DIR/second.log" \
  && [[ "$(cat "$T/.claude/agents/custom-agent.md")" == "keep-custom" \
    && "$(cat "$T/.codex/agents/custom-agent.toml")" == "keep-custom" \
    && "$(cat "$T/.codex/config.toml")" == "user-setting = true" ]]; then
  ok "second install has no further retirements and keeps custom content"
else
  bad "second install has no further retirements and keeps custom content"
fi
rm -rf "$T"

T="$FAKE_NPX_DIR/linked-retirements"
kept="$FAKE_NPX_DIR/kept"
mkdir -p "$T/.claude/agents" "$T/.claude/rules" "$T/.agents/rules" "$T/.agents/skills/entropy-check" \
  "$T/.codex" "$T/openspec" "$kept/codex" "$kept/skills/entropy-check"
git -C "$T" init -q
printf 'keep-agent\n' > "$kept/agent.md"
printf 'keep-codex\n' > "$kept/codex/git-commit-writer.toml"
printf 'keep-doc-updater\n' > "$kept/codex/doc-updater.toml"
printf 'keep-rule\n' > "$kept/rule.md"
printf 'keep-entropy\n' > "$kept/skills/entropy-check/SKILL.md"
ln -s "$kept/agent.md" "$T/.claude/agents/git-commit-writer.md"
ln -s "$kept/codex" "$T/.codex/agents"
ln -s "$kept/rule.md" "$T/.claude/rules/openspec-commits.md"
ln -s "$kept/rule.md" "$T/.agents/rules/openspec-commits.md"
ln -s "$kept/skills" "$T/.claude/skills"
ln -s "$kept/missing" "$T/openspec/.entropy-state"
touch "$T/.claude/agents/doc-updater.md"
linked_log="$FAKE_NPX_DIR/linked.log"
bash "$ROOT/scripts/skills/install.sh" --target "$T" > "$linked_log" 2>&1 \
  && ok "install with linked legacy paths succeeds" || bad "install with linked legacy paths succeeds"
for pair in \
  '.claude/agents/git-commit-writer.md agent.md' '.codex/agents codex' \
  '.claude/rules/openspec-commits.md rule.md' '.agents/rules/openspec-commits.md rule.md' \
  '.claude/skills skills' 'openspec/.entropy-state missing'; do
  rel="${pair% *}"
  [[ "$(readlink "$T/$rel")" == "$kept/${pair##* }" ]] \
    && ok "$rel keeps its link target" || bad "$rel keeps its link target"
done
for pair in \
  '.claude/agents/git-commit-writer.md .claude/agents/git-commit-writer.md' \
  '.codex/agents/git-commit-writer.toml .codex/agents' '.codex/agents/doc-updater.toml .codex/agents' \
  '.claude/rules/openspec-commits.md .claude/rules/openspec-commits.md' \
  '.agents/rules/openspec-commits.md .agents/rules/openspec-commits.md' \
  '.claude/skills/entropy-check .claude/skills' 'openspec/.entropy-state openspec/.entropy-state'; do
  rel="${pair% *}"
  grep -Fq "left $rel in place: ${pair##* } is a symlink" "$linked_log" \
    && ok "$rel reports its protection" || bad "$rel reports its protection"
done
if [[ "$(cat "$kept/agent.md")" == "keep-agent" \
  && "$(cat "$kept/codex/git-commit-writer.toml")" == "keep-codex" \
  && "$(cat "$kept/codex/doc-updater.toml")" == "keep-doc-updater" \
  && "$(cat "$kept/rule.md")" == "keep-rule" \
  && "$(cat "$kept/skills/entropy-check/SKILL.md")" == "keep-entropy" ]]; then
  ok "linked agent, rule and entropy content is retained"
else
  bad "linked agent, rule and entropy content is retained"
fi
[[ ! -e "$T/.claude/agents/doc-updater.md" && ! -e "$T/.agents/skills/entropy-check" ]] \
  && ok "ordinary agent and entropy paths still retire in a mixed install" \
  || bad "ordinary agent and entropy paths still retire in a mixed install"

T="$FAKE_NPX_DIR/referenced-retirements"
mkdir -p "$T/.claude/agents" "$T/.claude/skills/entropy-check" "$T/.claude/skills/mutation-check" \
  "$T/.codex/agents" "$T/.agents/skills/entropy-check" "$T/.agents/skills/mutation-check" "$T/openspec"
git -C "$T" init -q
printf 'agent-content\n' > "$T/.claude/agents/doc-updater.md"
printf 'entropy-content\n' > "$T/.claude/skills/entropy-check/notes"
printf 'mutation-content\n' > "$T/.claude/skills/mutation-check/notes"
ln -s doc-updater.md "$T/.claude/agents/git-commit-writer.md"
ln -s ../.claude/skills/entropy-check/notes "$T/openspec/.entropy-state"
ln -s ../../openspec/mutation-reference "$T/.agents/skills/mutation-setup"
ln -s "$T/.claude//skills/mutation-check/notes" "$T/openspec/mutation-reference"
touch "$T/.codex/agents/doc-updater.toml"
reference_log="$FAKE_NPX_DIR/referenced.log"
bash "$ROOT/scripts/skills/install.sh" --target "$T" > "$reference_log" 2>&1 \
  && ok "install with referenced retirement targets succeeds" || bad "install with referenced retirement targets succeeds"
for reference in \
  '.claude/agents/git-commit-writer.md doc-updater.md agent-content .claude/agents/doc-updater.md' \
  'openspec/.entropy-state ../.claude/skills/entropy-check/notes entropy-content .claude/skills/entropy-check' \
  '.agents/skills/mutation-setup ../../openspec/mutation-reference mutation-content .claude/skills/mutation-check'; do
  read -r link destination content cleanup <<< "$reference"
  if [[ "$(readlink "$T/$link")" == "$destination" && "$(cat "$T/$link")" == "$content" ]]; then
    ok "$link keeps its destination and content"
  else
    bad "$link keeps its destination and content"
  fi
  grep -Fq "left $cleanup in place: it is needed by symlink $link." "$reference_log" \
    && ok "$cleanup reports the referring symlink" || bad "$cleanup reports the referring symlink"
done
[[ ! -e "$T/.codex/agents/doc-updater.toml" && ! -e "$T/.agents/skills/entropy-check" \
  && ! -e "$T/.agents/skills/mutation-check" ]] \
  && ok "unrelated retirements still complete" || bad "unrelated retirements still complete"

old_rule=rules/openspec-commits.md
old_entropy=skills/entropy-check
for transition in added replaced; do
  T="$FAKE_NPX_DIR/mirror-$transition"
  mkdir -p "$T/.claude/rules" "$T/.agents/rules" "$T/.claude/$old_entropy" "$T/.agents/$old_entropy"
  git -C "$T" init -q
  printf 'claude-notes\n' > "$T/.claude/$old_entropy/notes"
  printf 'agents-notes\n' > "$T/.agents/$old_entropy/notes"
  if [[ "$transition" == added ]]; then
    ln -s "../$old_entropy/notes" "$T/.claude/$old_rule"
  else
    printf 'ordinary rule\n' > "$T/.claude/$old_rule"
    ln -s "../$old_entropy/notes" "$T/.agents/$old_rule"
  fi
  mirror_log="$FAKE_NPX_DIR/mirror-$transition.log"
  bash "$ROOT/scripts/skills/install.sh" --target "$T" > "$mirror_log" 2>&1 \
    && ok "install with $transition mirror link succeeds" || bad "install with $transition mirror link succeeds"
  mirror_warning="left .agents/$old_entropy in place: it is needed by symlink .agents/$old_rule."
  if [[ "$transition" == added ]]; then
    if [[ "$(readlink "$T/.agents/$old_rule")" == "../$old_entropy/notes" \
      && "$(cat "$T/.agents/$old_rule")" == agents-notes && "$(cat "$T/.claude/$old_rule")" == claude-notes ]]; then
      ok "mirrored rule link and both references survive"
    else
      bad "mirrored rule link and both references survive"
    fi
    grep -Fq "$mirror_warning" "$mirror_log" \
      && ok "added mirror link is reported as an entropy dependency" || bad "added mirror link is reported as an entropy dependency"
  else
    [[ ! -e "$T/.agents/$old_entropy" && ! -L "$T/.agents/$old_rule" && ! -e "$T/.agents/$old_rule" ]] \
      && ok "replaced mirror link no longer prevents entropy cleanup" || bad "replaced mirror link no longer prevents entropy cleanup"
    if grep -Fq "$mirror_warning" "$mirror_log"; then bad "replaced mirror link still reported as a dependency"; fi
  fi
done

mutation_link=.agents/skills/mutation-setup
mutation_dependency=.claude/skills/mutation-check
mutation_warning="left $mutation_dependency in place: it is needed by symlink $mutation_link."
for kind in plain trailing-newline; do
  relay=relay
  if [[ "$kind" == trailing-newline ]]; then relay+=$'\n'; fi
  T="$FAKE_NPX_DIR/mutation-$kind"
  mkdir -p "$T/.agents/skills" "$T/$mutation_dependency" "$T/openspec"
  git -C "$T" init -q
  printf 'mutation notes\n' > "$T/$mutation_dependency/notes"
  ln -s "../../openspec/$relay" "$T/$mutation_link"
  ln -s "../$mutation_dependency/notes" "$T/openspec/$relay"
  newline_log="$FAKE_NPX_DIR/mutation-$kind.log"
  bash "$ROOT/scripts/skills/install.sh" --target "$T" > "$newline_log" 2>&1 \
    && ok "$kind link install succeeds" || bad "$kind link install succeeds"
  if [[ "$(readlink -n "$T/$mutation_link" && printf '.')" == "../../openspec/$relay." \
    && "$(readlink -n "$T/openspec/$relay")" == "../$mutation_dependency/notes" \
    && "$(cat "$T/$mutation_link")" == 'mutation notes' ]]; then
    ok "$kind link keeps exact target and content"
  else
    bad "$kind link keeps exact target and content"
  fi
  grep -Fq "$mutation_warning" "$newline_log" \
    && ok "$kind link is reported as a mutation dependency" || bad "$kind link is reported as a mutation dependency"
done

FAIL_READLINK_DIR="$FAKE_NPX_DIR/readlink-failure"
mkdir -p "$FAIL_READLINK_DIR"
cat > "$FAIL_READLINK_DIR/readlink" <<'EOF'
#!/usr/bin/env bash
printf '%s' "$READLINK_PARTIAL"
printf 'injected readlink failure\n' >&2
exit 67
EOF
chmod +x "$FAIL_READLINK_DIR/readlink"
T="$FAKE_NPX_DIR/mutation-plain"
mkdir -p "$T/.claude/agents"
touch "$T/.claude/agents/doc-updater.md"
for partial in '' relay; do
  READLINK_PARTIAL="$partial" PATH="$FAIL_READLINK_DIR:$PATH" \
    bash "$ROOT/scripts/skills/install.sh" --target "$T" > "$FAKE_NPX_DIR/readlink-error.log" 2>&1
  status=$?
  if [[ "$status" -ne 0 && -f "$T/.claude/agents/doc-updater.md" && "$(cat "$T/$mutation_link")" == 'mutation notes' ]] \
    && grep -Fq 'injected readlink failure' "$FAKE_NPX_DIR/readlink-error.log"; then
    ok "readlink error stops cleanup with ${#partial} output bytes"
  else
    bad "readlink error stops cleanup with ${#partial} output bytes"
  fi
done

# Leave one operand in place and fail while forwarding any other operands.
FAIL_RM_DIR="$FAKE_NPX_DIR/remove-failure"
mkdir -p "$FAIL_RM_DIR"
cat > "$FAIL_RM_DIR/rm" <<'EOF'
#!/usr/bin/env bash
status=0
args=()
for arg in "$@"; do
  if [[ "$arg" == "$LEGACY_TEST_FAIL_PATH" ]]; then
    printf 'injected removal failure: %s\n' "$arg" >&2
    status=1
  else
    args+=("$arg")
  fi
done
"$LEGACY_TEST_REAL_RM" "${args[@]}" || status=$?
exit "$status"
EOF
chmod +x "$FAIL_RM_DIR/rm"
for batch in \
  'agent .claude/agents/git-commit-writer.md .claude/agents/doc-updater.md' \
  'rule .claude/rules/openspec-commits.md .agents/rules/openspec-commits.md' \
  'entropy .claude/skills/entropy-check .agents/skills/entropy-check' \
  'mutation .claude/skills/mutation-setup .claude/skills/mutation-check'; do
  read -r label first later <<< "$batch"
  T="$FAKE_NPX_DIR/failing-$label"
  mkdir -p "$T/$(dirname "$first")" "$T/$(dirname "$later")"
  git -C "$T" init -q
  if [[ "$first" == */skills/* ]]; then
    mkdir -p "$T/$first" "$T/$later"
    touch "$T/$first/fixture" "$T/$later/fixture"
  else
    touch "$T/$first" "$T/$later"
  fi
  failed_path="$(cd "$T" && pwd -P)/$first"
  failure_log="$FAKE_NPX_DIR/$label-failure.log"
  LEGACY_TEST_FAIL_PATH="$failed_path" LEGACY_TEST_REAL_RM="$(command -v rm)" PATH="$FAIL_RM_DIR:$PATH" \
    bash "$ROOT/scripts/skills/install.sh" --target "$T" > "$failure_log" 2>&1
  status=$?
  if [[ "$status" -eq 1 && -e "$T/$first" ]] && grep -Fq "injected removal failure: $failed_path" "$failure_log"; then
    ok "$label batch reports and returns the removal failure"
  else
    bad "$label batch reports and returns the removal failure"
  fi
  [[ ! -e "$T/$later" ]] \
    && ok "$label batch still removes a later ordinary path" || bad "$label batch still removes a later ordinary path"
done

# Linked worktrees use a .git file and share the repository hooks path.
WT_REPO="$(mktemp -d)"
WT_TARGET="${WT_REPO}-linked"
git -C "$WT_REPO" init -q
git -C "$WT_REPO" \
  -c user.name="Installer Test" \
  -c user.email="installer-test@example.invalid" \
  -c commit.gpgsign=false \
  commit --allow-empty -qm "baseline"
git -C "$WT_REPO" worktree add -q -b installer-test "$WT_TARGET"

if PATH="$FAKE_NPX_DIR:$PATH" bash "$ROOT/scripts/skills/install.sh" --target "$WT_TARGET" python >/dev/null 2>&1; then
  ok "linked worktree accepted as repository root"
else
  bad "linked worktree accepted as repository root"
fi
cmp -s "$CLAUDE_ENTRYPOINT" "$WT_TARGET/.claude/commands/opsx/commit.md" \
  && ok "linked worktree receives Claude entrypoint" || bad "linked worktree receives Claude entrypoint"
cmp -s "$ANTIGRAVITY_ENTRYPOINT" "$WT_TARGET/.agents/workflows/opsx-commit.md" \
  && ok "linked worktree receives Antigravity entrypoint" || bad "linked worktree receives Antigravity entrypoint"
WT_HOOKS="$(git -C "$WT_TARGET" rev-parse --git-path hooks)"
cmp -s "$ROOT/template/python/hooks/pre-commit" "$WT_HOOKS/pre-commit" \
  && ok "linked worktree profile hook uses Git hooks path" || bad "linked worktree profile hook uses Git hooks path"

mkdir -p "$WT_TARGET/nested"
if bash "$ROOT/scripts/skills/install.sh" --target "$WT_TARGET/nested" >/dev/null 2>&1; then
  bad "repository subdirectory rejected as install target"
else
  ok "repository subdirectory rejected as install target"
fi

git -C "$WT_REPO" worktree remove --force "$WT_TARGET" >/dev/null 2>&1
rm -rf "$WT_REPO"

cmp -s "$CLAUDE_ENTRYPOINT" "$ROOT/.claude/commands/opsx/commit.md" \
  && ok "repository Claude commit entrypoint synchronized" || bad "repository Claude commit entrypoint synchronized"
cmp -s "$ANTIGRAVITY_ENTRYPOINT" "$ROOT/.agents/workflows/opsx-commit.md" \
  && ok "repository Antigravity commit entrypoint synchronized" || bad "repository Antigravity commit entrypoint synchronized"
cmp -s "$CLAUDE_COMMIT_AGENT" "$ROOT/.claude/agents/git-commit-writer-agent.md" \
  && ok "repository Claude commit agent synchronized" || bad "repository Claude commit agent synchronized"
cmp -s "$CLAUDE_DOC_AGENT" "$ROOT/.claude/agents/doc-updater-agent.md" \
  && ok "repository Claude doc agent synchronized" || bad "repository Claude doc agent synchronized"
cmp -s "$CODEX_COMMIT_AGENT" "$ROOT/.codex/agents/git-commit-writer-agent.toml" \
  && ok "repository Codex commit agent synchronized" || bad "repository Codex commit agent synchronized"
cmp -s "$CODEX_DOC_AGENT" "$ROOT/.codex/agents/doc-updater-agent.toml" \
  && ok "repository Codex doc agent synchronized" || bad "repository Codex doc agent synchronized"
DOC_SKILL="$ROOT/template/common/skills/doc-updater"
[[ -f "$DOC_SKILL/scripts/resolve-range" && -x "$DOC_SKILL/scripts/resolve-range" ]] \
  && ok "doc-updater has an executable resolver" || bad "doc-updater has an executable resolver"
for installed in "$ROOT"/{.claude,.agents}/skills/doc-updater; do
  diff -qr "$DOC_SKILL" "$installed" && [[ -x "$installed/scripts/resolve-range" ]] \
    && ok "$installed synchronized with executable resolver" \
    || bad "$installed synchronized with executable resolver"
done

# GitHub copy agents (add-agent-handoff-loop): Claude uses Sonnet, Codex uses Terra/medium,
# both keep the caller's identity, and installed copies match their templates.
GH_T="$(mktemp -d)"; ( cd "$GH_T" && git init -q )
bash "$ROOT/scripts/skills/install.sh" --target "$GH_T" >/dev/null 2>&1
for agent in repo-pr-agent repo-issue-agent; do
  claude="$ROOT/template/common/.claude/agents/$agent.md"
  codex="$ROOT/template/common/.codex/agents/$agent.toml"
  if [[ -f "$claude" ]] && grep -q "^name: $agent\$" "$claude" && grep -q '^model: sonnet$' "$claude" && grep -q '^description:' "$claude"; then
    ok "Claude $agent uses Sonnet"
  else
    bad "Claude $agent uses Sonnet"
  fi
  if [[ -f "$codex" ]] && grep -q "^name = \"$agent\"\$" "$codex" \
    && grep -q '^model = "gpt-5.6-terra"$' "$codex" && grep -q '^model_reasoning_effort = "medium"$' "$codex" \
    && grep -q '^description = ' "$codex" && grep -q '^developer_instructions = ' "$codex"; then
    ok "Codex $agent uses Terra with medium effort"
  else
    bad "Codex $agent uses Terra with medium effort"
  fi
  for f in "$claude" "$codex"; do
    for t in author_file Posted-By SESSION-ID session_id; do
      grep -qF -- "$t" "$f" 2>/dev/null && bad "$(basename "$f") has no '$t'" || ok "$(basename "$f") has no '$t'"
    done
    # neutralize-repo-skills 6.1: confirmed means the write passed its level; the level is reported.
    grep -qF '`confirmed` (the write passed the confirmation level that applies to its kind)' "$f" 2>/dev/null \
      && ok "$(basename "$f") defines confirmed by the applicable level" || bad "$(basename "$f") defines confirmed by the applicable level"
    grep -qF 'the confirmation level used: `read-back` or `returned-url`' "$f" 2>/dev/null \
      && ok "$(basename "$f") reports the confirmation level" || bad "$(basename "$f") reports the confirmation level"
  done
  cmp -s "$claude" "$GH_T/.claude/agents/$agent.md" && ok "installer copies Claude $agent" || bad "installer copies Claude $agent"
  cmp -s "$codex" "$GH_T/.codex/agents/$agent.toml" && ok "installer copies Codex $agent" || bad "installer copies Codex $agent"
  cmp -s "$claude" "$ROOT/.claude/agents/$agent.md" && ok "repository Claude $agent synchronized" || bad "repository Claude $agent synchronized"
  cmp -s "$codex" "$ROOT/.codex/agents/$agent.toml" && ok "repository Codex $agent synchronized" || bad "repository Codex $agent synchronized"
done
rm -rf "$GH_T"

echo
[[ $fail -eq 0 ]] && { echo "PASS"; exit 0; } || { echo "FAIL"; exit 1; }
