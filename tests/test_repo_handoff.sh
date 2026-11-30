#!/usr/bin/env bash
# Verifies the GitHub change-handoff capability (revision transport-native-r01):
# the shared contract and its diagram are managed assets that reinstall refreshes;
# the retired identity-check script is no longer shipped, required, or called, and
# an unmodified legacy copy is removed while anything else is left and reported;
# the thin rule and protocol point at the single contract; Work Items stay independent;
# and the two entry skills reference it instead of restating its schema.
# Maps to openspec/changes/add-github-change-handoff specs.
#
# These are contract-presence and installer-behavior checks. They do not replay
# agent decisions or real GitHub calls; replays use tests/acceptance/ and their
# results go to the Work Item or the PR, never to docs/.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMMON="$ROOT/template/common"
DOC="$COMMON/docs/repo-handoff.md"
SVG="$COMMON/docs/diagrams/repo-handoff.svg"
RULE="$COMMON/.claude/rules/repo-handoff.md"
PROTO="$COMMON/docs/agent-protocol.md"
WORKFLOW="$COMMON/docs/openspec-workflow.md"
CONVENTION="$COMMON/work-items/AGENTS.md"
ISSUE_SKILL="$COMMON/skills/repo-issue"
PR_SKILL="$COMMON/skills/repo-pr"
BANK="$ROOT/tests/acceptance"
SHARED="$BANK/shared.md"
APPROVAL="$PR_SKILL/references/approval-records.md"
LEGACY="scripts/github/check-identity.sh"
LEGACY_REV="5348897"               # the only revision that shipped the retired script
MANAGED="docs/repo-handoff.md docs/diagrams/repo-handoff.svg"
fail=0
ok()  { printf '  ok   %s\n' "$1"; }
bad() { printf '  FAIL %s\n' "$1"; fail=1; }
has() { grep -Fq -- "$2" "$1" 2>/dev/null; }                 # $1 file, $2 fixed string
want() { if has "$1" "$2"; then ok "$3"; else bad "$3"; fi; }
deny() { if has "$1" "$2"; then bad "$3"; else ok "$3"; fi; }

TMPROOT="$(mktemp -d)"
trap 'rm -rf "$TMPROOT"' EXIT
new_target() {
  local d; d="$(mktemp -d "$TMPROOT/t.XXXXXX")"
  mkdir -p "$d/repo"; git init -q -b main "$d/repo"
  printf '%s\n' "$d/repo"
}
run_install() { bash "$ROOT/scripts/skills/install.sh" --target "$1" > "$1/../install.log" 2>&1; }
log_of() { cat "$1/../install.log" 2>/dev/null; }
sum1() { shasum "$1" 2>/dev/null | awk '{print $1}'; }
# The shared content / Next actions / trailer block, identical in both entry skills.
frame_of() { awk '/<!-- shared-frame:start/{f=1} f; /<!-- shared-frame:end/{f=0}' "$1" 2>/dev/null; }
# The attribution trailer block, identical in git-commit-writer, repo-issue and repo-pr.
trailer_of() { awk '/<!-- attribution-trailers:start/{f=1} f; /<!-- attribution-trailers:end/{f=0}' "$1" 2>/dev/null; }

# ── 1.1 Shared contract: target, operation, authorization, readback ──────────
echo "1.1 shared contract"
[[ -f "$DOC" ]] && ok "contract source exists" || bad "contract source exists"
want "$DOC" 'Managed by wk-agent-ops' "contract carries the managed banner"
missing=""
for field in type title description tags generated; do
  grep -qE "^${field}:" "$DOC" 2>/dev/null || missing="$missing $field"
done
[[ -z "$missing" ]] && ok "contract frontmatter complete" || bad "contract frontmatter complete (missing:$missing)"
if grep -qiE '\bcodex\b|antigravity' "$DOC" "$RULE" 2>/dev/null; then
  bad "contract and rule name no secondary tool"
else
  ok "contract and rule name no secondary tool"
fi
# The rules these assertions anchor moved from the contract to the entry skills
# and the approval-record reference (separate-github-contract-from-workflow).
want "$PR_SKILL/SKILL.md" '<!-- wk-agent-ops:handoff:start -->' "legacy managed block start marker stays readable"
want "$PR_SKILL/SKILL.md" '<!-- wk-agent-ops:handoff:end -->'   "legacy managed block end marker stays readable"
frame_of "$ISSUE_SKILL/SKILL.md" | grep -qF -- '- OpenSpec change: <' && ok "exact Change association line defined" || bad "exact Change association line defined"
want "$ISSUE_SKILL/SKILL.md" 'repository:'      "exact repository association key defined"
want "$ISSUE_SKILL/SKILL.md" 'host, owner, and repository' "full repository target is the unit of comparison"
want "$ISSUE_SKILL/SKILL.md" 'GitHub MCP'        "entry skill allows a configured GitHub MCP"
want "$ISSUE_SKILL/SKILL.md" 'does not
prove' "read access is not write permission"
want "$ISSUE_SKILL/SKILL.md" 'Never create a test' "no probe writes to test permission"
want "$ISSUE_SKILL/SKILL.md" 'Read the Issue back' "results are read back before completion"
want "$ISSUE_SKILL/SKILL.md" 'do not resend through another tool' "uncertain writes are reconciled before switching tools"
want "$APPROVAL" 'design-approval'                 "design-approval record defined"
want "$APPROVAL" 'human-github'                    "human approval source kind defined"
want "$APPROVAL" 'agent-attested-user-instruction' "attested approval source kind defined"
want "$APPROVAL" 'superseded'                      "superseded approval state defined"
want "$PR_SKILL/SKILL.md" 'changes-required' "review verdict vocabulary defined"
want "$PR_SKILL/SKILL.md" 'review-id'        "review identifier defined"
# simplify-post-format-and-trailers 2.1: posts carry no session field, so there is no withheld state.
frame_of "$ISSUE_SKILL/SKILL.md" | grep -qF 'withheld' && bad "frame defines no withheld session state" || ok "frame defines no withheld session state"
frame_of "$ISSUE_SKILL/SKILL.md" | grep -qF 'Refs #' && ok "issue reference uses a non-closing keyword" || bad "issue reference uses a non-closing keyword"
want "$BANK/README.md" 'repo-pr reply' "replay results go to the Work Item or the PR"
deny "$BANK/README.md" 'docs/verification/' "replay results are not kept under docs/"
cases="$(grep -cE '^### C-[0-9]+' "$SHARED" 2>/dev/null | tr -d ' ')"
for label in 'Fixture：' '模擬回覆：' '預期呼叫：' '禁止：' '判定：'; do
  n="$(grep -cF -- "- $label" "$SHARED" 2>/dev/null | tr -d ' ')"
  [[ "${n:-0}" -ge "${cases:-999}" && "${cases:-0}" -gt 0 ]] \
    && ok "every shared case states '$label'" || bad "every shared case states '$label' (${n:-0}/${cases:-0})"
done

# ── 1.2 Retired identity script: not shipped, not required, not called ───────
echo "1.2 retired identity script"
[[ ! -e "$COMMON/$LEGACY" ]] && ok "template no longer ships $LEGACY" || bad "template no longer ships $LEGACY"
if awk '/^MANAGED_FILES=\(/{f=1} f&&/^\)/{exit} f' "$ROOT/scripts/skills/install.sh" | grep -qF "$LEGACY"; then
  bad "installer no longer lists the script as managed"
else
  ok "installer no longer lists the script as managed"
fi
for f in "$RULE" "$PROTO" "$ISSUE_SKILL/SKILL.md" "$PR_SKILL/SKILL.md" \
         "$BANK/repo-issue.md" "$BANK/repo-pr.md" \
         "$COMMON/AGENTS.md" "$ROOT/README.md"; do
  if grep -qE 'check-identity|policy[_-]source|script-blob|GitHub handoff identity' "$f" 2>/dev/null; then
    bad "${f#"$ROOT"/} no longer requires the script or identity policy"
  else
    ok "${f#"$ROOT"/} no longer requires the script or identity policy"
  fi
done
deny "$DOC" 'bash scripts/github/check-identity.sh' "contract does not tell anyone to run the script"
deny "$DOC" 'policy_source' "contract has no mandatory policy snapshot"

# ── F-01 / 1.4 Secrets never enter output, records or commands ───────────────
echo "F-01 secrets and credential reconstruction"
want "$ISSUE_SKILL/SKILL.md" 'do not parse credential helpers' "entry skills forbid reconstructing credentials"
want "$ISSUE_SKILL/SKILL.md" 'Nothing from' "entry skills keep credential configuration out of records"
# Prohibition lists may name these actions; instructions and expected calls must not use them.
CRED_CMD='credential fill|ssh -T|get-regexp .*credential|config .*credential\.'
instructions() {                   # $1 file: every line except case prohibitions
  grep -vE '^- (禁止|Forbidden)：' "$1" 2>/dev/null
}
for f in "$DOC" "$ISSUE_SKILL/SKILL.md" "$PR_SKILL/SKILL.md" \
         "$BANK/repo-issue.md" "$BANK/repo-pr.md"; do
  if instructions "$f" | grep -vE '^\| ' | grep -qE "$CRED_CMD"; then
    bad "${f#"$ROOT"/} instructs no credential-reading or SSH principal command"
  else
    ok "${f#"$ROOT"/} instructs no credential-reading or SSH principal command"
  fi
done

# ── 1.3 Optional, explicit account restrictions; independent recorders ───────
echo "1.3 account restrictions and approval recorders"
want "$ISSUE_SKILL/SKILL.md" 'none by default' "no account restriction by default"
want "$PR_SKILL/SKILL.md" 'names an account for an operation' "explicit restrictions are checked when present"
want "$APPROVAL" '不能由 repository 權限推導' "recorder authority is not derived from repo access"
want "$ISSUE_SKILL/SKILL.md" 'unavailable' "unknown actors are recorded honestly"

# ── 1.3 / 1.4 Review report baseline ─────────────────────────────────────────
echo "1.4 review baseline"
CR_EXAMPLES="$COMMON/skills/change-review/references/examples.md"
for heading in '## Scope and Baseline' '## Findings' '## Summary and Limitations'; do
  want "$CR_EXAMPLES" "$heading" "review template has '$heading'"
done
# simplify-post-format-and-trailers 5.1: the baseline records no session or machine identifiers.
for field in 'Session-ID' 'Session-Alias' 'Machine-Alias'; do
  deny "$CR_EXAMPLES" "$field" "baseline has no '$field' field"
done
for field in 'Reviewer：' '版本依據：' \
             'AI-Assisted-By：' 'Git branches：' 'PR base SHA：' 'reviewed head SHA' \
             'Checkout HEAD：' '未提交內容：' '文件快照：' '實際執行的檢查與結果：'; do
  want "$CR_EXAMPLES" "$field" "baseline field '$field'"
done

# ── 3.3 Lifecycle manual and diagram ─────────────────────────────────────────
echo "3.3 lifecycle manual and diagram"
want "$DOC" 'diagrams/repo-handoff.svg' "contract links its diagram"
[[ -f "$SVG" ]] && ok "diagram source exists" || bad "diagram source exists"
if command -v xmllint >/dev/null 2>&1; then
  xmllint --noout "$SVG" 2>/dev/null && ok "diagram is well-formed XML" || bad "diagram is well-formed XML"
fi
want "$SVG" '<title' "diagram has a title"
want "$SVG" '<desc'  "diagram has a description"
want "$SVG" '圖例'   "diagram has a text legend"
want "$SVG" 'MCP'    "diagram shows the gh or MCP channel"
deny "$SVG" '共用腳本' "diagram no longer shows the retired script"
deny "$SVG" '既有實作待調整' "diagram is not labelled as pending implementation"
broken=""
while read -r ref; do
  [[ -z "$ref" ]] && continue
  [[ -e "$COMMON/docs/$ref" ]] || broken="$broken $ref"
done < <(grep -oE '\]\([^)#]+\.(md|svg)(#[^)]*)?\)' "$DOC" 2>/dev/null \
          | sed -E 's/^\]\(//; s/\)$//; s/#.*$//' | grep -vE '^https?://' | sort -u)
[[ -z "$broken" ]] && ok "every relative link in the contract resolves" || bad "every relative link in the contract resolves (broken:$broken)"

# ── 1.2 Entries: thin rule, protocol, workflow, Work Item boundary ───────────
echo "1.2 entries and Work Item boundary"
[[ -f "$RULE" ]] && ok "rule entry exists in the template" || bad "rule entry exists in the template"
want "$RULE" 'docs/repo-handoff.md' "rule points at the integration guide for workflow touchpoints"
want "$RULE" 'repo-issue' "rule sends Issue work to the entry skill"
want "$RULE" 'repo-pr' "rule sends PR work to the entry skill"
deny "$RULE" '先讀取並遵守 `docs/repo-handoff.md`' "rule no longer requires reading the guide before every write"
deny "$RULE" '唯一來源' "rule no longer calls the guide the source of templates"
if [[ -f "$RULE" ]] && [[ "$(wc -l < "$RULE" | tr -d ' ')" -le 30 ]]; then
  ok "rule entry stays short"; else bad "rule entry stays short"; fi
if [[ -f "$RULE" && "$(grep -c '^- ' "$RULE" | tr -d ' ')" == 0 ]]; then
  ok "rule entry carries no rule list"; else bad "rule entry carries no rule list"; fi
want "$RULE" '不是 hook' "rule does not present itself as a hook"
if grep -qE 'openspec-change:|approved_by|Session-ID' "$RULE" 2>/dev/null; then
  bad "rule restates no contract schema"; else ok "rule restates no contract schema"; fi
want "$PROTO" 'docs/repo-handoff.md' "protocol references the integration guide"
proto_gh() { awk '/closes a GitHub Issue or pull/{f=1} f&&/^## 2\./{exit} f' "$PROTO" 2>/dev/null; }
proto_gh | grep -qF 'repo-issue' && ok "protocol sends Issue and PR work to the entry skills" || bad "protocol sends Issue and PR work to the entry skills"
proto_gh | grep -qF 'confirm the full repository target, the operation, and its authorization' \
  && ok "protocol keeps the minimum write check" || bad "protocol keeps the minimum write check"
proto_gh | grep -qF 'read the result back' && ok "protocol keeps readback" || bad "protocol keeps readback"
proto_gh | grep -qF 'the shared handoff contract' && bad "protocol no longer calls the guide the shared contract" \
  || ok "protocol no longer calls the guide the shared contract"
deny "$COMMON/AGENTS.md" '先讀 `docs/repo-handoff.md`' "seed AGENTS no longer requires reading the guide first"
want "$COMMON/AGENTS.md" 'repo-pr' "seed AGENTS points at the entry skills"
grep -qE '^\| Version \| 2\.9\.0' "$PROTO" 2>/dev/null \
  && ok "protocol version bumped" || bad "protocol version bumped"
want "$WORKFLOW" 'repo-handoff.md' "OpenSpec workflow links the contract"
want "$WORKFLOW" 'optional' "OpenSpec workflow keeps GitHub handoff optional"
deny "$CONVENTION" '../docs/repo-handoff.md' "Work Item convention does not depend on the GitHub contract"
deny "$DOC" '../work-items/AGENTS.md' "GitHub contract owns its schema without importing Work Item policy"
want "$CONVENTION" 'Review 先寫在**當前目錄的 Work Item** 內' "local Review mode remains the default"
want "$CONVENTION" '不上傳、同步或公開整個 Work Item' "Work Item is not uploaded or synchronized"
want "$CONVENTION" '不跨 worktree 自動搬移、複製、搜尋補回或同步' "existing no-sync rule preserved"

# ── 2.x / 3.x Entry skills reference the contract ───────────────────────────
echo "2-3 entry skills"
for skill in "$ISSUE_SKILL" "$PR_SKILL"; do
  name="$(basename "$skill")"
  [[ -f "$skill/SKILL.md" ]] && ok "$name SKILL.md exists" || bad "$name SKILL.md exists"
  grep -qE "^name: $name\$" "$skill/SKILL.md" 2>/dev/null \
    && ok "$name frontmatter name matches directory" || bad "$name frontmatter name matches directory"
  grep -qE '^description:' "$skill/SKILL.md" 2>/dev/null \
    && ok "$name has a description" || bad "$name has a description"
  deny "$skill/SKILL.md" 'docs/repo-handoff.md' "$name does not require the integration guide"
  want "$skill/SKILL.md" 'MCP' "$name allows a configured GitHub MCP"
  # The skill holds its frame and layouts; approval and full-baseline layouts stay in references.
  if grep -qE '^- approved_by:|## Scope and Baseline' "$skill/SKILL.md" 2>/dev/null; then
    bad "$name keeps approval and baseline layouts in references"
  else
    ok "$name keeps approval and baseline layouts in references"
  fi
done
for op in create update; do
  grep -qE "^## .*\b$op\b" "$ISSUE_SKILL/SKILL.md" 2>/dev/null \
    && ok "repo-issue defines $op" || bad "repo-issue defines $op"
done
for op in create update reply close; do
  grep -qE "^## .*\b$op\b" "$PR_SKILL/SKILL.md" 2>/dev/null \
    && ok "repo-pr defines $op" || bad "repo-pr defines $op"
done
# simplify-github-pr: PR operations never publish Git content (old push-destination check retired).
grep -qE '^## .*\bpublish\b' "$PR_SKILL/SKILL.md" 2>/dev/null \
  && bad "repo-pr no longer defines a publish operation" || ok "repo-pr no longer defines a publish operation"
# Review codex-handoff-impl-s01-r01/W-01: the head repository is evidence, not an assumption.
for field in headRepository headRepositoryOwner baseRefName isCrossRepository; do
  want "$PR_SKILL/SKILL.md" "$field" "repo-pr reads $field for candidates and results"
done
want "$PR_SKILL/SKILL.md" '--head <head-owner>:<head-branch>' "repo-pr create names the head owner"
grep -E '^### GP-[0-9]+' "$BANK/repo-pr.md" 2>/dev/null | grep -qF 'fork' \
  && ok "repo-pr has a fork replay case" || bad "repo-pr has a fork replay case"

# ── simplify-github-issue 1.1: sources, minimal Issue body, Author ───────────
# Maps to openspec/changes/simplify-github-issue specs/github-issue.
echo "SGI-1 Issue sources and initial body"
ISSUE_CASES="$BANK/repo-issue.md"
# The Issue layouts live in the repo-issue skill (separate-github-contract-from-workflow).
issue_section() { cat "$ISSUE_SKILL/SKILL.md" 2>/dev/null; }
# fence_tail <file> <heading>: the last two non-blank lines of each markdown layout holding <heading>.
fence_tail() {
  awk -v want="$2" '/^```markdown/{f=1; a=""; b=""; has=0; next}
    f && /^```/{f=0; if (has) printf "%s|%s|\n", a, b; next}
    f && NF {a=b; b=$0} f && $0 == want {has=1}' "$1" 2>/dev/null
}
TRAILER2='Co-Authored-By: <tool> <email>|AI-Assisted-By: <model>|'
fence_with() {                     # $1 file, $2 heading → "## " headings of the markdown layout containing it
  awk -v want="$2" '/^```markdown/{f=1; buf=""; has=0; next}
    f && /^```/{f=0; if (has) printf "%s", buf; next}
    f && /^## /{buf = buf $0 "\n"; if ($0 == want) has = 1}' "$1" 2>/dev/null
}
initial="$(fence_with "$ISSUE_SKILL/SKILL.md" '## Goal' | tr '\n' '|')"
[[ "$initial" == '## Goal|'*'## References|'*'## Next actions|' ]] \
  && ok "initial Issue body starts with Goal and ends with Next actions" \
  || bad "initial Issue body starts with Goal and ends with Next actions ($initial)"
[[ "$(fence_tail "$ISSUE_SKILL/SKILL.md" '## Goal')" == "$TRAILER2" ]] && ok "initial Issue body ends with the two trailer lines" \
  || bad "initial Issue body ends with the two trailer lines ($(fence_tail "$ISSUE_SKILL/SKILL.md" '## Goal'))"
for field in '- OpenSpec change: <' 'Co-Authored-By:' 'AI-Assisted-By:'; do
  issue_section | grep -qF -- "$field" && ok "Issue template has '$field'" || bad "Issue template has '$field'"
done
for field in '## Handoff' '- work-item:' '- pull-request:' '- branch:' '- depends-on:'; do
  awk '/^```markdown/{f=1;next} f&&/^```/{f=0} f' "$ISSUE_SKILL/SKILL.md" | grep -qF -- "$field" && bad "Issue layouts drop '$field'" || ok "Issue layouts drop '$field'"
done
for field in 'wk-agent-ops:handoff:start' '- repository:' '### Provenance' 'Machine-Alias' 'Session:' '- owner:' '- next-action:'; do
  issue_section | grep -qF -- "$field" && bad "Issue template drops '$field'" || ok "Issue template drops '$field'"
done
want "$ISSUE_SKILL/SKILL.md" 'Work Item' "repo-issue accepts a Work Item source"
want "$ISSUE_SKILL/SKILL.md" 'Session-only' "repo-issue allows session-only creation"
want "$ISSUE_SKILL/SKILL.md" 'work-items/WI-*/README.md' "repo-issue reads Work Items directly, not via ignore-aware search"
want "$ISSUE_SKILL/SKILL.md" 'null' "repo-issue fills absent identifiers with null"
sed -n '/^description:/,/^[a-z]*:/p' "$ISSUE_SKILL/SKILL.md" | grep -q 'Work Item' \
  && ok "repo-issue description names Work Item sources" || bad "repo-issue description names Work Item sources"
for t in 'Work Item 單獨' 'Change 單獨' 'Work Item 與 Change' '分支唯一' '分支歧義' '指定來源不存在' \
         'Session-only' '主題不足' '未知模型' 'local-only' '完整 tasks'; do
  grep -E '^### GI-[0-9]+' "$ISSUE_CASES" 2>/dev/null | grep -qF -- "$t" \
    && ok "repo-issue has a case for '$t'" || bad "repo-issue has a case for '$t'"
done

# ── simplify-github-issue 2.1: comment-only update, legacy Issues, association ─
echo "SGI-2 Issue update appends a comment"
comment="$(fence_with "$ISSUE_SKILL/SKILL.md" '## Changes' | tr '\n' '|')"
# standardize-github-collaboration-records: every post carries Next actions before Author.
[[ "$comment" == '## Changes|'*'## Next actions|' && "$(fence_tail "$ISSUE_SKILL/SKILL.md" '## Changes')" == "$TRAILER2" ]] \
  && ok "update comment is Changes → Next actions → trailer" \
  || bad "update comment is Changes → Next actions → trailer ($comment)"
update_part() { sed -n '/^## Operation: update/,/^## Reporting/p' "$ISSUE_SKILL/SKILL.md" 2>/dev/null; }
update_part | grep -qF 'gh issue comment' && ok "repo-issue update posts a comment" || bad "repo-issue update posts a comment"
update_part | grep -qF 'comments' && ok "repo-issue update reads existing comments" || bad "repo-issue update reads existing comments"
# Body edits may appear only as prohibitions; no instruction or expected call may use them.
for f in "$ISSUE_SKILL/SKILL.md" "$ISSUE_CASES" "$ISSUE_SKILL/references/examples.md"; do
  if instructions "$f" | grep -qE 'gh issue edit|issue comment .*--edit|--edit-last'; then
    bad "${f#"$ROOT"/} never instructs an Issue body or comment edit"
  else
    ok "${f#"$ROOT"/} never instructs an Issue body or comment edit"
  fi
done
if grep -qiE 'adopt|接管|wk-agent-ops:handoff' "$ISSUE_SKILL/SKILL.md" "$ISSUE_SKILL/references/examples.md" 2>/dev/null; then
  bad "repo-issue has no managed-block adoption"; else ok "repo-issue has no managed-block adoption"; fi
for t in '人工正文' '完整標記' '破損標記' '連續兩輪' '留言關聯' 'null 不是' '多個候選' 'ID 衝突' \
         '只有 comment' '留言逾時' '回讀失敗' '指定 Issue'; do
  grep -E '^### GI-[0-9]+' "$ISSUE_CASES" 2>/dev/null | grep -qF -- "$t" \
    && ok "repo-issue has a case for '$t'" || bad "repo-issue has a case for '$t'"
done

# ── simplify-github-issue 3.1: shared rules separate Issue from PR / Review ──
echo "SGI-3 shared contract scopes managed-body rules to PR"
doc_section() { awk -v s="^## $1\\\\." -v e="^## $2\\\\." '$0~s{f=1} $0~e{f=0} f' "$DOC" 2>/dev/null; }
grep -qF '已知明確的 Issue／PR URL' "$PR_SKILL/SKILL.md" \
  && bad "PR lookup does not cover Issues" || ok "PR lookup does not cover Issues"
frame_of "$ISSUE_SKILL/SKILL.md" | grep -qF 'A post records no session identifier' \
  && ok "frame keeps Issue and PR attribution to the trailer" || bad "frame keeps Issue and PR attribution to the trailer"
grep -qF 'Issue updates are new comments' "$PR_SKILL/SKILL.md" \
  && ok "PR body-update rules exclude Issues" || bad "PR body-update rules exclude Issues"
deny "$ISSUE_SKILL/SKILL.md" '## Waiting' "repo-issue relies on no Issue Waiting block"
deny "$ISSUE_SKILL/SKILL.md" 'artifacts:' "repo-issue uses References, not an artifacts field"
for f in "$DOC" "$PR_SKILL/SKILL.md" "$BANK/repo-pr.md" \
         "$COMMON/skills/change-review/SKILL.md" "$BANK/change-review.md" \
         "$COMMON/skills/change-review/references/checklists.md" "$RULE"; do
  if instructions "$f" | grep -qE 'gh issue edit|Waiting 區段'; then
    bad "${f#"$ROOT"/} asks for no Issue body rewrite"
  else
    ok "${f#"$ROOT"/} asks for no Issue body rewrite"
  fi
done

# ── simplify-github-issue 5.x: sources are material, the Issue is a rewritten task ─
echo "SGI-4 source-to-content quality"
for label in '來源實文：' '產出 Issue：' '內容判定：'; do
  n="$(grep -cF -- "- $label" "$ISSUE_CASES" 2>/dev/null | tr -d ' ')"
  [[ "${n:-0}" -ge 3 ]] && ok "at least 3 source-to-content cases state '$label' (${n:-0})" \
    || bad "at least 3 source-to-content cases state '$label' (${n:-0})"
done
grep -E '^### GI-[0-9]+' "$ISSUE_CASES" 2>/dev/null | grep -qF '對話新決策' \
  && ok "repo-issue has a case where the session overrides a recorded decision" \
  || bad "repo-issue has a case where the session overrides a recorded decision"
deny "$ISSUE_CASES" '18 項細節任務' "no content case stands on a task count without the tasks"
deny "$ISSUE_SKILL/SKILL.md" 'stop at the first that applies' "explicit records do not exclude the session discussion"
want "$ISSUE_SKILL/SKILL.md" 'Always merge the relevant current-session discussion' "repo-issue merges session decisions into named sources"
issue_section | grep -qF "Do not keep the record's layout" \
  && ok "repo-issue rewrites sources into a task, not the record layout" \
  || bad "repo-issue rewrites sources into a task, not the record layout"
deny "$ISSUE_SKILL/references/examples.md" 'issues/7 合併' "example dependency names a mergeable PR, not an Issue"
want "$ISSUE_SKILL/references/examples.md" '/pull/' "example dependency links the PR whose merge releases it"

# Review r06 replay: a Change's task plan became Issue Tasks group-for-group.
want "$ISSUE_SKILL/SKILL.md" "not the plan's groups" "repo-issue turns a task plan into checkable outcomes"
issue_section | grep -qF 'test-by-test list' \
  && ok "repo-issue Tasks are outcomes, not the implementation plan" || bad "repo-issue Tasks are outcomes, not the implementation plan"

# Review r06 replay: a missing named source must halt; §3 must allow the C-20 fallback.
want "$ISSUE_SKILL/SKILL.md" 'stop and ask the user to confirm' "a missing named source halts before any remote call"
want "$ISSUE_SKILL/SKILL.md" 'another configured tool has it' "repo-issue lets another configured tool cover a missing capability"

# ── simplify-github-pr 1.x: sources, minimal PR frame, no Git writes ─────────
# Maps to openspec/changes/simplify-github-pr specs/github-pr.
echo "SGP-1 PR sources, frame and Git boundary"
PR_CASES="$BANK/repo-pr.md"
# PR layouts: the markdown layouts held by the repo-pr skill.
pr_section() { awk '/^```markdown/{f=1;next} f&&/^```/{f=0} f' "$PR_SKILL/SKILL.md" 2>/dev/null; }
body="$(fence_with "$PR_SKILL/SKILL.md" '## Summary' | tr '\n' '|')"
[[ "$body" == '## Summary|'*'## References|'*'## Next actions|' && "$(fence_tail "$PR_SKILL/SKILL.md" '## Summary')" == "$TRAILER2" ]] \
  && ok "PR body starts with Summary and ends with the trailer" || bad "PR body starts with Summary and ends with the trailer ($body)"
pr_section | grep -qE '^- branch:|^## Handoff|^- work-item:' && bad "PR layouts have no Handoff, branch or Work Item line" || ok "PR layouts have no Handoff, branch or Work Item line"
for field in '- OpenSpec change: <' '- Refs #' '## Dependencies' 'Co-Authored-By:' 'AI-Assisted-By:'; do
  pr_section | grep -qF -- "$field" && ok "PR template has '$field'" || bad "PR template has '$field'"
done
for field in '- brach:' 'wk-agent-ops:handoff:start' '### Provenance' '### design-approval' '### Reviews' '- phase:' '- owner:'; do
  pr_section | grep -qF -- "$field" && bad "PR template drops '$field'" || ok "PR template drops '$field'"
done
# streamline-github-pr-publication: only create may publish Git; update/reply/close never do.
nongit_part() { sed -n '/^## Operation: update/,/^## Reporting/p' "$PR_SKILL/SKILL.md" 2>/dev/null; }
if nongit_part | grep -vE '^- (禁止|Forbidden)：' | grep -qE 'git push|git commit|git add|git-commit-writer'; then
  bad "update, reply and close instruct no staging, commit or push"
else
  ok "update, reply and close instruct no staging, commit or push"
fi
want "$PR_SKILL/SKILL.md" 'publish` operation is removed' "repo-pr keeps publish removed"
want "$PR_SKILL/SKILL.md" 'Always merge the relevant current-session discussion' "repo-pr merges session decisions into named sources"
want "$PR_SKILL/SKILL.md" 'work-items/WI-*/README.md' "repo-pr reads Work Items directly"
pr_section | grep -qE '^(XIRP-)?SESSION-ID:|^Posted-By:|^## Author' && bad "PR layouts carry no Author block or session line" || ok "PR layouts carry no Author block or session line"
for label in '來源實文：' '產出 PR：' '內容判定：'; do
  n="$(grep -cF -- "- $label" "$PR_CASES" 2>/dev/null | tr -d ' ')"
  [[ "${n:-0}" -ge 3 ]] && ok "at least 3 PR source-to-content cases state '$label' (${n:-0})" \
    || bad "at least 3 PR source-to-content cases state '$label' (${n:-0})"
done
for t in '對話新決策' '未發布' '設計 PR' '沒有追蹤資料' '唯一既有 PR' '多個 PR' '缺少遠端分支' '空 diff' \
         'dirty checkout' 'plain body' 'legacy markers' '並行' '後補 Issue' '舊 publish' '未知模型'; do
  grep -E '^### GP-[0-9]+' "$PR_CASES" 2>/dev/null | grep -qF -- "$t" \
    && ok "repo-pr has a case for '$t'" || bad "repo-pr has a case for '$t'"
done

# Replay r01 gaps: plan enumeration, approval discovery, review next step, merged-PR close.
want "$PR_SKILL/SKILL.md" 'without enumerating its groups' "repo-pr links a task plan without enumerating it"
want "$PR_SKILL/SKILL.md" 'comments,reviews' "repo-pr reads reviews when looking for approval events"
want "$PR_SKILL/SKILL.md" 'Apply still needs' "a design pass reminds that Apply still needs human approval"
pr_section | grep -qF '下一步：' && ok "review reply template has a next step" || bad "review reply template has a next step"
want "$PR_SKILL/SKILL.md" 'already merged or closed counts as ended' "close treats an already ended PR as confirmed"

# ── simplify-github-pr 2.x: replies and independent approval events ─────────
echo "SGP-2 PR replies and approval events"
review="$(fence_with "$PR_SKILL/SKILL.md" '## Review' | tr '\n' '|')"
changes="$(awk '/^Fix reply:/{f=1} f' "$PR_SKILL/SKILL.md" | fence_with /dev/stdin '## Changes' | head -4 | tr '\n' '|')"
[[ "$review" == '## Review|## Verification|## Next actions|' && "$(fence_tail "$PR_SKILL/SKILL.md" '## Review')" == "$TRAILER2" ]] \
  && ok "reviewer reply is Review → Verification → Next actions → trailer" \
  || bad "reviewer reply is Review → Verification → Next actions → trailer ($review)"
[[ "$changes" == '## Changes|## Next actions|' ]] \
  && ok "implementer reply is Changes → Next actions → trailer" \
  || bad "implementer reply is Changes → Next actions → trailer ($changes)"
pr_section | grep -qF -- '- pull-request:' && bad "replies do not restate the PR" || ok "replies do not restate the PR"
reply_part() { sed -n '/^## Operation: reply/,/^## Operation: close/p' "$PR_SKILL/SKILL.md" 2>/dev/null; }
reply_part | grep -qF 'gh pr comment' && ok "reply posts a top-level comment" || bad "reply posts a top-level comment"
reply_part | grep -qF 'reviewed head' && ok "reply binds review content to the reviewed head" || bad "reply binds review content to the reviewed head"
for label in '產出回覆：'; do
  n="$(grep -cF -- "- $label" "$PR_CASES" 2>/dev/null | tr -d ' ')"
  [[ "${n:-0}" -ge 2 ]] && ok "at least 2 reply generation cases (${n:-0})" || bad "at least 2 reply generation cases (${n:-0})"
done
for t in 'Reviewer 回覆' '實作者回覆' '沒有 finding' '無法完成' '既有留言'; do
  grep -E '^### GP-[0-9]+' "$PR_CASES" 2>/dev/null | grep -qF -- "$t" \
    && ok "repo-pr has a case for '$t'" || bad "repo-pr has a case for '$t'"
done
grep -qF -- '- status:' "$APPROVAL" \
  && ok "approval event carries its own status" || bad "approval event carries its own status"
grep -qF '沒有正文批准區塊' "$APPROVAL" \
  && ok "approval records are found without a body block" || bad "approval records are found without a body block"
grep -qF 'source_ref' "$APPROVAL" \
  && ok "approval records still accept a legacy body source_ref" || bad "approval records still accept a legacy body source_ref"

# ── simplify-github-pr 3.x: close and uniform result checks ──────────────────
echo "SGP-3 close and result checks"
close_part() { sed -n '/^## Operation: close/,/^## Reporting/p' "$PR_SKILL/SKILL.md" 2>/dev/null; }
close_part | grep -qF 'gh pr close' && ok "close closes the PR" || bad "close closes the PR"
# standardize-github-collaboration-records: PR close no longer closes Issues.
close_part | grep -vE '^- (禁止|Forbidden)：' | grep -qF 'gh issue close' \
  && bad "PR close never closes an Issue" || ok "PR close never closes an Issue"
if instructions "$PR_SKILL/SKILL.md" | grep -qE 'gh pr merge|--delete-branch|gh pr reopen|gh issue reopen'; then
  bad "repo-pr never instructs merge, branch deletion or reopen"
else
  ok "repo-pr never instructs merge, branch deletion or reopen"
fi
for t in '直接 Issue 與依賴' '沒有 Issue' '關聯歧義' '多個直接 Issue' 'PR close 失敗' 'Closure 已發布' '已 closed' '已 merged'; do
  grep -E '^### GP-[0-9]+' "$PR_CASES" 2>/dev/null | grep -qF -- "$t" \
    && ok "repo-pr has a close case for '$t'" || bad "repo-pr has a close case for '$t'"
done
for op in create update reply close; do
  for t in '回讀失敗' '結果不明'; do
    grep -E '^### GP-[0-9]+' "$PR_CASES" 2>/dev/null | grep -F -- "$op" | grep -qF -- "$t" \
      && ok "repo-pr has a '$op $t' case" || bad "repo-pr has a '$op $t' case"
  done
done

# codex-simplify-pr-r02/F-01: a cancelled Issue was stored as closed/completed.
# standardize-github-collaboration-records moves Issue closure into repo-issue close.
echo "SGP-4 Issue close reason follows the evidence"
issue_close_part() { sed -n '/^## Operation: close/,/^## Reporting/p' "$ISSUE_SKILL/SKILL.md" 2>/dev/null; }
issue_close_part | grep -qE 'gh issue close .*--reason' && ok "Issue close sets an explicit close reason" \
  || bad "Issue close sets an explicit close reason"
issue_close_part | grep -qF '"not planned"' && ok "cancelled or superseded work closes as not planned" \
  || bad "cancelled or superseded work closes as not planned"
issue_close_part | grep -qF 'stateReason' && ok "Issue close reads back the stored close reason" || bad "Issue close reads back the stored close reason"
issue_close_part | grep -qF 'state_reason' && ok "Issue close names the MCP state_reason field" || bad "Issue close names the MCP state_reason field"
if instructions "$ISSUE_SKILL/SKILL.md" | grep -E 'gh issue close' | grep -vqF -- '--reason'; then
  bad "every repo-issue close command carries --reason"
else
  ok "every repo-issue close command carries --reason"
fi
if grep -E '^- 預期呼叫：' "$ISSUE_CASES" "$PR_CASES" 2>/dev/null | grep -E 'gh issue close [0-9]+' | grep -vqF -- '--reason'; then
  bad "every expected Issue close call in the cases carries --reason"
else
  ok "every expected Issue close call in the cases carries --reason"
fi
grep -qF 'stateReason: NOT_PLANNED' "$ISSUE_CASES" && ok "an Issue case reads back NOT_PLANNED" || bad "an Issue case reads back NOT_PLANNED"
grep -qF 'stateReason: COMPLETED' "$ISSUE_CASES" && ok "an Issue case keeps COMPLETED for finished work" || bad "an Issue case keeps COMPLETED for finished work"
issue_section | grep -qF 'reason mismatch' && ok "repo-issue ties the stored close reason to evidence" \
  || bad "repo-issue ties the stored close reason to evidence"

# ── streamline-github-pr-publication: create publishes; dual session Author ──
# Maps to openspec/changes/streamline-github-pr-publication specs/github-pr.
echo "SPP-1 create performs the necessary Git publication"
create_part() { sed -n '/^## Operation: create/,/^## Operation: update/p' "$PR_SKILL/SKILL.md" 2>/dev/null; }
for cmd in 'git status --porcelain=v1 --untracked-files=all' 'git add -- <pr-paths>' \
           'git commit --cleanup=verbatim -m "<message>" -- <pr-paths>' 'git remote get-url --push <remote>' \
           'git push <remote> HEAD:refs/heads/<head-branch>' 'git ls-remote <remote> refs/heads/<head-branch>'; do
  create_part | grep -qF -- "$cmd" && ok "create documents '$cmd'" || bad "create documents '$cmd'"
done
if create_part | awk '/^ *```/{f=!f; next} f' | grep -qE -- '--force|--no-verify|git add -A|git stash|git reset'; then
  bad "create never forces, bypasses hooks, stages everything or discards work"
else
  ok "create never forces, bypasses hooks, stages everything or discards work"
fi
create_part | grep -qF 'whole-worktree' && ok "create limits the whole-worktree commit writer to all-PR worktrees" \
  || bad "create limits the whole-worktree commit writer to all-PR worktrees"
create_part | grep -qF 'without asking again' && ok "create does not re-ask for routine publication" \
  || bad "create does not re-ask for routine publication"
deny "$DOC" 'Issue／PR 操作不 commit、不 push' "contract no longer forbids create from publishing"
deny "$ROOT/README.md" '兩個入口都不 commit、不 push' "README no longer forbids create from publishing"
for t in '未 commit' '已 commit 未 push' '已發布的分支' '前置 base' 'push 被拒' 'hook 失敗' 'non-fast-forward' \
         'push 後 create 失敗' 'push 後 create 結果不明' '混合工作區'; do
  grep -E '^### GP-[0-9]+' "$PR_CASES" 2>/dev/null | grep -qF -- "$t" \
    && ok "repo-pr has a publication case for '$t'" || bad "repo-pr has a publication case for '$t'"
done

echo "SPP-2 posts carry no session identifiers (simplify-post-format-and-trailers 2.1)"
n="$(pr_section | grep -cE '^(XIRP-)?SESSION-ID:')"
[[ "$n" == 0 ]] && ok "no PR layout has a session line" || bad "no PR layout has a session line ($n)"
deny "$PR_SKILL/SKILL.md" 'look up both IDs before' "repo-pr no longer looks up session IDs"
deny "$PR_SKILL/SKILL.md" 'CHIRP_SESSION_ID' "repo-pr reads no session environment key"
for t in 'Session ID 也不寫' 'Reviewer 回覆只帶自己的' '沒有已驗證 email' 'Codex 發文帶' '未知模型'; do
  grep -E '^### GP-[0-9]+' "$PR_CASES" 2>/dev/null | grep -qF -- "$t" \
    && ok "repo-pr has a trailer case for '$t'" || bad "repo-pr has a trailer case for '$t'"
done

# ── standardize-github-collaboration-records ─────────────────────────────────
# Maps to openspec/changes/standardize-github-collaboration-records specs.
# Static presence only; source-to-output replays are recorded separately.
echo "SCR-1 shared frame: content, Next actions, trailer"
frame_part() { frame_of "$ISSUE_SKILL/SKILL.md"; }
for term in '## Next actions' 'local-only' '"Attribution trailer"'; do
  frame_part | grep -qF -- "$term" && ok "shared frame defines '$term'" || bad "shared frame defines '$term'"
done
for term in '## Author' '原報告作者:' 'SESSION-ID:' 'XIRP-SESSION-ID:' 'Posted-By:'; do
  frame_part | grep -qF -- "$term" && bad "shared frame no longer writes '$term'" || ok "shared frame no longer writes '$term'"
done
for t in 'Direct associations' 'Dependencies' 'background' '`branch`, `work-item`, and `depends-on`' 'left as written'; do
  frame_part | grep -qF -- "$t" && ok "frame states association rule '$t'" || bad "frame states association rule '$t'"
done
frame_part | grep -qF 'Older posts with `null` fields' && bad "frame drops the legacy null-field reading rules" || ok "frame drops the legacy null-field reading rules"
n="$(issue_section | grep -cE '^(XIRP-)?SESSION-ID:|^## Author')"
[[ "$n" == 0 ]] && ok "no repo-issue layout has an Author block or session line" \
  || bad "no repo-issue layout has an Author block or session line ($n)"
issue_section | grep -qF 'Acceptance criteria' && ok "Issue body names Acceptance criteria" || bad "Issue body names Acceptance criteria"
frame_part | grep -qF '（貼文工具與已知模型）' && bad "frame does not exempt Issues from Session IDs" \
  || ok "frame does not exempt Issues from Session IDs"
pr_section | grep -qF 'close 時一起關閉的 Issue' && bad "PR Handoff issue no longer implies closure" \
  || ok "PR Handoff issue no longer implies closure"

echo "SCR-2 pause summaries and Closure"
cp_part() { frame_of "$ISSUE_SKILL/SKILL.md"; }
cl_part() { cat "$ISSUE_SKILL/SKILL.md" "$PR_SKILL/SKILL.md" 2>/dev/null; }
# simplify-post-format-and-trailers 4.1: no Checkpoint post type; pause summaries are progress comments.
for s in "$ISSUE_SKILL" "$PR_SKILL"; do
  [[ -z "$(fence_with "$s/SKILL.md" '## Checkpoint')" ]] && ok "$(basename "$s") has no Checkpoint layout" || bad "$(basename "$s") has no Checkpoint layout"
done
[[ -n "$(fence_with "$ISSUE_SKILL/SKILL.md" '## Closure')" ]] && ok "repo-issue defines the Closure layout" || bad "repo-issue defines the Closure layout"
for h in 'the current state' 'confirmed decisions or results' 'open questions' 'the published version or the work not yet published' \
         'the evidence' 'Next actions' 'Link the formal tasks instead of copying them' 'Routine progress stays short'; do
  cp_part | grep -qF -- "$h" && ok "pause summary states '$h'" || bad "pause summary states '$h'"
done
cp_part | grep -qF 'checks the events after it and the current version' && ok "receivers reconcile events after a summary" || bad "receivers reconcile events after a summary"
cp_part | grep -qF 'never settle it by timestamp' && ok "conflicting summaries are raised, not settled by timestamp" || bad "conflicting summaries are raised, not settled by timestamp"
cp_part | grep -qF 'An earlier Checkpoint post is read as a summary' && ok "earlier Checkpoint posts read as summaries" || bad "earlier Checkpoint posts read as summaries"
for h in '### Outcome' '### Remaining work' '## Next actions'; do
  cl_part | grep -qF -- "$h" && ok "Closure has '$h'" || bad "Closure has '$h'"
done
cl_part | grep -qF 'post the Closure first, confirm it' && ok "Closure is confirmed before the state change" \
  || bad "Closure is confirmed before the state change"
cl_part | grep -qF 'without merging' && ok "Closure never implies a merge" || bad "Closure never implies a merge"
deny "$DOC" '關閉 PR 與直接對應的 Issue' "§10 PR close no longer closes Issues"
deny "$DOC" '使用者要求時才把 pass 發布到 PR' "§8 remote pass is posted, not only on request"
deny "$SVG" 'repo-pr close 關 PR 與直接 Issue' "diagram no longer closes Issues from PR close"
want "$SVG" 'repo-issue close' "diagram shows the separate Issue close"
# 'close 部分失敗' and '重試' were C-35, removed as a duplicate of GI-49 (see
# tests/acceptance/README.md); the repo-issue case '摘要成功但 close 失敗' anchors it.
for t in '接手缺本地資料' '摘要過時' '平行摘要衝突' 'target 變更' \
         '人類直接發布' '代發' '雙 Session' '未知 metadata' 'legacy'; do
  grep -E '^### C-[0-9]+' "$SHARED" | grep -qF -- "$t" && ok "shared case for '$t'" || bad "shared case for '$t'"
done

echo "SCR-3 repo-issue close, reply and work identity"
grep -qE '^## Operation: close' "$ISSUE_SKILL/SKILL.md" && ok "repo-issue defines close" || bad "repo-issue defines close"
icp="$(issue_close_part | grep -nE 'gh issue comment|gh issue close' | head -2 | cut -d: -f2- | tr '\n' '|')"
[[ "$icp" == *'gh issue comment'*'|'*'gh issue close'* ]] && ok "Issue close posts Closure before closing" \
  || bad "Issue close posts Closure before closing ($icp)"
issue_close_part | grep -vE '^- (禁止|Forbidden)：' | grep -qF 'gh pr close' \
  && bad "Issue close never closes a PR" || ok "Issue close never closes a PR"
deny "$ISSUE_SKILL/SKILL.md" 'XIRP-SESSION-ID: <' "repo-issue writes no Xirp session field"
want "$ISSUE_SKILL/SKILL.md" 'source hint' "local Work Item IDs are source hints"
want "$ISSUE_SKILL/SKILL.md" 'reply to an Issue' "an Issue reply is an append-only update"
sed -n '/^description:/,/^[a-z]*:/p' "$ISSUE_SKILL/SKILL.md" | grep -qw 'close' \
  && ok "repo-issue description names close" || bad "repo-issue description names close"
for t in 'close 完成' 'close 取消' '驗收未完成' '已關閉' '理由不符' 'close 逾時' '摘要成功但 close 失敗' \
         '不同 WI 同一工作' '相同本地 ID' 'Issue 回覆' '人類直接發布' '交接摘要'; do
  grep -E '^### GI-[0-9]+' "$ISSUE_CASES" 2>/dev/null | grep -qF -- "$t" \
    && ok "repo-issue has a case for '$t'" || bad "repo-issue has a case for '$t'"
done
EX="$ISSUE_SKILL/references/examples.md"
for term in '## Next actions' '## Closure' 'Co-Authored-By: Claude Code <noreply@anthropic.com>' '虛構' 'local-only'; do
  want "$EX" "$term" "Issue examples show '$term'"
done
deny "$EX" '## Checkpoint' "Issue examples have no Checkpoint post"

echo "SCR-4 repo-pr Closure, pause summary and close scope"
cpp="$(close_part | grep -nE 'gh pr comment|gh pr close' | head -2 | cut -d: -f2- | tr '\n' '|')"
[[ "$cpp" == *'gh pr comment'*'|'*'gh pr close'* ]] && ok "PR close posts Closure before closing" \
  || bad "PR close posts Closure before closing ($cpp)"
reply_part | grep -qF 'Progress' && ok "reply covers progress and pause summaries" || bad "reply covers progress and pause summaries"
reply_part | grep -qF 'Review, Changes, progress, or Closure' && ok "reply types are Review, Changes, progress, Closure" || bad "reply types are Review, Changes, progress, Closure"
reply_part | grep -qF 'Closure' && ok "reply covers a Closure summary" || bad "reply covers a Closure summary"
want "$PR_SKILL/SKILL.md" 'links the verified source of the report' "relayed reports link their source instead of naming an original author"
sed -n '/^description:/,/^[a-z]*:/p' "$PR_SKILL/SKILL.md" | grep -qF 'corresponding Issues' \
  && bad "repo-pr description no longer closes Issues" || ok "repo-pr description no longer closes Issues"
if grep -E '^- 預期呼叫：' "$PR_CASES" 2>/dev/null | grep -qF 'gh issue close'; then
  bad "no PR case expects an Issue close"; else ok "no PR case expects an Issue close"; fi
for t in '準備合併' '被取代' 'Closure 已發布' '交接摘要' '代發' '人類直接發布'; do
  grep -E '^### GP-[0-9]+' "$PR_CASES" 2>/dev/null | grep -qF -- "$t" \
    && ok "repo-pr has a case for '$t'" || bad "repo-pr has a case for '$t'"
done
PEX="$PR_SKILL/references/examples.md"
for term in '## Closure' 'reviewer-b-r01/F-01' 'result: pass' '虛構'; do
  want "$PEX" "$term" "PR examples show '$term'"
done
deny "$PEX" '## Checkpoint' "PR examples have no Checkpoint post"
deny "$PEX" '原報告作者:' "PR examples have no original-author line"

# ── simplify-github-design-approval (Issue #17) ──────────────────────────────
# Maps to openspec/changes/simplify-github-design-approval specs. Static checks
# only; Apply decisions are replayed separately.
echo "SDA-1 explicit instruction authorizes Apply; no second identity gate"
# Approval records (format, discovery, version check) live in the repo-pr reference;
# whether implementation may start lives in docs/openspec-workflow.md.
sec43() { cat "$APPROVAL" 2>/dev/null; }
sec63() { cat "$APPROVAL" 2>/dev/null; }
sec9()  { cat "$APPROVAL" 2>/dev/null; }
sec9_auth() { cat "$WORKFLOW" 2>/dev/null; }
deny "$APPROVAL" '記錄者由已信任的專案批准規範或' "approval records drop the recorder allowlist"
sec43 | grep -qF '不要求證明 API 帳號就是使用者本人' && ok "approval records do not demand API-account identity proof" \
  || bad "approval records do not demand API-account identity proof"
sec43 | grep -qF '不能由 repository 權限推導' && ok "approval records still refuse repo access as authorization" \
  || bad "approval records still refuse repo access as authorization"
sec9 | grep -qF '而且能從 PR 找到' && bad "approval records do not require a PR event before Apply" || ok "approval records do not require a PR event before Apply"
sec9 | grep -qF '已授權的記錄者或人類本人' && bad "approval records drop the recorder-or-human author check" || ok "approval records drop the recorder-or-human author check"
for t in 'explicit user instruction' 'or PR event is required' 'Creating a Change' 'technical review pass' \
         'withdrawn' 'API account'; do
  sec9_auth | grep -qF -- "$t" && ok "OpenSpec workflow covers '$t'" || bad "OpenSpec workflow covers '$t'"
done
sec9 | grep -qF '沒有正文批准區塊' && ok "approval records keep legacy event discovery" || bad "approval records keep legacy event discovery"

echo "SDA-2 approval record: optional human identifier, honest metadata"
sec63 | grep -qF '人類批准者的 GitHub 帳號>' && bad "§6.3 no longer requires the approver's GitHub account" \
  || ok "§6.3 no longer requires the approver's GitHub account"
sec63 | grep -qF 'approved_by: <已知且可公開的人類識別；未知時整行省略>' && ok "§6.3 approved_by is optional" \
  || bad "§6.3 approved_by is optional"
for f in 'approved_scope:' 'artifact_revision:' 'source_kind:' 'source_ref:' 'recorded_by:' 'recorded_at:' 'approved_at:' 'supersedes:'; do
  sec63 | grep -qF -- "- $f" && ok "§6.3 keeps '$f'" || bad "§6.3 keeps '$f'"
done
sec63 | grep -qF '實際作者只代表發布帳號' && ok "§6.3 actual author is the publisher, not identity proof" \
  || bad "§6.3 actual author is the publisher, not identity proof"
deny "$SHARED" '明文指定 `octo-dev` 為可以代記人類' "shared case fixture has no recorder allowlist"
for t in '未知人類帳號' 'API 帳號與委託者不同' '沒有 PR 事件但已有明確實作指示' '只要求建立 Change' '來源不明的批准宣稱' '授權撤回'; do
  grep -E '^### C-[0-9]+' "$SHARED" | grep -qF -- "$t" && ok "shared case for '$t'" || bad "shared case for '$t'"
done
want "$WORKFLOW" 'explicit user instruction' "OpenSpec workflow accepts an explicit user instruction"
deny "$COMMON/AGENTS.md" '批准記錄者授權' "AGENTS seed drops recorder authorization"

echo "SDA-3 entries share the same approval semantics"
CR_SKILL="$COMMON/skills/change-review/SKILL.md"; CR_CASES="$BANK/change-review.md"
for f in "$PR_SKILL/SKILL.md" "$CR_SKILL"; do
  if grep -qE 'authorized recorder|contract 4\.3' "$f"; then bad "${f#"$ROOT"/} drops the recorder gate"; else ok "${f#"$ROOT"/} drops the recorder gate"; fi
done
want "$PR_SKILL/SKILL.md" 'omit the human identifier field' "repo-pr omits an unknown human identifier"
want "$PR_SKILL/SKILL.md" 'never infer it from the API login' "repo-pr never infers identity from the API login"
want "$CR_SKILL" 'explicit user instruction' "change-review recognizes an explicit instruction"
for f in "$PR_CASES" "$CR_CASES"; do
  deny "$f" '為可以代記人類設計批准的記錄者' "${f#"$ROOT"/} fixture has no recorder allowlist"
done
grep -E '^### GP-[0-9]+' "$PR_CASES" | grep -qF '未知帳號的批准紀錄' && ok "repo-pr case for an unknown-account approval reply" \
  || bad "repo-pr case for an unknown-account approval reply"
grep -E '^### CR-[0-9]+' "$CR_CASES" | grep -qF '明確指示涵蓋實作' && ok "change-review case for an explicit implementation instruction" \
  || bad "change-review case for an explicit implementation instruction"
deny "$SVG" '可由已授權 Agent 具名代記' "diagram drops the named-recorder wording"

# codex-sgda-r01/F-01, F-02: version binding covers the real worktree and
# local-only design revisions.
echo "SDA-4 design version check covers the worktree and local-only revisions"
sec9 | grep -qF 'git diff --quiet <artifact_revision> HEAD' && bad "§9 no longer compares commits only" \
  || ok "§9 no longer compares commits only"
for t in 'git diff --quiet <artifact_revision> -- openspec/changes/<change-id>/' \
         'git ls-files --others --exclude-standard -- openspec/changes/<change-id>/' \
         '結束碼大於 1' '只差在 tasks 的勾選' '不能當成相同'; do
  sec9 | grep -qF -- "$t" && ok "§9 covers '$t'" || bad "§9 covers '$t'"
done
for t in 'unpublished-snapshot' "printf '%s\\0'" '另一台機器' '不編造 commit'; do
  sec63 | grep -qF -- "$t" && ok "§6.3 covers '$t'" || bad "§6.3 covers '$t'"
done
for t in '工作區設計已實質改變' '只有 tasks 勾選' '基線不可得' '本機未提交規劃記到 PR'; do
  grep -E '^### C-[0-9]+' "$SHARED" | grep -qF -- "$t" && ok "shared case for '$t'" || bad "shared case for '$t'"
done
want "$PR_SKILL/SKILL.md" 'unpublished snapshot' "repo-pr records a local-only design revision honestly"

echo "SDA-5 rehearsal of the documented version check (real Git)"
VT="$(mktemp -d)"; VR="$VT/repo"; CH="openspec/changes/add-export"
vg() { git -C "$VR" "$@"; }
snap() {                           # documented unpublished-snapshot digest of $1 (Change root)
  ( cd "$1" && find . -type f | sed 's|^\./||' | LC_ALL=C sort | while IFS= read -r f; do
      printf '%s\0' "$f"
      if [ "$(basename "$f")" = tasks.md ]; then sed 's/^\([[:space:]]*\)- \[x\] /\1- [ ] /' "$f"; else cat "$f"; fi
      printf '\0'
    done ) | shasum -a 256 | cut -d' ' -f1
}
changed() {                        # documented check: 0 same, 1 changed, 2 not verifiable
  local rev="$1" rc
  vg rev-parse --verify -q "$rev^{commit}" >/dev/null || return 2
  vg diff --quiet "$rev" -- "$CH/" ':(exclude)'"$CH/tasks.md"; rc=$?
  (( rc > 1 )) && return 2; (( rc == 1 )) && return 1
  [[ -n "$(vg ls-files --others --exclude-standard -- "$CH/")" ]] && return 1
  # tasks.md: only checkbox state may differ
  diff -q <(vg show "$rev:$CH/tasks.md" 2>/dev/null | sed 's/- \[x\] /- [ ] /') \
          <(sed 's/- \[x\] /- [ ] /' "$VR/$CH/tasks.md") >/dev/null || return 1
  return 0
}
git init -q -b main "$VR"; vg config user.name T; vg config user.email t@example.invalid; vg config commit.gpgsign false
mkdir -p "$VR/$CH/specs/x"; printf 'decision A\n' > "$VR/$CH/design.md"; printf 'req\n' > "$VR/$CH/specs/x/spec.md"
printf -- '- [ ] 1.1 do it\n' > "$VR/$CH/tasks.md"
vg add -A; vg commit -q -m d1; D1="$(vg rev-parse HEAD)"; S1="$(snap "$VR/$CH")"
changed "$D1"; [[ $? == 0 ]] && ok "unchanged artifacts match the approved revision" || bad "unchanged artifacts match the approved revision"
sed -i.bak 's/- \[ \]/- [x]/' "$VR/$CH/tasks.md"; rm -f "$VR/$CH/tasks.md.bak"
changed "$D1"; [[ $? == 0 ]] && ok "task checkbox progress is bookkeeping, not a design change" || bad "task checkbox progress is bookkeeping, not a design change"
[[ "$(snap "$VR/$CH")" == "$S1" ]] && ok "snapshot digest ignores task checkbox progress" || bad "snapshot digest ignores task checkbox progress"
printf 'decision B\n' > "$VR/$CH/design.md"
vg diff --quiet "$D1" HEAD -- "$CH/" && ok "(gap reproduced) commit-to-HEAD comparison misses the worktree change" \
  || bad "(gap reproduced) commit-to-HEAD comparison misses the worktree change"
changed "$D1"; [[ $? == 1 ]] && ok "unstaged design change is detected" || bad "unstaged design change is detected"
[[ "$(snap "$VR/$CH")" != "$S1" ]] && ok "snapshot digest changes with the design" || bad "snapshot digest changes with the design"
vg add "$CH/design.md"
changed "$D1"; [[ $? == 1 ]] && ok "staged design change is detected" || bad "staged design change is detected"
vg checkout -q "$D1" -- "$CH/design.md"; printf 'new\n' > "$VR/$CH/specs/x/extra.md"
changed "$D1"; [[ $? == 1 ]] && ok "untracked design artifact is detected" || bad "untracked design artifact is detected"
rm -f "$VR/$CH/specs/x/extra.md"
changed "0000000000000000000000000000000000000000"; [[ $? == 2 ]] && ok "missing baseline is not verifiable, never 'same'" \
  || bad "missing baseline is not verifiable, never 'same'"
rm -rf "$VT"

# ── simplify-github-author-format (Issue #18) ────────────────────────────────
# Maps to openspec/changes/simplify-github-author-format specs.
echo "SAF-1 Author drops mode and human-account lines"
sec6_all() { cat "$ISSUE_SKILL/SKILL.md" "$PR_SKILL/SKILL.md" 2>/dev/null; }
in_fences() { awk '/^ *```/{f=!f; next} f'; }
n="$(sec6_all | in_fences | grep -cE '^[[:space:]]*(方式|人類):')"
[[ "$n" == 0 ]] && ok "no entry layout writes a mode or human-account line" || bad "no entry layout writes a mode or human-account line ($n)"
if sec6_all | in_fences | grep -qE '^[[:space:]]*(mode|Mode|publisher-human|發布方式|委託者|Human):'; then
  bad "no synonymous replacement label"; else ok "no synonymous replacement label"; fi
n="$(sec6_all | in_fences | grep -cE '^(XIRP-)?SESSION-ID:')"
[[ "$n" == 0 ]] && ok "Agent templates carry no session field" || bad "Agent templates carry no session field ($n)"
frame_part | grep -qF 'with no Agent involved, has no trailer' && ok "pure human-direct posts omit the trailer" \
  || bad "pure human-direct posts omit the trailer"
frame_part | grep -qF 'Content an Agent composes or posts' && ok "agent-on-behalf posts keep Agent metadata" || bad "agent-on-behalf posts keep Agent metadata"
frame_part | grep -qF 'are left as written' && ok "legacy Author blocks stay readable" || bad "legacy Author blocks stay readable"
sec63 | grep -qF 'approved_by' && ok "approval event keeps approved_by (Issue #17 untouched)" || bad "approval event keeps approved_by (Issue #17 untouched)"
for t in 'Agent 代人類發布' '新格式代發' '舊格式後追加新內容'; do
  grep -E '^### C-[0-9]+' "$SHARED" | grep -qF -- "$t" && ok "shared case for '$t'" || bad "shared case for '$t'"
done

# codex-author-r01/F-01: prose rules and inline expectations, not only template fences.
awk '/^## recorded_by/{f=1} f' "$APPROVAL" | grep -qE '方式|人類' && bad "provenance table names no mode/human Author line" || ok "provenance table names no mode/human Author line"
deny "$ISSUE_SKILL/SKILL.md" 'Goal, Next actions, and Author are always' "repo-issue does not require Author unconditionally"
issue_section | grep -qF 'is left out of a human-direct post' && ok "repo-issue requires the trailer only when an Agent posts" || bad "repo-issue requires the trailer only when an Agent posts"
inline_old() { grep -hE '^- (判定|預期呼叫|產出[^：]*)：' "$@" 2>/dev/null | grep -E '`(方式|人類): '; }
if inline_old "$DOC" "$ISSUE_SKILL"/references/*.md "$PR_SKILL"/references/*.md \
     "$COMMON"/skills/change-review/references/*.md "$COMMON"/skills/openspec-commit/references/*.md >/dev/null; then
  bad "no expected output or judgement asks for a mode/human Author line"
else
  ok "no expected output or judgement asks for a mode/human Author line"
fi
deny "$ISSUE_SKILL/references/examples.md" '省略模型與未確認的' "Issue example no longer mentions an omitted human field"

echo "SAF-2 entries and references write the reduced Author"
CRS="$COMMON/skills/change-review/SKILL.md"
for f in "$ISSUE_SKILL/SKILL.md" "$PR_SKILL/SKILL.md"; do
  if grep -qE '方式: Agent 協助`|方式: 人類直接發布|`人類` only' "$f"; then bad "${f#"$ROOT"/} no longer instructs mode/human lines"
  else ok "${f#"$ROOT"/} no longer instructs mode/human lines"; fi
  want "$f" 'no agent involved carries no trailer' "${f#"$ROOT"/} states the human-direct exception"
done
deny "$CRS" '原報告作者' "change-review no longer identifies an implementer from relay lines"
for f in "$ISSUE_SKILL/references/examples.md" "$ISSUE_CASES" "$PR_SKILL/references/examples.md" "$PR_CASES" \
         "$BANK/change-review.md" "$COMMON/skills/openspec-commit/references/examples.md"; do
  n="$(grep -cE '^[[:space:]]*(方式|人類): ' "$f")"
  [[ "$n" == 0 ]] && ok "${f#"$ROOT"/} writes no mode/human Author line" || bad "${f#"$ROOT"/} writes no mode/human Author line ($n)"
done
grep -E '^### GI-[0-9]+' "$ISSUE_CASES" | grep -qF '舊格式 Issue 追加留言' && ok "repo-issue case: new comment on a legacy Issue" \
  || bad "repo-issue case: new comment on a legacy Issue"
grep -E '^### GP-[0-9]+' "$PR_CASES" | grep -qF '新格式代發報告' && ok "repo-pr case: relay with the new markers" \
  || bad "repo-pr case: relay with the new markers"

# ── 4.1 Managed delivery and legacy script retirement ────────────────────────
echo "4.1 managed delivery"
T="$(new_target)"
mkdir -p "$T/scripts/github" "$T/docs/diagrams" "$T/work-items/WI-20260101-keep"
printf 'own helper\n' > "$T/scripts/github/local-helper.sh"
printf 'own script\n' > "$T/scripts/own.sh"
printf '<svg/>\n'     > "$T/docs/diagrams/own.svg"
printf 'record\n'     > "$T/work-items/WI-20260101-keep/README.md"
git -C "$T" config credential.helper 'store --file=/home/u/FAKE_SECRET_INSTALL_TEST'
KEEP_BEFORE="$(cat "$T/scripts/github/local-helper.sh" "$T/scripts/own.sh" "$T/docs/diagrams/own.svg" \
  "$T/work-items/WI-20260101-keep/README.md" "$T/.git/config" | shasum | awk '{print $1}')"
run_install "$T"
for f in $MANAGED; do
  cmp -s "$COMMON/$f" "$T/$f" && ok "first install delivers $f" || bad "first install delivers $f"
done
[[ ! -e "$T/$LEGACY" ]] && ok "fresh install does not deliver the retired script" || bad "fresh install does not deliver the retired script"
for f in $MANAGED; do
  [[ -f "$T/$f" ]] && printf 'local edit\n' > "$T/$f"
done
run_install "$T"
for f in $MANAGED; do
  cmp -s "$COMMON/$f" "$T/$f" && ok "re-install refreshes edited $f" || bad "re-install refreshes edited $f"
done
S_BEFORE="$(for f in $MANAGED; do sum1 "$T/$f"; done)"
run_install "$T"
[[ "$(for f in $MANAGED; do sum1 "$T/$f"; done)" == "$S_BEFORE" && -n "$S_BEFORE" ]] \
  && ok "a further install is idempotent" || bad "a further install is idempotent"
KEEP_AFTER="$(cat "$T/scripts/github/local-helper.sh" "$T/scripts/own.sh" "$T/docs/diagrams/own.svg" \
  "$T/work-items/WI-20260101-keep/README.md" "$T/.git/config" 2>/dev/null | shasum | awk '{print $1}')"
[[ "$KEEP_AFTER" == "$KEEP_BEFORE" ]] \
  && ok "unrelated scripts, diagrams, Work Items and credential config preserved" \
  || bad "unrelated scripts, diagrams, Work Items and credential config preserved"
if log_of "$T" | grep -q 'FAKE_SECRET_INSTALL_TEST'; then
  bad "installer output carries no credential configuration"
else
  ok "installer output carries no credential configuration"
fi

# An unmodified copy of the retired script is a managed artifact: remove it.
T="$(new_target)"; mkdir -p "$T/scripts/github"
git -C "$ROOT" show "$LEGACY_REV:template/common/$LEGACY" > "$T/$LEGACY"; chmod +x "$T/$LEGACY"
printf 'own helper\n' > "$T/scripts/github/local-helper.sh"
run_install "$T"
[[ ! -e "$T/$LEGACY" ]] && ok "unmodified legacy script is removed" || bad "unmodified legacy script is removed"
[[ -f "$T/scripts/github/local-helper.sh" ]] \
  && ok "neighbouring project script survives the removal" || bad "neighbouring project script survives the removal"
log_of "$T" | grep -q "removed retired $LEGACY" \
  && ok "removal is reported" || bad "removal is reported"
T="$(new_target)"; mkdir -p "$T/scripts/github"
git -C "$ROOT" show "$LEGACY_REV:template/common/$LEGACY" > "$T/$LEGACY"
run_install "$T"
[[ ! -d "$T/scripts/github" ]] && ok "a directory left empty by the removal is removed" || bad "a directory left empty by the removal is removed"

# A modified or unknown copy cannot be removed safely: keep it and report it.
T="$(new_target)"; mkdir -p "$T/scripts/github"
{ git -C "$ROOT" show "$LEGACY_REV:template/common/$LEGACY"; printf '# local change\n'; } > "$T/$LEGACY"
L_BEFORE="$(sum1 "$T/$LEGACY")"
run_install "$T"
[[ "$(sum1 "$T/$LEGACY")" == "$L_BEFORE" ]] \
  && ok "modified legacy script is left byte-identical" || bad "modified legacy script is left byte-identical"
log_of "$T" | grep -q "left $LEGACY in place" \
  && ok "kept legacy script is reported as no longer used" || bad "kept legacy script is reported as no longer used"

for skill in repo-issue repo-pr; do
  T="$(new_target)"; run_install "$T"
  if diff -r "$COMMON/skills/$skill" "$T/.claude/skills/$skill" >/dev/null 2>&1 \
    && diff -r "$COMMON/skills/$skill" "$T/.agents/skills/$skill" >/dev/null 2>&1; then
    ok "$skill and its cases reach both skill directories"
  else
    bad "$skill and its cases reach both skill directories"
  fi
done
if cmp -s "$RULE" "$T/.claude/rules/repo-handoff.md" && cmp -s "$RULE" "$T/.agents/rules/repo-handoff.md"; then
  ok "rule reaches .claude/rules and the .agents/rules mirror"
else
  bad "rule reaches .claude/rules and the .agents/rules mirror"
fi
# A tool that reads only AGENTS.md reaches the contract through managed files.
if has "$T/AGENTS.md" 'docs/agent-protocol.md' && has "$T/docs/agent-protocol.md" 'docs/repo-handoff.md' \
  && [[ -f "$T/docs/repo-handoff.md" ]]; then
  ok "AGENTS.md → protocol → integration guide chain is reachable"
else
  bad "AGENTS.md → protocol → integration guide chain is reachable"
fi
for s in repo-issue repo-pr change-review openspec-commit; do
  if has "$T/docs/repo-handoff.md" ".agents/skills/$s/SKILL.md" && [[ -f "$T/.agents/skills/$s/SKILL.md" ]]; then
    ok "integration guide → .agents/skills/$s/SKILL.md is reachable"
  else
    bad "integration guide → .agents/skills/$s/SKILL.md is reachable"
  fi
done

# ── 4.2 This repository's installed copies match their sources ───────────────
echo "4.2 repository installation"
for f in $MANAGED; do
  cmp -s "$COMMON/$f" "$ROOT/$f" && ok "repository $f synchronized" || bad "repository $f synchronized"
done
[[ ! -e "$ROOT/$LEGACY" ]] && ok "repository no longer carries the retired script" || bad "repository no longer carries the retired script"
for skill in repo-issue repo-pr; do
  if diff -r "$COMMON/skills/$skill" "$ROOT/.claude/skills/$skill" >/dev/null 2>&1 \
    && diff -r "$COMMON/skills/$skill" "$ROOT/.agents/skills/$skill" >/dev/null 2>&1; then
    ok "repository $skill synchronized"
  else
    bad "repository $skill synchronized"
  fi
done
if cmp -s "$RULE" "$ROOT/.claude/rules/repo-handoff.md" && cmp -s "$RULE" "$ROOT/.agents/rules/repo-handoff.md"; then
  ok "repository rule synchronized"
else
  bad "repository rule synchronized"
fi

# ── separate-github-contract-from-workflow: entry skills hold their own rules ──
# Maps to openspec/changes/separate-github-contract-from-workflow
# specs/github-issue, specs/github-pr and specs/github-change-handoff.
self_sufficient() {               # $1 = skill dir, $2 = name
  local s="$1" n="$2" f
  for f in "$s/SKILL.md" "$s"/references/*.md; do
    [[ -f "$f" ]] || continue
    if grep -qE 'docs/repo-handoff\.md|contract section [0-9]|契約第 ?[0-9]|共用契約' "$f"; then
      bad "${f#"$ROOT"/} depends on no external format document"
    else
      ok "${f#"$ROOT"/} depends on no external format document"
    fi
  done
  [[ -n "$(frame_of "$s/SKILL.md")" ]] && ok "$n holds the shared frame" || bad "$n holds the shared frame"
  for term in '## References' '## Next actions' 'Co-Authored-By:' 'AI-Assisted-By:' '"Attribution trailer"' \
              'local-only' 'with no Agent involved, has no trailer' 'Refs #N'; do
    frame_of "$s/SKILL.md" | grep -qF -- "$term" && ok "$n frame states '$term'" || bad "$n frame states '$term'"
  done
  [[ -n "$(trailer_of "$s/SKILL.md")" ]] && ok "$n holds the attribution trailer block" || bad "$n holds the attribution trailer block"
  for term in 'Fix the full target' 'authoriz' 'Account restriction' 'credential' 'before any retry' \
              'Pause and transfer summaries' '## Closure' 'read back'; do
    grep -qiF -- "$term" "$s/SKILL.md" && ok "$n states '$term'" || bad "$n states '$term'"
  done
}
echo "SCW-3 repo-issue holds its own format and write checks"
self_sufficient "$ISSUE_SKILL" repo-issue
for term in '## Goal' '## Acceptance criteria' '## Changes' 'source hint' 'stateReason'; do
  want "$ISSUE_SKILL/SKILL.md" "$term" "repo-issue states '$term'"
done

echo "SCW-4 repo-pr holds its own format and write checks"
self_sufficient "$PR_SKILL" repo-pr
for term in '## Summary' '## Review' 'reviewed-head:' 'review-id:' '### <review-id>/F-01' \
            'headRepositoryOwner' 'byte-identical' '--json body' 'without merging'; do
  want "$PR_SKILL/SKILL.md" "$term" "repo-pr states '$term'"
done
[[ -f "$PR_SKILL/references/approval-records.md" ]] && ok "repo-pr ships references/approval-records.md" \
  || bad "repo-pr ships references/approval-records.md"
grep -F 'references/approval-records.md' "$PR_SKILL/SKILL.md" 2>/dev/null | grep -qiE '\bread\b.*\b(when|before|if)\b' \
  && ok "repo-pr states when to read approval-records.md" || bad "repo-pr states when to read approval-records.md"
want "$PR_SKILL/SKILL.md" 'docs/openspec-workflow.md' "repo-pr leaves the Apply decision to the OpenSpec workflow"
if [[ -n "$(frame_of "$ISSUE_SKILL/SKILL.md")" ]] && diff <(frame_of "$ISSUE_SKILL/SKILL.md") <(frame_of "$PR_SKILL/SKILL.md") >/dev/null; then
  ok "repo-issue and repo-pr hold an identical shared frame"
else
  bad "repo-issue and repo-pr hold an identical shared frame"
fi

echo "SCW-6 the OpenSpec workflow owns Apply authorization and stage separation"
sec3() { awk '/^## 3\. /{f=1;next} /^## 4\. /{f=0} f' "$WORKFLOW" 2>/dev/null; }
sec5() { awk '/^## 5\. /{f=1;next} /^## /{f=0} f' "$WORKFLOW" 2>/dev/null; }
for t in 'traceable handoff' 'published approval record' 'does not authorize' 'agent suggestion' \
         'Clarify' 'pause' 'does not include permission to publish' 'returns to'; do
  sec3 | grep -qF -- "$t" && ok "workflow §3 covers '$t'" || bad "workflow §3 covers '$t'"
done
for t in 'design review' 'implementation review' 'real-data acceptance' 'Issue closure' \
         'design-only pull request' 'archive early'; do
  sec5 | grep -qF -- "$t" && ok "workflow §5 covers '$t'" || bad "workflow §5 covers '$t'"
done
deny "$WORKFLOW" 'git diff --quiet' "workflow carries no version-comparison commands"

echo "SCW-7 the integration guide describes touchpoints, not post formats"
if grep -qE '^## [0-9]+\. ' "$DOC"; then bad "integration guide drops the numbered contract sections"; else ok "integration guide drops the numbered contract sections"; fi
deny "$DOC" 'Co-Authored-By: <' "integration guide holds no Author layout"
deny "$DOC" '## Acceptance criteria' "integration guide holds no Issue layout"
deny "$DOC" '- reviewed-head:' "integration guide holds no review layout"
deny "$DOC" '### C-' "integration guide holds no acceptance cases"
for t in 'Issue-first' 'Change-first' '.claude/skills/repo-issue/SKILL.md' '.agents/skills/repo-pr/SKILL.md' \
         '](openspec-workflow.md)' '01 開立規格' '02 實作與發布' '03 Review 與修正交接' '04 封存與交付' \
         'repo-issue' 'repo-pr' 'change-review' 'openspec-commit'; do
  want "$DOC" "$t" "integration guide covers '$t'"
done
# Every section of the old contract has a named receiver (design D2).
CRS_MD="$COMMON/skills/change-review/SKILL.md"; OCS_MD="$COMMON/skills/openspec-commit/SKILL.md"
while IFS='|' read -r sec file term; do
  [[ -z "$sec" ]] && continue
  grep -qF -- "$term" "$ROOT/$file" 2>/dev/null && ok "receiver for $sec: $file" || bad "receiver for $sec: $file ('$term')"
done <<'MAP'
§2 prerequisites|template/common/skills/repo-issue/SKILL.md|Local `git` reads the remote
§3 write checks|template/common/skills/repo-pr/SKILL.md|**Write checks.**
§4.1 credentials|template/common/skills/repo-pr/SKILL.md|never treat the `gh` login as
§4.2 account restriction|template/common/skills/repo-issue/SKILL.md|**Account restriction**
§4.3 authorization|template/common/docs/openspec-workflow.md|API account shows only who
§5 Issue association|template/common/skills/repo-issue/SKILL.md|source hint
§5 PR association|template/common/skills/repo-pr/SKILL.md|headRepositoryOwner.login
§6 shared frame|template/common/skills/repo-pr/SKILL.md|<!-- shared-frame:start
§6.1 Issue layouts|template/common/skills/repo-issue/SKILL.md|## Acceptance criteria
§6.2 PR layouts|template/common/skills/repo-pr/SKILL.md|- reviewed-head:
§6.3 approval event|template/common/skills/repo-pr/references/approval-records.md|<!-- wk-agent-ops:design-approval -->
§6.4 review baseline|template/common/skills/change-review/references/examples.md|## Scope and Baseline
§6.5 transferable message|template/common/skills/change-review/SKILL.md|Delivery:
§6.6 pause summary|template/common/skills/repo-issue/SKILL.md|**Pause and transfer summaries**
§6.7 Closure|template/common/skills/repo-pr/SKILL.md|### Remaining work
§7 provenance|template/common/skills/repo-pr/references/approval-records.md|## recorded_by 與完整 provenance 欄位
§8 review identity|template/common/skills/change-review/SKILL.md|<!-- review-identity:start
§9 authorization|template/common/docs/openspec-workflow.md|traceable handoff
§9 record check|template/common/skills/repo-pr/references/approval-records.md|git ls-files --others
§10 stage separation|template/common/docs/openspec-workflow.md|real-data acceptance
§10 final review scope|template/common/skills/change-review/SKILL.md|**Final-version review.**
§10 merged PR follow-up|template/common/skills/openspec-commit/SKILL.md|follow-up PR
§11 description update|template/common/skills/repo-pr/SKILL.md|byte-identical
§12 replay method|tests/acceptance/README.md|## 重播方式
§13 removed publish|template/common/skills/repo-pr/SKILL.md|`publish` operation is removed
appendix A|tests/acceptance/shared.md|### C-01
MAP

echo "SCW-10 define has Issue-first and Change-first entries"
LOCAL_DEV="$ROOT/docs/workflow/local-development.md"; DEFINE_SVG="$ROOT/docs/diagrams/local-development-define.svg"
define_part() { awk '/^## 01 開立規格/{f=1;next} f&&/^## /{exit} f' "$LOCAL_DEV" 2>/dev/null; }
for t in 'Issue-first' 'Change-first' 'repo-issue update' '不另開'; do
  define_part | grep -qF -- "$t" && ok "local-development 01 covers '$t'" || bad "local-development 01 covers '$t'"
done
grep -F 'local-development-define.svg' "$ROOT/docs/diagrams/README.md" | grep -qF 'Issue-first' \
  && ok "diagram index describes both define entries" || bad "diagram index describes both define entries"
for t in 'Issue-first' 'Change-first'; do
  want "$DEFINE_SVG" "$t" "define diagram shows the '$t' start"
  grep -E '^### C-[0-9]+' "$SHARED" | grep -qF -- "$t" && ok "shared case for '$t'" || bad "shared case for '$t'"
done

# codex-implementation-r01/F-03: a dirty create holds its own commit-reference rules.
echo "SCW-11 repo-pr create holds its own Refs rules"
pr_commit_step() { awk '/^4\. \*\*Commit, only if/{f=1} f&&/^5\. \*\*Push/{exit} f' "$PR_SKILL/SKILL.md" 2>/dev/null; }
pr_commit_step | grep -qF 'git-commit-writer "GitHub references" rules' \
  && bad "the commit step does not defer its Refs rules to git-commit-writer" || ok "the commit step does not defer its Refs rules to git-commit-writer"
for t in 'same host is `#N`' 'full HTTPS URL' 'Deduplicate by host, owner, repository, and number' 'ascending order' \
         'lexical order' 'background' 'depends-on' 'omitted and reported' 'never `Closes`' 'never amend'; do
  pr_commit_step | grep -qF -- "$t" && ok "repo-pr commit step states '$t'" || bad "repo-pr commit step states '$t'"
done
# GP-92 replay: the commit step must also state the trailer order and attribution format.
pr_commit_step | grep -qF 'End the message with one `Refs:` line' \
  && bad "Refs is not placed after the attribution trailers" || ok "Refs is not placed after the attribution trailers"
# simplify-post-format-and-trailers 1.4: the format itself now lives in the skill's "Attribution trailer" block.
for t in 'first trailer' '"Attribution trailer"'; do
  pr_commit_step | grep -qF -- "$t" && ok "repo-pr commit step states '$t'" || bad "repo-pr commit step states '$t'"
done
frame_of "$PR_SKILL/SKILL.md" | grep -qF 'Commit trailers follow `git-commit-writer`' \
  && bad "the shared frame does not send commit trailers to another skill" || ok "the shared frame does not send commit trailers to another skill"
grep -E '^### GP-[0-9]+' "$PR_CASES" | grep -qF 'dirty create' && ok "repo-pr case for a dirty create with references" \
  || bad "repo-pr case for a dirty create with references"

# ── add-agent-handoff-loop: dedicated agents act for a caller ───────────────
echo "dedicated agents"
want "$PR_SKILL/SKILL.md" 'repo-pr-agent' "repo-pr names its dedicated agent"
want "$ISSUE_SKILL/SKILL.md" 'repo-issue-agent' "repo-issue names its dedicated agent"
want "$PR_SKILL/SKILL.md" "caller's identity" "repo-pr keeps the caller's identity when delegated"
want "$ISSUE_SKILL/SKILL.md" "caller's identity" "repo-issue keeps the caller's identity when delegated"
grep -q '^### GP-93 ' "$PR_CASES" && ok "acceptance case GP-93 exists" || bad "acceptance case GP-93 exists"
grep -q '^### GI-52 ' "$ISSUE_CASES" && ok "acceptance case GI-52 exists" || bad "acceptance case GI-52 exists"

# ── record-delegated-agent-attribution ───────────────────────────────────────
# Maps to openspec/changes/record-delegated-agent-attribution specs/github-{issue,pr}.
echo "RDA-2 delegated posts carry only the caller's trailer (simplify-post-format-and-trailers 2.1)"
frame_of "$ISSUE_SKILL/SKILL.md" | grep -qF 'Posted-By: <' && bad "shared frame shows no Posted-By line" || ok "shared frame shows no Posted-By line"
for s in "$ISSUE_SKILL" "$PR_SKILL"; do
  dp="$(sed -n '/^## Dedicated agent/,/^## [A-Z]/p' "$s/SKILL.md")"
  grep -qF '`tool` and `model`' <<<"$dp" && ok "$(basename "$s") delegation passes the caller's tool and model" || bad "$(basename "$s") delegation passes the caller's tool and model"
  grep -qE 'Posted-By|author_file|session ID' <<<"$dp" && bad "$(basename "$s") delegation names no Posted-By, author_file or session ID" \
    || ok "$(basename "$s") delegation names no Posted-By, author_file or session ID"
  grep -qF 'missing `tool`' <<<"$dp" && grep -qF 'missing `model`' <<<"$dp" && ok "$(basename "$s") delegation handles a missing tool and model" \
    || bad "$(basename "$s") delegation handles a missing tool and model"
done
for id in GI-52 GI-53 GI-54 GI-55 GI-56; do grep -q "^### $id " "$ISSUE_CASES" && ok "acceptance case $id exists" || bad "acceptance case $id exists"; done
for id in GP-93 GP-94 GP-96 GP-97 GP-98; do grep -q "^### $id " "$PR_CASES" && ok "acceptance case $id exists" || bad "acceptance case $id exists"; done
for f in "$ISSUE_SKILL/references/examples.md" "$PR_SKILL/references/examples.md"; do
  for t in '## Author' 'SESSION-ID' 'Posted-By' '原報告作者'; do
    grep -qF -- "$t" "$f" && bad "${f#"$ROOT"/} has no '$t'" || ok "${f#"$ROOT"/} has no '$t'"
  done
  grep -qF 'Team: platform' "$f" && ok "${f#"$ROOT"/} shows a trailer override" || bad "${f#"$ROOT"/} shows a trailer override"
done
for f in "$ISSUE_SKILL/SKILL.md" "$PR_SKILL/SKILL.md"; do
  for t in '原報告作者' 'Posted-By:' 'XIRP-SESSION-ID: <' 'CLAUDE_CODE_SESSION_ID'; do
    grep -qF -- "$t" "$f" && bad "${f#"$ROOT"/} has no '$t'" || ok "${f#"$ROOT"/} has no '$t'"
  done
done
sed -n '/^### Approval events/,/^## Operation: close/p' "$PR_SKILL/SKILL.md" | grep -qF "ending with the recorder's trailer" \
  && ok "approval events end with the recorder's trailer" || bad "approval events end with the recorder's trailer"
grep -qF '結尾是本輪記錄者的 trailer' "$APPROVAL" && ok "approval-records outer frame ends with the trailer" || bad "approval-records outer frame ends with the trailer"
echo "SPT-9 integration guide drops Author, Session and Checkpoint (7.1)"
for f in "$DOC" "$SVG"; do
  for t in 'SESSION-ID' 'Checkpoint' '## Author' 'Author' 'Session'; do
    grep -qF -- "$t" "$f" && bad "${f#"$ROOT"/} has no '$t'" || ok "${f#"$ROOT"/} has no '$t'"
  done
done
want "$DOC" '結果留在 PR' "review stage keeps the result on the PR"
grep -qF '指定的接收對象' "$DOC" && ok "review stage notifies only the loop or a named recipient" || bad "review stage notifies only the loop or a named recipient"
want "$DOC" 'References' "the guide points to the association forms in the entry skills"
echo "SPT-10 root README follows the current post format (codex-trailers-r02/F-05)"
for t in 'SESSION-ID' 'Posted-By' 'Checkpoint' '交件單作者欄位由 `handoff-author` 產生'; do
  deny "$ROOT/README.md" "$t" "README has no '$t'"
done
for t in 'docs/agent-trailers.md' '- OpenSpec change: <id>' '`- Refs #N`' '只有呼叫時' '`handoff-author` 已不再提供'; do
  want "$ROOT/README.md" "$t" "README states '$t'"
done
echo "SPT-8 Checkpoint folded into progress comments (4.1)"
for s in "$ISSUE_SKILL" "$PR_SKILL"; do
  sed -n '/^description:/,/^[a-z]*:/p' "$s/SKILL.md" | grep -q 'Checkpoint' && bad "$(basename "$s") description names no Checkpoint" || ok "$(basename "$s") description names no Checkpoint"
done
for id in GI-63 GP-115 C-74 C-75; do grep -qh "^### $id " "$ISSUE_CASES" "$PR_CASES" "$SHARED" && ok "summary case $id exists" || bad "summary case $id exists"; done
echo "SPT-7 PR update classifies the description (3.5)"
upd="$(sed -n '/^## Operation: update/,/^## Operation: reply/p' "$PR_SKILL/SKILL.md")"
for t in 'Earlier format' 'Current format' 'Plain' 'only ever replaces an existing trailing trailer, never adds one' \
         'byte-identical' 'Where a new References section goes' 'inside the markers' \
         'a `## Next actions` heading, an `## Author` heading, or the trailing trailer' 'at the end of the region' \
         'never replace the whole body' 'name one writer'; do
  grep -qF -- "$t" <<<"$upd" && ok "PR update states '$t'" || bad "PR update states '$t'"
done
for id in GP-110 GP-111 GP-112 GP-113 GP-114; do grep -q "^### $id " "$PR_CASES" && ok "update case $id exists" || bad "update case $id exists"; done
grep -q '^### OC-47 ' "$BANK/openspec-commit.md" && ok "update case OC-47 exists" || bad "update case OC-47 exists"
echo "SPT-6 posts use the two association forms (3.4)"
for f in "$ISSUE_SKILL/references/examples.md" "$PR_SKILL/references/examples.md"; do
  for t in '## Handoff' '- branch:' '- work-item:' '- depends-on:' 'WI-'; do
    grep -qF -- "$t" "$f" && bad "${f#"$ROOT"/} has no '$t'" || ok "${f#"$ROOT"/} has no '$t'"
  done
  grep -qF -- '- OpenSpec change:' "$f" && ok "${f#"$ROOT"/} shows the Change line" || bad "${f#"$ROOT"/} shows the Change line"
done
grep -qF -- '- Refs #' "$PR_SKILL/references/examples.md" && ok "PR examples show '- Refs #'" || bad "PR examples show '- Refs #'"
for id in GI-61 GI-62; do grep -q "^### $id " "$ISSUE_CASES" && ok "case $id exists" || bad "case $id exists"; done
for id in GP-107 GP-108 GP-109; do grep -q "^### $id " "$PR_CASES" && ok "case $id exists" || bad "case $id exists"; done
grep -q '^### C-73 ' "$SHARED" && ok "case C-73 exists" || bad "case C-73 exists"
echo "SPT-5 Issue association reads both forms (3.1)"
cstep="$(awk '/^## Operation: create/{f=1} f&&/^### Step 5/{exit} f' "$ISSUE_SKILL/SKILL.md")"
for t in '- OpenSpec change: <change-id>' 'openspec-change: <change-id>' 'background' 'does not mean the same work' 'report both and ask'; do
  grep -qF -- "$t" <<<"$cstep" && ok "Issue association step states '$t'" || bad "Issue association step states '$t'"
done
for id in GI-57 GI-58 GI-59 GI-60; do grep -q "^### $id " "$ISSUE_CASES" && ok "association case $id exists" || bad "association case $id exists"; done
echo "SPT-4 approval records carry no session reference (2.2)"
ev="$(awk '/^```markdown/{f=1;next} f&&/^```/{exit} f' "$APPROVAL")"
grep -qF -- '- recorded_by: Agent-Tool <工具>' <<<"$ev" && ! grep -qE 'Session|Machine-Alias|（<type>）' <<<"$ev" \
  && ok "the event layout records only the recording tool" || bad "the event layout records only the recording tool"
for f in status approved_scope artifact_revision source_kind source_ref recorded_at supersedes; do
  grep -qF -- "- $f:" <<<"$ev" && ok "the event layout keeps '$f'" || bad "the event layout keeps '$f'"
done
awk '/^## recorded_by/{f=1} f' "$APPROVAL" | grep -qE 'Session reference|Machine-Alias' \
  && bad "the provenance table has no Session reference or Machine-Alias row" || ok "the provenance table has no Session reference or Machine-Alias row"
grep -qF '舊事件（`recorded_by` 帶 Session reference）照原樣有效' "$APPROVAL" && ok "earlier events with a session reference stay valid" \
  || bad "earlier events with a session reference stay valid"
for id in C-71 C-72; do grep -q "^### $id " "$SHARED" && ok "approval case $id exists" || bad "approval case $id exists"; done
grep -q '^### GP-99 ' "$PR_CASES" && ok "approval case GP-99 exists" || bad "approval case GP-99 exists"

# ── simplify-post-format-and-trailers ────────────────────────────────────────
# Maps to openspec/changes/simplify-post-format-and-trailers specs/attribution-trailers.
COMMIT_WRITER="$COMMON/skills/git-commit-writer/SKILL.md"
echo "SPT-1 one shared attribution trailer block"
ref_block="$(trailer_of "$COMMIT_WRITER")"
[[ -n "$ref_block" ]] && ok "git-commit-writer holds the trailer block" || bad "git-commit-writer holds the trailer block"
for s in "$ISSUE_SKILL/SKILL.md" "$PR_SKILL/SKILL.md"; do
  b="$(trailer_of "$s")"
  if [[ -n "$b" && "$b" == "$ref_block" ]]; then ok "${s#"$ROOT"/} trailer block matches git-commit-writer"
  else bad "${s#"$ROOT"/} trailer block differs from ${COMMIT_WRITER#"$ROOT"/}"; fi
done
for t in 'Co-Authored-By: <tool> <email>' 'AI-Assisted-By: <model>' 'Co-Authored-By: Codex <noreply@openai.com>' \
         'Co-Authored-By: Claude Code <noreply@anthropic.com>' 'including Pi' 'never guessed' \
         'omit the whole `AI-Assisted-By` line' 'launcher stated' 'no agent involved carries no trailer' \
         'never accumulates earlier'; do
  grep -qF -- "$t" <<<"$ref_block" && ok "trailer block states '$t'" || bad "trailer block states '$t'"
done
for t in 'Committed-By:' 'PI_MODEL' 'assisting_model'; do
  grep -qF -- "$t" <<<"$ref_block" && bad "commit-only rule '$t' stays outside the block" || ok "commit-only rule '$t' stays outside the block"
done
echo "SPT-2 repository override template"
for t in 'docs/agent-trailers.md' 'exactly one fenced code block' 'exactly one `Co-Authored-By` line' '`{tool} {email}` or `{tool}`' \
         'exactly one `AI-Assisted-By` line' 'literal `Key: value`' \
         '`Committed-By`, `Refs`, `Closes`, `Fixes`, `Resolves`, `SESSION-ID`, `XIRP-SESSION-ID`, `Posted-By`' \
         'without regard to letter case' 'absolute local path, a hostname, a credential, or a session identifier' \
         'closing keyword' 'falls back to the default' 'still completes the write' 'reports the reason' \
         "that checkout's own repository" 'never fetched over the network' 'base or the head'; do
  grep -qF -- "$t" <<<"$ref_block" && ok "override rules state '$t'" || bad "override rules state '$t'"
done
for id in 52 53 54 55 56 57 58 59 60 61 62 63 64 65 66 67; do
  grep -q "^### C-$id " "$SHARED" && ok "override case C-$id exists" || bad "override case C-$id exists"
done

echo "SPT-3 installer never writes the override file (behavior already present)"
OT="$(new_target)"
run_install "$OT"
[[ ! -e "$OT/docs/agent-trailers.md" ]] && ok "first install creates no docs/agent-trailers.md" || bad "first install creates no docs/agent-trailers.md"
printf '%s\n' '# Trailers' '' '```text' 'Co-Authored-By: {tool}' 'AI-Assisted-By: {model}' 'Team: platform' '```' > "$OT/docs/agent-trailers.md"
before="$(sum1 "$OT/docs/agent-trailers.md")"
run_install "$OT"
[[ "$(sum1 "$OT/docs/agent-trailers.md")" == "$before" ]] && ok "reinstall leaves an existing override unchanged" || bad "reinstall leaves an existing override unchanged"

# ── neutralize-repo-skills 1.1 (a): entries install under the new names ──────
echo "NRS-1.1 (a) entries install under platform-neutral names"
NT="$(new_target)"
run_install "$NT"
for s in repo-issue repo-pr; do
  for root in .claude/skills .agents/skills; do
    f="$NT/$root/$s/SKILL.md"
    n="$(awk '/^---$/{c++; next} c==1 && /^name:/{sub(/^name:[ ]*/,""); print; exit}' "$f" 2>/dev/null)"
    [[ -f "$f" && "$n" == "$s" ]] && ok "$root/$s installed with name $s" || bad "$root/$s installed with name $s (name='${n}')"
  done
done
for a in repo-issue-agent repo-pr-agent; do
  f="$NT/.claude/agents/$a.md"
  n="$(awk '/^---$/{c++; next} c==1 && /^name:/{sub(/^name:[ ]*/,""); print; exit}' "$f" 2>/dev/null)"
  [[ "$n" == "$a" ]] && ok ".claude/agents/$a.md named $a" || bad ".claude/agents/$a.md named $a (name='${n}')"
  f="$NT/.codex/agents/$a.toml"
  grep -qE "^name = \"$a\"" "$f" 2>/dev/null && ok ".codex/agents/$a.toml named $a" || bad ".codex/agents/$a.toml named $a"
done
for p in .claude/rules/repo-handoff.md .agents/rules/repo-handoff.md docs/repo-handoff.md docs/diagrams/repo-handoff.svg; do
  [[ -s "$NT/$p" ]] && ok "$p installed" || bad "$p installed"
done
# Reading chain: protocol → rule → guide → installed skills. Every relative Markdown link
# resolves next to its file; every backticked docs path resolves from the project root;
# every Issue/PR entry name is an installed skill or agent.
chain_bad=""
for f in docs/agent-protocol.md .claude/rules/repo-handoff.md docs/repo-handoff.md; do
  [[ -f "$NT/$f" ]] || { chain_bad="$chain_bad $f(missing)"; continue; }
  while IFS= read -r l; do
    [[ -z "$l" || "$l" == http* || "$l" == \#* || "$l" == mailto:* ]] && continue
    l="${l%%#*}"
    [[ -e "$NT/$(dirname "$f")/$l" ]] || chain_bad="$chain_bad $f→$l"
  done < <(grep -oE '\]\([^)]+\)' "$NT/$f" | sed -E 's/^\]\(//; s/\)$//; s/ .*//')
  while IFS= read -r l; do
    [[ -e "$NT/$l" ]] || chain_bad="$chain_bad $f→$l"
  done < <(grep -oE '`(docs|work-items)/[^` ]+\.(md|svg)`' "$NT/$f" | tr -d '`')
  while IFS= read -r e; do
    [[ -d "$NT/.claude/skills/$e" || -f "$NT/.claude/agents/$e.md" ]] || chain_bad="$chain_bad $f→$e"
  done < <(grep -oE '`(github|repo)-(issue|pr)(-agent)?`' "$NT/$f" | tr -d '`' | sort -u)
done
[[ -z "$chain_bad" ]] && ok "protocol → rule → guide reading chain resolves" || bad "protocol → rule → guide reading chain resolves:$chain_bad"

# ── neutralize-repo-skills 1.2 (b): every caller names an installed entry ────
echo "NRS-1.2 (b) callers name installed Issue/PR entries"
ENTRY_RE='(^|[^A-Za-z0-9_/-])(github|repo)-(issue|pr)(-agent)?([^A-Za-z0-9_-]|$)'
entry_names() { grep -oE "$ENTRY_RE" | grep -oE '(github|repo)-(issue|pr)(-agent)?' | sort -u; }
installed_entry() { [[ -f "$NT/.claude/skills/$1/SKILL.md" || -f "$NT/.claude/agents/$1.md" ]]; }
callers_bad=""
while IFS= read -r f; do
  while IFS= read -r e; do
    installed_entry "$e" || callers_bad="$callers_bad ${f#"$NT"/}→$e"
  done < <(entry_names < "$f")
done < <(find "$NT/.claude/skills" "$NT/.agents/skills" "$NT/.claude/agents" "$NT/.codex/agents" -type f \( -name '*.md' -o -name '*.toml' -o -name '*.yaml' \))
for mode in pr local; do
  while IFS= read -r e; do
    installed_entry "$e" || callers_bad="$callers_bad ho_delivery_text($mode)→$e"
  done < <( (source "$ROOT/scripts/handoff/lib/handoff.sh" >/dev/null 2>&1; ho_delivery_text "$mode") | entry_names)
done
while IFS= read -r e; do
  installed_entry "$e" || callers_bad="$callers_bad roles.example.yaml→$e"
done < <(entry_names < "$COMMON/skills/agent-handoff/roles.example.yaml")
[[ -z "$callers_bad" ]] && ok "every Issue/PR entry a caller names is installed" || bad "every Issue/PR entry a caller names is installed:$callers_bad"

# ── neutralize-repo-skills 1.4: no earlier entry name in the live managed sources ──
# Scope: template/, scripts/, tests/, docs/, AGENTS.md, README.md. openspec/ (deltas, history,
# capability directories), work-items/ and .agent-handoff/ are out of scope. A capability path
# such as specs/github-pr and an archived change name such as simplify-github-pr are not entry names.
# Allowlist, one entry per line, tab-separated:
#   F <path>            the whole file
#   L <path> <ERE>      lines matching the ERE
#   S <path> <heading>  the section from that exact heading line to the next heading of the same level
OLD_NAME_ALLOW="$(cat <<'ALLOW'
F	docs/github-handoff.md
F	docs/diagrams/github-handoff.svg
F	tests/test_repo_handoff.sh
F	scripts/skills/retired-rename-manifest.txt
L	scripts/skills/install.sh	^RETIRED_CASE_SKILLS=|RETIRED_RENAME|github-(issue|pr|handoff)
L	tests/test_acceptance_bank.sh	RETIRED_SKILLS=|github-(pr|issue)
L	tests/handoff/install.sh	github-(pr|issue)
S	tests/acceptance/shared.md	## 平台中立的名稱與舊副本
S	template/common/docs/repo-handoff.md	## 從舊名稱升級
S	scripts/handoff/README.md	## Upgrading from the earlier entry names
ALLOW
)"
# old_name_scan <root>: prints path:line: text for every earlier entry name outside the allowlist.
old_name_scan() {
  local root="$1" f rel kind p arg hits
  ( cd "$root" && find template scripts tests docs AGENTS.md README.md -type f 2>/dev/null ) | sort | while IFS= read -r rel; do
    hits="$(perl -ne 'print "$.\t$_" if /(?<![\w-])(?<!specs\/)github-(issue|pr|handoff)/ || /test_github_/' "$root/$rel" 2>/dev/null)"
    [[ -n "$hits" ]] || continue
    while IFS=$'\t' read -r kind p arg; do
      [[ "$p" == "$rel" ]] || continue
      case "$kind" in
        F) hits="" ;;
        L) hits="$(printf '%s\n' "$hits" | awk -F'\t' -v re="$arg" '{ line=$0; sub(/^[0-9]+\t/, "", line); if (line !~ re) print }')" ;;
        S) hits="$(HITS="$hits" awk -v h="$arg" '
             BEGIN { n = split(ENVIRON["HITS"], H, "\n"); lvl = match(h, /[^#]/) - 1 }
             $0 == h { on = 1; next }
             on && /^#+ / { l = match($0, /[^#]/) - 1; if (l <= lvl) on = 0 }
             on { inside[NR] = 1 }
             END { for (i = 1; i <= n; i++) { split(H[i], P, "\t"); if (H[i] != "" && !(P[1] in inside)) print H[i] } }' "$root/$rel")" ;;
      esac
      [[ -n "$hits" ]] || break
    done <<<"$OLD_NAME_ALLOW"
    [[ -n "$hits" ]] && printf '%s\n' "$hits" | sed "s|^|$rel:|"
  done
}
echo "NRS-1.4 earlier entry names in the live managed sources"
scan_out="$(old_name_scan "$ROOT")"
if [[ -z "$scan_out" ]]; then ok "no earlier entry name outside the allowlist"
else bad "no earlier entry name outside the allowlist"; printf '%s\n' "$scan_out" | cut -c1-160 | sed 's/^/       /'; fi
# Counterexample: a copy with one planted earlier name must be reported.
CX="$TMPROOT/scan-cx"; mkdir -p "$CX/docs"
cp "$ROOT/README.md" "$CX/README.md"; printf 'Use `github-pr reply` to post.\n' > "$CX/docs/planted.md"
cx_out="$(old_name_scan "$CX")"
grep -qF 'docs/planted.md:1' <<<"$cx_out" && ok "a planted earlier name is reported (counterexample)" || bad "a planted earlier name is reported (counterexample)"
cp "$ROOT/tests/acceptance/shared.md" "$CX/shared.md" 2>/dev/null; mkdir -p "$CX/tests/acceptance"
{ printf '## Unrelated\n\nCall `github-issue close`.\n'; } > "$CX/tests/acceptance/shared.md"
grep -qF 'tests/acceptance/shared.md:3' <<<"$(old_name_scan "$CX")" \
  && ok "an allowlisted file is still reported outside its allowed section" || bad "an allowlisted file is still reported outside its allowed section"

echo
[[ $fail -eq 0 ]] && { echo "PASS"; exit 0; } || { echo "FAIL"; exit 1; }
