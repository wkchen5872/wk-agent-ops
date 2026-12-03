#!/usr/bin/env bash
# Text that template/common deliberately keeps in several places, because each skill and agent must stand alone,
# stays identical. No installer syncs these copies; this test is the only guard. Cases moved unchanged from
# tests/test_repo_handoff.sh and tests/test_trailer.sh.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMMON="$ROOT/template/common"
SKILLS="$COMMON/skills"
ISSUE_SKILL="$SKILLS/repo-issue"
PR_SKILL="$SKILLS/repo-pr"
fail=0
ok()  { printf '  ok   %s\n' "$1"; }
bad() { printf '  FAIL %s\n' "$1"; fail=1; }

# <name>_of <file>: the marked block, start and end comments included.
frame_of()   { awk '/<!-- shared-frame:start/{f=1} f; /<!-- shared-frame:end/{f=0}' "$1" 2>/dev/null; }
rid3()       { awk '/<!-- review-identity:start/{f=1} f; /<!-- review-identity:end/{f=0}' "$1" 2>/dev/null; }
trailer_of() { awk '/<!-- attribution-trailers:start/{f=1} f; /<!-- attribution-trailers:end/{f=0}' "$1" 2>/dev/null; }
tt_of()      { awk '/<!-- target-and-tool:start/{f=1} f; /<!-- target-and-tool:end/{f=0}' "$1" 2>/dev/null; }
# ref_action <file> <action>: the section of a tool reference for that action.
ref_action() { awk -v h="### \`$2\`" '$0 == h { f = 1; next } f && /^#{1,3} / { exit } f' "$1" 2>/dev/null; }
ops_of()     { grep -oE '^operation=<[^>]*>' "$1" 2>/dev/null; }
# Agent instructions: the Claude body after the frontmatter, the Codex developer_instructions string.
claude_body() { awk '/^---$/{c++; next} c>=2' "$1" | sed '/./,$!d'; }
codex_body()  { awk '/^developer_instructions = /{f=1; next} f && /^'"'''"'$/{exit} f' "$1"; }

echo "skill blocks"
if [[ -n "$(frame_of "$ISSUE_SKILL/SKILL.md")" ]] && diff <(frame_of "$ISSUE_SKILL/SKILL.md") <(frame_of "$PR_SKILL/SKILL.md") >/dev/null; then
  ok "repo-issue and repo-pr hold an identical shared frame"
else
  bad "repo-issue and repo-pr hold an identical shared frame"
fi
r_pr="$(rid3 "$PR_SKILL/references/reply.md")"
[[ -n "$r_pr" ]] && grep -qF 'keep identical in repo-pr, change-design-review and change-impl-review' <<<"$r_pr" \
  && [[ "$r_pr" == "$(rid3 "$SKILLS/change-design-review/SKILL.md")" && "$r_pr" == "$(rid3 "$SKILLS/change-impl-review/SKILL.md")" ]] \
  && ok "repo-pr, change-design-review and change-impl-review hold identical review-identity blocks" \
  || bad "repo-pr, change-design-review and change-impl-review hold identical review-identity blocks"
COMMIT_WRITER="$SKILLS/git-commit-writer/SKILL.md"
ref_block="$(trailer_of "$COMMIT_WRITER")"
for s in "$ISSUE_SKILL/SKILL.md" "$PR_SKILL/SKILL.md"; do
  b="$(trailer_of "$s")"
  if [[ -n "$b" && "$b" == "$ref_block" ]]; then ok "${s#"$ROOT"/} trailer block matches git-commit-writer"
  else bad "${s#"$ROOT"/} trailer block differs from ${COMMIT_WRITER#"$ROOT"/}"; fi
done
[[ -n "$(tt_of "$ISSUE_SKILL/SKILL.md")" && "$(tt_of "$ISSUE_SKILL/SKILL.md")" == "$(tt_of "$PR_SKILL/SKILL.md")" ]] \
  && ok "the two target-and-tool blocks are byte-identical and non-empty" || bad "the two target-and-tool blocks are byte-identical and non-empty"
ISSUE_GH="$ISSUE_SKILL/references/tool-gh.md"; PR_GH="$PR_SKILL/references/tool-gh.md"
[[ -n "$(ref_action "$ISSUE_GH" issue.closer)" && "$(ref_action "$ISSUE_GH" issue.closer)" == "$(ref_action "$PR_GH" issue.closer)" ]] \
  && ok "the two tool-gh.md issue.closer sections are identical" || bad "the two tool-gh.md issue.closer sections are identical"

echo "bundled scripts"
trailer="$SKILLS/git-commit-writer/scripts/trailer"
for skill in repo-issue repo-pr; do
  copy="$SKILLS/$skill/scripts/trailer"
  [[ -x "$copy" ]] && cmp -s "$trailer" "$copy" \
    && ok "$skill/scripts/trailer is executable and identical to git-commit-writer's" \
    || bad "$skill/scripts/trailer is executable and identical to git-commit-writer's"
done

echo "Claude and Codex agents"
RIA_CL="$COMMON/.claude/agents/repo-issue-agent.md"; RIA_CX="$COMMON/.codex/agents/repo-issue-agent.toml"
[[ -n "$(ops_of "$RIA_CL")" && "$(ops_of "$RIA_CL")" == "$(ops_of "$RIA_CX")" ]] \
  && ok "Claude and Codex repo-issue-agent list the same operations" || bad "Claude and Codex repo-issue-agent list the same operations"
for agent in repo-issue-agent repo-pr-agent; do
  cl="$(claude_body "$COMMON/.claude/agents/$agent.md")"; cx="$(codex_body "$COMMON/.codex/agents/$agent.toml")"
  [[ -n "$cl" && "$cl" == "$cx" ]] && ok "Claude and Codex $agent bodies are identical" || bad "Claude and Codex $agent bodies are identical"
done

echo
[[ $fail -eq 0 ]] && { echo "PASS"; exit 0; } || { echo "FAIL"; exit 1; }
