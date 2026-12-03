#!/usr/bin/env bash
# Verifies the change-impl-review skill's structure and installation: its frontmatter,
# the review-identity block, its references, its diagram and
# the installer's warnings for role prompts that name the earlier change-review skill.
# Maps to openspec/changes/split-change-review specs change-impl-review and change-review.
#
# Structure and installer behaviour only: no assertion checks the skill's wording (Issue #25 experiment).
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMMON="$ROOT/template/common"
DIR="$COMMON/skills/change-impl-review"
SKILL="$DIR/SKILL.md"
PR_REPLY="$COMMON/skills/repo-pr/references/reply.md"
EXAMPLES="$DIR/references/examples.md"
SVG="$DIR/references/implementation-review-flow.svg"
fail=0
ok()  { printf '  ok   %s\n' "$1"; }
bad() { printf '  FAIL %s\n' "$1"; fail=1; }
has() { grep -Fq -- "$2" "$1" 2>/dev/null; }
want() { if has "$1" "$2"; then ok "$3"; else bad "$3"; fi; }
block() { awk -v s="<!-- $2:start" -v e="<!-- $2:end" 'index($0,s){f=1} f; index($0,e){f=0}' "$1" 2>/dev/null; }

echo "3.1 skill and review identity"
[[ -f "$SKILL" ]] && ok "skill source exists" || bad "skill source exists"
grep -qE '^name: change-impl-review$' "$SKILL" 2>/dev/null && ok "frontmatter name is change-impl-review" || bad "frontmatter name is change-impl-review"
grep -qE '^description:' "$SKILL" 2>/dev/null && ok "skill has a description" || bad "skill has a description"
rid="$(block "$SKILL" review-identity | sed 1d)"
[[ -n "$rid" ]] && diff <(printf '%s\n' "$rid") <(block "$PR_REPLY" review-identity | sed 1d) >/dev/null \
  && ok "review-identity block body is identical to repo-pr's" || bad "review-identity block body is identical to repo-pr's"

echo "references"
for ref in $(grep -oE '\]\(references/[A-Za-z0-9._-]+' "$SKILL" 2>/dev/null | sed 's/^](//' | sort -u); do
  [[ -f "$DIR/$ref" ]] && ok "linked $ref exists" || bad "linked $ref exists"
done
for ref in checklist.md examples.md implementation-review-flow.svg; do
  grep -qF "references/$ref" "$SKILL" && ok "skill links references/$ref" || bad "skill links references/$ref"
done

echo "3.7 diagram"
[[ -f "$SVG" ]] && ok "diagram exists beside the skill" || bad "diagram exists beside the skill"
if command -v xmllint >/dev/null 2>&1; then xmllint --noout "$SVG" 2>/dev/null && ok "diagram is well-formed XML" || bad "diagram is well-formed XML"; fi
for t in '<title' '<desc'; do want "$SVG" "$t" "diagram has '$t'"; done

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

echo "5.2 role prompts that name the earlier change-review skill"
# The earlier skill directory itself is covered by tests/test_retired_cleanup.sh.
inst() { bash "$ROOT/scripts/skills/install.sh" --target "$1" 2>&1; }
newproj() { local d="$TMPROOT/$1"; git init -q -b main "$d"; printf '%s\n' "$d"; }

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
