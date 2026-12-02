#!/usr/bin/env bash
# Contract test for the project-owned OpenSpec local completion workflow.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ORCHESTRATOR="$ROOT/template/common/skills/openspec-commit/SKILL.md"
CLAUDE_ENTRYPOINT="$ROOT/template/common/.claude/commands/opsx/commit.md"
ANTIGRAVITY_ENTRYPOINT="$ROOT/template/common/.agents/workflows/opsx-commit.md"
COMMIT_SKILL="$ROOT/template/common/skills/git-commit-writer/SKILL.md"
COMMIT_AGENT="$ROOT/template/common/.claude/agents/git-commit-writer-agent.md"
CODEX_COMMIT_AGENT="$ROOT/template/common/.codex/agents/git-commit-writer-agent.toml"
fail=0
section="${1:-all}"

ok() { printf '  ok   %s\n' "$1"; }
bad() { printf '  FAIL %s\n' "$1"; fail=1; }

require_text() {
  local file="$1" text="$2" label="$3"
  grep -Fq "$text" "$file" && ok "$label" || bad "$label"
}

forbid_text() {
  local file="$1" text="$2" label="$3"
  grep -Fq "$text" "$file" && bad "$label" || ok "$label"
}

line_of() {
  grep -nF "$2" "$1" | head -1 | cut -d: -f1
}

run_section() {
  [[ "$section" == "all" || "$section" == "$1" ]]
}

if run_section orchestrator; then
printf 'openspec-commit orchestration\n'
require_text "$ORCHESTRATOR" 'openspec-archive-change' "portable archive capability named"
require_text "$ORCHESTRATOR" 'archive_path' "exact archive path retained"
require_text "$ORCHESTRATOR" 'Do not pass a spawn `model` or `reasoning_effort`' "native agents keep configured runtime"
[[ "$(grep -Fc 'Do not pass a spawn `model` or `reasoning_effort`' "$ORCHESTRATOR")" -eq 2 ]] \
  && ok "both native subagents keep configured runtime" || bad "both native subagents keep configured runtime"
forbid_text "$ORCHESTRATOR" 'ls -t openspec/changes/archive/' "no newest-archive rediscovery"

printf '\nprovider boundaries\n'
require_text "$ORCHESTRATOR" '.claude/commands/opsx/archive.md' "Claude native alias documented"
require_text "$ORCHESTRATOR" '.codex/skills/openspec-archive-change/' "Codex skill path documented"
require_text "$ORCHESTRATOR" '.agent/workflows/opsx-archive.md' "Antigravity native alias documented"
require_text "$ORCHESTRATOR" '.agents/skills/' "project-owned shared skill root documented"
require_text "$ORCHESTRATOR" 'Do not invoke both' "provider aliases cannot double-run an action"
require_text "$ORCHESTRATOR" 'Claude Code and Codex MUST NOT silently fall back' "known providers cannot silently use skills"
require_text "$ORCHESTRATOR" 'provider-native `doc-updater-agent`' "documentation agent route is explicit"
require_text "$ORCHESTRATOR" 'provider-native `git-commit-writer-agent`' "commit agent route is explicit"
require_text "$ORCHESTRATOR" 'Every other provider' "other providers use default route"
require_text "$ORCHESTRATOR" '.agents/skills/doc-updater/' "portable documentation fallback path named"
require_text "$ORCHESTRATOR" '.agents/skills/git-commit-writer/' "portable commit fallback path named"
forbid_text "$ORCHESTRATOR" '**Codex and Antigravity:**' "Codex is not grouped with skill-only provider"

printf '\nprovider entrypoints\n'
require_text "$CLAUDE_ENTRYPOINT" 'argument-hint: "[change-name]"' "Claude advertises optional change name"
require_text "$CLAUDE_ENTRYPOINT" '$ARGUMENTS' "Claude forwards command arguments"
require_text "$CLAUDE_ENTRYPOINT" 'unchanged' "Claude preserves command arguments"
require_text "$CLAUDE_ENTRYPOINT" 'exactly once' "Claude delegates exactly once"
require_text "$CLAUDE_ENTRYPOINT" 'Do not run archive' "Claude forbids duplicate completion actions"

require_text "$ANTIGRAVITY_ENTRYPOINT" '/opsx-commit' "Antigravity uses its flat command name"
require_text "$ANTIGRAVITY_ENTRYPOINT" 'pass it unchanged' "Antigravity preserves optional change name"
require_text "$ANTIGRAVITY_ENTRYPOINT" 'exactly once' "Antigravity delegates exactly once"
require_text "$ANTIGRAVITY_ENTRYPOINT" 'Do not run archive' "Antigravity forbids duplicate completion actions"
require_text "$ANTIGRAVITY_ENTRYPOINT" '.agents/skills/openspec-commit/SKILL.md' "Antigravity names the project skill fallback"
require_text "$ANTIGRAVITY_ENTRYPOINT" 'current context' "Antigravity fallback stays in context"
forbid_text "$ANTIGRAVITY_ENTRYPOINT" 'Skill tool' "Antigravity avoids Claude Skill tool terminology"
forbid_text "$ANTIGRAVITY_ENTRYPOINT" 'opsx:apply' "Antigravity avoids Claude command syntax"
fi

if run_section commit-writer; then
printf '\ngit-commit-writer boundary\n'
for file in "$COMMIT_SKILL" "$COMMIT_AGENT"; do
  require_text "$file" 'archive_path and change_id are provided' "$(basename "$file") explicit context is primary"
  require_text "$file" 'git add -A' "$(basename "$file") stages changes"
  require_text "$file" 'git diff --cached --quiet' "$(basename "$file") guards empty staged diff"
  require_text "$file" 'git diff --cached --name-only' "$(basename "$file") reads final staged paths"
  require_text "$file" '### Standalone context resolution' "$(basename "$file") names standalone resolution boundary"
  require_text "$file" 'feature/<change-id>' "$(basename "$file") requires exact feature branch evidence"
  require_text "$file" 'openspec/changes/<change-id>/' "$(basename "$file") requires exact active path evidence"
  require_text "$file" 'openspec/changes/archive/<archive-directory>/' "$(basename "$file") requires exact archive path evidence"
  require_text "$file" 'A sole active change without either association is not context.' "$(basename "$file") ignores a sole unrelated active change"
  require_text "$file" 'The number of active changes does not create an association.' "$(basename "$file") separates candidate count from association"
  require_text "$file" 'Zero associated candidates' "$(basename "$file") defines unscoped fallback"
  require_text "$file" 'One associated candidate' "$(basename "$file") defines associated context"
  require_text "$file" 'Multiple associated candidates' "$(basename "$file") guards ambiguity"
  require_text "$file" 'Re-run `git add -A`' "$(basename "$file") restages on retry"
  add_line="$(line_of "$file" 'git add -A')"
  diff_line="$(line_of "$file" 'git diff --cached --stat')"
  if [[ -n "$add_line" && -n "$diff_line" ]] && (( add_line < diff_line )); then
    ok "$(basename "$file") stages before reading cached diff"
  else
    bad "$(basename "$file") stages before reading cached diff"
  fi
  standalone_line="$(line_of "$file" '### Standalone context resolution')"
  if [[ -n "$add_line" && -n "$standalone_line" ]] && (( add_line < standalone_line )); then
    ok "$(basename "$file") stages before standalone resolution"
  else
    bad "$(basename "$file") stages before standalone resolution"
  fi
done

require_text "$COMMIT_SKILL" 'ask the user to select one' "portable skill asks on associated ambiguity"
require_text "$COMMIT_AGENT" 'stop and list them' "Claude agent stops on associated ambiguity"
fi

REFS="$ROOT/template/common/skills/openspec-commit/references"
EXAMPLES="$REFS/examples.md"
LOCAL_DOC="$ROOT/docs/workflow/local-development.md"
instr() { grep -vE '^- (禁止|Forbidden)：|^\| ' "$1" 2>/dev/null; }   # instructions, not prohibitions or tables

if run_section delivery; then
if instr "$ORCHESTRATOR" | grep -qE 'gh pr create|gh pr merge|gh pr close|gh issue close|--force|--no-verify|--delete-branch'; then
  bad "instructions never create, merge, close, force or bypass hooks"
else
  ok "instructions never create, merge, close, force or bypass hooks"
fi

require_text "$ORCHESTRATOR" '## Stage outcomes' "stage outcomes are reported separately"

printf '\nreferences (1.1)\n'
require_text "$ORCHESTRATOR" 'references/examples.md' "skill links its examples"
printf '\nentrypoints stay thin (3.2)\n'
for f in "$CLAUDE_ENTRYPOINT" "$ANTIGRAVITY_ENTRYPOINT"; do
  if grep -qE 'git push|repo-pr|gh pr' "$f"; then bad "$(basename "$f") adds no delivery logic"; else ok "$(basename "$f") adds no delivery logic"; fi
done
fi

if run_section references; then
# ── preserve-github-commit-references (Issue #19) ────────────────────────────
# Maps to openspec/changes/preserve-github-commit-references specs.
printf '\ncommit references: writer policy (1.1 / 1.2)\n'
for f in "$COMMIT_SKILL" "$COMMIT_AGENT" "$CODEX_COMMIT_AGENT"; do
  b="$(basename "$f")"
  require_text "$f" 'github_references=' "$b accepts confirmed GitHub references"
  require_text "$f" 'Refs: #19, #20' "$b shows the Refs line"
  require_text "$f" 'never `Closes` or `Fixes`' "$b forbids closing keywords"
  require_text "$f" 'directly addressed' "$b limits references to directly addressed work"
  require_text "$f" 'never amend' "$b never rewrites commits for references"
done
require_text "$COMMIT_SKILL" 'commit_repository=' "writer takes the verified commit repository"
require_text "$COMMIT_SKILL" 'host, owner, repository, and number' "writer deduplicates by repository identity"
require_text "$COMMIT_SKILL" 'full HTTPS URL' "other repositories keep full URLs"
require_text "$COMMIT_SKILL" 'background' "background links are excluded"
# codex-commit-refs-r01/F-01: background/dependency targets are dropped only
# when nothing separately confirms them as directly addressed — in every entry.
for f in "$COMMIT_SKILL" "$COMMIT_AGENT" "$CODEX_COMMIT_AGENT" "$ORCHESTRATOR"; do
  b="$(basename "$f")"
  require_text "$f" 'separately confirmed as directly addressed' "$b keeps a separately confirmed direct target"
  grep -qF 'drop background links, `references`, and' "$f" && bad "$b drops background/dependency targets unconditionally" \
    || ok "$b has no unconditional background drop"
  grep -qF '`depends-on` targets are not passed' "$f" && bad "$b withholds dependency targets unconditionally" \
    || ok "$b has no unconditional dependency drop"
done
printf '\ncommit references: callers (2.1 / 2.2)\n'
PR_SKILL_FILE="$ROOT/template/common/skills/repo-pr/SKILL.md"
create4="$(sed -n '/^4\. \*\*Commit, only if/,/^5\. \*\*Push/p' "$PR_SKILL_FILE")"
grep -qF 'Refs:' <<<"$create4" && ok "repo-pr create commit carries Refs" || bad "repo-pr create commit carries Refs"
grep -qF 'the new PR has no number yet' <<<"$create4" && ok "repo-pr create never guesses the new PR number" || bad "repo-pr create never guesses the new PR number"
grep -qF 'never amend' <<<"$create4" && ok "repo-pr create never amends to backfill" || bad "repo-pr create never amends to backfill"
fi

if run_section references-git; then
printf '\ncommit references: real Git trailer placement\n'
RT="$(mktemp -d)"; RG="$RT/r"; git init -q -b main "$RG"
rg() { git -C "$RG" "$@"; }
rg config user.name T; rg config user.email t@example.invalid; rg config commit.gpgsign false
printf 'x\n' > "$RG/a.txt"; rg add a.txt
rg commit -q -F - <<'MSG'
feat(preserve-github-commit-references): keep confirmed references

Pass confirmed direct Issue and PR links to the writer.

Refs: #19, #20, https://github.com/other/project/issues/19
Co-Authored-By: Claude Code <noreply@anthropic.com>
AI-Assisted-By: Claude Opus 5.5
MSG
tr="$(rg log -1 --format=%B | git interpret-trailers --parse | cut -d: -f1 | tr '\n' ' ')"
[[ "$tr" == "Refs Co-Authored-By AI-Assisted-By " ]] && ok "Refs is parsed as a trailer before attribution ($tr)" \
  || bad "Refs is parsed as a trailer before attribution ($tr)"
rg log -1 --format=%B | grep -qiE '^(closes|fixes|resolves)' && bad "message has no closing keyword" || ok "message has no closing keyword"
rm -rf "$RT"
fi

if run_section docs; then
printf '\nlocal development docs (4.1)\n'
[[ -f "$LOCAL_DOC" ]] && ok "local development doc exists" || bad "local development doc exists"
for f in type title description tags; do grep -qE "^$f:" "$LOCAL_DOC" 2>/dev/null && ok "doc frontmatter '$f'" || bad "doc frontmatter '$f'"; done
for s in define implement review finish; do
  # docs/workflow/diagrams/ keeps SVG only (user decision, 2026-11-14): no PNG copy, no PNG link.
  [[ -f "$ROOT/docs/workflow/diagrams/local-development-$s.svg" ]] && ok "diagram $s.svg exists" || bad "diagram $s.svg exists"
  [[ ! -e "$ROOT/docs/workflow/diagrams/local-development-$s.png" ]] && ok "diagram $s keeps no PNG copy" || bad "diagram $s keeps no PNG copy"
  require_text "$LOCAL_DOC" "diagrams/local-development-$s.svg" "doc links $s.svg"
  forbid_text "$LOCAL_DOC" "diagrams/local-development-$s.png" "doc links no $s.png"
  svg="$ROOT/docs/workflow/diagrams/local-development-$s.svg"
  if command -v xmllint >/dev/null 2>&1; then xmllint --noout "$svg" 2>/dev/null && ok "$s.svg is well-formed" || bad "$s.svg is well-formed"; fi
  require_text "$svg" '<title' "$s.svg has a title"
  require_text "$svg" '圖例' "$s.svg has a legend"
done
forbid_text "$LOCAL_DOC" 'work-items/WI-' "doc does not depend on Work Item paths"
require_text "$LOCAL_DOC" '人工發布檢核' "doc keeps manual publication checkpoints"
require_text "$LOCAL_DOC" 'merge' "doc leaves merge to separate authorization"
require_text "$LOCAL_DOC" 'repo-handoff/README.md' "doc links the shared GitHub contract"
require_text "$ROOT/docs/workflow/guide.md" 'local-development.md' "workflow guide links the doc"
require_text "$ROOT/docs/skills/openspec-commit.md" 'local-development.md' "commit playbook links the doc"
forbid_text "$ROOT/template/common/docs/agent-protocol.md" 'local-development' "personal flow stays out of the managed protocol"
[[ ! -e "$ROOT/template/common/docs/workflow/local-development.md" ]] \
  && ok "personal flow is not a managed template" || bad "personal flow is not a managed template"
fi

if run_section install; then
printf '\ninstallation (5.1)\n'
SRC="$ROOT/template/common/skills/openspec-commit"
TI="$(mktemp -d)"; mkdir -p "$TI/repo"; git init -q -b main "$TI/repo"
mkdir -p "$TI/repo/.claude/skills/third-party" "$TI/repo/work-items/WI-20260101-keep"
printf 'third\n' > "$TI/repo/.claude/skills/third-party/SKILL.md"; printf 'keep\n' > "$TI/repo/work-items/WI-20260101-keep/README.md"
bash "$ROOT/scripts/skills/install.sh" --target "$TI/repo" >/dev/null 2>&1
printf 'stale\n' > "$TI/repo/.claude/skills/openspec-commit/references/examples.md" 2>/dev/null
bash "$ROOT/scripts/skills/install.sh" --target "$TI/repo" >/dev/null 2>&1
diff -r "$SRC" "$TI/repo/.claude/skills/openspec-commit" >/dev/null 2>&1 && diff -r "$SRC" "$TI/repo/.agents/skills/openspec-commit" >/dev/null 2>&1 \
  && ok "skill and references reach both skill roots after reinstall" || bad "skill and references reach both skill roots after reinstall"
[[ "$(cat "$TI/repo/.claude/skills/third-party/SKILL.md")" == third && -f "$TI/repo/work-items/WI-20260101-keep/README.md" ]] \
  && ok "third-party skill and Work Item survive" || bad "third-party skill and Work Item survive"
[[ ! -e "$TI/repo/docs/workflow/local-development.md" ]] && ok "personal flow doc is not installed" || bad "personal flow doc is not installed"
rm -rf "$TI"
diff -r "$SRC" "$ROOT/.claude/skills/openspec-commit" >/dev/null 2>&1 && diff -r "$SRC" "$ROOT/.agents/skills/openspec-commit" >/dev/null 2>&1 \
  && ok "repository openspec-commit synchronized" || bad "repository openspec-commit synchronized"
fi

# ── separate-github-contract-from-workflow: only reference locations change ───
printf '\nSCW-5 openspec-commit and git-commit-writer cite no external format document\n'
for f in "$ORCHESTRATOR" "$EXAMPLES" "$COMMIT_SKILL"; do
  if grep -qE 'docs/repo-handoff\.md|contract section|契約第|共用契約' "$f" 2>/dev/null; then
    bad "${f#"$ROOT"/} cites no external format document"
  else
    ok "${f#"$ROOT"/} cites no external format document"
  fi
done

# ── add-agent-handoff-loop: completion inside a handoff loop ────────────────
printf '\nhandoff loop\n'
grep -Fq -- '--role finish' "$ORCHESTRATOR" && ok "completion ends with a finish record" || bad "completion ends with a finish record"

if run_section delegated; then
printf '\ncaller-supplied subject (1.4)\n'
for f in "$COMMIT_SKILL" "$COMMIT_AGENT" "$CODEX_COMMIT_AGENT"; do
  b="$(basename "$f")"
  require_text "$f" 'use it verbatim as the subject line' "$b uses the supplied subject verbatim"
  require_text "$f" 'empty or longer than 72 characters' "$b reports and replaces an invalid subject"
  # codex-rda-r01/F-03: Git's default cleanup strips trailing whitespace from a supplied subject.
  require_text "$f" 'git commit --cleanup=verbatim -m' "$b commits with verbatim cleanup"
  forbid_text "$f" 'git commit -m "<message>' "$b has no default-cleanup commit command"
done
RT="$(mktemp -d)"; git init -q -b main "$RT"
git -C "$RT" config user.name T; git -C "$RT" config user.email t@example.invalid; git -C "$RT" config commit.gpgsign false
subj='fix(add-export): address codex-add-export-r02 '
printf 'x\n' > "$RT/a"; git -C "$RT" add a
git -C "$RT" commit -q --cleanup=verbatim -m "$subj

Repair the export round.

Co-Authored-By: Claude Code <noreply@anthropic.com>
AI-Assisted-By: Claude Opus 5.5"
first="$(git -C "$RT" cat-file commit HEAD | sed -n '/^$/{n;p;q;}')"
[[ "$first" == "$subj" ]] && ok "verbatim cleanup keeps the supplied subject byte for byte" || bad "verbatim cleanup keeps the supplied subject byte for byte ('$first')"
tr="$(git -C "$RT" log -1 --format=%B | git interpret-trailers --parse | cut -d: -f1 | tr '\n' ' ')"
[[ "$tr" == "Co-Authored-By AI-Assisted-By " ]] && ok "verbatim message still parses its trailers ($tr)" || bad "verbatim message still parses its trailers ($tr)"
rm -rf "$RT"

printf '\ndelegated PR replies\n'
f="$ROOT/template/common/skills/change-impl-review/SKILL.md"
dp="$(grep -A4 -F 'repo-pr-agent`' "$f")"
grep -qE 'Posted-By|session ID|Author' <<<"$dp" && bad "$(basename "$(dirname "$f")") delegation names no Posted-By, session ID or Author" \
  || ok "$(basename "$(dirname "$f")") delegation names no Posted-By, session ID or Author"
fi

# ── simplify-post-format-and-trailers ────────────────────────────────────────
# Maps to openspec/changes/simplify-post-format-and-trailers specs/git-commit-writer.
if run_section trailers; then
printf '\nreference evidence reads both post formats (3.3)\n'
for f in "$COMMIT_SKILL" "$COMMIT_AGENT" "$CODEX_COMMIT_AGENT" "$ORCHESTRATOR"; do
  b="$(basename "$(dirname "$f")")/$(basename "$f")"
  for t in '`- Refs #N`' 'Handoff `openspec-change`, `issue`, or `pull-request`' 'Dependencies entries'; do
    require_text "$f" "$t" "$b names reference evidence '$t'"
  done
done
fi

# issue-work-queue 6.1: a '- Closes #N' References line in a PR description is directly addressed work.
oc_refs="$(sed -n '/^Collect the GitHub Issues and PRs this Change directly addresses/,/^Pass the same exact archive context/p' "$ORCHESTRATOR")"
grep -qF -- '`- Refs #N`' <<<"$oc_refs" && grep -qF -- '`- Closes #N`' <<<"$oc_refs" && ok "completion evidence lists both - Refs #N and - Closes #N" || bad "completion evidence lists both - Refs #N and - Closes #N"

printf '\n'
[[ $fail -eq 0 ]] && { echo "PASS"; exit 0; } || { echo "FAIL"; exit 1; }
