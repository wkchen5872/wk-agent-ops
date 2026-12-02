#!/usr/bin/env bash
# Checks design-review structure, shared identity, links and installation.
# Run agent behaviour cases in tests/acceptance/change-design-review.md.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMMON="$ROOT/template/common"
DIR="$COMMON/skills/change-design-review"
SKILL="$DIR/SKILL.md"
PR_REPLY="$COMMON/skills/repo-pr/references/reply.md"
fail=0
ok()  { printf '  ok   %s\n' "$1"; }
bad() { printf '  FAIL %s\n' "$1"; fail=1; }
has() { grep -Fq -- "$2" "$1" 2>/dev/null; }
want() { if has "$1" "$2"; then ok "$3"; else bad "$3"; fi; }
deny() { if has "$1" "$2"; then bad "$3"; else ok "$3"; fi; }
block() { awk -v s="<!-- $2:start" -v e="<!-- $2:end" 'index($0,s){f=1} f; index($0,e){f=0}' "$1" 2>/dev/null; }
section() { awk -v h="$2" 'index($0,h)==1{f=1;print;next} f&&/^## /{exit} f' "$1" 2>/dev/null | tr '\n' ' ' | tr -s ' '; }

echo "2.1 skill, conditional procedures and identity"
[[ -f "$SKILL" ]] && ok "skill source exists" || bad "skill source exists"
grep -qE '^name: change-design-review$' "$SKILL" 2>/dev/null && ok "frontmatter name is change-design-review" || bad "frontmatter name is change-design-review"
grep -qE '^description:' "$SKILL" 2>/dev/null && ok "skill has a description" || bad "skill has a description"
deny "$SKILL" '<!-- review-common:start' "the entry point has no mandatory shared procedure block"
for t in 'local-only' 'notification exclusion' 'confirmed no PR' 'PR lookup' 'look for its PR' 'lookup is unknown' \
         'already reviewed' 'another Change in this session'; do
  grep -qiF -- "$t" "$SKILL" && bad "skill has no '$t'" || ok "skill has no '$t'"
done
grep -qF 'loop.yaml' "$SKILL" && bad "skill does not read loop.yaml" || ok "skill does not read loop.yaml"
# The block's body matches repo-pr's; the marker lines are compared across all three copies in tests/test_repo_handoff.sh.
rid="$(block "$SKILL" review-identity | sed 1d)"
[[ -n "$rid" ]] && diff <(printf '%s\n' "$rid") <(block "$PR_REPLY" review-identity | sed 1d) >/dev/null \
  && ok "review-identity block body is identical to repo-pr's" || bad "review-identity block body is identical to repo-pr's"
step1="$(section "$SKILL" '## Step 1')"
for ref in pr-version.md snapshot.md; do
  grep -qF -- "](references/$ref)" <<<"$step1" && ok "version selection links $ref" || bad "version selection links $ref"
done

echo "2.2 input check and references"
inputs="$(section "$SKILL" '## Step 2')"
for t in 'openspec status' 'openspec validate' '--strict' 'blocked' 'task progress' 'no method is run'; do
  grep -qF -- "$t" <<<"$inputs" && ok "input check states '$t'" || bad "input check states '$t'"
done
grep -qF 'openspec-verify-change' <<<"$inputs" && grep -qF 'Do not run `openspec-verify-change`' <<<"$inputs" \
  && ok "input check does not run openspec-verify-change's implementation comparison" || bad "input check does not run openspec-verify-change's implementation comparison"
methods="$(section "$SKILL" '## Step 3')"
grep -qF '](references/checklist.md)' <<<"$methods" && ok "method step links checklist" || bad "method step links checklist"
want "$DIR/references/pr-version.md" '](../../repo-pr/references/approval-records.md)' "PR version links approval record procedure"
[[ -f "$DIR/references/../../repo-pr/references/approval-records.md" ]] \
  && ok "approval record procedure resolves" || bad "approval record procedure resolves"
delivery="$(section "$SKILL" '## Step 5')"
for ref in pr-publication.md delivery.md; do
  grep -qF -- "](references/$ref)" <<<"$delivery" && ok "report step links $ref" || bad "report step links $ref"
done
for ref in $(grep -oE '\]\(references/[A-Za-z0-9._-]+' "$SKILL" 2>/dev/null | sed 's/^](//' | sort -u); do
  [[ -f "$DIR/$ref" ]] && ok "linked $ref exists" || bad "linked $ref exists"
done
for ref in checklist.md examples.md design-review-flow.svg; do
  grep -qF "references/$ref" "$SKILL" && ok "skill links references/$ref" || bad "skill links references/$ref"
done
EX="$DIR/references/examples.md"
want "$EX" 'result: changes-required' "example is a complete design report"
want "$EX" '完成條件' "example finding has completion criteria"
grep -cE '^ *- \[ \]' "$EX" 2>/dev/null | grep -qvx '0' && ok "example completion criteria are a checklist" || bad "example completion criteria are a checklist"
want "$EX" '受影響位置' "example lists every affected location"
want "$EX" 'Co-Authored-By:' "example ends with the trailer"
for f in "$SKILL" "$DIR/references/checklist.md" "$EX"; do
  grep -qE 'docs/repo-handoff/README\.md|docs/repo-handoff\.md|共用契約' "$f" 2>/dev/null && bad "${f#"$ROOT"/} cites no external format document" || ok "${f#"$ROOT"/} cites no external format document"
done

echo "2.4 diagram"
SVG="$DIR/references/design-review-flow.svg"
[[ -f "$SVG" ]] && ok "diagram exists beside the skill" || bad "diagram exists beside the skill"
if command -v xmllint >/dev/null 2>&1; then xmllint --noout "$SVG" 2>/dev/null && ok "diagram is well-formed XML" || bad "diagram is well-formed XML"; fi
want "$SVG" '<title' "diagram has a title"
want "$SVG" '<desc' "diagram has a description"
want "$SVG" '圖例' "diagram has a text legend"
for t in '提案' '尚未實作'; do deny "$SVG" "$t" "diagram is not marked '$t'"; done
deny "$SVG" '查找 PR' "diagram does not look up a PR"
want "$SVG" '審該 PR 的版本' "a specified PR is the reviewed version in the diagram"
want "$ROOT/docs/skills/change-design-review.md" '一個 change 用一個審查 session' "skill doc recommends one review session per change"

echo "installation"
if diff -r "$DIR" "$ROOT/.claude/skills/change-design-review" >/dev/null 2>&1 \
  && diff -r "$DIR" "$ROOT/.agents/skills/change-design-review" >/dev/null 2>&1; then
  ok "installed copies match the source"
else
  bad "installed copies match the source"
fi

echo
[[ $fail -eq 0 ]] && { echo "PASS"; exit 0; } || { echo "FAIL"; exit 1; }
