#!/usr/bin/env bash
# Verifies the change-review capability: the cross-tool Skill exists with its
# phase and version entry, never takes the PR create/update/close or commit/push
# paths, ships its report examples, checklists and diagram, and reaches Claude Code
# and the .agents mirror through the existing installer.
# Maps to openspec/changes/add-change-review-skill specs.
#
# Contract presence and installer behavior only. Agent decisions are replayed
# from tests/acceptance/change-review.md; results go to the Work Item or the PR.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMMON="$ROOT/template/common"
SKILL_DIR="$COMMON/skills/change-review"
SKILL="$SKILL_DIR/SKILL.md"
CASES="$ROOT/tests/acceptance/change-review.md"
CHECKS="$SKILL_DIR/references/checklists.md"
EXAMPLES="$SKILL_DIR/references/examples.md"
SVG="$SKILL_DIR/references/review-loop.svg"
CONTRACT="$COMMON/docs/repo-handoff.md"
fail=0
ok()  { printf '  ok   %s\n' "$1"; }
bad() { printf '  FAIL %s\n' "$1"; fail=1; }
has() { grep -Fq -- "$2" "$1" 2>/dev/null; }
want() { if has "$1" "$2"; then ok "$3"; else bad "$3"; fi; }
deny() { if has "$1" "$2"; then bad "$3"; else ok "$3"; fi; }

TMPROOT="$(mktemp -d)"
trap 'rm -rf "$TMPROOT"' EXIT
new_target() {
  local d; d="$(mktemp -d "$TMPROOT/t.XXXXXX")"
  mkdir -p "$d/repo"; git init -q -b main "$d/repo"; printf '%s\n' "$d/repo"
}
run_install() { bash "$ROOT/scripts/skills/install.sh" --target "$1" > "$1/../install.log" 2>&1; }

# ── 1.1 Entry: PR, phase, optional expected head, selected Change ────────────
echo "1.1 entry and version fixing"
[[ -f "$SKILL" ]] && ok "Skill source exists" || bad "Skill source exists"
grep -qE '^name: change-review$' "$SKILL" 2>/dev/null && ok "frontmatter name matches" || bad "frontmatter name matches"
grep -qE '^description:' "$SKILL" 2>/dev/null && ok "Skill has a description" || bad "Skill has a description"
for term in 'phase' 'design' 'implementation' 'expected-head' 'reviewed head' 'stale'; do
  want "$SKILL" "$term" "Skill covers '$term'"
done
want "$SKILL" 'Change' "Skill requires a selected Change when several are linked"
want "$SKILL" 'Skill source' "Skill records its own source separately from the reviewed head"

# ── 1.2 / 1.3 The integration guide is not a prerequisite; templates stay out ──
echo "1.2-1.3 integration guide"
deny "$SKILL" 'docs/repo-handoff.md' "Skill does not require the integration guide"
for section in '## Scope and Baseline' '## Findings' '## Summary and Limitations' 'approved_by:'; do
  deny "$SKILL" "$section" "Skill does not restate contract template text '$section'"
done
want "$CONTRACT" 'change-review' "contract points reviewers at the Skill"

# ── 1.4 / 3.1 Native tools and publication boundaries ────────────────────────
echo "1.4 / 3.1 tools and publication"
want "$SKILL" 'MCP' "Skill allows a configured GitHub MCP"
# simplify-github-pr: reports go out as a repo-pr reply bound to the reviewed head.
want "$SKILL" 'repo-pr reply' "default report form is a repo-pr reply"
deny "$SKILL" 'Scope and Baseline first' "remote report no longer requires the full baseline table"
want "$EXAMPLES" 'repo-pr reply' "report examples publish through repo-pr reply"
for v in pass changes-required blocked; do want "$SKILL" "$v" "Skill keeps the '$v' verdict"; done
if grep -vE '^- (禁止|Forbidden)：' "$SKILL" "$CHECKS" 2>/dev/null | grep -qE 'repo-pr (create|update|close|publish)|Reviews 索引'; then
  bad "Reviewer path invokes no PR create, update, close or review index"
else
  ok "Reviewer path invokes no PR create, update, close or review index"
fi
want "$SKILL" '回讀' "publication is read back"
want "$SKILL" '尚未確認' "unconfirmed publication is a separate state"
if grep -qE 'check-identity|policy[_-]source|script-blob' "$SKILL" "$CASES" "$CHECKS" 2>/dev/null; then
  bad "no identity script, policy or blob prerequisite"
else
  ok "no identity script, policy or blob prerequisite"
fi
# Prohibition lines may name these; instructions must not use them.
if grep -vE '^- (禁止|Forbidden)：' "$SKILL" 2>/dev/null | grep -qE 'gh pr create|gh pr merge|git push|git commit|git add|repo-pr (create|publish|update|close)'; then
  bad "Skill instructs no PR create/update/close, merge, commit or push"
else
  ok "Skill instructs no PR create/update/close, merge, commit or push"
fi
want "$SKILL" 'create／update／close' "Skill states the create/update/close boundary explicitly"

# streamline-github-pr-publication: dual session Author and safe local lookup.
echo "dual session Author"
# simplify-post-format-and-trailers 5.2: no session identifiers are read or written.
for t in 'SESSION-ID' 'XIRP-SESSION-ID' 'Find the implementation Author' '原報告作者' 'Posted-By' 'implementation Author'; do
  grep -qF -- "$t" "$SKILL" && bad "Skill no longer has '$t'" || ok "Skill no longer has '$t'"
done
# simplify-post-format-and-trailers 2.1: report replies end with the reviewer's trailer, no session lines.
grep -qE '^(XIRP-)?SESSION-ID:|^## Author' "$EXAMPLES" && bad "report examples end with the trailer, no Author block" || ok "report examples end with the trailer, no Author block"

# ── simplify-change-review: Change/Issue entry, mandatory verify, reply, notify ─
# Maps to openspec/changes/simplify-change-review specs/change-review.
echo "SCR-1 entry, versions and PR-optional review"
if grep -qE '^\| (PR reference|phase) \| yes \|' "$SKILL" 2>/dev/null; then
  bad "PR and phase are no longer required inputs"; else ok "PR and phase are no longer required inputs"; fi
for term in 'Issue URL' '#N' 'Change name' 'no PR' 'unknown' 'local version'; do
  want "$SKILL" "$term" "Skill covers '$term'"
done
echo "SCR-2 verification and quality skills"
want "$SKILL" 'openspec-verify-change is mandatory' "openspec-verify-change is mandatory"
deny "$CHECKS" '有已安裝的 `openspec-verify-change` 時' "checklists no longer treat verify as optional"
for inv in '/openspec-verify-change' '$openspec-verify-change' '/code-review:code-review' '$ponytail:ponytail-review' '/ponytail:ponytail-review'; do
  want "$SKILL" "$inv" "Skill names the host invocation '$inv'"
done
want "$SKILL" 'original grading' "verify results keep their original grading"
echo "SCR-3 results, publication and notification"
want "$SKILL" 'returned directly' "pass and no-PR results are returned directly"
want "$SKILL" 'transferable message' "unreachable implementers get a transferable message"
want "$SKILL" 'local-only' "explicit local-only requests are respected"
for title in '無 PR 的本地報告' 'PR changes-required 回覆' 'PR blocked 回覆與可轉交訊息' 'PR pass 回覆'; do
  grep -qx -- "## $title" "$EXAMPLES" && ok "report example '$title'" || bad "report example '$title'"
done
for t in 'Change 名稱入口' 'Issue URL 入口' '#N 入口' '直接 PR 入口' 'PR 查找不明' 'repo 不明' '多個 Change' \
         'Issue 無 Change' 'Work Item 缺少' 'verify 缺少' '選用技能缺少' 'PR-only' '設計審查未勾 tasks' \
         '必要測試不能跑' '無 PR 報告' 'PR 失敗，沒有迴圈也沒指定 Session' '審查者自身環境造成 blocked' 'PR pass' 'reply 被拒' \
         '沒指定 Session' '識別碼無法解析' 'local-only' '複驗'; do
  grep -E '^### CR-[0-9]+' "$CASES" 2>/dev/null | grep -qF -- "$t" \
    && ok "change-review has a case for '$t'" || bad "change-review has a case for '$t'"
done
want "$SVG" 'openspec-verify-change' "skill diagram shows the mandatory verify"
want "$SVG" '無 PR' "skill diagram shows the no-PR branch"
deny "$ROOT/README.md" '提供 PR、phase（`design` 或 `implementation`）' "README no longer requires PR and phase"

# ── standardize-github-collaboration-records: remote pass is posted too ──────
echo "SCR remote verdicts and shared frame"
deny "$SKILL" 'posted only when the user asks' "a remote pass is no longer held back for a request"
want "$SKILL" 'any verdict' "any verdict on a confirmed PR is posted"
want "$SKILL" 'Next actions' "report carries Next actions"
want "$SKILL" 'pass never' "a posted pass sends no repair notification"
sed -n '/^description:/,/^[a-z]*:/p' "$SKILL" | grep -qF 'on a pass, it returns' \
  && bad "description no longer returns a PR pass locally" || ok "description no longer returns a PR pass locally"
for t in 'PR pass 發布' 'pass 發布失敗' 'PR unknown 的 pass' 'pass 後 head 移動'; do
  grep -E '^### CR-[0-9]+' "$CASES" 2>/dev/null | grep -qF -- "$t" \
    && ok "change-review has a case for '$t'" || bad "change-review has a case for '$t'"
done
want "$EXAMPLES" '## Next actions' "full report examples show Next actions"
want "$EXAMPLES" 'Co-Authored-By: Claude Code' "full report examples use the shared Author"
# simplify-github-author-format: relay detection works with and without the old mode marker.
for t in '只排除通知、沒指定 Session' '舊貼文仍有 Session ID'; do
  grep -E '^### CR-[0-9]+' "$CASES" | grep -qF -- "$t" && ok "case for '$t'" || bad "case for '$t'"
done
want "$SVG" '含 pass' "diagram posts every verdict, pass included"
deny "$SVG" '通過：回報本輪版本與限制。' "diagram no longer returns a PR pass directly"

# simplify-post-format-and-trailers 5.2: Step 6 sends only to a session the user names, outside a loop.
echo "SPT-5.2 result notification"
step6() { sed -n '/^## Step 6/,/^## Step 7/p' "$SKILL" 2>/dev/null; }
for t in 'Inside a handoff loop' 'Outside a loop' 'Send nothing and do not ask' 'Point out the conflict and ask' \
         'Send one message with the local report path' 'Send one message with the reply URL' 'never send a local message instead' \
         'the PR lookup is unknown' 'could not be saved or read back' 'any state not in the table sends nothing' \
         'asks for no repair' 'exactly as the user gave it' 'never convert' 'never reads an Issue or PR post'; do
  step6 | grep -qF -- "$t" && ok "Step 6 states '$t'" || bad "Step 6 states '$t'"
done
for t in 'status: blocked' 'local-only' 'skip GitHub but hand the result' 'does not write a handoff record'; do
  sed -n '/^## Inside a handoff loop/,/^## Step 1/p' "$SKILL" | grep -qF -- "$t" && ok "loop rules keep '$t'" || bad "loop rules keep '$t'"
done
for t in '指定 Session 又排除通知' '只說 local-only 又指定 Session' '不發 GitHub 但送給指定 Session' '指定 Session、PR 回覆已回讀' \
         'PR 發布失敗不改走本地交接' '指定 Session、確認沒有 PR' '指定 Session 而 PR 查找失敗' '本地報告無法儲存' '指定 Session、結論 pass' \
         '審查者自身環境造成 blocked' '識別碼無法解析' '舊貼文仍有 Session ID' '迴圈內指定了 Session' '最終版 Review 不送訊息'; do
  grep -E '^### CR-[0-9]+' "$CASES" | grep -qF -- "$t" && ok "notification case '$t'" || bad "notification case '$t'"
done

# ── improve-change-review-local-handoff (Issue #13) ──────────────────────────
# Maps to openspec/changes/improve-change-review-local-handoff specs.
case_has() { grep -E '^### CR-[0-9]+' "$CASES" 2>/dev/null | grep -qF -- "$1" && ok "case for '$1'" || bad "case for '$1'"; }
echo "ICR-1 announcement before checks (1.1)"
want "$SKILL" '**Announce before checking.**' "the round is announced before the checks"
want "$SKILL" 'not an approval gate' "the announcement adds no approval gate"
want "$SKILL" 'confirmed no PR' "confirmed no PR is named in the announcement"
for t in '開始提示：沒有 PR' '開始提示：PR 查找不明'; do case_has "$t"; done
want "$CHECKS" '本地審查' "checklists cover the local review"

echo "ICR-2 local report evidence (1.2)"
for t in 'staged, unstaged, and untracked' 'fingerprint of every included file' 'work-items/AGENTS.md' '<agent>-<session>-rNN.md' \
         "never overwrites another reviewer's report" 'another worktree' 'content moved'; do
  want "$SKILL" "$t" "local evidence covers '$t'"
done
for t in 'dirty checkout 快照' '既有 Work Item' '缺少 Work Item' '他人報告不覆寫' '審查中內容變動'; do case_has "$t"; done

echo "ICR-3 explicit local handoff (2.1)"
want "$SKILL" '**Local handoff (no PR).**' "an explicit local handoff path exists"
want "$SKILL" 'Without an explicit request, a no-PR review notifies no one' "default no-PR review sends nothing"
want "$SKILL" 'never a fallback' "local handoff never replaces a failed PR publication"
want "$SKILL" 'no PR URL' "local handoff fabricates no PR URL"
for t in '本地交接：不發 GitHub' '本地交接：未要求' '本地交接：只說 local-only' '識別碼對應到不只一個' 'PR 發布失敗不改走本地交接'; do
  case_has "$t"
done

echo "ICR-4 deferred publication (3.1)"
want "$SKILL" '**Later publication of a local report.**' "deferred publication path exists"
want "$SKILL" 'a local result never inherits' "an old local pass never covers a different head"
want "$SKILL" 'Creating a PR never publishes' "creating a PR does not auto-post the report"
for t in '後建 PR：內容相同' '後建 PR：新增差異' '後建 PR：原快照不可得' '後建 PR：由另一個 Session 補發' '後建 PR：後續複審'; do
  case_has "$t"
done

echo "ICR-5 diagram and name (3.2)"
want "$SVG" '本地報告' "diagram shows the saved local report"
want "$SVG" '使用者指定 Session' "diagram sends only to a session the user names"
grep -qE '^name: change-review$' "$SKILL" && ok "skill is still named change-review" || bad "skill is still named change-review"
n="$(grep -oE '^### CR-[0-9]+' "$CASES" | sort | uniq -d | wc -l | tr -d ' ')"
[[ "$n" == 0 ]] && ok "case IDs are unique" || bad "case IDs are unique ($n duplicates)"

# ── 2.x Phase checklists and findings ────────────────────────────────────────
echo "2.x checklists and findings"
[[ -f "$CHECKS" ]] && ok "phase checklists exist" || bad "phase checklists exist"
want "$CHECKS" '## design' "design checklist present"
want "$CHECKS" '## implementation' "implementation checklist present"
want "$CHECKS" 'ponytail-review' "optional quality extension named as optional"
want "$CHECKS" 'openspec-verify-change' "verification Skill used when available"
want "$SKILL" 'references/checklists.md' "Skill links the checklists"
want "$SKILL" '<origin-review-id>/F-NN' "Skill keeps origin-bound finding IDs"

# ── 3.2 / 3.3 Handoff and bounded rounds ─────────────────────────────────────
echo "3.2 / 3.3 handoff and rounds"
want "$SKILL" 'Session' "Skill addresses session handoff"
want "$SKILL" '一輪' "one invocation performs one round"
want "$SKILL" 'references/review-loop.svg' "Skill links its diagram"

# ── Replay cases (tests/acceptance/change-review.md) ─────────────────────────
echo "replay cases"
n="$(grep -cE '^### CR-[0-9]+' "$CASES" 2>/dev/null | tr -d ' ')"
for label in 'Fixture：' '模擬回覆：' '預期呼叫：' '禁止：' '判定：'; do
  c="$(grep -cF -- "- $label" "$CASES" 2>/dev/null | tr -d ' ')"
  [[ "${c:-0}" -ge "${n:-999}" && "${n:-0}" -gt 0 ]] \
    && ok "every case states '$label'" || bad "every case states '$label' (${c:-0}/${n:-0})"
done
for topic in 'expected-head' 'MCP' 'approved_at' 'recorded_at' '尚未確認' 'ponytail-review'; do
  want "$CASES" "$topic" "cases cover '$topic'"
done

# ── 4.2 Diagram ──────────────────────────────────────────────────────────────
echo "4.2 diagram"
[[ -f "$SVG" ]] && ok "diagram exists beside the Skill" || bad "diagram exists beside the Skill"
if command -v xmllint >/dev/null 2>&1; then
  xmllint --noout "$SVG" 2>/dev/null && ok "diagram is well-formed XML" || bad "diagram is well-formed XML"
fi
want "$SVG" '<title' "diagram has a title"
want "$SVG" '圖例' "diagram has a text legend"
deny "$SVG" '尚未實作' "diagram is not labelled as unimplemented"
[[ ! -e "$COMMON/docs/diagrams/review-loop.svg" ]] && ok "no seed-only copy in docs" || bad "no seed-only copy in docs"

# ── 4.1 Installation ─────────────────────────────────────────────────────────
echo "4.1 installation"
T="$(new_target)"
mkdir -p "$T/.claude/skills/third-party"; printf 'third\n' > "$T/.claude/skills/third-party/SKILL.md"
run_install "$T"
if diff -r "$SKILL_DIR" "$T/.claude/skills/change-review" >/dev/null 2>&1 \
  && diff -r "$SKILL_DIR" "$T/.agents/skills/change-review" >/dev/null 2>&1; then
  ok "Skill, cases, checklists and diagram reach both skill directories"
else
  bad "Skill, cases, checklists and diagram reach both skill directories"
fi
printf 'stale\n' > "$T/.claude/skills/change-review/references/examples.md"
printf '<svg/>\n' > "$T/.agents/skills/change-review/references/review-loop.svg"
run_install "$T"
if cmp -s "$EXAMPLES" "$T/.claude/skills/change-review/references/examples.md" \
  && cmp -s "$SVG" "$T/.agents/skills/change-review/references/review-loop.svg"; then
  ok "second install refreshes examples and diagram"
else
  bad "second install refreshes examples and diagram"
fi
[[ "$(cat "$T/.claude/skills/third-party/SKILL.md" 2>/dev/null)" == third ]] \
  && ok "unrelated skills are untouched" || bad "unrelated skills are untouched"
if has "$T/docs/repo-handoff.md" 'change-review'; then
  ok "installed contract points at the Skill"; else bad "installed contract points at the Skill"; fi

echo "repository installation"
if diff -r "$SKILL_DIR" "$ROOT/.claude/skills/change-review" >/dev/null 2>&1 \
  && diff -r "$SKILL_DIR" "$ROOT/.agents/skills/change-review" >/dev/null 2>&1; then
  ok "repository change-review synchronized"
else
  bad "repository change-review synchronized"
fi

# ── separate-github-contract-from-workflow: the review skill holds its rules ──
echo "SCW-5 change-review holds review identity and its own report rules"
rid_of() { awk '/<!-- review-identity:start/{f=1} f; /<!-- review-identity:end/{f=0}' "$1" 2>/dev/null; }
PR_SKILL_MD="$COMMON/skills/repo-pr/SKILL.md"
if [[ -n "$(rid_of "$SKILL")" ]] && diff <(rid_of "$SKILL") <(rid_of "$PR_SKILL_MD") >/dev/null; then
  ok "change-review and repo-pr hold an identical review-identity block"
else
  bad "change-review and repo-pr hold an identical review-identity block"
fi
for f in "$SKILL" "$CHECKS" "$EXAMPLES"; do
  if grep -qE 'docs/repo-handoff\.md|contract section|the contract|契約第|共用契約' "$f" 2>/dev/null; then
    bad "${f#"$ROOT"/} cites no external format document"
  else
    ok "${f#"$ROOT"/} cites no external format document"
  fi
done
want "$SKILL" 'docs/openspec-workflow.md' "approval is judged by the OpenSpec workflow"
want "$SKILL" 'OpenSpec task' "an Accepted finding links to its formal task"
want "$SKILL" 'transferable message' "an unreached implementer gets a transferable message"
want "$SKILL" 'limited to archive moves, spec synchronization' "a final-version review narrows only on diff evidence"
want "$SKILL" 'semantic change' "a semantic change in finalization broadens the review"
want "$EXAMPLES" '## Scope and Baseline' "examples hold the full review baseline"

# ── add-agent-handoff-loop: reviews inside a handoff loop ───────────────────
echo "handoff loop"
want "$SKILL" '.agent-handoff/<change-id>/loop.yaml' "a handoff loop is recognized by its loop.yaml"
want "$SKILL" 'newest implement record' "an implementation-round review is pinned to the newest implement record"
want "$SKILL" 'implementer.worktree' "a separate review worktree finds the implement record in the implementer worktree named by loop.yaml"
want "$SKILL" 'does not write a handoff record' "the final-version review writes no handoff record"
want "$SKILL" 'handoff-write' "a loop review ends with a handoff record"
want "$SKILL" 'keep the technical verdict' "unconfirmed publication writes status: blocked and keeps the verdict"
want "$SKILL" 'skip GitHub but hand the result to the implementer' "only an explicit local handoff instruction routes a local-only review"
want "$SKILL" 'the handoff hook routes' "an active loop leaves implementer notification to the hook"
want "$SKILL" 'is not a notification exclusion' "a loop prompt telling the reviewer not to message the implementer is not a notification exclusion"
grep -q '^### CR-104 ' "$CASES" && ok "acceptance case CR-104 exists" || bad "acceptance case CR-104 exists"
want "$SKILL" 'repo-pr-agent' "the PR reply may be delegated to repo-pr-agent"
# simplify-post-format-and-trailers 5.1: local reports and PR replies share one layout ending with the trailer.
step4="$(sed -n '/^## Step 4/,/^## Step 5/p' "$SKILL")"
for t in 'the same layout for a local report and a PR reply' "ending with the reviewer's trailer" 'no Handoff, Author, or session identifier' \
         'Reviewer, scope, version basis, uncommitted content, and the checks actually run' 'inside or outside a handoff loop'; do
  grep -qF -- "$t" <<<"$step4" && ok "Step 4 states '$t'" || bad "Step 4 states '$t'"
done
for t in '## Handoff' '## Author' 'SESSION-ID' 'Session-ID' 'Session-Alias' 'Machine-Alias' '- branch:'; do
  grep -qF -- "$t" "$EXAMPLES" && bad "report examples have no '$t'" || ok "report examples have no '$t'"
done
for t in 'Reviewer：' '審查範圍：' '版本依據：' '未提交內容：' '實際執行的檢查與結果：'; do
  grep -qF -- "$t" "$EXAMPLES" && ok "report examples keep the Work Item field '$t'" || bad "report examples keep the Work Item field '$t'"
done
for id in CR-109 CR-110 CR-111; do grep -q "^### $id " "$CASES" && ok "report case $id exists" || bad "report case $id exists"; done
# simplify-post-format-and-trailers 3.3: Step 1 reads the Change from either post format.
step1="$(sed -n '/^## Step 1/,/^## Step 2/p' "$SKILL")"
for t in '- OpenSpec change: <change-id>' 'Handoff `openspec-change`' 'Dependencies entries' 'no resolvable Change'; do
  grep -qF -- "$t" <<<"$step1" && ok "Step 1 states '$t'" || bad "Step 1 states '$t'"
done
for t in 'References 記有 Change' '舊格式 Issue 啟動' '只順帶提到 Change'; do
  grep -E '^### CR-[0-9]+' "$CASES" | grep -qF -- "$t" && ok "change-review case for '$t'" || bad "change-review case for '$t'"
done
# simplify-post-format-and-trailers 2.1: the delegated reply carries the reviewer's tool and model.
grep -A4 -F 'repo-pr-agent` within this round' "$SKILL" | grep -qF 'own `tool` and `model`' \
  && ok "delegated reply passes the reviewer's tool and model" || bad "delegated reply passes the reviewer's tool and model"
sed -n '/^### CR-103 /,/^### /p' "$CASES" | grep -qF '`tool` 與 `model`' && ok "CR-103 passes the reviewer's tool and model" || bad "CR-103 passes the reviewer's tool and model"
for id in CR-92 CR-93 CR-94 CR-95 CR-96 CR-97 CR-98 CR-99 CR-100 CR-101 CR-102 CR-103; do
  grep -q "^### $id " "$CASES" && ok "acceptance case $id exists" || bad "acceptance case $id exists"
done

# neutralize-repo-skills 6.1: a delegated post is evidence only when confirmed at the read-back level.
grep -qF 'both `confirmed` and `read-back`' "$SKILL" 2>/dev/null && ok "delegated evidence needs both confirmed and read-back" || bad "delegated evidence needs both confirmed and read-back"

# issue-work-queue 6.1: a PR that states '- Closes #N' directly addresses that Issue, like '- Refs #N'.
cr_step1="$(awk '/^## Step 1 /{f=1;next} f&&/^## /{exit} f' "$SKILL")"
grep -qF -- '`- Refs #N`' <<<"$cr_step1" && grep -qF -- '`- Closes #N`' <<<"$cr_step1" && ok "Step 1 names both Issue line forms of a PR" || bad "Step 1 names both Issue line forms of a PR"

echo
[[ $fail -eq 0 ]] && { echo "PASS"; exit 0; } || { echo "FAIL"; exit 1; }
