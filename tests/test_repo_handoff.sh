#!/usr/bin/env bash
# Checks the GitHub entry skills and the installer’s guidance retirement.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMMON="$ROOT/template/common"
ISSUE_SKILL="$COMMON/skills/repo-issue"
PR_SKILL="$COMMON/skills/repo-pr"
PR_REPLY="$PR_SKILL/references/reply.md"
PR_GH="$PR_SKILL/references/tool-gh.md"
ISSUE_GH="$ISSUE_SKILL/references/tool-gh.md"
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
# The attribution trailer block, identical in git-commit-writer, repo-issue and repo-pr.
trailer_of() { awk '/<!-- attribution-trailers:start/{f=1} f; /<!-- attribution-trailers:end/{f=0}' "$1" 2>/dev/null; }

# ── 1.2 Retired identity script: not shipped, not required, not called ───────
echo "1.2 retired identity script"
[[ ! -e "$COMMON/$LEGACY" ]] && ok "template no longer ships $LEGACY" || bad "template no longer ships $LEGACY"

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

# The retired script is a managed artifact: remove it (a modified copy: tests/test_retired_cleanup.sh).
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
if [[ -n "$(frame_of "$ISSUE_SKILL/SKILL.md")" ]] && diff <(frame_of "$ISSUE_SKILL/SKILL.md") <(frame_of "$PR_SKILL/SKILL.md") >/dev/null; then
  ok "repo-issue and repo-pr hold an identical shared frame"
else
  bad "repo-issue and repo-pr hold an identical shared frame"
fi
echo "split-change-review 4.3 review identity is held in three places"
rid3() { awk '/<!-- review-identity:start/{f=1} f; /<!-- review-identity:end/{f=0}' "$1" 2>/dev/null; }
r_pr="$(rid3 "$PR_REPLY")"
[[ -n "$r_pr" ]] && grep -qF 'keep identical in repo-pr, change-design-review and change-impl-review' <<<"$r_pr" \
  && [[ "$r_pr" == "$(rid3 "$COMMON/skills/change-design-review/SKILL.md")" && "$r_pr" == "$(rid3 "$COMMON/skills/change-impl-review/SKILL.md")" ]] \
  && ok "repo-pr, change-design-review and change-impl-review hold identical review-identity blocks" \
  || bad "repo-pr, change-design-review and change-impl-review hold identical review-identity blocks"

# ── simplify-post-format-and-trailers ────────────────────────────────────────
# Maps to openspec/changes/simplify-post-format-and-trailers specs/attribution-trailers.
COMMIT_WRITER="$COMMON/skills/git-commit-writer/SKILL.md"
echo "SPT-1 one shared attribution trailer block"
ref_block="$(trailer_of "$COMMIT_WRITER")"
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

# ── neutralize-repo-skills 2.1: single-file retirement ──
echo "NRS-2.1 retired single files"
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
  for p in .agents/rules/repo-handoff.md .agents/rules/github-handoff.md .claude/rules/github-handoff.md docs/repo-handoff.md; do
    [[ ! -e "$TG/$p" ]] && ok "custom or changed $p is removed on $root install" || bad "custom or changed $p is removed on $root install"
  done
  [[ -L "$TG/docs/repo-handoff" && -L "$TG/docs/diagrams/github-handoff.svg" ]] \
    && shipped_at newest template/common/docs/repo-handoff/README.md | cmp -s - "$TG/docs/repo-handoff/README.md" \
    && shipped_at newest template/common/docs/repo-handoff/diagrams/repo-handoff.svg | cmp -s - "$TG/docs/repo-handoff/diagrams/repo-handoff.svg" \
    && shipped_at newest template/common/docs/diagrams/github-handoff.svg | cmp -s - "$TG/docs/diagrams/github-handoff.svg" \
    || bad "symlinks and guidance reached through them are preserved"
  for p in docs/diagrams/github-handoff.svg docs/repo-handoff/README.md docs/repo-handoff/diagrams/repo-handoff.svg; do
    log_of "$TG" | grep -F "left $p in place" | grep -qF 'guidance is retired' || bad "linked $p is reported as retired"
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
        log_of "$TG" | grep -F "left $provider/rules/$rule in place" | grep -qE "$linked_provider/rules is a symlink|needed by symlink $linked_provider/rules" \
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
        log_of "$TG" | grep -F "left $kept_path in place" | grep -qE "$alias_path is a symlink|needed by symlink $alias_path" \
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
      log_of "$TG" | grep -F "left $kept_path in place" | grep -qE "$alias_path is a symlink|needed by symlink $alias_path" \
        || bad "$pass install reports $kept_path with its protecting link"
    done
  done <<'ALIASES'
docs/repo-handoff/README.md docs/repo-handoff.md
docs/repo-handoff/diagrams/repo-handoff.svg docs/diagrams/repo-handoff.svg
ALIASES
  [[ ! -e "$TG/docs/github-handoff.md" && ! -e "$TG/docs/diagrams/github-handoff.svg" ]] \
    || bad "$pass install retires the unrelated original and the custom diagram"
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

# ── neutralize-repo-skills 4.1: repo-issue names actions; the tool references hold the commands ──
echo "NRS-4.1 repo-issue actions and tool references"
IT="$(new_target)"; run_install "$IT"
[[ -s "$IT/.claude/skills/repo-issue/references/tool-gh.md" && -s "$IT/.claude/skills/repo-issue/references/tool-github-mcp.md" ]] \
  && ok "both repo-issue tool references are installed" || bad "both repo-issue tool references are installed"

# ── neutralize-repo-skills 4.2: repo-pr names actions; the tool references hold the commands ──
echo "NRS-4.2 repo-pr actions and tool references"
[[ -s "$IT/.claude/skills/repo-pr/references/tool-gh.md" && -s "$IT/.claude/skills/repo-pr/references/tool-github-mcp.md" ]] \
  && ok "both repo-pr tool references are installed" || bad "both repo-pr tool references are installed"

# ── neutralize-repo-skills 5.2: repo-pr uses the same block; the resolved target is the base ──
echo "NRS-5.2 repo-pr target and tool"
tt_of() { awk '/<!-- target-and-tool:start/{f=1} f; /<!-- target-and-tool:end/{f=0}' "$1" 2>/dev/null; }
[[ -n "$(tt_of "$ISSUE_SKILL/SKILL.md")" && "$(tt_of "$ISSUE_SKILL/SKILL.md")" == "$(tt_of "$PR_SKILL/SKILL.md")" ]] \
  && ok "the two target-and-tool blocks are byte-identical and non-empty" || bad "the two target-and-tool blocks are byte-identical and non-empty"

# ── neutralize-repo-skills 6.2: Issue progress comments are confirmed from the returned URL ──
echo "NRS-6.2 repo-issue progress comments"
# One assertion over the three installed places that state the rule.
c62="$(new_target)"; run_install "$c62"; incons=""
grep -qF 'returned URL names the target' "$c62/.claude/skills/repo-issue/references/issue-lifecycle.md" && grep -qF 'returned-url' "$c62/.claude/skills/repo-issue/SKILL.md" || incons="$incons skill"
grep -qF 'progress comment is confirmed by its returned URL (`returned-url`)' "$c62/.claude/agents/repo-issue-agent.md" || incons="$incons agent"
{ grep -qF 'at the level the skill defines' "$c62/docs/agent-protocol.md" && ! grep -qF 'read the result back afterward' "$c62/docs/agent-protocol.md"; } || incons="$incons protocol"
[[ -z "$incons" ]] && ok "installed skill, agent and protocol agree on progress comments" || bad "installed skill, agent and protocol agree on progress comments (differs:$incons)"

# ── neutralize-repo-skills 6.3: PR Changes and progress replies are confirmed from the returned URL ──
echo "NRS-6.3 repo-pr reply confirmation levels"
c63="$(new_target)"; run_install "$c63"; incons=""
grep -qF '| Changes reply (fix report) | Returned result |' "$c63/.claude/skills/repo-pr/references/reply.md" && grep -qF 'returned-url' "$c63/.claude/skills/repo-pr/SKILL.md" || incons="$incons skill"
grep -qF 'Changes or progress reply is confirmed by its returned URL (`returned-url`)' "$c63/.claude/agents/repo-pr-agent.md" || incons="$incons agent"
{ grep -qF 'at the level the skill defines' "$c63/docs/agent-protocol.md" && ! grep -qF 'read the result back afterward' "$c63/docs/agent-protocol.md"; } || incons="$incons protocol"
[[ -z "$incons" ]] && ok "installed skill, agent and protocol agree on fix reports" || bad "installed skill, agent and protocol agree on fix reports (differs:$incons)"

# ── neutralize-repo-skills 3.5: the resolver ships byte-identical in both skills ──
echo "NRS-3.5 resolver copies"
RI="$COMMON/shared-scripts/resolve-repo"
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

IS="$ISSUE_SKILL/SKILL.md"
echo "IWQ-5.2 create gives a triage label and records native blockers"
[[ "$(frame_of "$ISSUE_SKILL/SKILL.md")" == "$(frame_of "$PR_SKILL/SKILL.md")" ]] && ok "shared-frame is identical in repo-issue and repo-pr" || bad "shared-frame is identical in repo-issue and repo-pr"
echo "IWQ-6.3 Closes is written only where eligibility holds"
PS="$PR_SKILL/SKILL.md"
[[ "$(frame_of "$IS")" == "$(frame_of "$PS")" ]] && ok "shared-frame stays identical" || bad "shared-frame stays identical"
echo "IWQ-7.1 repo-issue-agent accepts the queue operations"
RIA_CL="$COMMON/.claude/agents/repo-issue-agent.md"; RIA_CX="$COMMON/.codex/agents/repo-issue-agent.toml"
ops_of() { grep -oE '^operation=<[^>]*>' "$1" 2>/dev/null; }
[[ -n "$(ops_of "$RIA_CL")" && "$(ops_of "$RIA_CL")" == "$(ops_of "$RIA_CX")" ]] && ok "Claude and Codex repo-issue-agent list the same operations" || bad "Claude and Codex repo-issue-agent list the same operations"
cl_body="$(awk '/^---$/{c++; next} c>=2' "$RIA_CL" | sed '/./,$!d')"
cx_body="$(awk '/^developer_instructions = /{f=1; next} f && /^'"'''"'$/{exit} f' "$RIA_CX")"
[[ -n "$cl_body" && "$cl_body" == "$cx_body" ]] && ok "Claude and Codex repo-issue-agent bodies are identical" || bad "Claude and Codex repo-issue-agent bodies are identical"

echo "CETT closing-event time tolerance (closing-event-time-tolerance)"
# Regression (passes before and after): the two gh sections stay identical.
[[ -n "$(ref_action "$ISSUE_GH" issue.closer)" && "$(ref_action "$ISSUE_GH" issue.closer)" == "$(ref_action "$PR_GH" issue.closer)" ]] && ok "the two tool-gh.md issue.closer sections are identical" || bad "the two tool-gh.md issue.closer sections are identical"

echo "RRI-3.1 single-source resolve-repo distribution"
RES_SRC="$COMMON/shared-scripts/resolve-repo"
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
RPA_CL="$COMMON/.claude/agents/repo-pr-agent.md"; RPA_CX="$COMMON/.codex/agents/repo-pr-agent.toml"
pr_cl_body="$(awk '/^---$/{c++; next} c>=2' "$RPA_CL" | sed '/./,$!d')"
pr_cx_body="$(awk '/^developer_instructions = /{f=1; next} f && /^'"'''"'$/{exit} f' "$RPA_CX")"
[[ -n "$pr_cl_body" && "$pr_cl_body" == "$pr_cx_body" ]] \
  && ok "Claude and Codex repo-pr-agent bodies are identical" \
  || bad "Claude and Codex repo-pr-agent bodies are identical"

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
