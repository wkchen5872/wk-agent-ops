#!/usr/bin/env bash
# Verifies the change-design-review skill: its frontmatter, the review-common block shared byte for byte with
# change-impl-review, the review-identity block shared with repo-pr and change-impl-review, the input check,
# the six methods, the boundary between a design pass and human approval, its references and its installation.
# Maps to openspec/changes/split-change-review specs change-design-review and change-review.
#
# Contract presence and installer behaviour only. Agent decisions are replayed from
# tests/acceptance/change-design-review.md; results go to the Work Item or the PR.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMMON="$ROOT/template/common"
DIR="$COMMON/skills/change-design-review"
SKILL="$DIR/SKILL.md"
IMPL="$COMMON/skills/change-impl-review/SKILL.md"
PR_SKILL="$COMMON/skills/repo-pr/SKILL.md"
fail=0
ok()  { printf '  ok   %s\n' "$1"; }
bad() { printf '  FAIL %s\n' "$1"; fail=1; }
has() { grep -Fq -- "$2" "$1" 2>/dev/null; }
want() { if has "$1" "$2"; then ok "$3"; else bad "$3"; fi; }
deny() { if has "$1" "$2"; then bad "$3"; else ok "$3"; fi; }
block() { awk -v s="<!-- $2:start" -v e="<!-- $2:end" 'index($0,s){f=1} f; index($0,e){f=0}' "$1" 2>/dev/null; }
section() { awk -v h="$2" 'index($0,h)==1{f=1;print;next} f&&/^## /{exit} f' "$1" 2>/dev/null | tr '\n' ' ' | tr -s ' '; }
flat() { tr '\n' ' ' | tr -s ' '; }

echo "2.1 skill, shared block and identity"
[[ -f "$SKILL" ]] && ok "skill source exists" || bad "skill source exists"
grep -qE '^name: change-design-review$' "$SKILL" 2>/dev/null && ok "frontmatter name is change-design-review" || bad "frontmatter name is change-design-review"
grep -qE '^description:' "$SKILL" 2>/dev/null && ok "skill has a description" || bad "skill has a description"
common="$(block "$SKILL" review-common)"; common_flat="$(flat <<<"$common")"
[[ -n "$common" ]] && ok "skill has a review-common block" || bad "skill has a review-common block"
for t in 'A named Change is reviewed as named' 'exactly one active Change' "current branch is the Change's own branch" \
         'stop and ask which Change' 'reviews its head' 'do not match' 'say so and ask which to review' \
         'Every rule about reading, reviewing or posting to a pull request applies only outside a handoff loop round' \
         'deliver the complete report in the reply only' 'A failed delivery' 'deliver to a destination the request did not specify as a substitute' \
         'Announce before checking' 'not an approval gate' 'staged, unstaged and untracked' 'take the fingerprints again' \
         'every affected location' 'check item by item' 'states the result to reach' 'evaluated against each counterexample' \
         'first-round methods' 'not a fixed step' 'create it and write only the report file' 'One invocation is one review round' \
         'pull request it will read if one was specified outside a loop round' \
         'Do not resend' 'reported as failed or unconfirmed' 'the commit it comes from'; do
  grep -qF -- "$t" <<<"$common_flat" && ok "shared block states '$t'" || bad "shared block states '$t'"
done
for t in 'local-only' 'notification exclusion' 'confirmed no PR' 'PR lookup' 'look for its PR' 'lookup is unknown' \
         'already reviewed' 'another Change in this session'; do
  grep -qiF -- "$t" "$SKILL" && bad "skill has no '$t'" || ok "skill has no '$t'"
done
grep -qF 'loop.yaml' "$SKILL" && bad "skill does not read loop.yaml" || ok "skill does not read loop.yaml"
# The block's body matches repo-pr's; the marker lines are compared across all three copies in tests/test_repo_handoff.sh.
rid="$(block "$SKILL" review-identity | sed 1d)"
[[ -n "$rid" ]] && diff <(printf '%s\n' "$rid") <(block "$PR_SKILL" review-identity | sed 1d) >/dev/null \
  && ok "review-identity block body is identical to repo-pr's" || bad "review-identity block body is identical to repo-pr's"
if [[ -f "$IMPL" ]]; then
  diff <(printf '%s\n' "$common") <(block "$IMPL" review-common) >/dev/null \
    && ok "review-common block is identical to change-impl-review's" || bad "review-common block is identical to change-impl-review's"
fi
for t in 'Fix the version' 'PR head' 'snapshot'; do want "$SKILL" "$t" "version fixing covers '$t'"; done
# codex-split-change-review-r01/F-04: a specified PR is bound to its actual version with the shared evidence.
step1="$(section "$SKILL" '## Step 1')"
for t in 'base and head' 'the diff' 'the description' 'implementation, repair and review comments' 'expected-head' \
         'reported to the caller only' 'never posted to the PR and never notified'; do
  grep -qF -- "$t" <<<"$step1" && ok "design Step 1 states '$t'" || bad "design Step 1 states '$t'"
done
grep -qF 'An expected head the request gives for the specified pull request is a condition' <<<"$common_flat" \
  && ok "shared block treats an expected head as a condition, not another version" || bad "shared block treats an expected head as a condition, not another version"

echo "2.2 input check, six methods and approval boundary"
inputs="$(section "$SKILL" '## Step 2')"
for t in 'openspec status' 'openspec validate' '--strict' 'blocked' 'task progress' 'no method is run'; do
  grep -qF -- "$t" <<<"$inputs" && ok "input check states '$t'" || bad "input check states '$t'"
done
grep -qF 'openspec-verify-change' <<<"$inputs" && grep -qF 'Do not run `openspec-verify-change`' <<<"$inputs" \
  && ok "input check does not run openspec-verify-change's implementation comparison" || bad "input check does not run openspec-verify-change's implementation comparison"
grep -qF 'unimplemented tasks are not defects' "$SKILL" && ok "unimplemented tasks raise no finding" || bad "unimplemented tasks raise no finding"
methods="$(section "$SKILL" '## Step 3')"
for m in 'Merged-specification comparison' 'Caller and reader consistency' 'Failure-path walkthrough' \
         'Adjacent counterexamples' 'Task Red validity' 'External tool facts'; do
  grep -qF -- "$m" <<<"$methods" && ok "method '$m'" || bad "method '$m'"
done
grep -qF 'temporary copy' <<<"$methods" && grep -qF "repository's specifications are never modified" <<<"$methods" \
  && ok "merged comparison runs on a temporary copy" || bad "merged comparison runs on a temporary copy"
grep -qF 'not applicable' <<<"$methods" && grep -qF 'never reported as passed' <<<"$methods" \
  && ok "each method is run, not applicable or not run" || bad "each method is run, not applicable or not run"
approval="$(section "$SKILL" '## Step 4')"
for t in 'not human design approval' "still needs the user's instruction" 'docs/openspec-workflow.md' 'approval-records.md' \
         'date-only' 'recorder' 'acceptance gap' 'specification correction'; do
  grep -qF -- "$t" <<<"$approval" && ok "approval boundary states '$t'" || bad "approval boundary states '$t'"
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
  grep -qE 'docs/repo-handoff\.md|共用契約' "$f" 2>/dev/null && bad "${f#"$ROOT"/} cites no external format document" || ok "${f#"$ROOT"/} cites no external format document"
done

echo "2.3 shared scenarios mapped to design cases (codex-split-change-review-r01/F-05)"
BANKD="$ROOT/tests/acceptance/change-design-review.md"
mapt="$(awk '/^## 共用情境對照/{f=1;next} f&&/^## /{exit} f' "$BANKD")"
# Every shared requirement and scenario of the change-review delta has a row: a design case or a stated reason.
for r in 'The reviewed Change is specified or unambiguous' \
         'Sources and destinations come from the request' \
         'Pull request rules apply only outside a loop round' \
         'A failed delivery is reported and not rerouted' \
         'Review announces what it will review and where the report goes' \
         'Uncommitted content is reviewed as a recorded snapshot' \
         'Findings are written to be fixed in one round' \
         'A loop round saves its report and writes a handoff record' \
         'A PR review is bound to its actual implementation version' \
         'Reports use the review format and the PR reply entry' \
         'Re-review verifies the new version and affected behavior' \
         'Review execution is bounded and preserves scope' \
         'OpenSpec verification is mandatory and quality extensions are optional' \
         'Failed PR reviews are appended through repo-pr reply' \
         'Loop reviews are pinned to the handed-over commit' \
         'An active loop replaces direct implementer notification'; do
  grep -qF -- "| $r |" <<<"$mapt" && ok "mapping has the requirement '$r'" || bad "mapping has the requirement '$r'"
done
for t in 'Change is named' \
         'One active Change and none named' \
         'Implementation review on the Change'\''s branch' \
         'Design review with several active Changes' \
         'Only an Issue or pull request is given' \
         'Pull request specified' \
         'Pull request specified together with a different version' \
         'Work Item or path specified' \
         'Session specified' \
         'Specified directory does not exist yet' \
         'Several destinations specified' \
         'Nothing specified' \
         'Pull request exists but was not specified' \
         'Loop round instruction names a pull request' \
         'Final-version review at completion' \
         'Pull request write is denied' \
         'Session cannot be resolved' \
         'One of two destinations fails' \
         'Named Change with a specified path' \
         'No destination specified' \
         'Design artifacts are untracked' \
         'Content moves during the round' \
         'Content is a clean commit' \
         'A premise is missing from several scenarios' \
         'Completion criteria are checkable' \
         'Reviewer proposes replacement text' \
         'Several Changes are linked' \
         'A target is selected while another linked Change is unfinished' \
         'Checkout is dirty or mismatched' \
         'Head moves during review' \
         'Caller supplies a head different from the current PR' \
         'A new Skill is tested against an earlier PR revision' \
         'Publishing feedback' \
         'Blocked review can still be reported' \
         'Remote publication fails' \
         'gh is unavailable but MCP can publish' \
         'Required capability or explicit account compliance is unavailable' \
         'Publication times out and another channel is available' \
         'Write reports success but readback cannot confirm it' \
         'A complete report is written' \
         'New head includes a repair and a related regression' \
         'A fix adds a new rule' \
         'Unchanged inputs' \
         'Same disagreement has no new evidence' \
         'Repair passes the selected scope' \
         'Optional quality skills are available' \
         'Optional extension is absent or incompatible' \
         'Mandatory verification is unavailable' \
         'Necessary tests cannot run' \
         'Real-data acceptance is still pending' \
         'PR review does not pass' \
         'PR review passes or publication was excluded' \
         'Report publication fails or is uncertain' \
         'Failed review inside a loop' \
         'Failed review without a loop'; do
  grep -qF -- "| $t |" <<<"$mapt" && ok "mapping has the scenario '$t'" || bad "mapping has the scenario '$t'"
done
grep -E '^\| [^|]+ \| [^|]+ \| *\|' <<<"$mapt" && bad "every mapping row names a case or a reason" || ok "every mapping row names a case or a reason"
for id in $(grep -oE 'CD-[0-9]+' <<<"$mapt" | sort -u); do
  grep -q "^### $id " "$BANKD" && ok "mapped case $id exists" || bad "mapped case $id exists"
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
