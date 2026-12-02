#!/usr/bin/env bash
# Checks the GitHub entry skills and the installer’s guidance retirement.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMMON="$ROOT/template/common"
PROTO="$COMMON/docs/agent-protocol.md"
WORKFLOW="$COMMON/docs/openspec-workflow.md"
CONVENTION="$COMMON/work-items/AGENTS.md"
ISSUE_SKILL="$COMMON/skills/repo-issue"
ISSUE_LIFE="$ISSUE_SKILL/references/issue-lifecycle.md"
ISSUE_QUEUE="$ISSUE_SKILL/references/issue-queue.md"
PR_SKILL="$COMMON/skills/repo-pr"
PR_CREATE="$PR_SKILL/references/create.md"
PR_UPDATE="$PR_SKILL/references/update.md"
PR_REPLY="$PR_SKILL/references/reply.md"
PR_CLOSE="$PR_SKILL/references/close.md"
PR_ELIG="$PR_SKILL/references/closing-eligibility.md"
APPROVAL="$PR_SKILL/references/approval-records.md"
LEGACY="scripts/github/check-identity.sh"
LEGACY_REV="5348897"               # the only revision that shipped the retired script
MANAGED="docs/agent-protocol.md docs/openspec-workflow.md"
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
  mkdir -p "$d/repo"; git init -q -b main "$@" "$d/repo" || return
  printf '%s\n' "$d/repo"
}
run_install() { bash "$ROOT/scripts/skills/install.sh" --target "$1" > "$1/../install.log" 2>&1; }
log_of() { cat "$1/../install.log" 2>/dev/null; }
GUIDANCE_PATHS=(
  .claude/rules/github-handoff.md .agents/rules/github-handoff.md
  .claude/rules/repo-handoff.md .agents/rules/repo-handoff.md
  docs/github-handoff.md docs/diagrams/github-handoff.svg
  docs/repo-handoff.md docs/diagrams/repo-handoff.svg
  docs/repo-handoff/README.md docs/repo-handoff/diagrams/repo-handoff.svg
)
sum1() { shasum "$1" 2>/dev/null | awk '{print $1}'; }
# The shared content / Next actions / trailer block, identical in both entry skills.
frame_of() { awk '/<!-- shared-frame:start/{f=1} f; /<!-- shared-frame:end/{f=0}' "$1" 2>/dev/null; }
# neutralize-repo-skills 4.x: SKILL.md names actions; references/tool-*.md hold the commands.
# ref_action <file> <action>: the section of a tool reference for that action.
ref_action() { awk -v h="### \`$2\`" '$0 == h { f = 1; next } f && /^#{1,3} / { exit } f' "$1" 2>/dev/null; }
# body_actions <files...>: action names the files use; ref_actions <reference>: actions it defines.
body_actions() { grep -h -oE '`(tool|issue|comment|pr|compare|viewer|label)\.[a-z-]+`' "$@" 2>/dev/null | tr -d '`' | LC_ALL=C sort -u; }
ref_actions() { grep -oE '^### `[a-z]+\.[a-z-]+`$' "$1" 2>/dev/null | sed -E 's/^### `|`$//g' | LC_ALL=C sort -u; }
# issue-work-queue 1.2: body_actions must also see the viewer.* and label.* actions.
BA_PROBE="$TMPROOT/body-actions-probe.md"
printf 'Run `viewer.read`, then `label.ensure`, then `issue.read`.\n' > "$BA_PROBE"
# The attribution trailer block, identical in git-commit-writer, repo-issue and repo-pr.
trailer_of() { awk '/<!-- attribution-trailers:start/{f=1} f; /<!-- attribution-trailers:end/{f=0}' "$1" 2>/dev/null; }

echo "IWQ-1.2 body_actions sees every action prefix"
ba="$(body_actions "$BA_PROBE" | tr '\n' ' ')"
[[ "$ba" == "issue.read label.ensure viewer.read " ]] && ok "body_actions returns viewer.read and label.ensure" || bad "body_actions returns viewer.read and label.ensure (got: $ba)"

want "$PR_UPDATE" '<!-- wk-agent-ops:handoff:start -->' "legacy managed block start marker stays readable"
want "$PR_UPDATE" '<!-- wk-agent-ops:handoff:end -->'   "legacy managed block end marker stays readable"
frame_of "$ISSUE_SKILL/SKILL.md" | grep -qF -- '- OpenSpec change: <' && ok "exact Change association line defined" || bad "exact Change association line defined"
want "$ISSUE_LIFE" 'repository:'      "exact repository association key defined"
want "$ISSUE_SKILL/SKILL.md" 'host, owner, and repository' "full repository target is the unit of comparison"
want "$ISSUE_SKILL/SKILL.md" 'GitHub MCP'        "entry skill allows a configured GitHub MCP"
want "$ISSUE_SKILL/SKILL.md" 'does not
prove' "read access is not write permission"
want "$ISSUE_SKILL/SKILL.md" 'Never create a test' "no probe writes to test permission"
want "$ISSUE_LIFE" 'Read the Issue back' "results are read back before completion"
want "$ISSUE_SKILL/SKILL.md" 'do not resend through another tool' "uncertain writes are reconciled before switching tools"
want "$APPROVAL" 'design-approval'                 "design-approval record defined"
want "$APPROVAL" 'human-github'                    "human approval source kind defined"
want "$APPROVAL" 'agent-attested-user-instruction' "attested approval source kind defined"
want "$APPROVAL" 'superseded'                      "superseded approval state defined"
want "$PR_REPLY" 'changes-required' "review verdict vocabulary defined"
want "$PR_REPLY" 'review-id'        "review identifier defined"
# simplify-post-format-and-trailers 2.1: posts carry no session field, so there is no withheld state.
frame_of "$ISSUE_SKILL/SKILL.md" | grep -qF 'withheld' && bad "frame defines no withheld session state" || ok "frame defines no withheld session state"
frame_of "$ISSUE_SKILL/SKILL.md" | grep -qF 'Refs #' && ok "issue reference uses a non-closing keyword" || bad "issue reference uses a non-closing keyword"

# ── 1.2 Retired identity script: not shipped, not required, not called ───────
echo "1.2 retired identity script"
[[ ! -e "$COMMON/$LEGACY" ]] && ok "template no longer ships $LEGACY" || bad "template no longer ships $LEGACY"
if awk '/^MANAGED_FILES=\(/{f=1} f&&/^\)/{exit} f' "$ROOT/scripts/skills/install.sh" | grep -qF "$LEGACY"; then
  bad "installer no longer lists the script as managed"
else
  ok "installer no longer lists the script as managed"
fi
for f in "$PROTO" "$ISSUE_SKILL/SKILL.md" "$PR_SKILL/SKILL.md" \
         "$COMMON/AGENTS.md" "$ROOT/README.md"; do
  if grep -qE 'check-identity|policy[_-]source|script-blob|GitHub handoff identity' "$f" 2>/dev/null; then
    bad "${f#"$ROOT"/} no longer requires the script or identity policy"
  else
    ok "${f#"$ROOT"/} no longer requires the script or identity policy"
  fi
done

# ── F-01 / 1.4 Secrets never enter output, records or commands ───────────────
echo "F-01 secrets and credential reconstruction"
want "$ISSUE_SKILL/SKILL.md" 'do not parse credential helpers' "entry skills forbid reconstructing credentials"
want "$ISSUE_SKILL/SKILL.md" 'Nothing from' "entry skills keep credential configuration out of records"
# Prohibition lists may name these actions; instructions must not use them.
CRED_CMD='credential fill|ssh -T|get-regexp .*credential|config .*credential\.'
instructions() {                   # $1 file: every line except prohibitions
  grep -vE '^- (禁止|Forbidden)：' "$1" 2>/dev/null
}
for f in "$ISSUE_SKILL/SKILL.md" "$PR_SKILL/SKILL.md"; do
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
CR_EXAMPLES="$COMMON/skills/change-impl-review/references/examples.md"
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

echo "1.2 protocol and Work Item boundary"
proto_gh() { awk '/closes a GitHub Issue or pull/{f=1} f&&/^## 2\./{exit} f' "$PROTO" 2>/dev/null; }
proto_gh | grep -qF 'repo-issue' && ok "protocol sends Issue and PR work to the entry skills" || bad "protocol sends Issue and PR work to the entry skills"
proto_gh | grep -qF 'confirm the full repository target, the operation, and its authorization' \
  && ok "protocol keeps the minimum write check" || bad "protocol keeps the minimum write check"
proto_gh | grep -qF 'confirm the result at the level the skill defines' && ok "protocol keeps readback (at the level the skill defines)" || bad "protocol keeps readback (at the level the skill defines)"
proto_gh | grep -qF 'read the result back afterward' && bad "protocol no longer reads every write back" || ok "protocol no longer reads every write back"
proto_gh | grep -qF 'the shared handoff contract' && bad "protocol no longer calls the guide the shared contract" \
  || ok "protocol no longer calls the guide the shared contract"
deny "$COMMON/AGENTS.md" '先讀 `docs/repo-handoff/README.md`' "seed AGENTS no longer requires reading the guide first"
want "$COMMON/AGENTS.md" 'repo-pr' "seed AGENTS points at the entry skills"
grep -qE '^\| Version \| 2\.11\.0' "$PROTO" 2>/dev/null \
  && ok "protocol version bumped" || bad "protocol version bumped"
want "$WORKFLOW" 'optional' "OpenSpec workflow keeps GitHub handoff optional"
deny "$CONVENTION" '../docs/repo-handoff/README.md' "Work Item convention does not depend on the GitHub contract"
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
  deny "$skill/SKILL.md" 'docs/repo-handoff/README.md' "$name does not require the integration guide"
  want "$skill/SKILL.md" 'MCP' "$name allows a configured GitHub MCP"
  # The skill holds its frame and layouts; approval and full-baseline layouts stay in references.
  if grep -qE '^- approved_by:|## Scope and Baseline' "$skill/SKILL.md" 2>/dev/null; then
    bad "$name keeps approval and baseline layouts in references"
  else
    ok "$name keeps approval and baseline layouts in references"
  fi
done
for op in create update; do
  grep -qE "^## .*\b$op\b" "$ISSUE_LIFE" 2>/dev/null \
    && ok "repo-issue defines $op" || bad "repo-issue defines $op"
done
for op in create update reply close; do
  grep -qE "^## .*\b$op\b" "$PR_SKILL/references/$op.md" 2>/dev/null \
    && ok "repo-pr defines $op" || bad "repo-pr defines $op"
done
# simplify-github-pr: PR operations never publish Git content (old push-destination check retired).
grep -qE '^## .*\bpublish\b' "$PR_SKILL/SKILL.md" "$PR_CREATE" "$PR_UPDATE" "$PR_REPLY" "$PR_CLOSE" 2>/dev/null \
  && bad "repo-pr no longer defines a publish operation" || ok "repo-pr no longer defines a publish operation"
# Review codex-handoff-impl-s01-r01/W-01: the head repository is evidence, not an assumption.
for field in headRepository headRepositoryOwner baseRefName isCrossRepository; do
  want "$PR_SKILL/SKILL.md" "$field" "repo-pr reads $field for candidates and results"
done
PR_GH="$PR_SKILL/references/tool-gh.md"; PR_MCP="$PR_SKILL/references/tool-github-mcp.md"
ref_action "$PR_GH" pr.create | grep -qF -- '--head <head-owner>:<head-branch>' && grep -qF 'head owner' "$PR_CREATE" \
  && ok "repo-pr create names the head owner" || bad "repo-pr create names the head owner"

# ── simplify-github-issue 1.1: sources, minimal Issue body, Author ───────────
# Maps to openspec/changes/simplify-github-issue specs/github-issue.
echo "SGI-1 Issue sources and initial body"
# The Issue layouts live in the repo-issue skill (separate-github-contract-from-workflow).
issue_section() { cat "$ISSUE_SKILL/SKILL.md" "$ISSUE_LIFE" "$ISSUE_QUEUE" 2>/dev/null; }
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
initial="$(fence_with "$ISSUE_LIFE" '## Goal' | tr '\n' '|')"
[[ "$initial" == '## Goal|'*'## References|'*'## Next actions|' ]] \
  && ok "initial Issue body starts with Goal and ends with Next actions" \
  || bad "initial Issue body starts with Goal and ends with Next actions ($initial)"
[[ "$(fence_tail "$ISSUE_LIFE" '## Goal')" == "$TRAILER2" ]] && ok "initial Issue body ends with the two trailer lines" \
  || bad "initial Issue body ends with the two trailer lines ($(fence_tail "$ISSUE_LIFE" '## Goal'))"
for field in '- OpenSpec change: <' 'Co-Authored-By:' 'AI-Assisted-By:'; do
  issue_section | grep -qF -- "$field" && ok "Issue template has '$field'" || bad "Issue template has '$field'"
done
for field in '## Handoff' '- work-item:' '- pull-request:' '- branch:' '- depends-on:'; do
  awk '/^```markdown/{f=1;next} f&&/^```/{f=0} f' "$ISSUE_SKILL/SKILL.md" "$ISSUE_LIFE" "$ISSUE_QUEUE" | grep -qF -- "$field" && bad "Issue layouts drop '$field'" || ok "Issue layouts drop '$field'"
done
for field in 'wk-agent-ops:handoff:start' '- repository:' '### Provenance' 'Machine-Alias' 'Session:' '- owner:' '- next-action:'; do
  issue_section | grep -qF -- "$field" && bad "Issue template drops '$field'" || ok "Issue template drops '$field'"
done
want "$ISSUE_LIFE" 'Work Item' "repo-issue accepts a Work Item source"
want "$ISSUE_LIFE" 'Session-only' "repo-issue allows session-only creation"
want "$ISSUE_LIFE" 'work-items/WI-*/README.md' "repo-issue reads Work Items directly, not via ignore-aware search"
want "$ISSUE_LIFE" 'null' "repo-issue fills absent identifiers with null"
sed -n '/^description:/,/^[a-z]*:/p' "$ISSUE_SKILL/SKILL.md" | grep -q 'Work Item' \
  && ok "repo-issue description names Work Item sources" || bad "repo-issue description names Work Item sources"

# ── simplify-github-issue 2.1: comment-only update, legacy Issues, association ─
echo "SGI-2 Issue update appends a comment"
comment="$(fence_with "$ISSUE_LIFE" '## Changes' | tr '\n' '|')"
# standardize-github-collaboration-records: every post carries Next actions before Author.
[[ "$comment" == '## Changes|'*'## Next actions|' && "$(fence_tail "$ISSUE_LIFE" '## Changes')" == "$TRAILER2" ]] \
  && ok "update comment is Changes → Next actions → trailer" \
  || bad "update comment is Changes → Next actions → trailer ($comment)"
update_part() { sed -n '/^## Operation: update/,/^## Operation: close/p' "$ISSUE_LIFE" 2>/dev/null; }
update_part | grep -qF '`issue.comment`' && ref_action "$ISSUE_SKILL/references/tool-gh.md" issue.comment | grep -qF 'gh issue comment' \
  && ok "repo-issue update posts a comment (issue.comment → gh issue comment)" || bad "repo-issue update posts a comment (issue.comment → gh issue comment)"
update_part | grep -qF 'comments' && ok "repo-issue update reads existing comments" || bad "repo-issue update reads existing comments"
# Body edits may appear only as prohibitions.
for f in "$ISSUE_SKILL/SKILL.md" "$ISSUE_LIFE" "$ISSUE_QUEUE" "$ISSUE_SKILL/references/examples.md" "$ISSUE_SKILL/references/tool-gh.md"; do
  if instructions "$f" | grep -qE 'gh issue edit|issue comment .*--edit|--edit-last'; then
    bad "${f#"$ROOT"/} never instructs an Issue body or comment edit"
  else
    ok "${f#"$ROOT"/} never instructs an Issue body or comment edit"
  fi
done
if grep -qiE 'adopt|接管|wk-agent-ops:handoff' "$ISSUE_SKILL/SKILL.md" "$ISSUE_LIFE" "$ISSUE_QUEUE" "$ISSUE_SKILL/references/examples.md" 2>/dev/null; then
  bad "repo-issue has no managed-block adoption"; else ok "repo-issue has no managed-block adoption"; fi

# ── simplify-github-issue 3.1: shared rules separate Issue from PR / Review ──
echo "SGI-3 shared contract scopes managed-body rules to PR"
grep -qF '已知明確的 Issue／PR URL' "$PR_SKILL/SKILL.md" \
  && bad "PR lookup does not cover Issues" || ok "PR lookup does not cover Issues"
frame_of "$ISSUE_SKILL/SKILL.md" | grep -qF 'A post records no session identifier' \
  && ok "frame keeps Issue and PR attribution to the trailer" || bad "frame keeps Issue and PR attribution to the trailer"
grep -qF 'Issue updates are new comments' "$PR_UPDATE" \
  && ok "PR body-update rules exclude Issues" || bad "PR body-update rules exclude Issues"
deny "$ISSUE_SKILL/SKILL.md" '## Waiting' "repo-issue relies on no Issue Waiting block"
deny "$ISSUE_SKILL/SKILL.md" 'artifacts:' "repo-issue uses References, not an artifacts field"
for f in "$PR_SKILL/SKILL.md" \
         "$COMMON/skills/change-design-review/SKILL.md" "$COMMON/skills/change-impl-review/SKILL.md" \
         "$COMMON/skills/change-design-review/references/checklist.md" "$COMMON/skills/change-impl-review/references/checklist.md"; do
  if instructions "$f" | grep -qE 'gh issue edit|Waiting 區段'; then
    bad "${f#"$ROOT"/} asks for no Issue body rewrite"
  else
    ok "${f#"$ROOT"/} asks for no Issue body rewrite"
  fi
done

# ── simplify-github-issue 5.x: sources are material, the Issue is a rewritten task ─
echo "SGI-4 source-to-content quality"
deny "$ISSUE_LIFE" 'stop at the first that applies' "explicit records do not exclude the session discussion"
want "$ISSUE_LIFE" 'Always merge the relevant current-session discussion' "repo-issue merges session decisions into named sources"
issue_section | grep -qF "Do not keep the record's layout" \
  && ok "repo-issue rewrites sources into a task, not the record layout" \
  || bad "repo-issue rewrites sources into a task, not the record layout"
deny "$ISSUE_SKILL/references/examples.md" 'issues/7 合併' "example dependency names a mergeable PR, not an Issue"
want "$ISSUE_SKILL/references/examples.md" '/pull/' "example dependency links the PR whose merge releases it"

# Review r06 replay: a Change's task plan became Issue Tasks group-for-group.
want "$ISSUE_LIFE" "not the plan's groups" "repo-issue turns a task plan into checkable outcomes"
issue_section | grep -qF 'test-by-test list' \
  && ok "repo-issue Tasks are outcomes, not the implementation plan" || bad "repo-issue Tasks are outcomes, not the implementation plan"

# Review r06 replay: a missing named source must halt; §3 must allow the C-20 fallback.
want "$ISSUE_LIFE" 'stop and ask the user to confirm' "a missing named source halts before any remote call"
want "$ISSUE_SKILL/SKILL.md" 'nothing named the tool and the next tool in' "repo-issue lets the next tool in the order cover a missing capability unless a tool was named"

# ── simplify-github-pr 1.x: sources, minimal PR frame, no Git writes ─────────
# Maps to openspec/changes/simplify-github-pr specs/github-pr.
echo "SGP-1 PR sources, frame and Git boundary"
# PR layouts: the markdown layouts held by the repo-pr skill.
pr_section() { awk '/^```markdown/{f=1;next} f&&/^```/{f=0} f' "$PR_SKILL/SKILL.md" "$PR_CREATE" "$PR_UPDATE" "$PR_REPLY" "$PR_CLOSE" "$PR_ELIG" 2>/dev/null; }
body="$(fence_with "$PR_CREATE" '## Summary' | tr '\n' '|')"
[[ "$body" == '## Summary|'*'## References|'*'## Next actions|' && "$(fence_tail "$PR_CREATE" '## Summary')" == "$TRAILER2" ]] \
  && ok "PR body starts with Summary and ends with the trailer" || bad "PR body starts with Summary and ends with the trailer ($body)"
pr_section | grep -qE '^- branch:|^## Handoff|^- work-item:' && bad "PR layouts have no Handoff, branch or Work Item line" || ok "PR layouts have no Handoff, branch or Work Item line"
for field in '- OpenSpec change: <' '- Refs #' '## Dependencies' 'Co-Authored-By:' 'AI-Assisted-By:'; do
  pr_section | grep -qF -- "$field" && ok "PR template has '$field'" || bad "PR template has '$field'"
done
for field in '- brach:' 'wk-agent-ops:handoff:start' '### Provenance' '### design-approval' '### Reviews' '- phase:' '- owner:'; do
  pr_section | grep -qF -- "$field" && bad "PR template drops '$field'" || ok "PR template drops '$field'"
done
# streamline-github-pr-publication: only create may publish Git; update/reply/close never do.
nongit_part() { cat "$PR_UPDATE" "$PR_REPLY" "$PR_CLOSE" 2>/dev/null; }
if nongit_part | grep -vE '^- (禁止|Forbidden)：' | grep -qE 'git push|git commit|git add|git-commit-writer'; then
  bad "update, reply and close instruct no staging, commit or push"
else
  ok "update, reply and close instruct no staging, commit or push"
fi
want "$PR_SKILL/SKILL.md" 'publish` operation is removed' "repo-pr keeps publish removed"
want "$PR_SKILL/SKILL.md" 'Always merge the relevant current-session discussion' "repo-pr merges session decisions into named sources"
want "$PR_SKILL/SKILL.md" 'work-items/WI-*/README.md' "repo-pr reads Work Items directly"
pr_section | grep -qE '^(XIRP-)?SESSION-ID:|^Posted-By:|^## Author' && bad "PR layouts carry no Author block or session line" || ok "PR layouts carry no Author block or session line"

# Replay r01 gaps: plan enumeration, approval discovery, review next step, merged-PR close.
want "$PR_CREATE" 'without enumerating its groups' "repo-pr links a task plan without enumerating it"
ref_action "$PR_GH" pr.read | grep -qF 'comments,reviews' && ok "repo-pr reads reviews when looking for approval events" \
  || bad "repo-pr reads reviews when looking for approval events"
want "$PR_REPLY" 'Apply still needs' "a design pass reminds that Apply still needs human approval"
pr_section | grep -qF '下一步：' && ok "review reply template has a next step" || bad "review reply template has a next step"
want "$PR_CLOSE" 'already merged or closed counts as ended' "close treats an already ended PR as confirmed"

# ── simplify-github-pr 2.x: replies and independent approval events ─────────
echo "SGP-2 PR replies and approval events"
review="$(fence_with "$PR_REPLY" '## Review' | tr '\n' '|')"
changes="$(awk '/^Fix reply:/{f=1} f' "$PR_REPLY" | fence_with /dev/stdin '## Changes' | head -4 | tr '\n' '|')"
[[ "$review" == '## Review|## Verification|## Next actions|' && "$(fence_tail "$PR_REPLY" '## Review')" == "$TRAILER2" ]] \
  && ok "reviewer reply is Review → Verification → Next actions → trailer" \
  || bad "reviewer reply is Review → Verification → Next actions → trailer ($review)"
[[ "$changes" == '## Changes|## Next actions|' ]] \
  && ok "implementer reply is Changes → Next actions → trailer" \
  || bad "implementer reply is Changes → Next actions → trailer ($changes)"
pr_section | grep -qF -- '- pull-request:' && bad "replies do not restate the PR" || ok "replies do not restate the PR"
reply_part() { sed -n '/^## Operation: reply/,$p' "$PR_REPLY" 2>/dev/null; }
reply_part | grep -qF '`pr.comment`' && ref_action "$PR_GH" pr.comment | grep -qF 'gh pr comment' \
  && ok "reply posts a top-level comment" || bad "reply posts a top-level comment"
reply_part | grep -qF 'reviewed head' && ok "reply binds review content to the reviewed head" || bad "reply binds review content to the reviewed head"
grep -qF -- '- status:' "$APPROVAL" \
  && ok "approval event carries its own status" || bad "approval event carries its own status"
grep -qF '沒有正文批准區塊' "$APPROVAL" \
  && ok "approval records are found without a body block" || bad "approval records are found without a body block"
grep -qF 'source_ref' "$APPROVAL" \
  && ok "approval records still accept a legacy body source_ref" || bad "approval records still accept a legacy body source_ref"

# ── simplify-github-pr 3.x: close and uniform result checks ──────────────────
echo "SGP-3 close and result checks"
close_part() { sed -n '/^## Operation: close/,$p' "$PR_CLOSE" 2>/dev/null; }
close_part | grep -qF '`pr.close`' && ref_action "$PR_GH" pr.close | grep -qF 'gh pr close' && ok "close closes the PR" || bad "close closes the PR"
# standardize-github-collaboration-records: PR close no longer closes Issues.
close_part | grep -vE '^- (禁止|Forbidden)：' | grep -qF 'gh issue close' \
  && bad "PR close never closes an Issue" || ok "PR close never closes an Issue"
if cat "$PR_SKILL/SKILL.md" "$PR_GH" 2>/dev/null | instructions /dev/stdin | grep -qE 'gh pr merge|--delete-branch|gh pr reopen|gh issue reopen'; then
  bad "repo-pr never instructs merge, branch deletion or reopen"
else
  ok "repo-pr never instructs merge, branch deletion or reopen"
fi

# codex-simplify-pr-r02/F-01: a cancelled Issue was stored as closed/completed.
# standardize-github-collaboration-records moves Issue closure into repo-issue close.
echo "SGP-4 Issue close reason follows the evidence"
issue_close_part() { sed -n '/^## Operation: close/,$p' "$ISSUE_LIFE" 2>/dev/null; }
ISSUE_GH="$ISSUE_SKILL/references/tool-gh.md"; ISSUE_MCP="$ISSUE_SKILL/references/tool-github-mcp.md"
ref_action "$ISSUE_GH" issue.close | grep -qE 'gh issue close .*--reason' && issue_close_part | grep -qF '`issue.close`' \
  && ok "Issue close sets an explicit close reason" || bad "Issue close sets an explicit close reason"
ref_action "$ISSUE_GH" issue.close | grep -qF '"not planned"' && issue_close_part | grep -qF 'not planned' \
  && ok "cancelled or superseded work closes as not planned" || bad "cancelled or superseded work closes as not planned"
issue_close_part | grep -qF 'stateReason' && ok "Issue close reads back the stored close reason" || bad "Issue close reads back the stored close reason"
ref_action "$ISSUE_MCP" issue.close | grep -qF 'state_reason' && ok "Issue close names the MCP state_reason field" || bad "Issue close names the MCP state_reason field"
if instructions "$ISSUE_GH" | grep -E 'gh issue close' | grep -vqF -- '--reason'; then
  bad "every repo-issue close command carries --reason"
else
  ok "every repo-issue close command carries --reason"
fi
issue_section | grep -qF 'reason mismatch' && ok "repo-issue ties the stored close reason to evidence" \
  || bad "repo-issue ties the stored close reason to evidence"

# ── streamline-github-pr-publication: create publishes; dual session Author ──
# Maps to openspec/changes/streamline-github-pr-publication specs/github-pr.
echo "SPP-1 create performs the necessary Git publication"
create_part() { sed -n '/^## Operation: create/,$p' "$PR_CREATE" 2>/dev/null; }
for cmd in 'git status --porcelain=v1 --untracked-files=all' 'git add -- <pr-paths>' \
           'git commit --cleanup=verbatim -m "<message>" -- <pr-paths>' 'git remote get-url --push --all <remote>' \
           'git push <remote> HEAD:refs/heads/<head-branch>' 'git ls-remote <push-url> refs/heads/<head-branch>'; do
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
deny "$ROOT/README.md" '兩個入口都不 commit、不 push' "README no longer forbids create from publishing"

echo "SPP-2 posts carry no session identifiers (simplify-post-format-and-trailers 2.1)"
n="$(pr_section | grep -cE '^(XIRP-)?SESSION-ID:')"
[[ "$n" == 0 ]] && ok "no PR layout has a session line" || bad "no PR layout has a session line ($n)"
deny "$PR_SKILL/SKILL.md" 'look up both IDs before' "repo-pr no longer looks up session IDs"
deny "$PR_SKILL/SKILL.md" 'CHIRP_SESSION_ID' "repo-pr reads no session environment key"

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
cl_part() { cat "$ISSUE_SKILL/SKILL.md" "$ISSUE_LIFE" "$PR_SKILL/SKILL.md" "$PR_REPLY" "$PR_CLOSE" 2>/dev/null; }
# simplify-post-format-and-trailers 4.1: no Checkpoint post type; pause summaries are progress comments.
for s in "$ISSUE_SKILL" "$PR_SKILL"; do
  [[ -z "$(fence_with "$s/SKILL.md" '## Checkpoint')" ]] && ok "$(basename "$s") has no Checkpoint layout" || bad "$(basename "$s") has no Checkpoint layout"
done
[[ -n "$(fence_with "$ISSUE_LIFE" '## Closure')" ]] && ok "repo-issue defines the Closure layout" || bad "repo-issue defines the Closure layout"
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

echo "SCR-3 repo-issue close, reply and work identity"
grep -qE '^## Operation: close' "$ISSUE_LIFE" && ok "repo-issue defines close" || bad "repo-issue defines close"
icp="$(issue_close_part | grep -oE '`issue\.(comment|close)`' | awk '!s[$0]++' | head -2 | tr -d '`' | tr '\n' '|')"
[[ "$icp" == 'issue.comment|issue.close|' ]] && ok "Issue close posts Closure before closing" \
  || bad "Issue close posts Closure before closing ($icp)"
issue_close_part | grep -vE '^- (禁止|Forbidden)：' | grep -qF 'gh pr close' \
  && bad "Issue close never closes a PR" || ok "Issue close never closes a PR"
deny "$ISSUE_SKILL/SKILL.md" 'XIRP-SESSION-ID: <' "repo-issue writes no Xirp session field"
want "$ISSUE_LIFE" 'source hint' "local Work Item IDs are source hints"
want "$ISSUE_SKILL/SKILL.md" 'reply to an Issue' "an Issue reply is an append-only update"
sed -n '/^description:/,/^[a-z]*:/p' "$ISSUE_SKILL/SKILL.md" | grep -qw 'close' \
  && ok "repo-issue description names close" || bad "repo-issue description names close"
EX="$ISSUE_SKILL/references/examples.md"
for term in '## Next actions' '## Closure' 'Co-Authored-By: Claude Code <noreply@anthropic.com>' '虛構' 'local-only'; do
  want "$EX" "$term" "Issue examples show '$term'"
done
deny "$EX" '## Checkpoint' "Issue examples have no Checkpoint post"

echo "SCR-4 repo-pr Closure, pause summary and close scope"
cpp="$(close_part | grep -oE '`pr\.(comment|close)`' | awk '!s[$0]++' | head -2 | tr -d '`' | tr '\n' '|')"
[[ "$cpp" == 'pr.comment|pr.close|' ]] && ok "PR close posts Closure before closing" \
  || bad "PR close posts Closure before closing ($cpp)"
reply_part | grep -qF 'Progress' && ok "reply covers progress and pause summaries" || bad "reply covers progress and pause summaries"
reply_part | grep -qF 'Review, Changes, progress, or Closure' && ok "reply types are Review, Changes, progress, Closure" || bad "reply types are Review, Changes, progress, Closure"
reply_part | grep -qF 'Closure' && ok "reply covers a Closure summary" || bad "reply covers a Closure summary"
want "$PR_SKILL/SKILL.md" 'links the verified source of the report' "relayed reports link their source instead of naming an original author"
sed -n '/^description:/,/^[a-z]*:/p' "$PR_SKILL/SKILL.md" | grep -qF 'corresponding Issues' \
  && bad "repo-pr description no longer closes Issues" || ok "repo-pr description no longer closes Issues"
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
want "$WORKFLOW" 'explicit user instruction' "OpenSpec workflow accepts an explicit user instruction"
deny "$COMMON/AGENTS.md" '批准記錄者授權' "AGENTS seed drops recorder authorization"

echo "SDA-3 entries share the same approval semantics"
CR_SKILL="$COMMON/skills/change-design-review/SKILL.md"
for f in "$PR_SKILL/SKILL.md" "$CR_SKILL"; do
  if grep -qE 'authorized recorder|contract 4\.3' "$f"; then bad "${f#"$ROOT"/} drops the recorder gate"; else ok "${f#"$ROOT"/} drops the recorder gate"; fi
done
want "$PR_REPLY" 'omit the human identifier field' "repo-pr omits an unknown human identifier"
want "$PR_REPLY" 'never infer it from the API login' "repo-pr never infers identity from the API login"
want "$CR_SKILL" 'explicit user instruction' "change-design-review recognizes an explicit instruction"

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
want "$PR_REPLY" 'unpublished snapshot' "repo-pr records a local-only design revision honestly"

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
sec6_all() { cat "$ISSUE_SKILL/SKILL.md" "$ISSUE_LIFE" "$ISSUE_QUEUE" "$PR_SKILL/SKILL.md" 2>/dev/null; }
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

# codex-author-r01/F-01: prose rules and inline expectations, not only template fences.
awk '/^## recorded_by/{f=1} f' "$APPROVAL" | grep -qE '方式|人類' && bad "provenance table names no mode/human Author line" || ok "provenance table names no mode/human Author line"
deny "$ISSUE_SKILL/SKILL.md" 'Goal, Next actions, and Author are always' "repo-issue does not require Author unconditionally"
issue_section | grep -qF 'is left out of a human-direct post' && ok "repo-issue requires the trailer only when an Agent posts" || bad "repo-issue requires the trailer only when an Agent posts"
inline_old() { grep -hE '^- (判定|預期呼叫|產出[^：]*)：' "$@" 2>/dev/null | grep -E '`(方式|人類): '; }
if inline_old "$ISSUE_SKILL"/references/*.md "$PR_SKILL"/references/*.md \
     "$COMMON/skills/change-design-review"/references/*.md "$COMMON/skills/change-impl-review"/references/*.md "$COMMON"/skills/openspec-commit/references/*.md >/dev/null; then
  bad "no expected output or judgement asks for a mode/human Author line"
else
  ok "no expected output or judgement asks for a mode/human Author line"
fi
deny "$ISSUE_SKILL/references/examples.md" '省略模型與未確認的' "Issue example no longer mentions an omitted human field"

echo "SAF-2 entries and references write the reduced Author"
CRS="$COMMON/skills/change-impl-review/SKILL.md"
for f in "$ISSUE_SKILL/SKILL.md" "$PR_SKILL/SKILL.md"; do
  if grep -qE '方式: Agent 協助`|方式: 人類直接發布|`人類` only' "$f"; then bad "${f#"$ROOT"/} no longer instructs mode/human lines"
  else ok "${f#"$ROOT"/} no longer instructs mode/human lines"; fi
done
deny "$CRS" '原報告作者' "change-impl-review identifies no implementer from relay lines"
deny "$COMMON/skills/change-design-review/SKILL.md" '原報告作者' "change-design-review identifies no implementer from relay lines"
for f in "$ISSUE_SKILL/references/examples.md" "$PR_SKILL/references/examples.md" \
         "$COMMON/skills/openspec-commit/references/examples.md"; do
  n="$(grep -cE '^[[:space:]]*(方式|人類): ' "$f")"
  [[ "$n" == 0 ]] && ok "${f#"$ROOT"/} writes no mode/human Author line" || bad "${f#"$ROOT"/} writes no mode/human Author line ($n)"
done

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
for p in "${GUIDANCE_PATHS[@]}"; do
  [[ ! -e "$T/$p" && ! -L "$T/$p" ]] && ok "fresh install omits $p" || bad "fresh install omits $p"
done
for name in repo-issue repo-pr change-design-review change-impl-review; do
  for provider in .claude .agents; do
    cmp -s "$COMMON/skills/$name/SKILL.md" "$T/$provider/skills/$name/SKILL.md" \
      && ok "fresh install delivers $provider/skills/$name" || bad "fresh install delivers $provider/skills/$name"
  done
done
for name in repo-issue-agent repo-pr-agent; do
  for p in ".claude/agents/$name.md" ".codex/agents/$name.toml"; do
    cmp -s "$COMMON/$p" "$T/$p" && ok "fresh install delivers $p" || bad "fresh install delivers $p"
  done
done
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
[[ ! -e "$T/scripts/github" && ! -e "$T/scripts" ]] \
  && ok "both empty identity script parents are removed" || bad "both empty identity script parents are removed"

# A modified or unknown copy cannot be removed safely: keep it and report it.
T="$(new_target)"; mkdir -p "$T/scripts/github"
{ git -C "$ROOT" show "$LEGACY_REV:template/common/$LEGACY"; printf '# local change\n'; } > "$T/$LEGACY"
L_BEFORE="$(sum1 "$T/$LEGACY")"
run_install "$T"
[[ "$(sum1 "$T/$LEGACY")" == "$L_BEFORE" ]] \
  && ok "modified legacy script is left byte-identical" || bad "modified legacy script is left byte-identical"
log_of "$T" | grep -q "left $LEGACY in place" \
  && ok "kept legacy script is reported as no longer used" || bad "kept legacy script is reported as no longer used"

echo "3.1 retired identity symlinks"
git -C "$ROOT" show "$LEGACY_REV:template/common/$LEGACY" > "$TMPROOT/identity-shipped" || exit 1
for identity_link in scripts scripts/github "$LEGACY"; do
  T="$(new_target)"
  identity_outside="$T/../identity-outside"
  mkdir -p "$(dirname "$T/$identity_link")" "$identity_outside/scripts/github"
  cp "$TMPROOT/identity-shipped" "$identity_outside/$LEGACY"
  ln -s "$identity_outside/$identity_link" "$T/$identity_link"
  run_install "$T" || bad "installer succeeds with identity symlink at $identity_link"
  [[ "$(readlink "$T/$identity_link")" == "$identity_outside/$identity_link" ]] \
    && ok "identity symlink at $identity_link keeps its target" || bad "identity symlink at $identity_link keeps its target"
  cmp -s "$TMPROOT/identity-shipped" "$identity_outside/$LEGACY" \
    && ok "identity symlink at $identity_link preserves destination bytes" || bad "identity symlink at $identity_link preserves destination bytes"
  grep -Fq "left $LEGACY in place: $identity_link is a symlink" "$T/../install.log" \
    && ok "identity symlink at $identity_link is reported" || bad "identity symlink at $identity_link is reported"
done

echo "F-01 referenced identity cleanup paths"
identity_link=.claude/agents/git-commit-writer.md
identity_case_alias=scripts/github/CHECK-IDENTITY.SH
for identity_referent in "$LEGACY" scripts/github "$identity_case_alias"; do
  T="$(new_target)"
  mkdir -p "$T/scripts/github" "$T/.claude/agents"
  cp "$TMPROOT/identity-shipped" "$T/$LEGACY"
  chmod +x "$T/$LEGACY"
  if [[ "$identity_referent" == "$identity_case_alias" && ! "$T/$LEGACY" -ef "$T/$identity_case_alias" ]]; then
    echo "  skip identity case alias on a case-sensitive volume"
    continue
  fi
  ln -s "../../$identity_referent" "$T/$identity_link"
  run_install "$T" || bad "installer succeeds with a symlink to $identity_referent"
  [[ "$(readlink "$T/$identity_link")" == "../../$identity_referent" ]] \
    && ok "symlink to $identity_referent keeps its exact destination" \
    || bad "symlink to $identity_referent keeps its exact destination"
  if [[ "$identity_referent" != scripts/github ]]; then
    identity_cleanup="$LEGACY"
    cmp -s "$TMPROOT/identity-shipped" "$T/$identity_link" \
      && ok "symlink to $identity_referent keeps the shipped identity bytes" \
      || bad "symlink to $identity_referent keeps the shipped identity bytes"
  else
    identity_cleanup="$identity_referent"
    [[ -d "$T/$identity_link" && -d "$T/scripts/github" && ! -L "$T/scripts/github" ]] \
      && ok "referenced scripts/github directory survives" || bad "referenced scripts/github directory survives"
    [[ ! -e "$T/$LEGACY" && ! -L "$T/$LEGACY" ]] \
      && ok "ordinary identity script inside the referenced directory is removed" \
      || bad "ordinary identity script inside the referenced directory is removed"
  fi
  want "$T/../install.log" "left $identity_cleanup in place: it is needed by symlink $identity_link." \
    "warning identifies $identity_cleanup and $identity_link for $identity_referent"
done

echo "r03/F-03 hardlinked cleanup paths"
T="$(new_target)" || exit 1
hardlink_kept=.claude/agents/local-note
hardlink_destination=local-note
hardlink_cleanup=(.claude/agents/doc-updater.md .agents/rules/openspec-commits.md "$LEGACY" openspec/.entropy-state)
mkdir -p "$T/.claude/agents" "$T/.agents/rules" "$T/scripts/github" "$T/openspec" \
  && cp "$TMPROOT/identity-shipped" "$T/$hardlink_kept" \
  && ln -s "$hardlink_destination" "$T/$identity_link" || exit 1
for hardlink_path in "${hardlink_cleanup[@]}"; do
  ln "$T/$hardlink_kept" "$T/$hardlink_path" || exit 1
done
run_install "$T" && ok "installer succeeds with hardlinked cleanup paths" \
  || bad "installer succeeds with hardlinked cleanup paths"
for hardlink_path in "${hardlink_cleanup[@]}"; do
  [[ ! -e "$T/$hardlink_path" && ! -L "$T/$hardlink_path" ]] \
    && ok "hardlinked cleanup path $hardlink_path is removed" \
    || bad "hardlinked cleanup path $hardlink_path is removed"
done
[[ "$(readlink "$T/$identity_link")" == "$hardlink_destination" ]] \
  && ok "symlink to the kept hardlink name keeps its exact destination" \
  || bad "symlink to the kept hardlink name keeps its exact destination"
cmp -s "$TMPROOT/identity-shipped" "$T/$identity_link" \
  && ok "symlink to the kept hardlink name keeps the shipped bytes" \
  || bad "symlink to the kept hardlink name keeps the shipped bytes"
deny "$T/../install.log" "it is needed by symlink" "no dependency warning for distinct hardlink names"

echo "r04/F-01 Unicode aliases of cleanup paths"
printf 'retired fixture\n' > "$TMPROOT/unicode-payload" || exit 1
# Columns: locale, cleanup path, alias basename, optional same-parent hardlink role.
while IFS='|' read -r case_locale cleanup alias_name hardlink_role; do
  case_name="r04/F-01 $case_locale $cleanup via $alias_name${hardlink_role:+ ($hardlink_role hardlink)}"
  if [[ "$case_locale" != C && "$(LC_ALL="$case_locale" locale charmap 2>/dev/null)" != UTF-8 ]]; then
    printf '  skip %s (locale unavailable)\n' "$case_name"
    continue
  fi

  T="$(new_target)" || exit 1
  parent="${cleanup%/*}"
  fixture="$TMPROOT/unicode-payload"
  [[ "$cleanup" != "$LEGACY" ]] || fixture="$TMPROOT/identity-shipped"
  mkdir -p "$T/$parent" "$T/${identity_link%/*}" && cp "$fixture" "$T/$cleanup" || exit 1
  referent="$cleanup"
  if [[ -n "$hardlink_role" ]]; then
    sibling="$parent/local-notes.sh"
    ln "$T/$cleanup" "$T/$sibling" || exit 1
    [[ "$hardlink_role" != referent ]] || referent="$sibling"
  fi
  if [[ ! "$T/$referent" -ef "$T/$parent/$alias_name" ]]; then
    printf '  skip %s (alias unavailable on fixture volume)\n' "$case_name"
    continue
  fi
  destination="../../$parent/$alias_name"
  ln -s "$destination" "$T/$identity_link" || exit 1

  LC_ALL="$case_locale" run_install "$T" && ok "$case_name installer succeeds" \
    || bad "$case_name installer succeeds"
  cmp -s <(printf '%s\n' "$destination") <(readlink "$T/$identity_link") \
    && ok "$case_name keeps the exact link target" || bad "$case_name keeps the exact link target"
  cmp -s "$fixture" "$T/$identity_link" \
    && ok "$case_name keeps the linked bytes" || bad "$case_name keeps the linked bytes"
  if [[ "$hardlink_role" == referent ]]; then
    [[ ! -e "$T/$cleanup" && ! -L "$T/$cleanup" ]] \
      && ok "$case_name removes the separate cleanup name" || bad "$case_name removes the separate cleanup name"
    deny "$T/../install.log" "left $cleanup in place: it is needed by symlink" "$case_name has no dependency warning"
  else
    cmp -s "$fixture" "$T/$cleanup" \
      && ok "$case_name keeps the cleanup entry" || bad "$case_name keeps the cleanup entry"
    if [[ "$hardlink_role" == sibling ]]; then
      [[ "$T/$cleanup" -ef "$T/$sibling" ]] \
        && ok "$case_name preserves the distinct hardlink" || bad "$case_name preserves the distinct hardlink"
    fi
    want "$T/../install.log" "left $cleanup in place: it is needed by symlink $identity_link." \
      "$case_name warning names $cleanup and $identity_link"
  fi
done <<'UNICODE_ALIAS_CASES'
C|scripts/github/check-identity.sh|checK-identity.sh|
C|scripts/github/check-identity.sh|check-identity.ſh|
en_US.UTF-8|scripts/github/check-identity.sh|check-identity.ſh|
C|.claude/rules/openspec-commits.md|openspec-commitſ.md|
C|.agents/rules/openspec-commits.md|openspec-commitſ.md|
C|openspec/.entropy-state|.entropy-ſtate|
C|scripts/github/check-identity.sh|check-identity.ſh|sibling
C|scripts/github/check-identity.sh|local-noteſ.sh|referent
UNICODE_ALIAS_CASES

for skill in repo-issue repo-pr; do
  T="$(new_target)"; run_install "$T"
  if diff -r --exclude=resolve-repo "$COMMON/skills/$skill" "$T/.claude/skills/$skill" >/dev/null 2>&1 \
    && diff -r --exclude=resolve-repo "$COMMON/skills/$skill" "$T/.agents/skills/$skill" >/dev/null 2>&1 \
    && cmp -s "$COMMON/shared-scripts/resolve-repo" "$T/.claude/skills/$skill/scripts/resolve-repo" \
    && cmp -s "$COMMON/shared-scripts/resolve-repo" "$T/.agents/skills/$skill/scripts/resolve-repo"; then
    ok "$skill and its cases reach both skill directories"
  else
    bad "$skill and its cases reach both skill directories"
  fi
done
# ── 4.2 This repository's installed copies match their sources ───────────────
echo "4.2 repository installation"
for f in $MANAGED; do
  cmp -s "$COMMON/$f" "$ROOT/$f" && ok "repository $f synchronized" || bad "repository $f synchronized"
done
[[ ! -e "$ROOT/$LEGACY" ]] && ok "repository no longer carries the retired script" || bad "repository no longer carries the retired script"
for skill in repo-issue repo-pr; do
  if diff -r --exclude=resolve-repo "$COMMON/skills/$skill" "$ROOT/.claude/skills/$skill" >/dev/null 2>&1 \
    && diff -r --exclude=resolve-repo "$COMMON/skills/$skill" "$ROOT/.agents/skills/$skill" >/dev/null 2>&1 \
    && cmp -s "$COMMON/shared-scripts/resolve-repo" "$ROOT/.claude/skills/$skill/scripts/resolve-repo" \
    && cmp -s "$COMMON/shared-scripts/resolve-repo" "$ROOT/.agents/skills/$skill/scripts/resolve-repo"; then
    ok "repository $skill synchronized"
  else
    bad "repository $skill synchronized"
  fi
done
# ── separate-github-contract-from-workflow: entry skills hold their own rules ──
# Maps to openspec/changes/separate-github-contract-from-workflow
# specs/github-issue, specs/github-pr and specs/github-change-handoff.
self_sufficient() {               # $1 = skill dir, $2 = name
  local s="$1" n="$2" f
  for f in "$s/SKILL.md" "$s"/references/*.md; do
    [[ -f "$f" ]] || continue
    if grep -qE 'docs/repo-handoff/README\.md|contract section [0-9]|契約第 ?[0-9]|共用契約' "$f"; then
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
    cat "$s/SKILL.md" "$s"/references/issue-*.md "$s"/references/create.md "$s"/references/update.md "$s"/references/reply.md "$s"/references/close.md 2>/dev/null | grep -qiF -- "$term" && ok "$n states '$term'" || bad "$n states '$term'"
  done
}
echo "SCW-3 repo-issue holds its own format and write checks"
self_sufficient "$ISSUE_SKILL" repo-issue
for term in '## Goal' '## Acceptance criteria' '## Changes' 'source hint' 'stateReason'; do
  want "$ISSUE_LIFE" "$term" "repo-issue states '$term'"
done

echo "SCW-4 repo-pr holds its own format and write checks"
self_sufficient "$PR_SKILL" repo-pr
for term in '## Summary' '## Review' 'reviewed-head:' 'review-id:' '### <review-id>/F-01' \
            'headRepositoryOwner' 'byte-identical' '--json body' 'without merging'; do
  cat "$PR_SKILL/SKILL.md" "$PR_CREATE" "$PR_UPDATE" "$PR_REPLY" "$PR_CLOSE" 2>/dev/null | grep -qF -- "$term" \
    && ok "repo-pr states '$term'" || bad "repo-pr states '$term'"
done
[[ -f "$PR_SKILL/references/approval-records.md" ]] && ok "repo-pr ships references/approval-records.md" \
  || bad "repo-pr ships references/approval-records.md"
grep -F 'references/approval-records.md' "$PR_SKILL/SKILL.md" 2>/dev/null | grep -qiE '\bread\b.*\b(when|before|if)\b' \
  && ok "repo-pr states when to read approval-records.md" || bad "repo-pr states when to read approval-records.md"
want "$PR_REPLY" 'docs/openspec-workflow.md' "repo-pr leaves the Apply decision to the OpenSpec workflow"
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

# Each retained section of the old contract has a named receiver (design D2).
while IFS='|' read -r sec file term; do
  [[ -z "$sec" ]] && continue
  grep -qF -- "$term" "$ROOT/$file" 2>/dev/null && ok "receiver for $sec: $file" || bad "receiver for $sec: $file ('$term')"
done <<'MAP'
§2 prerequisites|template/common/skills/repo-issue/SKILL.md|Local `git` reads the remote
§3 write checks|template/common/skills/repo-pr/SKILL.md|**Write checks.**
§4.1 credentials|template/common/skills/repo-pr/SKILL.md|never treat the `gh` login as
§4.2 account restriction|template/common/skills/repo-issue/SKILL.md|**Account restriction**
§4.3 authorization|template/common/docs/openspec-workflow.md|API account shows only who
§5 Issue association|template/common/skills/repo-issue/references/issue-lifecycle.md|source hint
§5 PR association|template/common/skills/repo-pr/SKILL.md|headRepositoryOwner.login
§6 shared frame|template/common/skills/repo-pr/SKILL.md|<!-- shared-frame:start
§6.1 Issue layouts|template/common/skills/repo-issue/references/issue-lifecycle.md|## Acceptance criteria
§6.2 PR layouts|template/common/skills/repo-pr/references/reply.md|- reviewed-head:
§6.3 approval event|template/common/skills/repo-pr/references/approval-records.md|<!-- wk-agent-ops:design-approval -->
§6.4 review baseline|template/common/skills/change-impl-review/references/examples.md|## Scope and Baseline
§6.5 transferable message|template/common/skills/change-impl-review/SKILL.md|Delivery:
§6.6 pause summary|template/common/skills/repo-issue/SKILL.md|**Pause and transfer summaries**
§6.7 Closure|template/common/skills/repo-pr/references/reply.md|### Remaining work
§7 provenance|template/common/skills/repo-pr/references/approval-records.md|## recorded_by 與完整 provenance 欄位
§8 review identity|template/common/skills/change-impl-review/SKILL.md|<!-- review-identity:start
§9 authorization|template/common/docs/openspec-workflow.md|traceable handoff
§9 record check|template/common/skills/repo-pr/references/approval-records.md|git ls-files --others
§10 stage separation|template/common/docs/openspec-workflow.md|real-data acceptance
§10 final review scope|template/common/skills/change-impl-review/SKILL.md|## Final-version review
§11 description update|template/common/skills/repo-pr/references/update.md|byte-identical
§13 removed publish|template/common/skills/repo-pr/SKILL.md|`publish` operation is removed
MAP

echo "split-change-review 4.3 review identity is held in three places"
rid3() { awk '/<!-- review-identity:start/{f=1} f; /<!-- review-identity:end/{f=0}' "$1" 2>/dev/null; }
r_pr="$(rid3 "$PR_REPLY")"
[[ -n "$r_pr" ]] && grep -qF 'keep identical in repo-pr, change-design-review and change-impl-review' <<<"$r_pr" \
  && [[ "$r_pr" == "$(rid3 "$COMMON/skills/change-design-review/SKILL.md")" && "$r_pr" == "$(rid3 "$COMMON/skills/change-impl-review/SKILL.md")" ]] \
  && ok "repo-pr, change-design-review and change-impl-review hold identical review-identity blocks" \
  || bad "repo-pr, change-design-review and change-impl-review hold identical review-identity blocks"

# codex-implementation-r01/F-03: a dirty create holds its own commit-reference rules.
echo "SCW-11 repo-pr create holds its own Refs rules"
pr_commit_step() { awk '/^4\. \*\*Commit, only if/{f=1} f&&/^5\. \*\*Push/{exit} f' "$PR_CREATE" 2>/dev/null; }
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

# ── add-agent-handoff-loop: dedicated agents act for a caller ───────────────
echo "dedicated agents"
want "$PR_SKILL/SKILL.md" 'repo-pr-agent' "repo-pr names its dedicated agent"
want "$ISSUE_SKILL/SKILL.md" 'repo-issue-agent' "repo-issue names its dedicated agent"

# ── record-delegated-agent-attribution ───────────────────────────────────────
# Maps to openspec/changes/record-delegated-agent-attribution specs/github-{issue,pr}.
frame_of "$ISSUE_SKILL/SKILL.md" | grep -qF 'Posted-By: <' && bad "shared frame shows no Posted-By line" || ok "shared frame shows no Posted-By line"
for s in "$ISSUE_SKILL" "$PR_SKILL"; do
  dp="$(sed -n '/^## Dedicated agent/,/^## [A-Z]/p' "$s/SKILL.md")"
  grep -qE 'Posted-By|author_file|session ID' <<<"$dp" && bad "$(basename "$s") delegation names no Posted-By, author_file or session ID" \
    || ok "$(basename "$s") delegation names no Posted-By, author_file or session ID"
done
for f in "$ISSUE_SKILL/references/examples.md" "$PR_SKILL/references/examples.md"; do
  for t in '## Author' 'SESSION-ID' 'Posted-By' '原報告作者'; do
    grep -qF -- "$t" "$f" && bad "${f#"$ROOT"/} has no '$t'" || ok "${f#"$ROOT"/} has no '$t'"
  done
done
for f in "$ISSUE_SKILL/SKILL.md" "$PR_SKILL/SKILL.md"; do
  for t in '原報告作者' 'Posted-By:' 'XIRP-SESSION-ID: <' 'CLAUDE_CODE_SESSION_ID'; do
    grep -qF -- "$t" "$f" && bad "${f#"$ROOT"/} has no '$t'" || ok "${f#"$ROOT"/} has no '$t'"
  done
done
sed -n '/^### Approval events/,$p' "$PR_REPLY" | grep -qF "ending with the recorder's trailer" \
  && ok "approval events end with the recorder's trailer" || bad "approval events end with the recorder's trailer"
grep -qF '結尾是本輪記錄者的 trailer' "$APPROVAL" && ok "approval-records outer frame ends with the trailer" || bad "approval-records outer frame ends with the trailer"
echo "SPT-10 root instructions follow the current post format (codex-trailers-r02/F-05)"
for t in 'SESSION-ID' 'Posted-By' 'Checkpoint' '交件單作者欄位由 `handoff-author` 產生'; do
  deny "$ROOT/README.md" "$t" "README has no '$t'"
done
# The root README is an index since a6402c2; the formats live in the skill guides and AGENTS.md.
for t in '- OpenSpec change: <id>' '`- Refs #N`'; do
  want "$ROOT/docs/skills/repo-pr.md" "$t" "repo-pr guide states '$t'"
done
for t in '- OpenSpec change: <id>' '`- Refs #N`' '`handoff-author` 已不再提供'; do
  want "$ROOT/AGENTS.md" "$t" "AGENTS.md states '$t'"
done
echo "SPT-8 Checkpoint folded into progress comments (4.1)"
for s in "$ISSUE_SKILL" "$PR_SKILL"; do
  sed -n '/^description:/,/^[a-z]*:/p' "$s/SKILL.md" | grep -q 'Checkpoint' && bad "$(basename "$s") description names no Checkpoint" || ok "$(basename "$s") description names no Checkpoint"
done
echo "SPT-7 PR update classifies the description (3.5)"
upd="$(sed -n '/^## Operation: update/,$p' "$PR_UPDATE")"
for t in 'Earlier format' 'Current format' 'Plain' 'only ever replaces an existing trailing trailer, never adds one' \
         'byte-identical' 'Where a new References section goes' 'inside the markers' \
         'a `## Next actions` heading, an `## Author` heading, or the trailing trailer' 'at the end of the region' \
         'never replace the whole body' 'name one writer'; do
  grep -qF -- "$t" <<<"$upd" && ok "PR update states '$t'" || bad "PR update states '$t'"
done
echo "SPT-6 posts use the two association forms (3.4)"
for f in "$ISSUE_SKILL/references/examples.md" "$PR_SKILL/references/examples.md"; do
  for t in '## Handoff' '- branch:' '- work-item:' '- depends-on:' 'WI-'; do
    grep -qF -- "$t" "$f" && bad "${f#"$ROOT"/} has no '$t'" || ok "${f#"$ROOT"/} has no '$t'"
  done
  grep -qF -- '- OpenSpec change:' "$f" && ok "${f#"$ROOT"/} shows the Change line" || bad "${f#"$ROOT"/} shows the Change line"
done
grep -qF -- '- Refs #' "$PR_SKILL/references/examples.md" && ok "PR examples show '- Refs #'" || bad "PR examples show '- Refs #'"
echo "SPT-5 Issue association reads both forms (3.1)"
cstep="$(awk '/^## Operation: create/{f=1} f&&/^### Step 5/{exit} f' "$ISSUE_LIFE")"
for t in '- OpenSpec change: <change-id>' 'openspec-change: <change-id>' 'background' 'does not mean the same work' 'report both and ask'; do
  grep -qF -- "$t" <<<"$cstep" && ok "Issue association step states '$t'" || bad "Issue association step states '$t'"
done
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
# Validate links from the installed root instructions and shared workflow.
chain_bad=""
for f in AGENTS.md docs/agent-protocol.md docs/openspec-workflow.md; do
  [[ -f "$NT/$f" ]] || { chain_bad="$chain_bad $f(missing)"; continue; }
  while IFS= read -r l; do
    [[ -z "$l" || "$l" == http* || "$l" == \#* || "$l" == mailto:* ]] && continue
    l="${l%%#*}"
    [[ -e "$NT/$(dirname "$f")/$l" ]] || chain_bad="$chain_bad ${f}→$l"
  done < <(grep -oE '\]\([^)]+\)' "$NT/$f" | sed -E 's/^\]\(//; s/\)$//; s/ .*//')
  while IFS= read -r l; do
    [[ -e "$NT/$l" ]] || chain_bad="$chain_bad ${f}→$l"
  done < <(grep -oE '`(docs|work-items)/[^` ]+\.(md|svg)`' "$NT/$f" | tr -d '`')
  while IFS= read -r e; do
    [[ -d "$NT/.claude/skills/$e" || -f "$NT/.claude/agents/$e.md" ]] || chain_bad="$chain_bad ${f}→$e"
  done < <(grep -oE '`((github|repo)-(issue|pr)(-agent)?|change-(design|impl)-review)`' "$NT/$f" | tr -d '`' | sort -u)
done
[[ -z "$chain_bad" ]] && ok "installed instruction and workflow links resolve" || bad "installed instruction and workflow links resolve:$chain_bad"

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
F	tests/test_repo_handoff.sh
F	scripts/skills/retired-rename-manifest.txt
F	scripts/skills/gen-retired-rename-manifest.sh
L	scripts/skills/install.sh	^RETIRED_CASE_SKILLS=|RETIRED_RENAME|github-(issue|pr|handoff)
L	tests/test_acceptance_bank.sh	RETIRED_SKILLS=|github-(pr|issue)
L	tests/handoff/install.sh	github-(pr|issue)
L	AGENTS.md	^- 移除改名前的 `github-issue`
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
mkdir -p "$CX/scripts/handoff"
printf '## Upgrading from the earlier entry names\nUse `github-pr reply`.\n\n## Unrelated\nCall `github-issue close`.\n' > "$CX/scripts/handoff/README.md"
cx_out="$(old_name_scan "$CX")"
grep -qF 'scripts/handoff/README.md:5' <<<"$cx_out" && ! grep -qF 'scripts/handoff/README.md:2' <<<"$cx_out" \
  && ok "an allowlisted file is still reported outside its allowed section" || bad "an allowlisted file is still reported outside its allowed section"

# ── neutralize-repo-skills 2.1: shipped-version record and single-file retirement ──
echo "NRS-2.1 retired single files"
MANIFEST="$ROOT/scripts/skills/retired-rename-manifest.txt"
[[ -s "$MANIFEST" ]] && ok "retired-rename manifest exists" || bad "retired-rename manifest exists"
grep -qF 'gen-retired-rename-manifest.sh' "$MANIFEST" 2>/dev/null && ok "manifest header names its generation command" || bad "manifest header names its generation command"
if [[ "$(git -C "$ROOT" rev-parse --is-shallow-repository 2>/dev/null)" == true ]]; then
  echo "  skip manifest regeneration: shallow clone, history incomplete"
elif ! git -C "$ROOT" rev-parse -q --verify main >/dev/null; then
  echo "  skip manifest regeneration: no local main branch, history incomplete"
else
  diff <(bash "$ROOT/scripts/skills/gen-retired-rename-manifest.sh" main 2>/dev/null) "$MANIFEST" >/dev/null \
    && ok "manifest equals its regeneration from git history" || bad "manifest equals its regeneration from git history"
fi
# shipped_at <newest|oldest> <template source path> → content of that shipped version on stdout
shipped_at() {
  local c order=()
  [[ "$1" == oldest ]] && order=(--reverse)
  for c in $(git -C "$ROOT" log ${order[@]+"${order[@]}"} --format=%H main -- "$2"); do
    git -C "$ROOT" cat-file -e "$c:$2" 2>/dev/null && { git -C "$ROOT" show "$c:$2"; return; }
  done
  return 1
}
SRC_AGENT_PR=template/common/.claude/agents/github-pr-agent.md
SRC_AGENT_IS=template/common/.claude/agents/github-issue-agent.md
SRC_CODEX_PR=template/common/.codex/agents/github-pr-agent.toml
SRC_CODEX_IS=template/common/.codex/agents/github-issue-agent.toml
SRC_RULE=template/common/.claude/rules/github-handoff.md
SRC_GUIDE=template/common/docs/github-handoff.md
SRC_SVG=template/common/docs/diagrams/github-handoff.svg
put() { mkdir -p "$(dirname "$1")"; shipped_at "$2" "$3" > "$1"; }
retire_log_lines() { log_of "$1" | grep -E 'retired|left .*(github-|in place)' ; }

echo "retire-repo-handoff-guidance: historical copies"
TG="$(new_target)"
for p in "${GUIDANCE_PATHS[@]}"; do
  src="template/common/${p/#.agents\//.claude/}"
  version=oldest
  [[ "$p" != docs/repo-handoff/* ]] || version=newest
  put "$TG/$p" "$version" "$src" || bad "historical fixture exists for $p"
done
printf 'team note\n' > "$TG/docs/repo-handoff/team.md"
printf 'team note\n' > "$TMPROOT/team.md"
run_install "$TG" || bad "install over historical guidance succeeds"
for p in "${GUIDANCE_PATHS[@]}"; do
  [[ ! -e "$TG/$p" ]] && ok "upgrade removes shipped $p" || bad "upgrade removes shipped $p"
  log_of "$TG" | grep -qF "removed retired $p" || bad "upgrade reports removal of $p"
done
cmp -s "$TMPROOT/team.md" "$TG/docs/repo-handoff/team.md" || bad "sibling of retired guide is preserved"

echo "retire-repo-handoff-guidance: local copies and repeat install"
TG="$(new_target)"
put "$TG/.claude/rules/repo-handoff.md" newest template/common/.claude/rules/repo-handoff.md
mkdir -p "$TG/.agents/rules" "$TG/docs/diagrams" "$TMPROOT/guidance-outside/diagrams"
printf 'custom Antigravity repo rule\n' > "$TMPROOT/agents-repo-rule"
printf 'custom Antigravity GitHub rule\n' > "$TMPROOT/agents-github-rule"
printf 'custom Claude GitHub rule\n' > "$TMPROOT/claude-github-rule"
cp "$TMPROOT/agents-repo-rule" "$TG/.agents/rules/repo-handoff.md"
cp "$TMPROOT/agents-github-rule" "$TG/.agents/rules/github-handoff.md"
cp "$TMPROOT/claude-github-rule" "$TG/.claude/rules/github-handoff.md"
put "$TG/docs/repo-handoff.md" newest template/common/docs/repo-handoff.md
chmod +x "$TG/docs/repo-handoff.md"
put "$TMPROOT/guidance-outside/README.md" newest template/common/docs/repo-handoff/README.md
put "$TMPROOT/guidance-outside/diagrams/repo-handoff.svg" newest template/common/docs/repo-handoff/diagrams/repo-handoff.svg
put "$TMPROOT/old-guidance.svg" newest template/common/docs/diagrams/github-handoff.svg
ln -s "$TMPROOT/guidance-outside" "$TG/docs/repo-handoff"
ln -s "$TMPROOT/old-guidance.svg" "$TG/docs/diagrams/github-handoff.svg"

printf 'Read docs/agent-protocol.md and [old guide](docs/repo-handoff/).\n' > "$TMPROOT/AGENTS.md"
printf 'Read docs/agent-protocol.md and [old guide](docs/repo-handoff/README.md#intro).\n' > "$TMPROOT/AGENTS.override.md"
for root in AGENTS.md AGENTS.override.md; do
  cp "$TMPROOT/$root" "$TG/$root"
  run_install "$TG" || bad "install preserves local guidance"
  [[ ! -e "$TG/.claude/rules/repo-handoff.md" ]] || bad "shipped Claude rule beside custom Antigravity rule is removed"
  if cmp -s "$TMPROOT/agents-repo-rule" "$TG/.agents/rules/repo-handoff.md" \
    && cmp -s "$TMPROOT/agents-github-rule" "$TG/.agents/rules/github-handoff.md" \
    && cmp -s "$TMPROOT/claude-github-rule" "$TG/.claude/rules/github-handoff.md"; then
    ok "both providers keep their own rules on $root install"
  else
    bad "both providers keep their own rules on $root install"
  fi
  [[ -x "$TG/docs/repo-handoff.md" ]] \
    && shipped_at newest template/common/docs/repo-handoff.md | cmp -s - "$TG/docs/repo-handoff.md" \
    || bad "guide with changed executable bit is preserved"
  [[ -L "$TG/docs/repo-handoff" && -L "$TG/docs/diagrams/github-handoff.svg" ]] \
    && shipped_at newest template/common/docs/repo-handoff/README.md | cmp -s - "$TG/docs/repo-handoff/README.md" \
    && shipped_at newest template/common/docs/repo-handoff/diagrams/repo-handoff.svg | cmp -s - "$TG/docs/repo-handoff/diagrams/repo-handoff.svg" \
    && shipped_at newest template/common/docs/diagrams/github-handoff.svg | cmp -s - "$TG/docs/diagrams/github-handoff.svg" \
    || bad "symlinks and guidance reached through them are preserved"
  for p in .agents/rules/repo-handoff.md .claude/rules/github-handoff.md .agents/rules/github-handoff.md \
           docs/repo-handoff.md docs/diagrams/github-handoff.svg docs/repo-handoff/README.md docs/repo-handoff/diagrams/repo-handoff.svg; do
    log_of "$TG" | grep -F "left $p in place" | grep -qF 'guidance is retired' || bad "retained $p is reported as retired"
  done
  cmp -s "$TMPROOT/AGENTS.md" "$TG/AGENTS.md" && cmp -s "$TMPROOT/$root" "$TG/$root" \
    || bad "root instructions are preserved byte for byte"
  expected_ref=docs/repo-handoff/
  [[ "$root" != AGENTS.override.md ]] || expected_ref=docs/repo-handoff/README.md
  [[ "$(log_of "$TG" | grep -F 'still references retired handoff guidance:')" == "⚠️  $root still references retired handoff guidance: $expected_ref" ]] \
    && ok "only the stale reference from the active $root is reported" || bad "only the stale reference from the active $root is reported"
done
printf '%s\n' 'Read docs/agent-protocol.md and [backup](docs/repo-handoff/README.md.bak).' \
  'See [copy](docs/repo-handoff/README.md:copy) as well.' \
  'See [literal filename](docs/repo-handoff/README.md. "backup") too.' > "$TMPROOT/AGENTS.override.md"
cp "$TMPROOT/AGENTS.override.md" "$TG/AGENTS.override.md"
printf 'local backup\n' > "$TG/docs/repo-handoff/README.md.bak"
printf 'local copy\n' > "$TG/docs/repo-handoff/README.md:copy"
printf 'local backup with a trailing dot\n' > "$TG/docs/repo-handoff/README.md."
run_install "$TG" || bad "install with active override linking a backup succeeds"
log_of "$TG" | grep -qF 'still references retired handoff guidance:' \
  && bad "backup filename in active override does not trigger retirement warning" \
  || ok "backup filename in active override does not trigger retirement warning"
cmp -s "$TMPROOT/AGENTS.md" "$TG/AGENTS.md" && cmp -s "$TMPROOT/AGENTS.override.md" "$TG/AGENTS.override.md" \
  || bad "instructions with backup pointer are preserved byte for byte"

for root in AGENTS.md AGENTS.override.md; do
  TG="$(new_target)"
  if [[ "$root" == AGENTS.override.md ]]; then
    printf '%s\n' '[inactive](docs/github-handoff.md)' > "$TG/AGENTS.md"
  fi
  for sentence in 'Read docs/repo-handoff/README.md.' '請先看 @docs/repo-handoff/README.md。'; do
    printf '%s\n' "$sentence" > "$TG/$root"
    run_install "$TG" || bad "install succeeds for prose in $root"
    reference=docs/repo-handoff/README.md
    [[ "$sentence" != *@docs/* ]] || reference="@$reference"
    [[ "$(log_of "$TG" | grep -F 'still references retired handoff guidance:')" == "⚠️  $root still references retired handoff guidance: $reference" ]] \
      && ok "prose reference in $root is reported for $sentence" || bad "prose reference in $root is reported for $sentence"
    printf '%s\n' "$sentence" | cmp -s - "$TG/$root" || bad "$root prose is preserved byte for byte"
  done
done

TG="$(new_target)"
mkdir -p "$TG/.claude" "$TG/.agents/rules"
put "$TMPROOT/linked-claude-rules/repo-handoff.md" newest template/common/.claude/rules/repo-handoff.md
printf 'stale\n' > "$TMPROOT/linked-claude-rules/tdd-enforcement.md"
printf 'local\n' > "$TMPROOT/linked-claude-rules/team.md"
chmod 0644 "$TMPROOT/linked-claude-rules/team.md"
chmod 0700 "$TMPROOT/linked-claude-rules" "$TG/.agents/rules"
ln -s "$TMPROOT/linked-claude-rules" "$TG/.claude/rules"
for pass in first second; do
  run_install "$TG" || bad "$pass install succeeds with linked Claude rules"
  [[ -L "$TG/.claude/rules" && ! -e "$TG/.agents/rules/repo-handoff.md" ]] \
    && shipped_at newest template/common/.claude/rules/repo-handoff.md | cmp -s - "$TG/.claude/rules/repo-handoff.md" \
    && printf 'local\n' | cmp -s - "$TG/.claude/rules/team.md" \
    && ok "$pass install preserves symlink and original and custom rules" \
    || bad "$pass install preserves symlink and original and custom rules"
  log_of "$TG" | grep -F 'left .claude/rules/repo-handoff.md in place' | grep -qF '.claude/rules is a symlink' \
    || bad "$pass install reports Claude rules symlink ancestor"
  for provider in .claude .agents; do
    rule_mode="$(stat -L -c %a "$TG/$provider/rules" 2>/dev/null || stat -L -f %Lp "$TG/$provider/rules")"
    [[ "$rule_mode" == 700 ]] && ok "$pass install preserves mode 0700 for $provider/rules" \
      || bad "$pass install preserves mode 0700 for $provider/rules (got $rule_mode)"
    for rule in "$COMMON"/.claude/rules/*.md; do
      cmp -s "$rule" "$TG/$provider/rules/${rule##*/}" \
        && ok "$pass linked install delivers $provider/rules/${rule##*/}" \
        || bad "$pass linked install delivers $provider/rules/${rule##*/}"
    done
  done
done

for linked_provider in .claude .agents; do
  TG="$(new_target)"
  real_provider=.claude
  [[ "$linked_provider" != .claude ]] || real_provider=.agents
  mkdir -p "$TG/$real_provider/rules" "$TG/$linked_provider"
  for rule in github-handoff.md repo-handoff.md; do
    put "$TG/$real_provider/rules/$rule" newest "template/common/.claude/rules/$rule"
  done
  printf 'shared custom rule\n' > "$TG/$real_provider/rules/team.md"
  printf 'stale\n' > "$TG/$real_provider/rules/tdd-enforcement.md"
  ln -s "../$real_provider/rules" "$TG/$linked_provider/rules"
  for pass in first second; do
    run_install "$TG" || bad "$pass install succeeds when $linked_provider links to $real_provider rules"
    [[ "$(readlink "$TG/$linked_provider/rules")" == "../$real_provider/rules" ]] \
      || bad "$pass install preserves $linked_provider rules link"
    printf 'shared custom rule\n' | cmp -s - "$TG/$real_provider/rules/team.md" \
      || bad "$pass install preserves the shared custom rule"
    for rule in github-handoff.md repo-handoff.md; do
      shipped_at newest "template/common/.claude/rules/$rule" | cmp -s - "$TG/$real_provider/rules/$rule" \
        && ok "$pass install preserves $rule shared through $linked_provider" \
        || bad "$pass install preserves $rule shared through $linked_provider"
      for provider in .claude .agents; do
        log_of "$TG" | grep -F "left $provider/rules/$rule in place" | grep -qF "$linked_provider/rules is a symlink" \
          || bad "$pass install reports $provider/rules/$rule with the shared symlink"
      done
    done
    for rule in "$COMMON"/.claude/rules/*.md; do
      cmp -s "$rule" "$TG/.claude/rules/${rule##*/}" && cmp -s "$rule" "$TG/.agents/rules/${rule##*/}" \
        || bad "$pass install delivers ${rule##*/} through the shared directory"
    done
  done
done

for provider in .claude .agents; do
  TG="$(new_target)"
  restricted_rules="$TG/../read-only-rules"
  mkdir -p "$TG/$provider" "$restricted_rules"
  printf 'local\n' > "$restricted_rules/team.md"
  ln -s "$restricted_rules" "$TG/$provider/rules"
  chmod 0500 "$restricted_rules"
  if [[ -w "$restricted_rules" ]]; then
    run_install "$TG" || bad "install succeeds when permitted to update $provider/rules"
  elif run_install "$TG"; then
    bad "install fails when $provider/rules is not writable"
  elif log_of "$TG" | grep -qF "$provider/rules"; then
    ok "installer reports the blocked $provider/rules destination"
  else
    bad "installer reports the blocked $provider/rules destination"
  fi
  rule_mode="$(stat -c %a "$restricted_rules" 2>/dev/null || stat -f %Lp "$restricted_rules")"
  [[ "$rule_mode" == 500 && -L "$TG/$provider/rules" ]] && printf 'local\n' | cmp -s - "$restricted_rules/team.md" \
    && ok "install preserves mode 0500, symlink and custom rule for $provider/rules" \
    || bad "install preserves mode 0500, symlink and custom rule for $provider/rules"
  chmod u+w "$restricted_rules"
done

for linked_provider in .claude .agents; do
  TG="$(new_target)"
  real_provider=.claude
  [[ "$linked_provider" != .claude ]] || real_provider=.agents
  mkdir -p "$TG/$linked_provider/rules"
  for rule in github-handoff.md repo-handoff.md; do
    put "$TG/$real_provider/rules/$rule" newest "template/common/.claude/rules/$rule"
    ln -s "../../$real_provider/rules/$rule" "$TG/$linked_provider/rules/$rule"
  done
  for pass in first second; do
    run_install "$TG" || bad "$pass install succeeds with retired rules linked from $linked_provider"
    for rule in github-handoff.md repo-handoff.md; do
      alias_path="$linked_provider/rules/$rule"
      original="$real_provider/rules/$rule"
      [[ "$(readlink "$TG/$alias_path")" == "../../$original" ]] \
        && shipped_at newest "template/common/.claude/rules/$rule" | cmp -s - "$TG/$alias_path" \
        && ok "$pass install preserves $alias_path and its shipped target" \
        || bad "$pass install preserves $alias_path and its shipped target"
      for kept_path in "$alias_path" "$original"; do
        log_of "$TG" | grep -F "left $kept_path in place" | grep -qF "$alias_path is a symlink" \
          || bad "$pass install reports $kept_path with its protecting link"
      done
    done
  done
done

TG="$(new_target)"
put "$TG/docs/repo-handoff.md" newest template/common/docs/repo-handoff.md
put "$TG/docs/diagrams/repo-handoff.svg" newest template/common/docs/diagrams/repo-handoff.svg
put "$TG/docs/github-handoff.md" newest template/common/docs/github-handoff.md
printf 'local diagram\n' > "$TG/docs/diagrams/github-handoff.svg"
mkdir -p "$TG/docs/repo-handoff/diagrams"
ln -s ../repo-handoff.md "$TG/docs/repo-handoff/README.md"
ln -s ../../diagrams/repo-handoff.svg "$TG/docs/repo-handoff/diagrams/repo-handoff.svg"
for pass in first second; do
  run_install "$TG" || bad "$pass install succeeds with linked guidance"
  while read -r alias_path original; do
    [[ -L "$TG/$alias_path" ]] && [[ "$TG/$alias_path" -ef "$TG/$original" ]] \
      && shipped_at newest "template/common/$original" | cmp -s - "$TG/$alias_path" \
      && ok "$pass install preserves linked $alias_path and its target" \
      || bad "$pass install preserves linked $alias_path and its target"
    for kept_path in "$alias_path" "$original"; do
      log_of "$TG" | grep -F "left $kept_path in place" | grep -qF "$alias_path is a symlink" \
        || bad "$pass install reports $kept_path with its protecting link"
    done
  done <<'ALIASES'
docs/repo-handoff/README.md docs/repo-handoff.md
docs/repo-handoff/diagrams/repo-handoff.svg docs/diagrams/repo-handoff.svg
ALIASES
  [[ ! -e "$TG/docs/github-handoff.md" ]] && printf 'local diagram\n' | cmp -s - "$TG/docs/diagrams/github-handoff.svg" \
    || bad "$pass install retires the unrelated original and preserves a custom diagram"
done

for layout in plain linked; do
  TG="$(new_target)"
  mkdir -p "$TG/.claude/rules/team" "$TG/.agents"
  rules="$TG/.agents/rules"
  if [[ "$layout" == linked ]]; then
    rules="$TG/../linked-agents-rules"
    ln -s "$rules" "$TG/.agents/rules"
  fi
  mkdir -p "$rules/team"
  printf 'source rule\n' > "$TG/.claude/rules/team/source.md"
  printf 'private rule\n' > "$rules/team/private.md"
  chmod 0750 "$TG/.claude/rules"
  chmod 0700 "$rules"
  chmod 0500 "$rules/team"
  if [[ -w "$rules/team" ]]; then
    run_install "$TG" || bad "install succeeds when permitted to mirror the $layout subtree"
  elif run_install "$TG"; then
    bad "install fails when the $layout team subtree is not writable"
  else
    log_of "$TG" | grep -qF 'Antigravity rules could not be mirrored' \
      && log_of "$TG" | grep -qF '.agents/rules/team' && [[ ! -e "$rules/team/source.md" ]] \
      || bad "installer reports and leaves the blocked $layout team subtree unwritten"
  fi
  rule_mode="$(stat -c %a "$rules/team" 2>/dev/null || stat -f %Lp "$rules/team")"
  [[ "$rule_mode" == 500 ]] && printf 'private rule\n' | cmp -s - "$rules/team/private.md" \
    && ok "install preserves mode 0500 and content in the $layout team subtree" \
    || bad "install preserves mode 0500 and content in the $layout team subtree"

  chmod 0750 "$rules/team"
  for pass in first second; do
    run_install "$TG" || bad "$pass writable install succeeds with $layout nested rules"
    rule_mode="$(stat -c %a "$rules/team" 2>/dev/null || stat -f %Lp "$rules/team")"
    claude_mode="$(stat -c %a "$TG/.claude/rules" 2>/dev/null || stat -f %Lp "$TG/.claude/rules")"
    agents_mode="$(stat -c %a "$rules" 2>/dev/null || stat -f %Lp "$rules")"
    [[ "$rule_mode:$claude_mode:$agents_mode" == 750:750:700 ]] \
      && cmp -s "$TG/.claude/rules/team/source.md" "$rules/team/source.md" \
      && printf 'private rule\n' | cmp -s - "$rules/team/private.md" \
      && ok "$pass install syncs the $layout team subtree and preserves all modes" \
      || bad "$pass install syncs the $layout team subtree and preserves all modes"
  done
  if [[ "$layout" == linked && ! -L "$TG/.agents/rules" ]]; then
    bad "install preserves the Antigravity rules link"
  fi
done

for layout in source-root source-sibling top-overlap external corresponding; do
  TG="$(new_target)"
  mkdir -p "$TG/.claude/rules/team" "$TG/.claude/rules/another" "$TG/.agents"
  cp "$COMMON"/.claude/rules/*.md "$TG/.claude/rules/"
  printf 'custom team rule\n' > "$TG/.claude/rules/team/work-items.md"
  printf 'custom sibling rule\n' > "$TG/.claude/rules/another/work-items.md"
  cp -R "$TG/.claude/rules" "$TG/../source-before"

  link=.agents/rules/team
  case "$layout" in
    source-root) link_target=../../.claude/rules ;;
    source-sibling) link_target=../../.claude/rules/another ;;
    top-overlap) link=.agents/rules; link_target=../.claude/rules/another ;;
    external) link_target="$TG/../external-team"; mkdir "$link_target" ;;
    corresponding) link_target=../../.claude/rules/team ;;
  esac
  mkdir -p "$(dirname "$TG/$link")"
  ln -s "$link_target" "$TG/$link"
  resolved_rules="$(cd -P -- "$TG/$link" && printf '%q' "$PWD")"
  source_rules="$(cd -P -- "$TG/.claude/rules" && printf '%q' "$PWD")"
  for pass in first second; do
    case "$layout" in
      external|corresponding)
        run_install "$TG" && cmp -s "$TG/.claude/rules/team/work-items.md" "$TG/$link/work-items.md" \
          && cmp -s "$COMMON/.claude/rules/work-items.md" "$TG/.agents/rules/work-items.md" \
          && ok "$pass install mirrors writable $layout layout" \
          || bad "$pass install mirrors writable $layout layout"
        ;;
      *)
        if run_install "$TG"; then
          bad "$pass install rejects $layout mirror overlap"
        elif log_of "$TG" | grep -F "$link" | grep -qF "$resolved_rules and overlaps source rules tree $source_rules."; then
          ok "$pass install reports destination and source for $layout mirror overlap"
        else
          bad "$pass install reports destination and source for $layout mirror overlap"
        fi
        ;;
    esac
    [[ "$(readlink "$TG/$link")" == "$link_target" ]] && diff -r "$TG/../source-before" "$TG/.claude/rules" >/dev/null \
      && ok "$pass install preserves $layout symlink and complete source rules tree" \
      || bad "$pass install preserves $layout symlink and complete source rules tree"
  done
done

for layout in case-alias trailing-newline prefix-external; do
  TG="$(new_target)"
  src="$TG/.claude/rules"
  mkdir -p "$TG/.claude" "$TG/.agents/rules/team"
  if [[ "$layout" == case-alias ]]; then
    mkdir "$src"
    if [[ ! "$src" -ef "$TG/.claude/RULES" ]]; then
      echo "  skip case-alias fixture on a case-sensitive volume"
      continue
    fi
    link_target=../../../.claude/RULES/another
  else
    source_target="$TG/../external rules"
    if [[ "$layout" == trailing-newline ]]; then
      source_target+=$'\n'
      link_target="$source_target/another"
    else
      link_target="$source_target mirror"
      mkdir "$link_target"
    fi
    mkdir "$source_target"
    ln -s "$source_target" "$src"
  fi
  mkdir -p "$src/team/level2" "$src/another"
  cp "$COMMON"/.claude/rules/*.md "$src/"
  printf 'source team rule\n' > "$src/team/level2/sample.md"
  printf 'source sibling rule\n' > "$src/another/sample.md"
  cp -R "$src/" "$TG/../source-before"

  link=.agents/rules/team/level2
  ln -s "$link_target" "$TG/$link"
  resolved_rules="$(cd -P -- "$TG/$link" && printf '%q' "$PWD")"
  overlap_root="$(cd -P -- "$TG/$link" && cd -P .. && printf '%q' "$PWD")"
  for pass in first second; do
    if [[ "$layout" == prefix-external ]]; then
      run_install "$TG" && cmp -s "$src/team/level2/sample.md" "$TG/$link/sample.md" \
        && ok "$pass install mirrors independent path with the same prefix" \
        || bad "$pass install mirrors independent path with the same prefix"
    elif run_install "$TG"; then
      bad "$pass install rejects $layout mirror overlap"
    elif log_of "$TG" | grep -F "$link" | grep -qF "$resolved_rules and overlaps source rules tree $overlap_root."; then
      ok "$pass install reports destination and source for $layout mirror overlap"
    else
      bad "$pass install reports destination and source for $layout mirror overlap"
    fi
    [[ "$(readlink "$TG/$link")" == "$link_target" ]] && diff -r "$TG/../source-before" "$src/" >/dev/null \
      && ok "$pass install preserves $layout symlink and complete source rules tree" \
      || bad "$pass install preserves $layout symlink and complete source rules tree"
  done
done

TG="$(new_target)"
mkdir -p "$TG/.claude"
ln -s "$TMPROOT/missing-rules" "$TG/.claude/rules"
if run_install "$TG"; then
  bad "dangling Claude rules symlink prevents a successful install"
else
  [[ -L "$TG/.claude/rules" ]] && log_of "$TG" | grep -F 'Claude Code' | grep -qF 'Antigravity' \
    && log_of "$TG" | grep -qF 'work-items.md' \
    && ok "dangling symlink is preserved and unavailable rules are reported for both providers" \
    || bad "dangling symlink is preserved and unavailable rules are reported for both providers"
fi

echo "retire-repo-handoff-guidance: executable permissions and hash failures"
TG="$(new_target)"
for owner_mode in 0744 0654 0645; do
  guide=docs/repo-handoff/README.md
  put "$TG/$guide" newest "template/common/$guide"
  chmod "$owner_mode" "$TG/$guide"
  run_install "$TG" || bad "install succeeds with changed mode $owner_mode"
  actual_mode="$(stat -c %a "$TG/$guide" 2>/dev/null || stat -f %Lp "$TG/$guide" 2>/dev/null)"
  [[ "$actual_mode" == "${owner_mode#0}" ]] && shipped_at newest "template/common/$guide" | cmp -s - "$TG/$guide" \
    && ok "guide with mode $owner_mode is preserved" || bad "guide with mode $owner_mode is preserved"
  log_of "$TG" | grep -qF "left $guide in place" || bad "guide with mode $owner_mode is reported"
done
mkdir -p "$TMPROOT/retire-fake-bin"
cat > "$TMPROOT/retire-fake-bin/git" <<'EOF'
#!/usr/bin/env bash
if [[ " $* " == *" hash-object "* && "$PWD/${!#}" == */"$RETIRE_HASH_PATH" ]]; then
  case "$RETIRE_HASH_FAULT" in
    empty) ;;
    partial) printf 'abcd\n' ;;
    full) "$RETIRE_REAL_GIT" "$@" ;;
  esac
  exit 43
fi
exec "$RETIRE_REAL_GIT" "$@"
EOF
chmod +x "$TMPROOT/retire-fake-bin/git"
real_git="$(command -v git)"
for fault in empty partial full; do
  put "$TG/$guide" newest "template/common/$guide"
  chmod 0644 "$TG/$guide"
  PATH="$TMPROOT/retire-fake-bin:$PATH" RETIRE_HASH_PATH="$guide" RETIRE_HASH_FAULT="$fault" RETIRE_REAL_GIT="$real_git" run_install "$TG" \
    || bad "install succeeds after $fault hash failure"
  shipped_at newest "template/common/$guide" | cmp -s - "$TG/$guide" \
    && ok "guide is preserved after $fault hash failure" || bad "guide is preserved after $fault hash failure"
  log_of "$TG" | grep -F "left $guide in place" | grep -qF 'could not complete the shipped-version comparison' \
    || bad "$fault hash failure is reported as an incomplete comparison"
done
put "$TG/$guide" newest "template/common/$guide"
run_install "$TG" && [[ ! -e "$TG/$guide" ]] && ok "successful hash retires the guide" || bad "successful hash retires the guide"

echo "retire-repo-handoff-guidance: Git object format and invocation directory"
for format in sha1 sha256; do
  TG="$(new_target --object-format="$format")" || { bad "prepare $format target"; continue; }
  mkdir -p "$TG/.agents/rules"
  printf 'local rule\n' > "$TG/.agents/rules/repo-handoff.md"
  put "$TG/$guide" newest "template/common/$guide"
  (cd "$TG" && bash "$ROOT/scripts/skills/install.sh" > ../install.log 2>&1) \
    && [[ ! -e "$TG/$guide" ]] && printf 'local rule\n' | cmp -s - "$TG/.agents/rules/repo-handoff.md" \
    && ok "install from inside $format removes only the shipped guide" \
    || bad "install from inside $format removes only the shipped guide"
  put "$TG/$guide" newest "template/common/$guide"
  run_install "$TG" && [[ ! -e "$TG/$guide" ]] && printf 'local rule\n' | cmp -s - "$TG/.agents/rules/repo-handoff.md" \
    && ok "explicit --target reinstall also preserves the custom rule in $format" \
    || bad "explicit --target reinstall also preserves the custom rule in $format"
done

T21="$(new_target)"; run_install "$T21"
[[ -z "$(log_of "$T21" | grep -E 'removed retired .*github-|left .*github-.* in place')" ]] && ok "fresh install prints no removal or keep message" || bad "fresh install prints no removal or keep message"
# All retired single files, exactly as the newest version shipped them.
put "$T21/.claude/agents/github-pr-agent.md" newest "$SRC_AGENT_PR"
put "$T21/.claude/agents/github-issue-agent.md" newest "$SRC_AGENT_IS"
put "$T21/.codex/agents/github-pr-agent.toml" newest "$SRC_CODEX_PR"
put "$T21/.codex/agents/github-issue-agent.toml" oldest "$SRC_CODEX_IS"          # an earlier shipped version
put "$T21/.claude/rules/github-handoff.md" newest "$SRC_RULE"
put "$T21/.agents/rules/github-handoff.md" newest "$SRC_RULE"
put "$T21/docs/github-handoff.md" oldest "$SRC_GUIDE"
put "$T21/docs/diagrams/github-handoff.svg" newest "$SRC_SVG"
run_install "$T21"
for p in .claude/agents/github-pr-agent.md .claude/agents/github-issue-agent.md .codex/agents/github-pr-agent.toml \
         .codex/agents/github-issue-agent.toml .claude/rules/github-handoff.md .agents/rules/github-handoff.md \
         docs/github-handoff.md docs/diagrams/github-handoff.svg; do
  [[ ! -e "$T21/$p" ]] && ok "unmodified $p is removed" || bad "unmodified $p is removed"
  log_of "$T21" | grep -qF "removed retired $p" && ok "removal of $p is reported" || bad "removal of $p is reported"
done
log_of "$T21" | grep -F 'removed retired .codex/agents/github-issue-agent.toml' | grep -qF 'repo-issue-agent.toml' \
  && ok "a removal names the replacement" || bad "a removal names the replacement"
[[ -f "$T21/.claude/agents/repo-pr-agent.md" ]] && ok "the repo-* names are installed beside the removal" || bad "the repo-* names are installed beside the removal"
run_install "$T21"
log_of "$T21" | grep -qF 'removed retired' && bad "a second run removes nothing more" || ok "a second run removes nothing more"

T21K="$(new_target)"; run_install "$T21K"
{ shipped_at newest "$SRC_RULE"; printf 'local note\n'; } > "$T21K/.claude/rules/github-handoff.md"
put "$T21K/.claude/agents/github-pr-agent.md" newest "$SRC_AGENT_IS"           # another path's shipped content
put "$T21K/.codex/agents/github-pr-agent.toml" newest "$SRC_CODEX_PR"; chmod +x "$T21K/.codex/agents/github-pr-agent.toml"
shipped_at newest "$SRC_GUIDE" > "$TMPROOT/guide-outside.md"; ln -s "$TMPROOT/guide-outside.md" "$T21K/docs/github-handoff.md"
before_list="$(cd "$T21K" && find . -path ./.git -prune -o -print | LC_ALL=C sort)"
run_install "$T21K"; k_log1="$(retire_log_lines "$T21K")"
[[ -f "$T21K/.claude/rules/github-handoff.md" ]] && grep -qF 'local note' "$T21K/.claude/rules/github-handoff.md" \
  && ok "a rule with one changed line is kept" || bad "a rule with one changed line is kept"
log_of "$T21K" | grep -F 'left .claude/rules/github-handoff.md in place' | grep -qF 'guidance is retired' \
  && ok "the kept rule is reported as retired" || bad "the kept rule is reported as retired"
[[ -f "$T21K/.claude/agents/github-pr-agent.md" ]] && ok "an agent holding another path's shipped content is kept" || bad "an agent holding another path's shipped content is kept"
log_of "$T21K" | grep -qF 'left .claude/agents/github-pr-agent.md in place' && ok "that agent is reported" || bad "that agent is reported"
[[ -f "$T21K/.codex/agents/github-pr-agent.toml" ]] && ok "an agent whose only change is the executable bit is kept" || bad "an agent whose only change is the executable bit is kept"
log_of "$T21K" | grep -qF 'left .codex/agents/github-pr-agent.toml in place' && ok "the executable-bit agent is reported" || bad "the executable-bit agent is reported"
[[ -L "$T21K/docs/github-handoff.md" && -f "$TMPROOT/guide-outside.md" ]] && ok "a symlinked earlier guide and its target are kept" || bad "a symlinked earlier guide and its target are kept"
log_of "$T21K" | grep -F 'left docs/github-handoff.md in place' | grep -qF 'symlink' && ok "the symlinked guide is reported" || bad "the symlinked guide is reported"
after_list="$(cd "$T21K" && find . -path ./.git -prune -o -print | LC_ALL=C sort)"
[[ -z "$(comm -23 <(printf '%s\n' "$before_list") <(printf '%s\n' "$after_list"))" ]] && ok "nothing was deleted when every copy is kept" || bad "nothing was deleted when every copy is kept"
run_install "$T21K"
[[ "$(retire_log_lines "$T21K")" == "$k_log1" ]] && ok "a second run repeats the same keep messages" || bad "a second run repeats the same keep messages"

# ── neutralize-repo-skills 2.2: earlier skill directories are judged as a whole ──
echo "NRS-2.2 retired skill directories"
# Versions of a skill, newest first, as recorded from git history.
skill_versions() { git -C "$ROOT" log --format=%H main -- "template/common/skills/$1/" | while read -r c; do
  [[ -n "$(git -C "$ROOT" ls-tree "$c" -- "template/common/skills/$1/")" ]] && echo "${c:0:12}"; done; }
# mk_skill <skill> <version> <dest dir>: write that shipped snapshot with its recorded modes.
mk_skill() {
  local rel mode blob
  mkdir -p "$3"
  awk -v s="$1" -v v="$2" '$1 == "S" && $2 == s && $3 == v { print $4, $5, $6 }' "$MANIFEST" | while read -r rel mode blob; do
    mkdir -p "$3/$(dirname "$rel")"; git -C "$ROOT" cat-file blob "$blob" > "$3/$rel"
    if [[ "$mode" == 100755 ]]; then chmod +x "$3/$rel"; else chmod -x "$3/$rel"; fi
  done
}
blob_of() { awk -v s="$1" -v v="$2" -v r="$3" '$1 == "S" && $2 == s && $3 == v && $4 == r { print $6 }' "$MANIFEST"; }
PR_NEW="$(skill_versions github-pr | head -1)"; PR_OLD="$(skill_versions github-pr | tail -1)"
IS_NEW="$(skill_versions github-issue | head -1)"
[[ -n "$PR_NEW" && -n "$PR_OLD" && "$PR_NEW" != "$PR_OLD" && -n "$IS_NEW" ]] && ok "shipped skill versions found in history" || bad "shipped skill versions found in history"
X_BANK="$(awk '$1 == "X" && $2 == "github-pr" && $3 == "references/acceptance-cases.md" { print $5; exit }' "$MANIFEST")"
# A SKILL.md / examples pair that no shipped version had.
MIX="$(awk '$1=="S" && $2=="github-pr" && ($4=="SKILL.md"||$4=="references/examples.md"){ k[$3" "$4]=$6; v[$3]=1 }
  END { for (a in v) for (b in v) { s=k[a" SKILL.md"]; e=k[b" references/examples.md"]; if (s==""||e=="") continue
        f=0; for (c in v) if (k[c" SKILL.md"]==s && k[c" references/examples.md"]==e) f=1; if (!f) { print a, b; exit } } }' "$MANIFEST")"
skill_msg() { log_of "$1" | grep -F "left $2 in place"; }
kept_ok() {  # $1 target, $2 rel, $3 label
  [[ -d "$1/$2" ]] && ok "$3: kept" || bad "$3: kept"
  skill_msg "$1" "$2" | grep -qF "$(basename "${2/github-/repo-}") replaces it" && skill_msg "$1" "$2" | grep -qF 'can still be triggered' \
    && ok "$3: reported with the new name and that it can still be triggered" || bad "$3: reported with the new name and that it can still be triggered"
}
removed_ok() {
  [[ ! -e "$1/$2" ]] && ok "$3: removed" || bad "$3: removed"
  log_of "$1" | grep -qF "removed retired $2" && ok "$3: removal reported" || bad "$3: removal reported"
}
TF="$(new_target)"
legacy_skill=.claude/skills/github-pr
mk_skill github-pr "$PR_NEW" "$TF/$legacy_skill"
cp -R "$TF/$legacy_skill" "$TMPROOT/shipped-pr"
PATH="$TMPROOT/retire-fake-bin:$PATH" RETIRE_HASH_PATH="$legacy_skill/SKILL.md" RETIRE_HASH_FAULT=full RETIRE_REAL_GIT="$real_git" \
  run_install "$TF" && diff -r "$TMPROOT/shipped-pr" "$TF/$legacy_skill" >/dev/null \
  && ok "whole skill is preserved after one valid-looking hash fails" \
  || bad "whole skill is preserved after one valid-looking hash fails"
log_of "$TF" | grep -F "left $legacy_skill in place" | grep -qF 'could not complete the shipped-version comparison' \
  || bad "incomplete whole-skill comparison is reported"

# Removable cases, one target: newest, earlier version, newest plus a dropped file in each place.
R="$(new_target)"; run_install "$R"
mk_skill github-pr "$PR_NEW" "$R/.claude/skills/github-pr"
mk_skill github-pr "$PR_OLD" "$R/.agents/skills/github-pr"
mk_skill github-issue "$IS_NEW" "$R/.claude/skills/github-issue"
mk_skill github-issue "$IS_NEW" "$R/.agents/skills/github-issue"
X_IS="$(awk '$1 == "X" && $2 == "github-issue" { print $5; exit }' "$MANIFEST")"
git -C "$ROOT" cat-file blob "$X_IS" > "$R/.agents/skills/github-issue/references/acceptance-cases.md"
before_r="$(cd "$R" && find . -path ./.git -prune -o -print | LC_ALL=C sort)"
run_install "$R"
removed_ok "$R" .claude/skills/github-pr "newest shipped github-pr"
removed_ok "$R" .agents/skills/github-pr "earlier shipped github-pr"
removed_ok "$R" .claude/skills/github-issue "newest shipped github-issue"
removed_ok "$R" .agents/skills/github-issue "newest github-issue plus its unmodified earlier acceptance bank"
after_r="$(cd "$R" && find . -path ./.git -prune -o -print | LC_ALL=C sort)"
gone="$(comm -23 <(printf '%s\n' "$before_r") <(printf '%s\n' "$after_r") | grep -vE '^\./\.(claude|agents)/skills/github-(issue|pr)(/|$)')"
[[ -z "$gone" ]] && ok "nothing outside the retired skill directories was deleted" || bad "nothing outside the retired skill directories was deleted: $(echo $gone)"
run_install "$R"
log_of "$R" | grep -qF 'removed retired' && bad "a second run removes nothing more" || ok "a second run removes nothing more"

# Kept cases, one directory each.
keep_case() {  # $1 label, then a function that prepares $D from the newest version
  local T D; T="$(new_target)"; run_install "$T"; D="$T/.claude/skills/github-pr"
  mk_skill github-pr "$PR_NEW" "$D"; "$2" "$D" "$T"
  local before; before="$(cd "$T" && find . -path ./.git -prune -o -print | LC_ALL=C sort)"
  run_install "$T"; local m1; m1="$(skill_msg "$T" .claude/skills/github-pr)"
  kept_ok "$T" .claude/skills/github-pr "$1"
  [[ -z "$(comm -23 <(printf '%s\n' "$before") <(printf '%s\n' "$(cd "$T" && find . -path ./.git -prune -o -print | LC_ALL=C sort)"))" ]] \
    && ok "$1: nothing deleted" || bad "$1: nothing deleted"
  run_install "$T"; [[ "$(skill_msg "$T" .claude/skills/github-pr)" == "$m1" ]] && ok "$1: second run repeats the message" || bad "$1: second run repeats the message"
  LAST_T="$T"
}
c_edit()    { printf 'local\n' >> "$1/SKILL.md"; }
c_notes()   { printf 'notes\n' > "$1/notes.md"; }
c_copy()    { cp "$1/references/examples.md" "$1/references/examples-copy.md"; }
c_mix()     { local a="${MIX%% *}" b="${MIX##* }"; git -C "$ROOT" cat-file blob "$(blob_of github-pr "$a" SKILL.md)" > "$1/SKILL.md"
              git -C "$ROOT" cat-file blob "$(blob_of github-pr "$b" references/examples.md)" > "$1/references/examples.md"; }
c_link()    { ln -s "$TMPROOT/outside.txt" "$1/link.md"; }
c_xbit()    { chmod +x "$1/references/examples.md"; }
c_emptydir(){ mkdir -p "$1/scratch"; }
c_bankx()   { git -C "$ROOT" cat-file blob "$X_BANK" > "$1/references/acceptance-cases.md"; chmod +x "$1/references/acceptance-cases.md"; }
c_banksib() { git -C "$ROOT" cat-file blob "$X_BANK" > "$1/references/acceptance-cases.md"; printf 'local\n' >> "$1/references/examples.md"; }
printf 'outside\n' > "$TMPROOT/outside.txt"
[[ -n "$MIX" ]] && ok "a SKILL.md/examples pair no version shipped exists ($MIX)" || bad "a SKILL.md/examples pair no version shipped exists"
keep_case "SKILL.md with one changed line" c_edit
keep_case "an added notes.md" c_notes
keep_case "an added file copying another shipped file" c_copy
keep_case "SKILL.md and examples from different versions" c_mix
keep_case "a symlink inside the directory" c_link
[[ -f "$TMPROOT/outside.txt" ]] && ok "the symlink target is untouched" || bad "the symlink target is untouched"
keep_case "a file whose executable bit changed" c_xbit
keep_case "an empty subdirectory that never shipped" c_emptydir
keep_case "an earlier acceptance bank whose executable bit changed" c_bankx
b="$LAST_T/.claude/skills/github-pr/references/acceptance-cases.md"
[[ -x "$b" && "$(git hash-object --no-filters "$b")" == "$X_BANK" ]] && ok "that bank keeps its content and permission" || bad "that bank keeps its content and permission"
keep_case "an unmodified acceptance bank beside a modified file" c_banksib
[[ -f "$LAST_T/.claude/skills/github-pr/references/acceptance-cases.md" ]] && ok "that bank is still there" || bad "that bank is still there"
# The directory itself, or a directory above it, is a symlink.
T="$(new_target)"; run_install "$T"; mk_skill github-pr "$PR_NEW" "$TMPROOT/pr-linked"
ln -s "$TMPROOT/pr-linked" "$T/.claude/skills/github-pr"
run_install "$T"
[[ -L "$T/.claude/skills/github-pr" && -f "$TMPROOT/pr-linked/SKILL.md" ]] && ok "a symlinked skill directory and its target are kept" || bad "a symlinked skill directory and its target are kept"
skill_msg "$T" .claude/skills/github-pr | grep -qF 'symlink' && ok "the symlinked skill directory is reported" || bad "the symlinked skill directory is reported"
T="$(new_target)"; run_install "$T"; mkdir -p "$TMPROOT/skills-root"; mk_skill github-pr "$PR_NEW" "$TMPROOT/skills-root/github-pr"
rm -rf "$T/.agents/skills"; ln -s "$TMPROOT/skills-root" "$T/.agents/skills"
run_install "$T"
[[ -f "$TMPROOT/skills-root/github-pr/SKILL.md" ]] && ok "a skill under a symlinked skills root is kept" || bad "a skill under a symlinked skills root is kept"
skill_msg "$T" .agents/skills/github-pr | grep -qF '.agents/skills is a symlink' && ok "the symlinked skills root is reported" || bad "the symlinked skills root is reported"
# Each skill is judged on its own.
T="$(new_target)"; run_install "$T"
mk_skill github-issue "$IS_NEW" "$T/.claude/skills/github-issue"
mk_skill github-pr "$PR_NEW" "$T/.claude/skills/github-pr"; printf 'local\n' >> "$T/.claude/skills/github-pr/SKILL.md"
run_install "$T"
[[ ! -e "$T/.claude/skills/github-issue" && -d "$T/.claude/skills/github-pr" ]] && ok "github-issue is removed while a modified github-pr is kept" || bad "github-issue is removed while a modified github-pr is kept"


# ── neutralize-repo-skills 4.1: repo-issue names actions; the tool references hold the commands ──
echo "NRS-4.1 repo-issue actions and tool references"
cmd_lines() { grep -nE '^[[:space:]]*gh ' "$1" 2>/dev/null; }
[[ -z "$(cmd_lines "$ISSUE_SKILL/SKILL.md")" ]] && ok "repo-issue SKILL.md has no line starting with a gh command" \
  || bad "repo-issue SKILL.md has no line starting with a gh command: $(cmd_lines "$ISSUE_SKILL/SKILL.md" | cut -d: -f1 | tr '\n' ' ')"
ib="$(body_actions "$ISSUE_SKILL/SKILL.md")"; ig="$(ref_actions "$ISSUE_GH")"; im="$(ref_actions "$ISSUE_MCP")"
[[ -n "$ib" && "$ib" == "$ig" && "$ib" == "$im" ]] && ok "repo-issue body, tool-gh.md and tool-github-mcp.md name the same actions" \
  || bad "repo-issue body, tool-gh.md and tool-github-mcp.md name the same actions (body: $(echo $ib); gh: $(echo $ig); mcp: $(echo $im))"
for a in tool.check issue.search issue.read issue.create issue.comment comment.read issue.close; do
  grep -qx "$a" <<<"$ib" && ok "repo-issue uses $a" || bad "repo-issue uses $a"
done
bad_cmd="$(grep -E '^[[:space:]]*gh ' "$ISSUE_GH" 2>/dev/null | grep -vE -- '-R <host>/<owner>/<repo>|--hostname <host>')"
[[ -n "$(grep -E '^[[:space:]]*gh ' "$ISSUE_GH" 2>/dev/null)" && -z "$bad_cmd" ]] && ok "every repo-issue gh command names the full target" || bad "every repo-issue gh command names the full target: $bad_cmd"
miss=""; for a in $im; do sec="$(ref_action "$ISSUE_MCP" "$a")"; grep -qi 'owner' <<<"$sec" && grep -qiE 'repo(sitory)?' <<<"$sec" || miss="$miss $a"; done
[[ -n "$im" && -z "$miss" ]] && ok "every repo-issue MCP action names owner and repository" || bad "every repo-issue MCP action names owner and repository:$miss"
want "$ISSUE_MCP" 'Tool names differ between servers' "repo-issue MCP reference says tool names differ between servers"
want "$ISSUE_MCP" 'missing operation' "repo-issue MCP reference treats a missing capability as a missing operation"
want "$ISSUE_SKILL/SKILL.md" 'references/tool-github-mcp.md' "repo-issue body points MCP use at its reference"
deny "$ISSUE_SKILL/SKILL.md" 'use its equivalent tools' "repo-issue body no longer asks to translate commands for an MCP"
IT="$(new_target)"; run_install "$IT"
[[ -s "$IT/.claude/skills/repo-issue/references/tool-gh.md" && -s "$IT/.claude/skills/repo-issue/references/tool-github-mcp.md" ]] \
  && ok "both repo-issue tool references are installed" || bad "both repo-issue tool references are installed"


# ── neutralize-repo-skills 4.2: repo-pr names actions; the tool references hold the commands ──
echo "NRS-4.2 repo-pr actions and tool references"
[[ -z "$(cmd_lines "$PR_SKILL/SKILL.md")" ]] && ok "repo-pr SKILL.md has no line starting with a gh command" \
  || bad "repo-pr SKILL.md has no line starting with a gh command: $(cmd_lines "$PR_SKILL/SKILL.md" | cut -d: -f1 | tr '\n' ' ')"
pb="$(body_actions "$PR_SKILL/SKILL.md" "$PR_CREATE" "$PR_UPDATE" "$PR_REPLY" "$PR_CLOSE" "$PR_ELIG")"; pg="$(ref_actions "$PR_GH")"; pm="$(ref_actions "$PR_MCP")"
[[ -n "$pb" && "$pb" == "$pg" && "$pb" == "$pm" ]] && ok "repo-pr body, tool-gh.md and tool-github-mcp.md name the same actions" \
  || bad "repo-pr body, tool-gh.md and tool-github-mcp.md name the same actions (body: $(echo $pb); gh: $(echo $pg); mcp: $(echo $pm))"
for a in tool.check pr.find pr.read compare.read pr.create pr.edit-body pr.comment comment.read pr.close; do
  grep -qx "$a" <<<"$pb" && ok "repo-pr uses $a" || bad "repo-pr uses $a"
done
bad_cmd="$(grep -E '^[[:space:]]*gh ' "$PR_GH" 2>/dev/null | grep -vE -- '-R <host>/<owner>/<repo>|--hostname <host>')"
[[ -n "$(grep -E '^[[:space:]]*gh ' "$PR_GH" 2>/dev/null)" && -z "$bad_cmd" ]] && ok "every repo-pr gh command names the full target" || bad "every repo-pr gh command names the full target: $bad_cmd"
miss=""; for a in $pm; do sec="$(ref_action "$PR_MCP" "$a")"; grep -qi 'owner' <<<"$sec" && grep -qiE 'repo(sitory)?' <<<"$sec" || miss="$miss $a"; done
[[ -n "$pm" && -z "$miss" ]] && ok "every repo-pr MCP action names owner and repository" || bad "every repo-pr MCP action names owner and repository:$miss"
want "$PR_MCP" 'Tool names differ between servers' "repo-pr MCP reference says tool names differ between servers"
ref_action "$PR_MCP" pr.create | grep -qF '<head-owner>:<head-branch>' && ok "MCP pr.create names the head owner" || bad "MCP pr.create names the head owner"
ref_action "$PR_MCP" compare.read | grep -qF '<head-owner>' && ok "MCP compare.read names the head owner" || bad "MCP compare.read names the head owner"
ref_action "$PR_GH" compare.read | grep -qF '<head-owner>:<head-branch>' && ok "gh compare.read names the head owner" || bad "gh compare.read names the head owner"
want "$PR_SKILL/SKILL.md" 'references/tool-github-mcp.md' "repo-pr body points MCP use at its reference"
deny "$PR_SKILL/SKILL.md" 'use its equivalent tools' "repo-pr body no longer asks to translate commands for an MCP"
create_body="$(sed -n '/^## Operation: create/,$p' "$PR_CREATE")"
grep -qF 'git push <remote> HEAD:refs/heads/<head-branch>' <<<"$create_body" && grep -qF 'git commit --cleanup=verbatim' <<<"$create_body" \
  && ok "commit and push stay in the repo-pr body" || bad "commit and push stay in the repo-pr body"
[[ -s "$IT/.claude/skills/repo-pr/references/tool-gh.md" && -s "$IT/.claude/skills/repo-pr/references/tool-github-mcp.md" ]] \
  && ok "both repo-pr tool references are installed" || bad "both repo-pr tool references are installed"

# ── neutralize-repo-skills 4.3: GitLab holds a place and gives no command ────
echo "NRS-4.3 GitLab placeholder"
for s in "$ISSUE_SKILL" "$PR_SKILL"; do
  f="$s/references/tool-gitlab.md"; n="$(basename "$s")"
  [[ -s "$f" ]] && grep -qF 'not supported yet' "$f" && ok "$n tool-gitlab.md says GitLab is not supported yet" || bad "$n tool-gitlab.md says GitLab is not supported yet"
  grep -qE '^```|^[[:space:]]*(glab|gh|curl|git) ' "$f" 2>/dev/null && bad "$n tool-gitlab.md has no command or code block" || ok "$n tool-gitlab.md has no command or code block"
done

# ── neutralize-repo-skills 5.1: repo-issue takes its target from the resolver and a fixed tool order ──
echo "NRS-5.1 repo-issue target and tool"
tt_of() { awk '/<!-- target-and-tool:start/{f=1} f; /<!-- target-and-tool:end/{f=0}' "$1" 2>/dev/null; }
outside_tt() { awk '/<!-- target-and-tool:start/{f=1} !f; /<!-- target-and-tool:end/{f=0}' "$1" 2>/dev/null; }
tt_checks() {  # $1 skill dir
  local n tt; n="$(basename "$1")"; tt="$(tt_of "$1/SKILL.md")"
  [[ -n "$tt" ]] && ok "$n has a target-and-tool block" || bad "$n has a target-and-tool block"
  for t in 'scripts/resolve-repo' 'named in this task' 'do not switch to another tool on your own' \
           '`gh` for GitHub' 'Then a GitHub MCP' \
           'not installed, not signed in to the target host' 'lacks an operation' 'explicitly denies' \
           'never try it through another tool' 'Write result unknown' 'Permission information incomplete' \
           '`status=ambiguous`' '`status=none`' '`host_confirmed=no`' 'gh repo set-default' \
           'full host, owner, and repository' "tool's own default repository never replaces it" \
           'GitLab is not supported yet' 'compose no GitLab command' \
           'explicit instruction names the platform' 'confirms in its own context that it serves that host' 'ask which platform'; do
    grep -qF -- "$t" <<<"$tt" && ok "$n block states '$t'" || bad "$n block states '$t'"
  done
  outside_tt "$1/SKILL.md" | grep -qF 'Pick `gh` or a configured GitHub MCP' && bad "$n has no old 'pick gh or MCP' rule outside the block" || ok "$n has no old 'pick gh or MCP' rule outside the block"
  grep -qiF 'explicit repository' "$1/SKILL.md" && bad "$n no longer requires an explicit repository" || ok "$n no longer requires an explicit repository"
  for st in 'Step 2' 'Step 3'; do
    awk -v h="### $st " 'index($0, h) == 1 { f = 1; next } f && /^#{2,3} / { exit } f' "$1/SKILL.md" | grep -qF '"Target and tool"' \
      && ok "$n $st refers to the target-and-tool block" || bad "$n $st refers to the target-and-tool block"
  done
}
tt_checks "$ISSUE_SKILL"
grep -qF 'Issue named by full URL' "$ISSUE_SKILL/SKILL.md" && ok "an Issue URL fixes the target" || bad "an Issue URL fixes the target"
grep -qF 'bare number is read against the resolved repository' "$ISSUE_SKILL/SKILL.md" && ok "a bare Issue number uses the resolved repository" || bad "a bare Issue number uses the resolved repository"

# ── neutralize-repo-skills 5.2: repo-pr uses the same block; the resolved target is the base ──
echo "NRS-5.2 repo-pr target and tool"
tt_checks "$PR_SKILL"
[[ -n "$(tt_of "$ISSUE_SKILL/SKILL.md")" && "$(tt_of "$ISSUE_SKILL/SKILL.md")" == "$(tt_of "$PR_SKILL/SKILL.md")" ]] \
  && ok "the two target-and-tool blocks are byte-identical and non-empty" || bad "the two target-and-tool blocks are byte-identical and non-empty"
grep -qF 'The resolved target is the base repository' "$PR_SKILL/SKILL.md" && ok "the resolved target is the PR base" || bad "the resolved target is the PR base"
grep -qF 'head repository is where the head branch is published' "$PR_SKILL/SKILL.md" && ok "the head repository comes from where the head is published" || bad "the head repository comes from where the head is published"

# ── neutralize-repo-skills 6.1: write confirmation has two levels everywhere ──
echo "NRS-6.1 confirmation levels in policy and skills"
for sk in "$ISSUE_SKILL" "$PR_SKILL"; do
  n="$(basename "$sk")"
  for t in 'at the level its kind of write requires' '**Read back**' '**Returned result**' \
           'an Issue progress comment, a PR Changes reply, or a PR progress reply' 'cannot be classified' 'fits both levels'; do
    grep -qF -- "$t" "$sk/SKILL.md" && ok "$n write checks state '$t'" || bad "$n write checks state '$t'"
  done
done

# ── neutralize-repo-skills 6.2: Issue progress comments are confirmed from the returned URL ──
echo "NRS-6.2 repo-issue progress comments"
upd="$(sed -n '/^## Operation: update/,/^## Operation: close/p' "$ISSUE_LIFE")"; crt="$(sed -n '/^## Operation: create/,/^## Operation: update/p' "$ISSUE_LIFE")"; cls="$(issue_close_part)"
grep -qF '`comment.read`' <<<"$upd" && bad "update reads its progress comment back no more" || ok "update reads its progress comment back no more"
grep -qF 'returned URL names the target host, owner, repository, and Issue' <<<"$upd" && ok "update confirms the returned URL" || bad "update confirms the returned URL"
for t in 'returns no URL' 'names another Issue' 'times out'; do
  grep -qF -- "$t" <<<"$upd" && ok "update treats '$t' as uncertain" || bad "update treats '$t' as uncertain"
done
grep -qF '`issue.read`' <<<"$crt" && ok "create still reads the Issue back" || bad "create still reads the Issue back"
grep -qF '`comment.read`' <<<"$cls" && grep -qF 'stateReason' <<<"$cls" && ok "close still reads back its Closure and final state" || bad "close still reads back its Closure and final state"
for f in "$COMMON/.claude/agents/repo-issue-agent.md" "$COMMON/.codex/agents/repo-issue-agent.toml"; do
  grep -qF 'progress comment is confirmed by its returned URL (`returned-url`)' "$f" && ok "$(basename "$f") reports returned-url for progress comments" || bad "$(basename "$f") reports returned-url for progress comments"
done
# One assertion over the three installed places that state the rule.
c62="$(new_target)"; run_install "$c62"; incons=""
grep -qF 'returned URL names the target' "$c62/.claude/skills/repo-issue/references/issue-lifecycle.md" && grep -qF 'returned-url' "$c62/.claude/skills/repo-issue/SKILL.md" || incons="$incons skill"
grep -qF 'progress comment is confirmed by its returned URL (`returned-url`)' "$c62/.claude/agents/repo-issue-agent.md" || incons="$incons agent"
{ grep -qF 'at the level the skill defines' "$c62/docs/agent-protocol.md" && ! grep -qF 'read the result back afterward' "$c62/docs/agent-protocol.md"; } || incons="$incons protocol"
[[ -z "$incons" ]] && ok "installed skill, agent and protocol agree on progress comments" || bad "installed skill, agent and protocol agree on progress comments (differs:$incons)"

# ── neutralize-repo-skills 6.3: PR Changes and progress replies are confirmed from the returned URL ──
echo "NRS-6.3 repo-pr reply confirmation levels"
rp="$(reply_part)"
for t in '| Review reply | Read back |' '| Closure | Read back |' '| Approval record | Read back |' \
         '| Changes reply (fix report) | Returned result |' '| Progress reply | Returned result |' \
         'the stricter level applies' 'cannot be classified' 'returned URL names the target host, owner, repository, and pull request'; do
  grep -qF -- "$t" <<<"$rp" && ok "reply states '$t'" || bad "reply states '$t'"
done
for t in 'returns no URL' 'names another pull request' 'times out'; do
  grep -qF -- "$t" <<<"$rp" && ok "reply treats '$t' as uncertain" || bad "reply treats '$t' as uncertain"
done
grep -qiE 'read (it )?back|回讀' "$APPROVAL" && ok "approval records are still read back" || bad "approval records are still read back"
for f in "$COMMON/.claude/agents/repo-pr-agent.md" "$COMMON/.codex/agents/repo-pr-agent.toml"; do
  grep -qF 'Changes or progress reply is confirmed by its returned URL (`returned-url`)' "$f" && grep -qF 'Review, Closure, and approval replies' "$f" \
    && ok "$(basename "$f") states both confirmation levels" || bad "$(basename "$f") states both confirmation levels"
done
c63="$(new_target)"; run_install "$c63"; incons=""
grep -qF '| Changes reply (fix report) | Returned result |' "$c63/.claude/skills/repo-pr/references/reply.md" && grep -qF 'returned-url' "$c63/.claude/skills/repo-pr/SKILL.md" || incons="$incons skill"
grep -qF 'Changes or progress reply is confirmed by its returned URL (`returned-url`)' "$c63/.claude/agents/repo-pr-agent.md" || incons="$incons agent"
{ grep -qF 'at the level the skill defines' "$c63/docs/agent-protocol.md" && ! grep -qF 'read the result back afterward' "$c63/docs/agent-protocol.md"; } || incons="$incons protocol"
[[ -z "$incons" ]] && ok "installed skill, agent and protocol agree on fix reports" || bad "installed skill, agent and protocol agree on fix reports (differs:$incons)"

# ── neutralize-repo-skills 7.2: upgrade notes ─────────────────────────────────
echo "NRS-7.2 upgrade notes"
up_rt="$(awk '$0 == "## Upgrading from the earlier entry names" { f = 1; next } f && /^## / { exit } f' "$ROOT/scripts/handoff/README.md")"
for t in 'scripts/handoff/install.sh' 'scripts/skills/install.sh' 'roles.yaml' 'repo-pr'; do
  grep -qF -- "$t" <<<"$up_rt" && ok "runtime README upgrade notes state '$t'" || bad "runtime README upgrade notes state '$t'"
done

# codex-neutralize-r01/F-03: Step 2 never re-asks about a target a URL or an explicit name fixed.
echo "NRS-F03 Step 2 agrees with the target-and-tool block"
step2_of() { awk 'index($0, "### Step 2 ") == 1 { f = 1; next } f && /^#{2,3} / { exit } f' "$1"; }
is2="$(step2_of "$ISSUE_SKILL/SKILL.md")"; ps2="$(step2_of "$PR_SKILL/SKILL.md")"
grep -qF 'disagree, stop and ask' <<<"$is2" && bad "repo-issue Step 2 does not stop on every disagreement" || ok "repo-issue Step 2 does not stop on every disagreement"
grep -qF 'disagree, stop and ask' <<<"$ps2" && bad "repo-pr Step 2 does not stop on every disagreement" || ok "repo-pr Step 2 does not stop on every disagreement"
grep -qF 'fixes the target: every call uses it even when it differs from the checkout' <<<"$is2" && ok "repo-issue Step 2 follows a URL or named repository" || bad "repo-issue Step 2 follows a URL or named repository"
grep -qF 'fixes the base: every call uses it even when it differs from the checkout' <<<"$ps2" && ok "repo-pr Step 2 follows a URL or named repository" || bad "repo-pr Step 2 follows a URL or named repository"
for st in "$is2" "$ps2"; do
  grep -qF 'tool default that points elsewhere never replaces it and is not a reason to stop' <<<"$st" && ok "Step 2 treats a differing tool default as no reason to stop" || bad "Step 2 treats a differing tool default as no reason to stop"
done
grep -qF 'base and head identities' <<<"$ps2" && ok "repo-pr Step 2 keeps the fork base/head check" || bad "repo-pr Step 2 keeps the fork base/head check"

# ── neutralize-repo-skills 3.5: the resolver ships byte-identical in both skills ──
echo "NRS-3.5 resolver copies"
RI="$COMMON/shared-scripts/resolve-repo"
[[ -s "$RI" && -x "$RI" ]] && ok "maintained resolve-repo source is non-empty and executable" \
  || bad "maintained resolve-repo source is non-empty and executable"
RT="$(new_target)"; git -C "$RT" remote add origin https://github.com/acme/widgets.git; run_install "$RT"
want_out="$(cd "$RT" && bash "$RI" 2>&1; echo "rc=$?")"
for c in .claude/skills/repo-issue .claude/skills/repo-pr .agents/skills/repo-issue .agents/skills/repo-pr; do
  f="$RT/$c/scripts/resolve-repo"
  [[ -x "$f" ]] && cmp -s "$RI" "$f" && ok "$c/scripts/resolve-repo is installed executable and matches source" || bad "$c/scripts/resolve-repo is installed executable and matches source"
  [[ "$(cd "$RT" && "$f" 2>&1; echo "rc=$?")" == "$want_out" ]] && ok "$c copy gives the template's result" || bad "$c copy gives the template's result"
done

# ── neutralize-repo-skills 2.4: this repository's installed locations hold no earlier names ──
echo "NRS-2.4 installed locations of this repository"
left_old="$(cd "$ROOT" && find .claude .agents .codex/agents docs \( -name 'github-issue*' -o -name 'github-pr*' -o -name 'github-handoff*' \) 2>/dev/null | LC_ALL=C sort)"
[[ -z "$left_old" ]] && ok "no earlier-name file under .claude/, .agents/, .codex/agents/ or docs/" \
  || bad "no earlier-name file under .claude/, .agents/, .codex/agents/ or docs/: $(echo $left_old)"

# ── follow-ssh-config-includes 2.1: a global Include is followed, and how to stop the question ──
echo "FSI-2.1 Include wording"
for f in "$ISSUE_SKILL/SKILL.md" "$PR_SKILL/SKILL.md"; do
  n="${f#"$COMMON"/skills/}"
  grep -qF '`Match`/`Include`' "$f" && bad "$n no longer says any Include leaves the host unconfirmed" || ok "$n no longer says any Include leaves the host unconfirmed"
  grep -qF 'global-scope `Include`' "$f" && ok "$n says a global-scope Include is followed" || bad "$n says a global-scope Include is followed"
  grep -qF 'name the repository in the project rules' "$f" && ok "$n names the project-rules way" || bad "$n names the project-rules way"
  grep -qF 'move the `Include` to the top of the file' "$f" && grep -qF 'which makes it global' "$f" \
    && ok "$n warns that moving the Include to the top makes it global" || bad "$n warns that moving the Include to the top makes it global"
done
# codex-ssh-includes-r01/F-02: moving the Include helps only for a statically readable Include placed
# after a Host line, and a full-host SSH URL still reads the SSH configuration.
for f in "$ISSUE_SKILL/SKILL.md" "$PR_SKILL/SKILL.md"; do
  n="${f#"$COMMON"/skills/}"
  grep -qF 'Only when the sole cause is an `Include` after a `Host` line' "$f" && ok "$n limits moving the Include to an Include after a Host line" || bad "$n limits moving the Include to an Include after a Host line"
  grep -qF 'does not help with a path the resolver cannot read' "$f" && ok "$n says moving does not help with an unreadable path" || bad "$n says moving does not help with an unreadable path"
done
# codex-ssh-includes-r02/F-02: recording a default repository is offered only for ambiguity, never for an unconfirmed host.
for f in "$ISSUE_SKILL/SKILL.md" "$PR_SKILL/SKILL.md"; do
  n="${f#"$COMMON"/skills/}"
  grep -qxF '`git config remote.<name>.gh-resolved base` — removes the question next time.' "$f" && bad "$n does not offer a default repository unconditionally" || ok "$n does not offer a default repository unconditionally"
  grep -qF 'A default does not confirm a host' "$f" && ok "$n says a default does not confirm a host" || bad "$n says a default does not confirm a host"
done
# codex-ssh-includes-r03/F-02: only reason=several-repositories is removed by recording one default.
for f in "$ISSUE_SKILL/SKILL.md" "$PR_SKILL/SKILL.md"; do
  n="${f#"$COMMON"/skills/}"
  grep -qF 'When the question comes from several repositories (`status=ambiguous`)' "$f" && bad "$n does not tie the default-repository advice to every ambiguity" || ok "$n does not tie the default-repository advice to every ambiguity"
  grep -qF 'Only for `reason=several-repositories`' "$f" && ok "$n limits the default-repository advice to several-repositories" || bad "$n limits the default-repository advice to several-repositories"
  grep -qF 'For any other reason' "$f" && ok "$n keeps asking for other reasons" || bad "$n keeps asking for other reasons"
done
# ── issue-work-queue: queue operations in repo-issue ─────────────────────────
# Maps to openspec/changes/issue-work-queue specs/issue-work-queue and specs/github-issue.
IS="$ISSUE_SKILL/SKILL.md"
# issue_op <name>: the "## Operation: <name>" section in the group reference that owns it.
issue_op() {
  local f="$ISSUE_LIFE"
  case "$1" in next|claim|release|triage|block) f="$ISSUE_QUEUE" ;; esac
  awk -v h="## Operation: $1" '$0 == h { f = 1; print; next } f && /^```/ { c = !c } f && !c && /^## / { exit } f' "$f" 2>/dev/null
}
# ops_row <name>: the row of the "What this skill may change" table for that operation.
ops_row() { awk '/^## What this skill may change/{f=1;next} f&&/^## /{exit} f' "$IS" 2>/dev/null | grep -F "| \`$1\` |"; }
# no_writes <section text> <label> <actions...>: none of the listed actions appears.
no_actions() { local txt="$1" lab="$2" a hit=""; shift 2; for a in "$@"; do grep -qF "\`$a\`" <<<"$txt" && hit="$hit $a"; done
  [[ -z "$hit" ]] && ok "$lab" || bad "$lab (found:$hit)"; }
# order_ok <section text> <first> <second>: the first action appears before the second's first appearance.
first_line() { grep -nF "\`$2\`" <<<"$1" | head -1 | cut -d: -f1; }
last_line()  { grep -nF "\`$2\`" <<<"$1" | tail -1 | cut -d: -f1; }
before() { local a b; a="$(first_line "$1" "$2")"; b="$(first_line "$1" "$3")"; [[ -n "$a" && -n "$b" && "$a" -lt "$b" ]]; }
after_last() { local a b; a="$(last_line "$1" "$2")"; b="$(last_line "$1" "$3")"; [[ -n "$a" && -n "$b" && "$b" -gt "$a" ]]; }
WRITES="issue.create issue.comment issue.close issue.assign issue.unassign issue.label label.ensure issue.block issue.unblock"

echo "IWQ-2.1 next lists the takeable Issues"
row="$(ops_row next)"
[[ -n "$row" ]] && ok "operation table has next" || bad "operation table has next"
grep -qi 'read-only' <<<"$row" && ok "next is marked read-only" || bad "next is marked read-only"
nx="$(issue_op next)"
[[ -n "$nx" ]] && ok "repo-issue has an Operation: next section" || bad "repo-issue has an Operation: next section"
for t in 'It is open' 'exactly one' '`ready-for-agent`' 'no assignee' 'no open blocker' 'ascending'; do
  grep -qF -- "$t" <<<"$nx" && ok "next states '$t'" || bad "next states '$t'"
done
grep -qF 'last page' <<<"$nx" && ok "next: the Issue list is complete only to the last page" || bad "next: the Issue list is complete only to the last page"
grep -qF 'first entry may not be the lowest' <<<"$nx" && ok "next: an incomplete list says its first entry may not be the lowest" || bad "next: an incomplete list says its first entry may not be the lowest"
grep -qF 'unknown dependency state' <<<"$nx" && ok "next: incomplete blockers mean an unknown dependency state" || bad "next: incomplete blockers mean an unknown dependency state"
grep -qF 'without a state' <<<"$nx" && ok "next: a blocker without a state is not complete" || bad "next: a blocker without a state is not complete"
grep -qF 'each of the five triage labels' <<<"$nx" && ok "next: labels are complete or answer each triage label" || bad "next: labels are complete or answer each triage label"
grep -qF 'not users' <<<"$nx" && ok "next: assignees include accounts that are not users" || bad "next: assignees include accounts that are not users"
grep -qF 'inconsistent triage labels' <<<"$nx" && ok "next reports inconsistent triage labels" || bad "next reports inconsistent triage labels"
grep -qF '`issue.queue`' <<<"$nx" && ok "next reads through issue.queue" || bad "next reads through issue.queue"
no_actions "$nx" "next names no write action" $WRITES
for f in "$ISSUE_GH" "$ISSUE_MCP"; do
  ref_action "$f" issue.queue | grep -qiE 'last page|hasNextPage' && ok "$(basename "$f") issue.queue reads to the last page" || bad "$(basename "$f") issue.queue reads to the last page"
  ref_action "$f" issue.read | grep -qiE 'not users|Bot' && ok "$(basename "$f") issue.read covers non-user assignees" || bad "$(basename "$f") issue.read covers non-user assignees"
done
grep -qF 'totalCount' <<<"$(ref_action "$ISSUE_GH" issue.read)" && ok "tool-gh.md issue.read compares returned items with the total" || bad "tool-gh.md issue.read compares returned items with the total"
sed -n '/^description:/,/^license:/p' "$IS" | grep -qF '有哪些票可以接' && ok "description has the takeable-list trigger" || bad "description has the takeable-list trigger"

echo "IWQ-3.1 claim assigns the acting account first and reads back"
[[ -n "$(ops_row claim)" ]] && ok "operation table has claim" || bad "operation table has claim"
cl="$(issue_op claim)"
[[ -n "$cl" ]] && ok "repo-issue has an Operation: claim section" || bad "repo-issue has an Operation: claim section"
before "$cl" viewer.read issue.assign && ok "claim: viewer.read before issue.assign" || bad "claim: viewer.read before issue.assign"
before "$cl" issue.read issue.assign && ok "claim: issue.read before issue.assign" || bad "claim: issue.read before issue.assign"
after_last "$cl" issue.assign issue.read && ok "claim: issue.read after issue.assign" || bad "claim: issue.read after issue.assign"
no_actions "$cl" "claim names no label or comment write" issue.label issue.comment label.ensure
grep -qF '`issue.unassign`' <<<"$cl" && grep -qF '`collision`' <<<"$cl" && ok "claim withdraws on a collision" || bad "claim withdraws on a collision"
for st in '`claimed`' '`already-claimed`' '`not-takeable`' '`failed`' '`unconfirmed`' '`withdrawal=confirmed`' '`withdrawal=failed`'; do
  grep -qF -- "$st" <<<"$cl" && ok "claim states $st" || bad "claim states $st"
done
grep -qF 'first write' <<<"$cl" && ok "claim: the assignment is the first write" || bad "claim: the assignment is the first write"
grep -qF 'incomplete' <<<"$cl" && grep -qF 'confirm again' <<<"$cl" && ok "claim with no Issue named: stops on an incomplete list and confirms again" || bad "claim with no Issue named: stops on an incomplete list and confirms again"
for a in issue.assign issue.unassign; do
  sec="$(ref_action "$ISSUE_GH" "$a")"
  grep -qF '/assignees' <<<"$sec" && ok "tool-gh.md $a uses the /assignees endpoint" || bad "tool-gh.md $a uses the /assignees endpoint"
  grep -qE -- '--add-assignee|--remove-assignee' <<<"$sec" && bad "tool-gh.md $a has no whole-list assignee flag" || ok "tool-gh.md $a has no whole-list assignee flag"
  ref_action "$ISSUE_MCP" "$a" | grep -qiF 'whole' && ok "tool-github-mcp.md $a says a whole-list field is a missing operation" || bad "tool-github-mcp.md $a says a whole-list field is a missing operation"
done
may="$(awk '/^## What this skill may change/{f=1;next} f&&/^## /{exit} f' "$IS")"
grep -qF 'title, labels, or assignees' <<<"$may" && bad "no blanket ban on labels and assignees" || ok "no blanket ban on labels and assignees"
grep -qF 'only the acting account' <<<"$may" && ok "assignee writes are limited to the acting account" || bad "assignee writes are limited to the acting account"
grep -qF 'one item at a time' "$ISSUE_QUEUE" && ok "queue writes change one item at a time" || bad "queue writes change one item at a time"
sed -n '/^description:/,/^license:/p' "$IS" | grep -qF '認領' && ok "description has the claim trigger" || bad "description has the claim trigger"

echo "IWQ-3.2 release leaves a summary and removes only the own assignee"
[[ -n "$(ops_row release)" ]] && ok "operation table has release" || bad "operation table has release"
rl="$(issue_op release)"
[[ -n "$rl" ]] && ok "repo-issue has an Operation: release section" || bad "repo-issue has an Operation: release section"
bline="$(grep -n 'boundary' <<<"$rl" | head -1 | cut -d: -f1)"; cline="$(first_line "$rl" issue.comment)"
[[ -n "$bline" && -n "$cline" && "$bline" -lt "$cline" ]] && ok "release: the comment boundary is read before issue.comment" || bad "release: the comment boundary is read before issue.comment"
before "$rl" issue.read issue.comment && ok "release: issue.read before issue.comment" || bad "release: issue.read before issue.comment"
before "$rl" issue.comment issue.unassign && ok "release: issue.comment before issue.unassign" || bad "release: issue.comment before issue.unassign"
before "$rl" comment.read issue.unassign && ok "release: comment.read before issue.unassign" || bad "release: comment.read before issue.unassign"
after_last "$rl" issue.unassign issue.read && ok "release: issue.read after issue.unassign" || bad "release: issue.read after issue.unassign"
no_actions "$rl" "release names no label write" issue.label label.ensure issue.assign
for t in 'on this Issue' 'by the acting account' 'word for word' 'after the boundary' 'every comment past the boundary' '`issue.assign-history`'; do
  grep -qF -- "$t" <<<"$rl" && ok "release states '$t'" || bad "release states '$t'"
done
for f in "$ISSUE_GH" "$ISSUE_MCP"; do
  sec="$(ref_action "$f" issue.read)"
  grep -qiE -- '--paginate|page' <<<"$sec" && grep -qiE 'author|user\.login' <<<"$sec" && ok "$(basename "$f") issue.read lists comments with paging and author" || bad "$(basename "$f") issue.read lists comments with paging and author"
  [[ -n "$(ref_action "$f" issue.assign-history)" ]] && ok "$(basename "$f") has issue.assign-history" || bad "$(basename "$f") has issue.assign-history"
done
grep -qF 'Only a write clearly classified as an Issue progress comment, a PR Changes reply, or a PR progress reply' "$IS" && ok "write checks keep the three returned-URL kinds" || bad "write checks keep the three returned-URL kinds"
sed -n '/^\*\*Write checks\.\*\*/,/^### Step 2/p' "$IS" | grep -qF '`release` comment' && ok "write checks: a release comment is read back" || bad "write checks: a release comment is read back"
sed -n '/^description:/,/^license:/p' "$IS" | grep -qF '放棄認領' && ok "description has the release trigger" || bad "description has the release trigger"

echo "IWQ-4.1 triage sets one of five fixed labels, adding before removing"
while IFS='|' read -r name desc; do
  n="$(grep -cxF "| \`$name\` | $desc |" "$ISSUE_QUEUE")"
  [[ "$n" == 1 ]] && ok "label table row for $name appears once with its fixed description" || bad "label table row for $name appears once with its fixed description ($n)"
done <<'ROWS'
needs-triage|Maintainer needs to evaluate this issue
needs-info|Waiting on reporter for more information
ready-for-agent|Fully specified, ready for an AFK agent
ready-for-human|Requires human implementation
wontfix|Will not be actioned
ROWS
[[ -n "$(ops_row triage)" ]] && ok "operation table has triage" || bad "operation table has triage"
tr_="$(issue_op triage)"
[[ -n "$tr_" ]] && ok "repo-issue has an Operation: triage section" || bad "repo-issue has an Operation: triage section"
before "$tr_" label.ensure issue.label && ok "triage: label.ensure before issue.label" || bad "triage: label.ensure before issue.label"
after_last "$tr_" issue.label issue.read && ok "triage: issue.read after the last issue.label" || bad "triage: issue.read after the last issue.label"
l1="$(grep -nF '`issue.label`' <<<"$tr_" | sed -n 1p | cut -d: -f1)"; l2="$(grep -nF '`issue.label`' <<<"$tr_" | sed -n 2p | cut -d: -f1)"
mid="$( [[ -n "$l1" && -n "$l2" ]] && sed -n "${l1},${l2}p" <<<"$tr_" )"
grep -qF '`issue.read`' <<<"$mid" && ok "triage: issue.read between adding and removing" || bad "triage: issue.read between adding and removing"
grep -qF 'only after' <<<"$tr_" && ok "triage removes only after confirming the new label" || bad "triage removes only after confirming the new label"
no_actions "$tr_" "triage names no close or assignee write" issue.close issue.assign issue.unassign issue.comment
grep -qF 'own judgement' "$ISSUE_QUEUE" && ok "the agent never promotes an Issue on its own judgement" || bad "the agent never promotes an Issue on its own judgement"
sec="$(ref_action "$ISSUE_GH" issue.label)"
grep -qF '/labels' <<<"$sec" && ok "tool-gh.md issue.label uses the /labels endpoints" || bad "tool-gh.md issue.label uses the /labels endpoints"
grep -qE -- '--add-label|--remove-label' <<<"$sec" && bad "tool-gh.md issue.label has no label edit flags" || ok "tool-gh.md issue.label has no label edit flags"
ref_action "$ISSUE_GH" label.ensure | grep -qF 'labels/<name>' && ok "tool-gh.md label.ensure reads the label first" || bad "tool-gh.md label.ensure reads the label first"
sed -n '/^description:/,/^license:/p' "$IS" | grep -qF 'ready-for-agent' && sed -n '/^description:/,/^license:/p' "$IS" | grep -qF '標成' && ok "description has the triage trigger" || bad "description has the triage trigger"

echo "IWQ-5.1 block records a native dependency and reads it back"
[[ -n "$(ops_row block)" ]] && ok "operation table has block" || bad "operation table has block"
bk="$(issue_op block)"
[[ -n "$bk" ]] && ok "repo-issue has an Operation: block section" || bad "repo-issue has an Operation: block section"
before "$bk" tool.check issue.block && before "$bk" tool.check issue.unblock && ok "block: tool.check before writing" || bad "block: tool.check before writing"
after_last "$bk" issue.block issue.read && after_last "$bk" issue.unblock issue.read && ok "block: issue.read after issue.block and issue.unblock" || bad "block: issue.read after issue.block and issue.unblock"
grep -qF 'host, owner, repository, and number' <<<"$bk" && ok "block compares Issues by host, owner, repository, and number" || bad "block compares Issues by host, owner, repository, and number"
grep -qF '`404`' <<<"$bk" && grep -qF 'not a missing capability' <<<"$bk" && ok "block: a write error is not a missing capability" || bad "block: a write error is not a missing capability"
no_actions "$bk" "block names no label, assignee or comment write" issue.label issue.assign issue.unassign issue.comment label.ensure
for f in "$ISSUE_GH" "$ISSUE_MCP"; do for a in issue.block issue.unblock; do
  [[ -n "$(ref_action "$f" "$a")" ]] && ok "$(basename "$f") has $a" || bad "$(basename "$f") has $a"
done; done
ref_action "$ISSUE_GH" issue.block | grep -qF 'dependencies/blocked_by' && ok "tool-gh.md issue.block uses the dependencies endpoint" || bad "tool-gh.md issue.block uses the dependencies endpoint"
sed -n '/^description:/,/^license:/p' "$IS" | grep -qF '擋住' && ok "description has the block trigger" || bad "description has the block trigger"

echo "IWQ-5.2 create gives a triage label and records native blockers"
cr="$(issue_op create)"
grep -qF '`needs-triage`' <<<"$cr" && ok "create defaults to needs-triage" || bad "create defaults to needs-triage"
grep -qF 'asked for no label' <<<"$cr" && ok "create adds no label when the user asked for none" || bad "create adds no label when the user asked for none"
before "$cr" label.ensure issue.create && ok "create: label.ensure before issue.create" || bad "create: label.ensure before issue.create"
wb="$(awk '/^#### With native blockers/{f=1;next} f&&/^#{2,4} /{exit} f' <<<"$cr")"
[[ -n "$wb" ]] && ok "create has a 'With native blockers' part" || bad "create has a 'With native blockers' part"
before "$wb" issue.create issue.block && ok "create with blockers: issue.block after issue.create" || bad "create with blockers: issue.block after issue.create"
nb="$(grep -cF '`issue.block`' <<<"$wb")"; nr="$(awk '/`issue.block`/{b=1} b&&/`issue.read`/{n++; b=0} END{print n+0}' <<<"$wb")"
[[ "${nb:-0}" -gt 0 && "$nr" -ge "$nb" ]] && ok "create with blockers: every issue.block is followed by a read-back" || bad "create with blockers: every issue.block is followed by a read-back ($nr/$nb)"
lb="$(last_line "$wb" issue.block)"; ll="$(last_line "$wb" issue.label)"
[[ -n "$lb" && -n "$ll" && "$ll" -gt "$lb" ]] && ok "create with blockers: issue.label comes last" || bad "create with blockers: issue.label comes last"
grep -qF 'separately' <<<"$cr" && grep -qF 'created itself in this session' <<<"$cr" && ok "create reports parts separately and completes only its own Issue" || bad "create reports parts separately and completes only its own Issue"
ref_action "$ISSUE_GH" issue.create | grep -qF -- '--label' && ok "tool-gh.md issue.create takes a label" || bad "tool-gh.md issue.create takes a label"
[[ "$(frame_of "$ISSUE_SKILL/SKILL.md")" == "$(frame_of "$PR_SKILL/SKILL.md")" ]] && ok "shared-frame is identical in repo-issue and repo-pr" || bad "shared-frame is identical in repo-issue and repo-pr"
frame_of "$ISSUE_SKILL/SKILL.md" | grep -qF 'native blocked-by relationship' && ok "shared-frame says Issue waits are also native relationships" || bad "shared-frame says Issue waits are also native relationships"

echo "IWQ-6.1 readers treat '- Closes #N' as a direct association"
pc="$(sed -n '/The `Refs:` line lists/,/^5\. \*\*Push/p' "$PR_CREATE")"
grep -qF -- '`- Refs #N`' <<<"$pc" && grep -qF -- '`- Closes #N`' <<<"$pc" && ok "repo-pr create's commit evidence lists both - Refs #N and - Closes #N" || bad "repo-pr create's commit evidence lists both - Refs #N and - Closes #N"

echo "IWQ-6.2 workflow documents let a Closes merge close its Issue"
sec5="$(awk '/^## 5\./{f=1} f&&/^## GitHub handoff/{exit} f' "$WORKFLOW")"
grep -qF 'authorizing the merge of a pull request whose description states `Closes #N`' <<<"$sec5" && ok "section 5 states the Closes exception" || bad "section 5 states the Closes exception"
grep -qF 'must not state `Closes`' <<<"$sec5" && ok "section 5: work needing acceptance after merge must not state Closes" || bad "section 5: work needing acceptance after merge must not state Closes"
awk '/^## GitHub handoff/{f=1;next} f&&/^## /{exit} f' "$WORKFLOW" | grep -qF '`next`' && ok "GitHub handoff names the queue operations" || bad "GitHub handoff names the queue operations"
grep -qE '^\| Version \| 2\.11\.0 ' "$PROTO" && ok "agent protocol is version 2.11.0" || bad "agent protocol is version 2.11.0"
proto_gh | grep -qF 'claim' && proto_gh | grep -qF 'triage' && ok "agent protocol's Issue item covers claim and triage" || bad "agent protocol's Issue item covers claim and triage"
grep -qF '不使用 `Closes`／`Fixes`' "$ROOT/docs/workflow/local-development.md" && bad "local-development.md no longer forbids Closes outright" || ok "local-development.md no longer forbids Closes outright"

echo "IWQ-6.3 Closes is written only where eligibility holds"
PS="$PR_SKILL/SKILL.md"
[[ "$(frame_of "$IS")" == "$(frame_of "$PS")" ]] && ok "shared-frame stays identical" || bad "shared-frame stays identical"
frame_of "$IS" | grep -qF 'Never write `Closes` or `Fixes`' && bad "shared-frame no longer bans Closes outright" || ok "shared-frame no longer bans Closes outright"
frame_of "$IS" | grep -qF '`- Closes #N`' && frame_of "$IS" | grep -qF '`Resolves`' && ok "shared-frame limits Closes to a PR description line and bans Fixes/Resolves" || bad "shared-frame limits Closes to a PR description line and bans Fixes/Resolves"
elig="$(awk '/^### Closing eligibility/{f=1;next} f&&/^#{2,3} /{exit} f' "$PR_ELIG")"
[[ -n "$elig" ]] && ok "repo-pr has a Closing eligibility section" || bad "repo-pr has a Closing eligibility section"
n="$(grep -cE '^\| [1-7] \|' <<<"$elig")"; [[ "$n" == 7 ]] && ok "eligibility lists seven conditions" || bad "eligibility lists seven conditions ($n)"
for t in 'default branch' 'base repository' 'disabled' 'keep the Issue open' 'not only design' 'whole scope' 'after merge'; do
  grep -qF -- "$t" <<<"$elig" && ok "eligibility covers '$t'" || bad "eligibility covers '$t'"
done
for op in create update; do
  sec="$(awk -v h="## Operation: $op" '$0==h{f=1;next} f&&/^```/{c=!c} f&&!c&&/^## /{exit} f' "$PR_SKILL/references/$op.md")"
  grep -qF '"Closing eligibility"' <<<"$sec" && ok "$op refers to Closing eligibility" || bad "$op refers to Closing eligibility"
done
grep -qF 'head <完整 SHA>；Issue 正文 sha256:<指紋>' "$PR_ELIG" && grep -qF 'head <完整 SHA>）' "$PR_ELIG" && ok "basis line layout records the full head and the fingerprint" || bad "basis line layout records the full head and the fingerprint"
grep -qF 'last edit time' "$PR_ELIG" && grep -qF 'no longer holds' "$PR_ELIG" && ok "a user confirmation lapses on head or fingerprint change, never by edit time" || bad "a user confirmation lapses on head or fingerprint change, never by edit time"
grep -qF '`issue.closer`' "$PR_ELIG" && grep -qF 'current closed state' "$PR_ELIG" && ok "repo-pr attributes a close only by the closing event" || bad "repo-pr attributes a close only by the closing event"
for a in issue.read issue.closer; do grep -qx "$a" <<<"$(body_actions "$PS" "$PR_ELIG")" && ok "repo-pr uses $a" || bad "repo-pr uses $a"; done
up="$(awk '/^## Operation: update/{f=1;next} f&&/^```/{c=!c} f&&!c&&/^## /{exit} f' "$PR_UPDATE")"
grep -qF 'no longer qualifies' <<<"$up" && grep -qF 'never changes a line to `Closes` on its own' <<<"$up" && ok "update reverts to Refs on its own and never upgrades on its own" || bad "update reverts to Refs on its own and never upgrades on its own"
rp="$(awk '/^## Operation: reply/{f=1;next} f&&/^### Reply layouts/{exit} f' "$PR_REPLY")"
grep -qF 'checks every `- Closes #N` line again' <<<"$rp" && grep -qF 'is not posted' <<<"$rp" && ok "a ready-to-merge Closure re-checks and is not posted when a line fails" || bad "a ready-to-merge Closure re-checks and is not posted when a line fails"
lay_issue="$(awk '/^## Operation: create/{f=1} f' "$ISSUE_LIFE" | awk '/^```markdown/{f=1;next} f&&/^```/{f=0} f')"
grep -qF 'Closes #' <<<"$lay_issue" && bad "repo-issue body, comment and Closure layouts have no Closes #" || ok "repo-issue body, comment and Closure layouts have no Closes #"
lay_reply="$(awk '/^### Reply layouts/{f=1} /^### Approval events/{f=0} f' "$PR_REPLY" | awk '/^```markdown/{f=1;next} f&&/^```/{f=0} f')"
grep -qF 'Closes #' <<<"$lay_reply" && bad "repo-pr reply layouts have no Closes #" || ok "repo-pr reply layouts have no Closes #"
grep -qF 'never `Closes`' "$PR_CREATE" && grep -qF 'the commit says `Refs: #N`' "$PR_CREATE" && ok "create's commit stays Refs even when the description says Closes" || bad "create's commit stays Refs even when the description says Closes"
grep -qF '`issue.closer`' <<<"$(issue_op close)" && ok "repo-issue close reads the closing event for an already closed Issue" || bad "repo-issue close reads the closing event for an already closed Issue"

echo "IWQ-7.1 repo-issue-agent accepts the queue operations"
RIA_CL="$COMMON/.claude/agents/repo-issue-agent.md"; RIA_CX="$COMMON/.codex/agents/repo-issue-agent.toml"
ops_of() { grep -oE '^operation=<[^>]*>' "$1" 2>/dev/null; }
[[ -n "$(ops_of "$RIA_CL")" && "$(ops_of "$RIA_CL")" == "$(ops_of "$RIA_CX")" ]] && ok "Claude and Codex repo-issue-agent list the same operations" || bad "Claude and Codex repo-issue-agent list the same operations"
for op in next claim release triage block; do
  ops_of "$RIA_CL" | grep -qE "[<|]$op[|>]" && ok "repo-issue-agent accepts $op" || bad "repo-issue-agent accepts $op"
done
for f in "$RIA_CL" "$RIA_CX"; do for st in claimed already-claimed collision not-takeable; do
  grep -qF "\`$st\`" "$f" && ok "$(basename "$f") returns claim status $st" || bad "$(basename "$f") returns claim status $st"
done; done
cl_body="$(awk '/^---$/{c++; next} c>=2' "$RIA_CL" | sed '/./,$!d')"
cx_body="$(awk '/^developer_instructions = /{f=1; next} f && /^'"'''"'$/{exit} f' "$RIA_CX")"
[[ -n "$cl_body" && "$cl_body" == "$cx_body" ]] && ok "Claude and Codex repo-issue-agent bodies are identical" || bad "Claude and Codex repo-issue-agent bodies are identical"

echo "IWQ-R2 iwq-review-r01 fixes"
# F-01: the release comment read-back returns author and creation time.
ref_action "$ISSUE_GH" comment.read | grep -qF 'author: .user.login' && ref_action "$ISSUE_GH" comment.read | grep -qF 'created_at' \
  && ok "tool-gh.md comment.read returns the author and the creation time" || bad "tool-gh.md comment.read returns the author and the creation time"
ref_action "$ISSUE_MCP" comment.read | grep -qF 'author' && ref_action "$ISSUE_MCP" comment.read | grep -qF 'creation time' \
  && ok "tool-github-mcp.md comment.read requires the author and the creation time for release" || bad "tool-github-mcp.md comment.read requires the author and the creation time for release"
rl2="$(issue_op release)"
grep -qF 'no author' <<<"$rl2" && grep -qF 'keep the assignee' <<<"$rl2" && ok "release keeps the assignee when the read-back shows no author or another author" || bad "release keeps the assignee when the read-back shows no author or another author"
# F-02: an event in the same second as the comment has no established order.
grep -qF 'same second as the comment' <<<"$rl2" && ok "release treats a same-second event as having no order and stays unconfirmed" || bad "release treats a same-second event as having no order and stays unconfirmed"
# F-03: create needs only the capabilities it will use.
grep -qF 'needs no label capability' <<<"$(issue_op create)" && ok "create with no label needs no label capability" || bad "create with no label needs no label capability"
# F-04: the attribution decision itself, not only its words.
grep -qF 'only when `issue.closer` returns the closing event behind the Issue'"'"'s current closed state and it names this PR' "$PR_ELIG" \
  && ok "repo-pr attribution requires the current closing event to name this PR" || bad "repo-pr attribution requires the current closing event to name this PR"
grep -qF 'Merged plus closed is not enough' "$PR_ELIG" && ok "repo-pr: merged plus closed is not attribution" || bad "repo-pr: merged plus closed is not attribution"
for f in "$ISSUE_GH" "$PR_GH"; do ref_action "$f" issue.closer | grep -qF 'never an earlier event' && ok "$(basename "$(dirname "$(dirname "$f")")") tool-gh.md issue.closer never falls back to an earlier event" || bad "$(basename "$(dirname "$(dirname "$f")")") tool-gh.md issue.closer never falls back to an earlier event"; done

echo "IWQ-R3 iwq-review-r02: create checks the label capabilities label.ensure needs"
cr3="$(issue_op create)"
grep -qF 'whenever this create adds a triage label' <<<"$cr3" && ok "create needs repo label read and create whenever it adds a triage label" || bad "create needs repo label read and create whenever it adds a triage label"
grep -qF 'only when the label is added at creation' <<<"$cr3" && grep -qF 'only when the label follows the blockers' <<<"$cr3" \
  && ok "create checks label-at-creation and label-after-blockers separately" || bad "create checks label-at-creation and label-after-blockers separately"
grep -qF 'needs no label capability' <<<"$cr3" && ok "create with no label still needs no label capability" || bad "create with no label still needs no label capability"

echo "CETT closing-event time tolerance (closing-event-time-tolerance)"
# Behavior: the closing event counts within a one-way window, and a read without one is repeated once.
for f in "$ISSUE_GH" "$PR_GH"; do
  n="$(basename "$(dirname "$(dirname "$f")")") tool-gh.md issue.closer"
  sec="$(ref_action "$f" issue.closer)"
  grep -qF 'not earlier than the Issue'"'"'s `closedAt` and at most 5 seconds later' <<<"$sec" && ok "$n counts an event not earlier than closedAt and at most 5 seconds later" || bad "$n counts an event not earlier than closedAt and at most 5 seconds later"
  grep -qF 'equals the Issue'"'"'s `closedAt`' <<<"$sec" && bad "$n no longer requires the event time to equal closedAt" || ok "$n no longer requires the event time to equal closedAt"
  grep -qE '±|either side|before or after' <<<"$sec" && bad "$n has no two-way window" || ok "$n has no two-way window"
  grep -qF 'An event earlier than `closedAt` never counts' <<<"$sec" && ok "$n rejects an event earlier than closedAt" || bad "$n rejects an event earlier than closedAt"
  grep -qF 'Only when the read succeeds, the Issue is `CLOSED`, and no event counts' <<<"$sec" && grep -qF 'run the same query once more' <<<"$sec" && grep -qF 'only the second reply decides' <<<"$sec" \
    && ok "$n repeats the query once only for a closed Issue with no qualifying event, and the second reply decides" || bad "$n repeats the query once only for a closed Issue with no qualifying event, and the second reply decides"
  grep -qF 'A failed read is not repeated' <<<"$sec" && grep -qF 'never a third' <<<"$sec" && ok "$n does not repeat a failed read and never reads a third time" || bad "$n does not repeat a failed read and never reads a third time"
  grep -qF 'state stateReason closedAt' <<<"$sec" && ok "$n queries stateReason" || bad "$n queries stateReason"
  grep -qF 'carries the `state`, `stateReason`, and `closedAt` of the reply it was decided on' <<<"$sec" && ok "$n returns the state, reason, and close time it decided on" || bad "$n returns the state, reason, and close time it decided on"
  grep -qF '10:00:03' <<<"$sec" && grep -qF 'accepted limit' <<<"$sec" && ok "$n states the accepted limit with its example" || bad "$n states the accepted limit with its example"
  grep -qF '2026-12-01' <<<"$sec" && grep -qF 'not a measurement' <<<"$sec" && ok "$n records the measurement and that the wait is not one" || bad "$n records the measurement and that the wait is not one"
done
for f in "$ISSUE_MCP" "$PR_MCP"; do
  n="$(basename "$(dirname "$(dirname "$f")")") tool-github-mcp.md issue.closer"
  sec="$(ref_action "$f" issue.closer)"
  grep -qF 'not earlier than the Issue'"'"'s `closedAt` and at most 5 seconds later' <<<"$sec" && ok "$n uses the same time rule" || bad "$n uses the same time rule"
  grep -qF 'Without the capability, send no query' <<<"$sec" && grep -qF 'the result is unknown' <<<"$sec" && ok "$n sends no query without the capability and the result is unknown" || bad "$n sends no query without the capability and the result is unknown"
done
grep -qF 'take the state, close reason, and close time from the read `issue.closer` decided on' "$PR_ELIG" && ok "repo-pr takes the Issue state from the read issue.closer decided on" || bad "repo-pr takes the Issue state from the read issue.closer decided on"
grep -qF 'take the state, close reason, and close time from the read `issue.closer` decided on' <<<"$(issue_op close)" && ok "repo-issue close takes the Issue state from the read issue.closer decided on" || bad "repo-issue close takes the Issue state from the read issue.closer decided on"
grep -qF 'report that the state changed, stop, and write nothing' <<<"$(issue_op close)" && ok "repo-issue close stops and writes nothing when issue.closer returns the Issue open" || bad "repo-issue close stops and writes nothing when issue.closer returns the Issue open"
# Regression (passes before and after): the two gh sections stay identical.
[[ -n "$(ref_action "$ISSUE_GH" issue.closer)" && "$(ref_action "$ISSUE_GH" issue.closer)" == "$(ref_action "$PR_GH" issue.closer)" ]] && ok "the two tool-gh.md issue.closer sections are identical" || bad "the two tool-gh.md issue.closer sections are identical"

echo "CETT-R2 codex-closing-event-review-r01 fixes"
# F-01: a tool without issue.closer does not block the post-merge summary; the source becomes unknown.
st3="$(awk '/^### Step 3 — Choose the tool/{f=1;next} f&&/^#{2,3} /{exit} f' "$PS")"
grep -qF 'A tool that lacks only `issue.closer` is not a known blocker' <<<"$st3" && grep -qF 'give the source as unknown' <<<"$st3" \
  && ok "repo-pr Step 3: lacking only issue.closer is not a blocker and gives an unknown source" || bad "repo-pr Step 3: lacking only issue.closer is not a blocker and gives an unknown source"
# F-02: repo-issue's first read returns the close time the comparison needs.
ref_action "$ISSUE_GH" issue.read | grep -qE -- '--json [a-zA-Z,]*closedAt' && ok "repo-issue tool-gh.md issue.read reads closedAt" || bad "repo-issue tool-gh.md issue.read reads closedAt"
ref_action "$ISSUE_MCP" issue.read | grep -qF 'close time' && ok "repo-issue tool-github-mcp.md issue.read reads the close time" || bad "repo-issue tool-github-mcp.md issue.read reads the close time"
grep -qF 'linked PRs, state, close reason, and close time' <<<"$(issue_op close)" && ok "repo-issue close Step 4 reads the close time with issue.read" || bad "repo-issue close Step 4 reads the close time with issue.read"

echo "RRI-1.1 repo-issue description and operation table completion evidence"
desc_block="$(sed -n '/^description:/,/^license:/p' "$IS")"
grep -qF 'Every write checks' <<<"$desc_block" && grep -qF 'and is read back.' <<<"$desc_block" \
  && bad "description no longer claims every write is read back" || ok "description no longer claims every write is read back"
grep -qiE 'returned-url|returned URL' <<<"$desc_block" && grep -qiE 'read-back|read back' <<<"$desc_block" \
  && ok "description distinguishes returned-url and read-back confirmation" || bad "description distinguishes returned-url and read-back confirmation"
ops_hdr="$(awk '/^## What this skill may change/{f=1;next} f&&/^\| Operation \|/{print; exit}' "$IS")"
grep -qiE 'confirmation|completion|evidence' <<<"$ops_hdr" \
  && ok "operation table has a completion evidence column" || bad "operation table has a completion evidence column"
ops_row update | grep -qF 'returned-url' && ok "operation table marks update as returned-url" || bad "operation table marks update as returned-url"
for op in create close claim release triage block; do
  ops_row "$op" | grep -qF 'read-back' && ok "operation table marks $op as read-back" || bad "operation table marks $op as read-back"
done
ops_row next | grep -qi 'read-only' && ok "operation table marks next as read-only" || bad "operation table marks next as read-only"
grep -qF 'On a timeout or an unknown result, look up the actual state first' "$IS" \
  && ok "shared write checks handle unknown results before any resend" || bad "shared write checks handle unknown results before any resend"

echo "RRI-1.2 repo-issue splits lifecycle and queue references and routes callers"
ISSUE_LIFE="$ISSUE_SKILL/references/issue-lifecycle.md"
ISSUE_QUEUE="$ISSUE_SKILL/references/issue-queue.md"
[[ -s "$ISSUE_LIFE" ]] && ok "references/issue-lifecycle.md exists" || bad "references/issue-lifecycle.md exists"
[[ -s "$ISSUE_QUEUE" ]] && ok "references/issue-queue.md exists" || bad "references/issue-queue.md exists"
grep -qE '^## Operation: ' "$IS" && bad "SKILL.md moves detailed Operation sections out to references" || ok "SKILL.md moves detailed Operation sections out to references"
for op in create update close; do
  ops_row "$op" | grep -qF 'references/issue-lifecycle.md' && ok "operation table routes $op to references/issue-lifecycle.md" || bad "operation table routes $op to references/issue-lifecycle.md"
  grep -qE "^## Operation: $op\$" "$ISSUE_LIFE" 2>/dev/null && ok "issue-lifecycle.md defines Operation: $op" || bad "issue-lifecycle.md defines Operation: $op"
done
for op in next claim release triage block; do
  ops_row "$op" | grep -qF 'references/issue-queue.md' && ok "operation table routes $op to references/issue-queue.md" || bad "operation table routes $op to references/issue-queue.md"
  grep -qE "^## Operation: $op\$" "$ISSUE_QUEUE" 2>/dev/null && ok "issue-queue.md defines Operation: $op" || bad "issue-queue.md defines Operation: $op"
done
for f in "$ISSUE_LIFE" "$ISSUE_QUEUE"; do
  [[ -z "$(cmd_lines "$f")" ]] && ok "${f#"$ROOT"/} has no line starting with a gh command" || bad "${f#"$ROOT"/} has no line starting with a gh command"
done
ig_all="$(body_actions "$IS" "$ISSUE_LIFE" "$ISSUE_QUEUE")"
[[ -n "$ig_all" && "$ig_all" == "$(ref_actions "$ISSUE_GH")" && "$ig_all" == "$(ref_actions "$ISSUE_MCP")" ]] \
  && ok "entry + lifecycle + queue actions match tool-gh.md and tool-github-mcp.md" \
  || bad "entry + lifecycle + queue actions match tool-gh.md and tool-github-mcp.md"
for f in "$RIA_CL" "$RIA_CX"; do
  grep -qF 'Skill in full' "$f" && bad "$(basename "$f") no longer requires reading the Skill in full" || ok "$(basename "$f") no longer requires reading the Skill in full"
  grep -qF 'references/issue-lifecycle.md' "$f" && grep -qF 'references/issue-queue.md' "$f" \
    && ok "$(basename "$f") routes to lifecycle or queue reference" || bad "$(basename "$f") routes to lifecycle or queue reference"
done
grep -qF 'issue-lifecycle.md' "$ISSUE_SKILL/references/examples.md" && grep -qF 'issue-queue.md' "$ISSUE_SKILL/references/examples.md" \
  && ok "examples.md references both lifecycle and queue guides" || bad "examples.md references both lifecycle and queue guides"

echo "RRI-2.2 queue-next wired into tool references and issue-queue.md"
for f in "$ISSUE_GH" "$ISSUE_MCP"; do
  sec="$(ref_action "$f" issue.queue)"
  grep -qF 'scripts/queue-next' <<<"$sec" && grep -qF 'list_complete' <<<"$sec" && grep -qF 'covers_all_actor_types' <<<"$sec" \
    && ok "$(basename "$f") issue.queue maps observations and evidence for scripts/queue-next" \
    || bad "$(basename "$f") issue.queue maps observations and evidence for scripts/queue-next"
done
nx2="$(issue_op next)"
grep -qF 'scripts/queue-next' <<<"$nx2" && grep -qF 'python3' <<<"$nx2" \
  && ok "issue-queue.md next uses scripts/queue-next and documents python3 runtime" \
  || bad "issue-queue.md next uses scripts/queue-next and documents python3 runtime"
cl2="$(issue_op claim)"
grep -qF 'list_complete' <<<"$cl2" && grep -qF 'confirm again all four conditions' <<<"$cl2" \
  && ok "issue-queue.md unnamed claim stops on list_complete=false and re-confirms candidates" \
  || bad "issue-queue.md unnamed claim stops on list_complete=false and re-confirms candidates"
grep -qF 'python3' "$IS" && ok "SKILL.md compatibility notes python3 runtime" || bad "SKILL.md compatibility notes python3 runtime"

echo "RRI-3.1 single-source resolve-repo distribution"
RES_SRC="$COMMON/shared-scripts/resolve-repo"
[[ -x "$RES_SRC" ]] && ok "single source template/common/shared-scripts/resolve-repo exists and is executable" \
  || bad "single source template/common/shared-scripts/resolve-repo exists and is executable"
[[ ! -e "$COMMON/skills/repo-issue/scripts/resolve-repo" && ! -e "$COMMON/skills/repo-pr/scripts/resolve-repo" ]] \
  && ok "no duplicate resolve-repo copies remain inside template/common/skills/" \
  || bad "no duplicate resolve-repo copies remain inside template/common/skills/"
if [[ -x "$RES_SRC" ]]; then
  RT31="$(new_target)"; git -C "$RT31" remote add origin https://github.com/acme/widgets.git
  run_install "$RT31"
  want_r31="$(cd "$RT31" && "$RES_SRC" 2>&1; echo "rc=$?")"
  for c in .claude/skills/repo-issue .claude/skills/repo-pr .agents/skills/repo-issue .agents/skills/repo-pr; do
    f="$RT31/$c/scripts/resolve-repo"
    [[ -x "$f" ]] && cmp -s "$RES_SRC" "$f" && ok "fresh install: $c/scripts/resolve-repo is executable and matches source" \
      || bad "fresh install: $c/scripts/resolve-repo is executable and matches source"
  done
  # Upgrade from older installed copies, then repeat install
  for c in .claude/skills/repo-issue .claude/skills/repo-pr .agents/skills/repo-issue .agents/skills/repo-pr; do
    printf '#!/usr/bin/env bash\necho old\n' > "$RT31/$c/scripts/resolve-repo"; chmod -x "$RT31/$c/scripts/resolve-repo"
  done
  run_install "$RT31"
  run_install "$RT31"
  for c in .claude/skills/repo-issue .claude/skills/repo-pr .agents/skills/repo-issue .agents/skills/repo-pr; do
    f="$RT31/$c/scripts/resolve-repo"
    [[ -x "$f" ]] && cmp -s "$RES_SRC" "$f" && ok "upgrade+reinstall: $c/scripts/resolve-repo is executable and matches source" \
      || bad "upgrade+reinstall: $c/scripts/resolve-repo is executable and matches source"
  done
  # Standalone copy of one installed skill resolves a test repo on its own
  ALONE="$TMPROOT/standalone-skill"; rm -rf "$ALONE"; mkdir -p "$ALONE"
  cp -R "$RT31/.agents/skills/repo-issue" "$ALONE/repo-issue"
  [[ "$(cd "$RT31" && "$ALONE/repo-issue/scripts/resolve-repo" 2>&1; echo "rc=$?")" == "$want_r31" ]] \
    && ok "standalone copied repo-issue skill resolves test repo independently" \
    || bad "standalone copied repo-issue skill resolves test repo independently"
fi

echo "RRP-1.1 repo-pr description, operation routing, and delegated agent entrypoints"
pr_ops_row() { awk -v op="$1" '/^## What each operation may change/{f=1;next} f&&/^## /{exit} f&&$0 ~ "^\\| `" op "` \\|"{print; exit}' "$PS"; }
pr_desc_block="$(sed -n '/^description:/,/^license:/p' "$PS")"
grep -qF 'Every write checks' <<<"$pr_desc_block" && grep -qF 'and is read back.' <<<"$pr_desc_block" \
  && bad "repo-pr description no longer claims every write is read back" || ok "repo-pr description no longer claims every write is read back"
grep -qiE 'returned-url|returned URL' <<<"$pr_desc_block" && grep -qiE 'read-back|read back' <<<"$pr_desc_block" \
  && ok "repo-pr description distinguishes returned-url and read-back confirmation" || bad "repo-pr description distinguishes returned-url and read-back confirmation"
pr_ops_hdr="$(awk '/^## What each operation may change/{f=1;next} f&&/^\| Operation \|/{print; exit}' "$PS")"
grep -qiE 'confirmation|completion|evidence' <<<"$pr_ops_hdr" \
  && ok "repo-pr operation table has a completion evidence column" || bad "repo-pr operation table has a completion evidence column"
for op in create update reply close; do
  pr_ops_row "$op" | grep -qF "references/$op.md" \
    && ok "repo-pr operation table routes $op to references/$op.md" || bad "repo-pr operation table routes $op to references/$op.md"
done
for op in create update close; do
  pr_ops_row "$op" | grep -qF 'read-back' \
    && ok "repo-pr operation table marks $op as read-back" || bad "repo-pr operation table marks $op as read-back"
done
pr_ops_row reply | grep -qF 'returned-url' && pr_ops_row reply | grep -qF 'read-back' \
  && ok "repo-pr operation table marks reply with returned-url and read-back by kind" \
  || bad "repo-pr operation table marks reply with returned-url and read-back by kind"
grep -qE '^## Operation: ' "$PS" \
  && bad "repo-pr SKILL.md moves detailed Operation sections out to references" \
  || ok "repo-pr SKILL.md moves detailed Operation sections out to references"
RPA_CL="$COMMON/.claude/agents/repo-pr-agent.md"; RPA_CX="$COMMON/.codex/agents/repo-pr-agent.toml"
for f in "$RPA_CL" "$RPA_CX"; do
  grep -qF 'Skill in full' "$f" \
    && bad "$(basename "$f") no longer requires reading the Skill in full" \
    || ok "$(basename "$f") no longer requires reading the Skill in full"
  if grep -qF 'references/create.md' "$f" && grep -qF 'references/update.md' "$f" \
     && grep -qF 'references/reply.md' "$f" && grep -qF 'references/close.md' "$f"; then
    ok "$(basename "$f") routes to references/{create,update,reply,close}.md"
  else
    bad "$(basename "$f") routes to references/{create,update,reply,close}.md"
  fi
done
pr_cl_body="$(awk '/^---$/{c++; next} c>=2' "$RPA_CL" | sed '/./,$!d')"
pr_cx_body="$(awk '/^developer_instructions = /{f=1; next} f && /^'"'''"'$/{exit} f' "$RPA_CX")"
[[ -n "$pr_cl_body" && "$pr_cl_body" == "$pr_cx_body" ]] \
  && ok "Claude and Codex repo-pr-agent bodies are identical" \
  || bad "Claude and Codex repo-pr-agent bodies are identical"

echo "RRP-1.2 create, update, and closing-eligibility extracted cleanly"
for f in "$PR_CREATE" "$PR_UPDATE" "$PR_ELIG"; do
  [[ -s "$f" ]] && ok "${f#"$ROOT"/} exists" || bad "${f#"$ROOT"/} exists"
  [[ -z "$(cmd_lines "$f")" ]] && ok "${f#"$ROOT"/} has no line starting with a gh command" || bad "${f#"$ROOT"/} has no line starting with a gh command"
done
grep -qE '^## Operation: create$' "$PR_CREATE" && ok "create.md defines Operation: create" || bad "create.md defines Operation: create"
grep -qE '^## Operation: update$' "$PR_UPDATE" && ok "update.md defines Operation: update" || bad "update.md defines Operation: update"
grep -qF '(closing-eligibility.md)' "$PR_CREATE" && grep -qF '(closing-eligibility.md)' "$PR_UPDATE" \
  && ok "create.md and update.md link closing-eligibility.md with relative paths" \
  || bad "create.md and update.md link closing-eligibility.md with relative paths"

echo "RRP-2.1 reply and close extracted cleanly with targeted links"
for f in "$PR_REPLY" "$PR_CLOSE"; do
  [[ -s "$f" ]] && ok "${f#"$ROOT"/} exists" || bad "${f#"$ROOT"/} exists"
  [[ -z "$(cmd_lines "$f")" ]] && ok "${f#"$ROOT"/} has no line starting with a gh command" || bad "${f#"$ROOT"/} has no line starting with a gh command"
done
grep -qE '^## Operation: reply$' "$PR_REPLY" && ok "reply.md defines Operation: reply" || bad "reply.md defines Operation: reply"
grep -qE '^## Operation: close$' "$PR_CLOSE" && ok "close.md defines Operation: close" || bad "close.md defines Operation: close"
grep -qF '(closing-eligibility.md)' "$PR_REPLY" && grep -qF '(approval-records.md)' "$PR_REPLY" \
  && ok "reply.md links closing-eligibility.md and approval-records.md with relative paths" \
  || bad "reply.md links closing-eligibility.md and approval-records.md with relative paths"
grep -qF '(reply.md#reply-layouts)' "$PR_CLOSE" \
  && ok "close.md links Closure layout in reply.md#reply-layouts" \
  || bad "close.md links Closure layout in reply.md#reply-layouts"
pr_all_actions="$(body_actions "$PS" "$PR_CREATE" "$PR_UPDATE" "$PR_REPLY" "$PR_CLOSE" "$PR_ELIG")"
[[ -n "$pr_all_actions" && "$pr_all_actions" == "$(ref_actions "$PR_GH")" && "$pr_all_actions" == "$(ref_actions "$PR_MCP")" ]] \
  && ok "repo-pr entry + operation guides + closing-eligibility actions match tool-gh.md and tool-github-mcp.md" \
  || bad "repo-pr entry + operation guides + closing-eligibility actions match tool-gh.md and tool-github-mcp.md"

echo "RRP-2.2 relative link integrity, examples, docs, and cross-skill parity"
check_md_links() {
  python3 - "$1" <<'PY'
import os, re, sys
root = sys.argv[1]
md_files = []
for dirpath, _, filenames in os.walk(root):
    for fn in sorted(filenames):
        if fn.endswith(".md"):
            md_files.append(os.path.join(dirpath, fn))
errors = []
link_re = re.compile(r'\[[^\]]+\]\(([^)]+)\)')
heading_re = re.compile(r'^#{1,6}\s+(.*)$', re.MULTILINE)
def slugify(h):
    s = h.strip().lower()
    s = re.sub(r'[^\w\s-]', '', s)
    s = re.sub(r'\s+', '-', s)
    return s
for f in md_files:
    text = open(f, encoding="utf-8").read()
    # strip fenced code blocks
    text_nofence = re.sub(r'```[\s\S]*?```', '', text)
    for m in link_re.finditer(text_nofence):
        target = m.group(1).strip()
        if target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        path_part, _, frag = target.partition("#")
        resolved = os.path.normpath(os.path.join(os.path.dirname(f), path_part))
        if not os.path.isfile(resolved):
            errors.append(f"{os.path.relpath(f, root)} -> missing {target}")
        elif frag:
            t_text = open(resolved, encoding="utf-8").read()
            slugs = {slugify(h) for h in heading_re.findall(t_text)}
            if frag not in slugs:
                errors.append(f"{os.path.relpath(f, root)} -> missing anchor #{frag} in {path_part}")
if errors:
    for e in errors:
        print(e)
    sys.exit(1)
PY
}
check_md_links "$PR_SKILL" && ok "all relative links and anchors in template repo-pr resolve" \
  || bad "all relative links and anchors in template repo-pr resolve"
for ref in create.md update.md reply.md close.md closing-eligibility.md approval-records.md; do
  grep -qF "($ref)" "$PR_SKILL/references/examples.md" \
    && ok "repo-pr examples.md links $ref" || bad "repo-pr examples.md links $ref"
done
grep -qF '/template/common/skills/repo-pr/references/closing-eligibility.md' "$ROOT/docs/skills/repo-pr.md" \
  && ok "docs/skills/repo-pr.md points closing-eligibility footnote to references/closing-eligibility.md" \
  || bad "docs/skills/repo-pr.md points closing-eligibility footnote to references/closing-eligibility.md"
RT_RRP="$(new_target)"; run_install "$RT_RRP"
for p in .claude/skills/repo-pr .agents/skills/repo-pr; do
  check_md_links "$RT_RRP/$p" && ok "all relative links and anchors in installed $p resolve" \
    || bad "all relative links and anchors in installed $p resolve"
  for f in SKILL.md references/create.md references/update.md references/reply.md references/close.md references/closing-eligibility.md references/approval-records.md references/examples.md references/tool-gh.md references/tool-github-mcp.md references/tool-gitlab.md scripts/trailer; do
    cmp -s "$PR_SKILL/$f" "$RT_RRP/$p/$f" && ok "installed $p/$f matches template" || bad "installed $p/$f matches template"
  done
  [[ -x "$RT_RRP/$p/scripts/resolve-repo" ]] && cmp -s "$COMMON/shared-scripts/resolve-repo" "$RT_RRP/$p/scripts/resolve-repo" \
    && ok "installed $p/scripts/resolve-repo matches shared source" \
    || bad "installed $p/scripts/resolve-repo matches shared source"
done
cmp -s "$COMMON/.claude/agents/repo-pr-agent.md" "$RT_RRP/.claude/agents/repo-pr-agent.md" \
  && ok "installed Claude repo-pr-agent.md matches template" \
  || bad "installed Claude repo-pr-agent.md matches template"
cmp -s "$COMMON/.codex/agents/repo-pr-agent.toml" "$RT_RRP/.codex/agents/repo-pr-agent.toml" \
  && ok "installed Codex repo-pr-agent.toml matches template" \
  || bad "installed Codex repo-pr-agent.toml matches template"

echo
[[ $fail -eq 0 ]] && { echo "PASS"; exit 0; } || { echo "FAIL"; exit 1; }
