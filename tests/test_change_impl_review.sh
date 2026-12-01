#!/usr/bin/env bash
# Verifies the change-impl-review skill: its frontmatter, the review-common block shared byte for byte with
# change-design-review, the review-identity block, the ordered checks with early end, the five methods, tasks
# deferred to final acceptance, design gaps, loop rounds, the final-version review and later publication moved
# from change-review, its references, its diagram and its installation.
# Maps to openspec/changes/split-change-review specs change-impl-review and change-review.
#
# Contract presence and installer behaviour only. Agent decisions are replayed from
# tests/acceptance/change-impl-review.md; results go to the Work Item or the PR.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMMON="$ROOT/template/common"
DIR="$COMMON/skills/change-impl-review"
SKILL="$DIR/SKILL.md"
DESIGN="$COMMON/skills/change-design-review/SKILL.md"
PR_SKILL="$COMMON/skills/repo-pr/SKILL.md"
CHECKS="$DIR/references/checklist.md"
EXAMPLES="$DIR/references/examples.md"
SVG="$DIR/references/implementation-review-flow.svg"
CASES="$ROOT/tests/acceptance/change-impl-review.md"
fail=0
ok()  { printf '  ok   %s\n' "$1"; }
bad() { printf '  FAIL %s\n' "$1"; fail=1; }
has() { grep -Fq -- "$2" "$1" 2>/dev/null; }
want() { if has "$1" "$2"; then ok "$3"; else bad "$3"; fi; }
deny() { if has "$1" "$2"; then bad "$3"; else ok "$3"; fi; }
flat() { tr '\n' ' ' | tr -s ' '; }
block() { awk -v s="<!-- $2:start" -v e="<!-- $2:end" 'index($0,s){f=1} f; index($0,e){f=0}' "$1" 2>/dev/null; }
section() { awk -v h="$2" 'index($0,h)==1{f=1;print;next} f&&/^## /{exit} f' "$1" 2>/dev/null | flat; }
says() { local text="$1" what="$2"; shift 2; local t; for t in "$@"; do grep -qF -- "$t" <<<"$text" && ok "$what states '$t'" || bad "$what states '$t'"; done; }

echo "3.1 skill, shared blocks and ordered checks"
[[ -f "$SKILL" ]] && ok "skill source exists" || bad "skill source exists"
grep -qE '^name: change-impl-review$' "$SKILL" 2>/dev/null && ok "frontmatter name is change-impl-review" || bad "frontmatter name is change-impl-review"
grep -qE '^description:' "$SKILL" 2>/dev/null && ok "skill has a description" || bad "skill has a description"
common="$(block "$SKILL" review-common)"
[[ -n "$common" ]] && diff <(printf '%s\n' "$common") <(block "$DESIGN" review-common) >/dev/null \
  && ok "review-common block is identical to change-design-review's" || bad "review-common block is identical to change-design-review's"
rid="$(block "$SKILL" review-identity | sed 1d)"
[[ -n "$rid" ]] && diff <(printf '%s\n' "$rid") <(block "$PR_SKILL" review-identity | sed 1d) >/dev/null \
  && ok "review-identity block body is identical to repo-pr's" || bad "review-identity block body is identical to repo-pr's"
checks="$(section "$SKILL" '## Step 2')"
says "$checks" "ordered checks" 'Run these three in order' 'the round ends with that result' 'the later checks are not run in this round' \
  'openspec-verify-change is mandatory' '/openspec-verify-change' '$openspec-verify-change' 'original grading' \
  'each new reviewed version runs them again' 'no result is taken from a previous round' \
  'applies only before the Change is archived'
c="$(grep -n 'Completeness check' "$SKILL" | head -1 | cut -d: -f1)"; t="$(grep -n 'Required tests' "$SKILL" | head -1 | cut -d: -f1)"
m="$(grep -n 'Five probing methods' "$SKILL" | head -1 | cut -d: -f1)"
[[ -n "$c" && -n "$t" && -n "$m" && "$c" -lt "$t" && "$t" -lt "$m" ]] && ok "completeness, tests and methods appear in that order" || bad "completeness, tests and methods appear in that order"
says "$checks" "five methods" 'Running the affected command or tool' 'Counterexamples and boundary inputs' 'Fault injection' \
  'Reverting the product' 'Tracing the callers' 'not applicable' 'never reported as passed'
for t in 'local-only review' 'asked for **local-only**' 'notification exclusion' 'confirmed no PR' 'PR lookup' 'look for its PR' 'lookup is unknown' 'Issue URL'; do
  grep -qiF -- "$t" "$SKILL" && bad "skill has no '$t'" || ok "skill has no '$t'"
done

echo "3.2 final acceptance and design gaps"
fa="$(section "$SKILL" '## Step 3')"
says "$fa" "final acceptance" 'does not prevent a `pass`' 'lists each task pending final acceptance' 'never says when completion starts' \
  'states that a later task depends on it' 'verdict is not `pass`' 'nothing is pending' 'marked as a design gap' 'names the design text' \
  "the user's decision" 'never sends the Change back to design review'
grep -qF 'never treated as a task deferred to final acceptance' <<<"$checks" && ok "a required test without credentials stays blocked" || bad "a required test without credentials stays blocked"

echo "3.3 loop rounds"
step1="$(section "$SKILL" '## Step 1')"
says "$step1" "version" 'compute no fingerprint' "worktree's \`HEAD\` equals that commit" 'Never read `.agent-handoff/` files to decide'
loopr="$(section "$SKILL" '## Step 4')"
says "$loopr" "loop round" 'Never query for, read or post to a pull request' 'not even one the instruction names or the branch has open' \
  'directory the instruction names' 'handoff-write --role review' 'write no review record' 'Message no one' \
  'keep its finding IDs' 'review the round as a first round and say so'
grep -qF 'loop.yaml' "$SKILL" && bad "skill does not read loop.yaml" || ok "skill does not read loop.yaml"

echo "3.4 moved from change-review without change"
for t in 'expected-head' 'reviewed head' 'stale' 'Skill source' 'MCP' 'repo-pr reply' '回讀' '尚未確認' 'any verdict' 'pass never' \
         'OpenSpec task' 'transferable message' 'repo-pr-agent' 'both `confirmed` and `read-back`' 'own `tool` and `model`' \
         'limited to archive moves, spec synchronization' 'semantic change' 'does not write a handoff record' \
         '**Later publication of a local report.**' 'a local result never inherits' 'Creating a PR never publishes'; do
  want "$SKILL" "$t" "skill states '$t'"
done
for v in pass changes-required blocked; do want "$SKILL" "$v" "skill keeps the '$v' verdict"; done
if grep -vE '^- (禁止|Forbidden)：' "$SKILL" 2>/dev/null | grep -qE 'gh pr create|gh pr merge|git push|git commit|git add|repo-pr (create|publish|update|close)'; then
  bad "skill instructs no PR create/update/close, merge, commit or push"
else ok "skill instructs no PR create/update/close, merge, commit or push"; fi
grep -qE 'check-identity|policy[_-]source|script-blob' "$SKILL" && bad "no identity script prerequisite" || ok "no identity script prerequisite"
for t in 'SESSION-ID' 'Find the implementation Author' 'Posted-By' '## Author'; do deny "$SKILL" "$t" "skill has no '$t'"; done

echo "references"
for ref in $(grep -oE '\]\(references/[A-Za-z0-9._-]+' "$SKILL" 2>/dev/null | sed 's/^](//' | sort -u); do
  [[ -f "$DIR/$ref" ]] && ok "linked $ref exists" || bad "linked $ref exists"
done
for ref in checklist.md examples.md implementation-review-flow.svg; do
  grep -qF "references/$ref" "$SKILL" && ok "skill links references/$ref" || bad "skill links references/$ref"
done
want "$CHECKS" 'openspec-verify-change' "checklist names the completeness check"
want "$CHECKS" 'ponytail-review' "checklist names an optional quality skill as optional"
want "$EXAMPLES" '尚待最後驗收' "an example pass lists tasks pending final acceptance"
want "$EXAMPLES" '設計缺口' "an example marks a design gap"
want "$EXAMPLES" '## Next actions' "examples show Next actions"
want "$EXAMPLES" 'Co-Authored-By: Claude Code' "examples end with the shared trailer"
want "$EXAMPLES" 'repo-pr reply' "examples publish through repo-pr reply"
for t in '## Handoff' '## Author' 'SESSION-ID' 'Session-Alias'; do deny "$EXAMPLES" "$t" "examples have no '$t'"; done
for f in "$SKILL" "$CHECKS" "$EXAMPLES"; do
  grep -qE 'docs/repo-handoff\.md|共用契約' "$f" 2>/dev/null && bad "${f#"$ROOT"/} cites no external format document" || ok "${f#"$ROOT"/} cites no external format document"
done

echo "3.7 diagram and doc"
[[ -f "$SVG" ]] && ok "diagram exists beside the skill" || bad "diagram exists beside the skill"
if command -v xmllint >/dev/null 2>&1; then xmllint --noout "$SVG" 2>/dev/null && ok "diagram is well-formed XML" || bad "diagram is well-formed XML"; fi
for t in '<title' '<desc' '圖例' 'openspec-verify-change' '不讀取、不發布' '只有迴圈外才讀取指定的 PR'; do want "$SVG" "$t" "diagram has '$t'"; done
for t in '提案' '尚未實作'; do deny "$SVG" "$t" "diagram is not marked '$t'"; done
want "$ROOT/docs/skills/change-impl-review.md" '一個 change 用一個審查 session' "skill doc recommends one review session per change"

echo "installation"
TMPROOT="$(mktemp -d)"; trap 'rm -rf "$TMPROOT"' EXIT
T="$TMPROOT/repo"; git init -q -b main "$T"
mkdir -p "$T/.claude/skills/third-party"; printf 'third\n' > "$T/.claude/skills/third-party/SKILL.md"
bash "$ROOT/scripts/skills/install.sh" --target "$T" > "$TMPROOT/install.log" 2>&1
for s in change-impl-review change-design-review; do
  diff -r "$COMMON/skills/$s" "$T/.claude/skills/$s" >/dev/null 2>&1 && diff -r "$COMMON/skills/$s" "$T/.agents/skills/$s" >/dev/null 2>&1 \
    && ok "$s reaches both skill directories" || bad "$s reaches both skill directories"
done
printf 'stale\n' > "$T/.claude/skills/change-impl-review/references/examples.md"
bash "$ROOT/scripts/skills/install.sh" --target "$T" >> "$TMPROOT/install.log" 2>&1
cmp -s "$EXAMPLES" "$T/.claude/skills/change-impl-review/references/examples.md" && ok "a second install refreshes the examples" || bad "a second install refreshes the examples"
[[ "$(cat "$T/.claude/skills/third-party/SKILL.md" 2>/dev/null)" == third ]] && ok "unrelated skills are untouched" || bad "unrelated skills are untouched"
for s in change-impl-review change-design-review; do
  diff -r "$COMMON/skills/$s" "$ROOT/.claude/skills/$s" >/dev/null 2>&1 && diff -r "$COMMON/skills/$s" "$ROOT/.agents/skills/$s" >/dev/null 2>&1 \
    && ok "repository $s synchronized" || bad "repository $s synchronized"
done

echo "5.2 retirement of the earlier change-review skill"
SRC=template/common/skills/change-review
# ver_with <file>: the newest commit whose shipped change-review directory holds <file>.
ver_with() { local c; for c in $(git -C "$ROOT" log --format=%H -- "$SRC/"); do git -C "$ROOT" cat-file -e "$c:$SRC/$1" 2>/dev/null && { echo "$c"; return; }; done; }
NEWEST="$(ver_with SKILL.md)"; WITHCASES="$(ver_with references/acceptance-cases.md)"
[[ -n "$NEWEST" && -n "$WITHCASES" ]] && ok "shipped change-review versions found in Git history" || bad "shipped change-review versions found in Git history"
# put <commit> <skills dir>: that commit's change-review directory, as an earlier installer left it.
put() { local x; x="$(mktemp -d "$TMPROOT/x.XXXXXX")"; git -C "$ROOT" archive "$1" "$SRC" | tar -x -C "$x"; mkdir -p "$2"; rm -rf "$2/change-review"; mv "$x/$SRC" "$2/change-review"; }
listing() { (cd "$1" 2>/dev/null && find . | LC_ALL=C sort); }
inst() { bash "$ROOT/scripts/skills/install.sh" --target "$1" 2>&1; }
newproj() { local d="$TMPROOT/$1"; git init -q -b main "$d"; printf '%s\n' "$d"; }

R="$(newproj ret-newest)"; put "$NEWEST" "$R/.claude/skills"; put "$NEWEST" "$R/.agents/skills"
out="$(inst "$R")"
[[ ! -e "$R/.claude/skills/change-review" && ! -e "$R/.agents/skills/change-review" ]] && grep -qF 'removed retired .claude/skills/change-review' <<<"$out" \
  && grep -qF 'removed retired .agents/skills/change-review' <<<"$out" && ok "an unmodified earlier change-review is removed from both skill locations and reported" \
  || bad "an unmodified earlier change-review is removed from both skill locations and reported"
[[ -f "$R/.claude/skills/change-impl-review/SKILL.md" && -f "$R/.agents/skills/change-design-review/SKILL.md" ]] && ok "the two new skills are installed" || bad "the two new skills are installed"

R="$(newproj ret-cases)"; put "$WITHCASES" "$R/.claude/skills"; put "$WITHCASES" "$R/.agents/skills"
out="$(inst "$R")"
[[ ! -e "$R/.claude/skills/change-review" && ! -e "$R/.agents/skills/change-review" ]] && grep -qF 'removed retired .claude/skills/change-review' <<<"$out" \
  && ok "an unmodified earlier version with its acceptance reference is removed whole" || bad "an unmodified earlier version with its acceptance reference is removed whole"

R="$(newproj ret-kept)"; put "$WITHCASES" "$R/.claude/skills"; put "$WITHCASES" "$R/.agents/skills"
printf 'local note\n' > "$R/.claude/skills/change-review/references/notes.md"
printf '\n### CR-999 本地補充\n' >> "$R/.agents/skills/change-review/references/acceptance-cases.md"
l1="$(listing "$R/.claude/skills/change-review")"; l2="$(listing "$R/.agents/skills/change-review")"
out="$(inst "$R")"
[[ -n "$l1" && "$(listing "$R/.claude/skills/change-review")" == "$l1" && -f "$R/.claude/skills/change-review/references/acceptance-cases.md" ]] \
  && ok "a directory with an added local file is kept whole, its acceptance reference included" || bad "a directory with an added local file is kept whole, its acceptance reference included"
[[ -n "$l2" && "$(listing "$R/.agents/skills/change-review")" == "$l2" ]] && ok "a directory whose acceptance reference was modified is kept whole" || bad "a directory whose acceptance reference was modified is kept whole"
rep1="$(grep -F 'skills/change-review' <<<"$out")"
grep -qF 'left .claude/skills/change-review in place' <<<"$rep1" && grep -qF 'left .agents/skills/change-review in place' <<<"$rep1" \
  && grep -qF 'change-design-review and change-impl-review replace it' <<<"$rep1" && grep -qF 'can still be triggered' <<<"$rep1" \
  && ok "a kept copy is reported with both replacing skills" || bad "a kept copy is reported with both replacing skills"
out="$(inst "$R")"
[[ "$(listing "$R/.claude/skills/change-review")" == "$l1" && "$(listing "$R/.agents/skills/change-review")" == "$l2" ]] \
  && [[ "$(grep -F 'skills/change-review' <<<"$out")" == "$rep1" ]] && ! grep -qF 'removed retired' <<<"$out" \
  && ok "a second run removes nothing and repeats the same report" || bad "a second run removes nothing and repeats the same report"

R="$(newproj ret-edited)"; put "$NEWEST" "$R/.claude/skills"; printf '\nlocal edit\n' >> "$R/.claude/skills/change-review/SKILL.md"
out="$(inst "$R")"
[[ -f "$R/.claude/skills/change-review/SKILL.md" ]] && grep -qF 'left .claude/skills/change-review in place' <<<"$out" \
  && ok "a locally edited SKILL.md keeps the whole directory" || bad "a locally edited SKILL.md keeps the whole directory"

R="$(newproj ret-link)"; mkdir -p "$TMPROOT/outside"; put "$NEWEST" "$TMPROOT/outside"; mkdir -p "$R/.claude/skills"
ln -s "$TMPROOT/outside/change-review" "$R/.claude/skills/change-review"
out="$(inst "$R")"
[[ -L "$R/.claude/skills/change-review" && -f "$TMPROOT/outside/change-review/SKILL.md" ]] && grep -qF 'left .claude/skills/change-review in place' <<<"$out" \
  && grep -qF 'symlink' <<<"$out" && ok "nothing is removed through a symbolic link" || bad "nothing is removed through a symbolic link"

R="$(newproj roles-old)"; mkdir -p "$R/.agent-handoff"
printf 'review:\n  harness: codex\n  prompt: "$change-review {change}：第 {round} 輪"\n' > "$R/.agent-handoff/roles.yaml"; cp "$R/.agent-handoff/roles.yaml" "$TMPROOT/roles.before"
out="$(inst "$R")"
grep -F 'roles.yaml' <<<"$out" | grep -qF 'change-impl-review' && cmp -s "$R/.agent-handoff/roles.yaml" "$TMPROOT/roles.before" \
  && ok "roles.yaml that calls change-review is reported with change-impl-review and left unchanged" || bad "roles.yaml that calls change-review is reported with change-impl-review and left unchanged"
# codex-split-change-review-r01/F-02: every shipped call syntax of the earlier name is reported; near names are not.
for form in '$change-review' '/change-review' '/skill:change-review'; do
  R="$(newproj "roles-form-$(tr -c 'a-z' 'x' <<<"$form")")"; mkdir -p "$R/.agent-handoff"
  printf 'review:\n  prompt: "%s {change}"\n' "$form" > "$R/.agent-handoff/roles.yaml"; cp "$R/.agent-handoff/roles.yaml" "$TMPROOT/roles.form"
  out="$(inst "$R")"
  grep -F 'calls change-review' <<<"$out" | grep -qF 'change-impl-review' && cmp -s "$R/.agent-handoff/roles.yaml" "$TMPROOT/roles.form" \
    && ok "roles.yaml calling $form is reported and left unchanged" || bad "roles.yaml calling $form is reported and left unchanged"
done
for form in '/skill:change-impl-review' '$change-review-extra' '/skill:change-reviewer'; do
  R="$(newproj "roles-near-$(tr -c 'a-z' 'x' <<<"$form")")"; mkdir -p "$R/.agent-handoff"
  printf 'review:\n  prompt: "%s {change} .agent-handoff/{change}/reviews/ {report}"\n' "$form" > "$R/.agent-handoff/roles.yaml"
  out="$(inst "$R")"
  grep -qF 'calls change-review' <<<"$out" && bad "roles.yaml calling $form gives no earlier-name warning" || ok "roles.yaml calling $form gives no earlier-name warning"
done
# codex-split-change-review-r01/F-01: a shipped earlier review prompt renamed only still lacks what a loop round needs.
for line in 35 75; do
  R="$(newproj "roles-renamed-$line")"; mkdir -p "$R/.agent-handoff"
  oldp="$(git -C "$ROOT" show a86fcfa:template/common/skills/agent-handoff/roles.example.yaml | sed -n "${line}p" | sed 's/^#   /  /; s/change-review/change-impl-review/')"
  printf 'review:\n  harness: codex\n%s\n' "$oldp" > "$R/.agent-handoff/roles.yaml"; cp "$R/.agent-handoff/roles.yaml" "$TMPROOT/roles.renamed"
  out="$(inst "$R")"
  w="$(grep -A2 -F 'review prompt' <<<"$out")"
  grep -qF '.agent-handoff/{change}/reviews/' <<<"$w" && grep -qF '{report}' <<<"$w" && grep -qF 'roles.example.yaml' <<<"$w" \
    && cmp -s "$R/.agent-handoff/roles.yaml" "$TMPROOT/roles.renamed" && ! grep -qF 'calls change-review' <<<"$out" \
    && ok "a shipped earlier review prompt renamed only (line $line) is reported as missing the report directory and {report}" \
    || bad "a shipped earlier review prompt renamed only (line $line) is reported as missing the report directory and {report}"
done
# codex-split-change-review-r02/F-01: only real role prompts count — not comments, not other roles' prompts.
EXP="$(grep -E '^  prompt: "\$change-impl-review' "$COMMON/skills/agent-handoff/roles.example.yaml")"
R="$(newproj roles-comment)"; mkdir -p "$R/.agent-handoff"
printf '# old migration note: /skill:change-review\nreview:\n  harness: codex\n%s\n' "$EXP" > "$R/.agent-handoff/roles.yaml"
out="$(inst "$R")"
grep -qF 'calls change-review' <<<"$out" || grep -qF 'review prompt' <<<"$out" \
  && bad "an earlier name only in a comment gives no warning" || ok "an earlier name only in a comment gives no warning"
R="$(newproj roles-other-role)"; mkdir -p "$R/.agent-handoff"
printf 'implement:\n  harness: claude\n  prompt: "/openspec-apply-change {change}，之後由 $change-impl-review 審查"\nreview:\n  harness: codex\n%s\n' "$EXP" > "$R/.agent-handoff/roles.yaml"
out="$(inst "$R")"
grep -qF 'review prompt' <<<"$out" && bad "another role's prompt mentioning change-impl-review gives no missing-part warning" \
  || ok "another role's prompt mentioning change-impl-review gives no missing-part warning"
R="$(newproj roles-review-missing)"; mkdir -p "$R/.agent-handoff"
printf 'review:\n  harness: claude\n  prompt: "/change-impl-review {change} commit {head}"\n' > "$R/.agent-handoff/roles.yaml"
out="$(inst "$R")"; w="$(grep -A4 -F 'review prompt' <<<"$out")"
grep -qF 'Claude Code' <<<"$w" && grep -qF '/skill:' <<<"$w" && grep -qF 'scripts/handoff/README.md' <<<"$w" \
  && ok "the missing-part warning says how to convert the example for each tool" || bad "the missing-part warning says how to convert the example for each tool"
# codex-split-change-review-r03/F-01: the role checks are warnings only — they never stop the install or miss a match.
R="$(newproj roles-unreadable)"; mkdir -p "$R/.agent-handoff"
printf 'review:\n  prompt: "$change-review {change}"\n' > "$R/.agent-handoff/roles.yaml"; cp "$R/.agent-handoff/roles.yaml" "$TMPROOT/roles.unread"
chmod 000 "$R/.agent-handoff/roles.yaml"
out="$(inst "$R")"; rc=$?
mode="$(ls -l "$R/.agent-handoff/roles.yaml" | cut -c1-10)"; chmod 644 "$R/.agent-handoff/roles.yaml"
[[ "$rc" == 0 ]] && grep -qF 'Done. Installed profiles' <<<"$out" && grep -qF '無法檢查 .agent-handoff/roles.yaml' <<<"$out" \
  && [[ "$mode" == '----------' ]] && cmp -s "$R/.agent-handoff/roles.yaml" "$TMPROOT/roles.unread" \
  && ok "an unreadable roles.yaml is reported as not checked, the install completes and the file is untouched" \
  || bad "an unreadable roles.yaml is reported as not checked, the install completes and the file is untouched ($rc)"
# codex-split-change-review-r04/F-01: a roles.yaml that is not a regular file (a named pipe with no writer) is not read.
R="$(newproj roles-fifo)"; mkdir -p "$R/.agent-handoff"; mkfifo "$R/.agent-handoff/roles.yaml"
( inst "$R" > "$TMPROOT/fifo.out" 2>&1; echo "rc=$?" >> "$TMPROOT/fifo.out" ) & fpid=$!
for _ in $(seq 1 60); do kill -0 "$fpid" 2>/dev/null || break; sleep 0.5; done
killtree() { local c; for c in $(pgrep -P "$1" 2>/dev/null); do killtree "$c"; done; kill "$1" 2>/dev/null; }
if kill -0 "$fpid" 2>/dev/null; then killtree "$fpid"; hung=1; else hung=0; fi
wait "$fpid" 2>/dev/null
[[ "$hung" == 0 ]] && grep -qx 'rc=0' "$TMPROOT/fifo.out" && grep -qF 'Done. Installed profiles' "$TMPROOT/fifo.out" \
  && grep -qF '無法檢查 .agent-handoff/roles.yaml' "$TMPROOT/fifo.out" && [[ -p "$R/.agent-handoff/roles.yaml" ]] \
  && ok "a named-pipe roles.yaml is not read: one warning, the install completes within 30 s, the pipe stays" \
  || bad "a named-pipe roles.yaml is not read: one warning, the install completes within 30 s, the pipe stays (hung=$hung)"
R="$(newproj roles-long)"; mkdir -p "$R/.agent-handoff"
{ printf 'review:\n  prompt: "$change-review {change}"\nfinish:\n  prompt: "'; head -c 1048576 /dev/zero | tr '\0' 'x'; printf '"\n'; } > "$R/.agent-handoff/roles.yaml"
out="$(inst "$R")"; rc=$?
[[ "$rc" == 0 ]] && grep -qF 'calls change-review' <<<"$out" && ok "an earlier review call is still reported when a 1 MiB prompt follows it" \
  || bad "an earlier review call is still reported when a 1 MiB prompt follows it ($rc)"
R="$(newproj roles-new)"; mkdir -p "$R/.agent-handoff"
grep -E '^(#   |  )prompt: "(\$|/skill:)change-impl-review' "$COMMON/skills/agent-handoff/roles.example.yaml" | sed 's/^#   /  /' | head -1 \
  | { printf 'review:\n  harness: codex\n'; cat; } > "$R/.agent-handoff/roles.yaml"
out="$(inst "$R")"
grep -qF 'review prompt' <<<"$out" || grep -F 'roles.yaml' <<<"$out" | grep -qF 'change-impl-review' \
  && bad "a review prompt copied from the example gives no warning" || ok "a review prompt copied from the example gives no warning"
R="$(newproj roles-none)"
out="$(inst "$R")"
! grep -F 'roles.yaml' <<<"$out" | grep -qF 'change-impl-review' && ! grep -qF 'review prompt' <<<"$out" && grep -qF '$change-impl-review' "$R/.agent-handoff/roles.yaml" \
  && ! grep -qE '(\$|/)change-review' "$R/.agent-handoff/roles.yaml" && ok "without roles.yaml there is no warning and the example uses change-impl-review" \
  || bad "without roles.yaml there is no warning and the example uses change-impl-review"

echo
[[ $fail -eq 0 ]] && { echo "PASS"; exit 0; } || { echo "FAIL"; exit 1; }
