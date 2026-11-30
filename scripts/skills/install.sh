#!/usr/bin/env bash
# install.sh — Copy custom skills/rules/workflows into a target project
#
# Usage (from inside the target project):
#   bash /path/to/wk-agent-ops/scripts/skills/install.sh [profile...]
#
# Or with explicit target:
#   bash /path/to/wk-agent-ops/scripts/skills/install.sh --target /path/to/target-project [profile...]
#
# Profiles:
#   (none)   — common only (language-agnostic skills, rules, workflows)
#   python   — common + Python coding style rules + pre-commit hook
#   node     — common + Node.js coding style rules + pre-commit hook
#   jvm      — common + Java/Kotlin mutation testing skills
#   dotnet   — common + .NET mutation testing skills
#
# Examples:
#   bash install.sh                  # common only
#   bash install.sh python           # common + python
#   bash install.sh python node      # common + python + node
#   bash install.sh jvm dotnet       # common + JVM + .NET

set -euo pipefail

SOURCE_REPO="$(cd "$(dirname "$0")/../.." && pwd)"
TEMPLATE="$SOURCE_REPO/template"
COMMON="$TEMPLATE/common"

# Parse --target option and remaining positional args as profiles
TARGET=""
PROFILES=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --target)
      TARGET="$2"; shift 2 ;;
    --target=*)
      TARGET="${1#--target=}"; shift ;;
    -*)
      echo "❌ Unknown option: $1"; exit 1 ;;
    *)
      PROFILES+=("$1"); shift ;;
  esac
done

TARGET="$(cd "${TARGET:-$(pwd)}" && pwd -P)"

# Validate target is a git repository root. Linked worktrees have a .git file,
# so ask Git for the canonical top-level instead of assuming .git is a directory.
if ! GIT_TOPLEVEL="$(git -C "$TARGET" rev-parse --show-toplevel 2>/dev/null)"; then
  echo "❌ Error: $TARGET is not a git repository root"
  exit 1
fi
GIT_TOPLEVEL="$(cd "$GIT_TOPLEVEL" && pwd -P)"
if [[ "$GIT_TOPLEVEL" != "$TARGET" ]]; then
  echo "❌ Error: $TARGET is not a git repository root"
  exit 1
fi

# Discover available profiles (subdirs of template/ excluding common/)
AVAILABLE_PROFILES=()
for d in "$TEMPLATE"/*/; do
  name="$(basename "$d")"
  [[ "$name" != "common" ]] && AVAILABLE_PROFILES+=("$name")
done

# Validate requested profiles
for profile in "${PROFILES[@]+"${PROFILES[@]}"}"; do
  valid=false
  for avail in "${AVAILABLE_PROFILES[@]+"${AVAILABLE_PROFILES[@]}"}"; do
    [[ "$profile" == "$avail" ]] && valid=true && break
  done
  if [[ "$valid" == false ]]; then
    echo "❌ Unknown profile: '$profile'"
    echo "   Available profiles: ${AVAILABLE_PROFILES[*]:-"(none yet)"}"
    exit 1
  fi
done

# Select one testland/qa runner per language profile. Keep this mapping here,
# beside profile validation, so the installer has one source of truth.
MUTATION_SKILLS=()
add_mutation_skill() {
  local candidate="$1" existing
  for existing in "${MUTATION_SKILLS[@]+"${MUTATION_SKILLS[@]}"}"; do
    [[ "$candidate" == "$existing" ]] && return 0
  done
  MUTATION_SKILLS+=("$candidate")
}

for profile in "${PROFILES[@]+"${PROFILES[@]}"}"; do
  case "$profile" in
    node) add_mutation_skill "stryker-mutation" ;;
    python) add_mutation_skill "mutmut-mutation" ;;
    jvm) add_mutation_skill "pitest-mutation" ;;
    dotnet) add_mutation_skill "stryker-net-mutation" ;;
  esac
done
if [[ ${#MUTATION_SKILLS[@]} -gt 0 ]]; then
  add_mutation_skill "mutant-survival-triage"
fi

PROFILES_DISPLAY="common${PROFILES[*]:+ ${PROFILES[*]}}"
echo "🔧 Installing custom agent extensions"
echo "   source  : $TEMPLATE"
echo "   target  : $TARGET"
echo "   profiles: ${PROFILES_DISPLAY}"
echo ""

sync_dir() {
  local src="$1" dst="$2"
  [[ -d "$src" ]] || return 0
  mkdir -p "$dst"
  rsync -a --itemize-changes "$src/" "$dst/"
}

# --- Install common ---
# Targets: Claude Code (.claude/) and Antigravity (.agents/ — flat rules/workflows).

# skills/ → .claude/skills/ and .agents/skills/
sync_dir "$COMMON/skills" "$TARGET/.claude/skills"
sync_dir "$COMMON/skills" "$TARGET/.agents/skills"

# .claude/ and .agents/ (excluding skills/)
mkdir -p "$TARGET/.claude" "$TARGET/.agents"
# Remove only the project-owned agent names retired by the `-agent` migration.
rm -f "$TARGET/.claude/agents/git-commit-writer.md" \
      "$TARGET/.claude/agents/doc-updater.md" \
      "$TARGET/.codex/agents/git-commit-writer.toml" \
      "$TARGET/.codex/agents/doc-updater.toml"
rsync -a --itemize-changes --exclude 'skills/' "$COMMON/.claude/" "$TARGET/.claude/"
sync_dir "$COMMON/.agents" "$TARGET/.agents"   # agent workflows → .agents/workflows/
sync_dir "$COMMON/.codex/agents" "$TARGET/.codex/agents"

# --- AGENTS.md: copy only if not present in target ---
if [[ -f "$COMMON/AGENTS.md" && ! -f "$TARGET/AGENTS.md" ]]; then
  cp "$COMMON/AGENTS.md" "$TARGET/AGENTS.md"
  echo ">f+++++++ AGENTS.md"
fi

# --- Managed vs seed files ---
# Managed files are shared upstream standards: always overwritten so a re-run of
# install.sh propagates updates to already-installed repos. Paths are target-root
# relative, so a managed file may live outside docs/. Add new shared standards to
# MANAGED_FILES. Everything else in docs/ is seed (project-fill): copied only if
# absent, never overwritten.
MANAGED_FILES=(
  docs/agent-protocol.md
  docs/okf-conventions.md
  docs/mutation-testing.md
  docs/openspec-workflow.md
  docs/github-handoff.md
  docs/diagrams/github-handoff.svg
  work-items/AGENTS.md
)
for f in "${MANAGED_FILES[@]}"; do
  [[ -f "$COMMON/$f" ]] || continue
  mkdir -p "$TARGET/$(dirname "$f")"
  rsync -a --itemize-changes "$COMMON/$f" "$TARGET/$f"
done
if [[ -d "$COMMON/docs" ]]; then
  mkdir -p "$TARGET/docs"
  rsync -a --ignore-existing --itemize-changes "$COMMON/docs/" "$TARGET/docs/"
fi

# --- Install requested profiles ---

for profile in "${PROFILES[@]+"${PROFILES[@]}"}"; do
  PROFILE_DIR="$TEMPLATE/$profile"
  sync_dir "$PROFILE_DIR/.claude/rules" "$TARGET/.claude/rules"
  if [[ -d "$PROFILE_DIR/hooks" ]]; then
    GIT_HOOKS_DIR="$(git -C "$TARGET" rev-parse --git-path hooks)"
    if [[ "$GIT_HOOKS_DIR" != /* ]]; then
      GIT_HOOKS_DIR="$TARGET/$GIT_HOOKS_DIR"
    fi
    sync_dir "$PROFILE_DIR/hooks" "$GIT_HOOKS_DIR"
    find "$GIT_HOOKS_DIR" -maxdepth 1 -type f -exec chmod +x {} +
  fi
done

# --- Mirror all installed rules to Antigravity's flat .agents/rules/ ---
# Claude Code reads .claude/rules/; Antigravity reads flat .agents/rules/*.md.
# .claude/rules/ is flat in this template, so a direct copy preserves the flat layout.
sync_dir "$TARGET/.claude/rules" "$TARGET/.agents/rules"

# Remove the retired OpenSpec commit rule from existing installations.
rm -f "$TARGET/.claude/rules/openspec-commits.md" \
      "$TARGET/.agents/rules/openspec-commits.md"

# Retire the GitHub handoff identity-check script. Only a byte-identical copy of
# a version this installer shipped is removed; a modified or unknown file may hold
# local work, so it is left in place and reported. Nothing reads its contents.
LEGACY_ID_SCRIPT="scripts/github/check-identity.sh"
LEGACY_ID_BLOBS=" e43ee68edf95d5a408df8687764d573a9414efae "
if [[ -f "$TARGET/$LEGACY_ID_SCRIPT" && ! -L "$TARGET/$LEGACY_ID_SCRIPT" ]]; then
  legacy_blob="$(git hash-object --no-filters -- "$TARGET/$LEGACY_ID_SCRIPT" 2>/dev/null || true)"
  if [[ -n "$legacy_blob" && "$LEGACY_ID_BLOBS" == *" $legacy_blob "* ]]; then
    rm -f "$TARGET/$LEGACY_ID_SCRIPT"
    rmdir "$TARGET/scripts/github" "$TARGET/scripts" 2>/dev/null || true
    echo "ℹ️  removed retired $LEGACY_ID_SCRIPT (unmodified managed copy)"
  else
    echo "⚠️  left $LEGACY_ID_SCRIPT in place: it differs from every shipped version."
    echo "    The GitHub handoff no longer uses it; delete it yourself if it is not needed."
  fi
elif [[ -L "$TARGET/$LEGACY_ID_SCRIPT" ]]; then
  echo "⚠️  left $LEGACY_ID_SCRIPT in place: it is a symlink. The GitHub handoff no longer uses it."
fi

# Retire the acceptance-case banks that used to ship inside five skills; they now
# live in the wk-agent-ops repository's tests/acceptance/. Only a byte-identical
# copy of a version this installer shipped is removed; a modified or unknown file,
# or a symlink, may hold local work, so it is left in place and reported. The blob
# list is every version of these files in Git history (2 + 9 + 5 + 1 + 10).
RETIRED_CASE_SKILLS="openspec-commit github-pr github-issue git-commit-writer change-review"
RETIRED_CASE_BLOBS=(
  09550fa9e2d4e71ec31f831c5e43b003b69323c6
  0fcbc927171e640d78793f530fb6c0b3e23f0bac
  149b06563d173c56456ea9001a77391406d90f2d
  1881d7c0244dee8f88ac4ff659d1cc41ef906a5a
  1f2205f27dffbebb14c5bdfec4c1e54b098f0da7
  1fdb0d07fa5122969a6ca331308451e7e5bb4cbe
  2d0da52e0550e88de9c3c9ae70be9c82435ad728
  2d37ae9f3246a98b0b7fc98bc90396b110c07d36
  3b62629fd8f50021da7bbcbe1bdc5f4a14376a0a
  4bdda84e14fe78cb34e091427275c48c5b4da8d5
  527a84b97e1dbd392221db2f3ab94e1685974fd2
  666de00a99bfd8f1c37bd0a1907b9826a5b1e029
  68f8f8b3fc09a1ad129c797787e17e440bb672a9
  69f590f39cc12a3927d54b7b689b9eb9ac60f25c
  7283fb6085ca9240c5e1491d3a1137c8963c0918
  748b2a0865c17dec27d4e202350d6b524166e8e0
  893e863b4c9abf3fcd085a8e1db390b4d6d4cb65
  a5f38584ca99d0d9afae91873ed0925e9c57eeec
  bcb842a12819ae076da2c1835dc93585af497a16
  d20139d817986d8d0de59caacfc02aef99de7dfb
  dca23f423e92bacc40ceeac2fff72cf9595a6a24
  de3007fd5e9edbe208fe7d4b29ac3cc16762126b
  eab279350c1ff7bf3bafb6af0c60d341407c20e5
  eee1a9951525b3ed148ee4d4552cfc23145ad66e
  f548757e3f71c6063eee5d96deeffb67992c3006
  f855d73124d6b8ecb02c1036ef7e0ba6f1af2c62
  fa1f156b11d90e4a2b4b16766dfbf213eaa3345c
)
# Every path component below the target root is checked, not only the file: a
# symlinked .claude, skills root, skill, or references directory could point the
# removal at files outside the project.
for case_root in .claude/skills .agents/skills; do
  for case_skill in $RETIRED_CASE_SKILLS; do
    case_rel="$case_root/$case_skill/references/acceptance-cases.md"
    case_file="$TARGET/$case_rel"
    case_link=""
    case_walk="$TARGET"
    for case_part in ${case_rel//\// }; do
      case_walk="$case_walk/$case_part"
      if [[ -L "$case_walk" ]]; then case_link="${case_walk#"$TARGET"/}"; break; fi
    done
    if [[ -n "$case_link" ]]; then
      if [[ -e "$case_file" || -L "$case_file" ]]; then
        echo "⚠️  left $case_rel in place: $case_link is a symlink."
        echo "    Acceptance cases now live in the wk-agent-ops repository's tests/acceptance/."
      fi
    elif [[ -f "$case_file" ]]; then
      case_blob="$(git hash-object --no-filters -- "$case_file" 2>/dev/null || true)"
      if [[ -n "$case_blob" && " ${RETIRED_CASE_BLOBS[*]} " == *" $case_blob "* ]]; then
        rm -f "$case_file"
        rmdir "$TARGET/$case_root/$case_skill/references" 2>/dev/null || true
        echo "ℹ️  removed retired $case_rel (unmodified managed copy)"
      else
        echo "⚠️  left $case_rel in place: it differs from every shipped version."
        echo "    Acceptance cases now live in the wk-agent-ops repository's tests/acceptance/; delete it yourself if it is not needed."
      fi
    fi
  done
done

# Remove the retired entropy audit from existing installations.
rm -rf "$TARGET/.claude/skills/entropy-check" \
       "$TARGET/.agents/skills/entropy-check"
rm -f "$TARGET/openspec/.entropy-state"
if [[ -f "$TARGET/.gitignore" ]]; then
  IGNORE_TMP="$(mktemp)"
  grep -vFx 'openspec/.entropy-state' "$TARGET/.gitignore" > "$IGNORE_TMP" || true
  mv "$IGNORE_TMP" "$TARGET/.gitignore"
fi

# --- Work Item records: versioned ignore rule and effect verification ---
WI_RULE='/work-items/WI-*/'

# The paths whose ignore status decides whether records are protected: a generic
# probe, which covers a target holding no records yet or an empty record directory,
# plus every file that actually exists inside each record directory. One
# representative path per directory is not enough, because an exception can be
# written for a single file such as context.md or a file under agents/.
wi_record_paths() {
  printf '%s\n' 'work-items/WI-00000000-probe/README.md'
  local d f had
  for d in "$TARGET"/work-items/WI-*/; do
    [[ -d "$d" ]] || continue
    had=0
    while IFS= read -r f; do
      if [[ -n "$f" ]]; then
        printf '%s\n' "${f#"$TARGET"/}"
        had=1
      fi
    done < <(find "$d" -type f 2>/dev/null)
    if [[ "$had" -eq 0 ]]; then
      printf 'work-items/%s/README.md\n' "$(basename "$d")"
    fi
  done
}

# One Git call for every record path. `-n` also reports non-matching paths, so a
# path that is not ignored shows up in one of two forms: an empty `::` field when
# no pattern covers it at all, or the negation pattern itself when a `!` rule
# re-includes it. Both must count as unprotected.
wi_scan() {
  wi_record_paths | git -C "$TARGET" check-ignore --no-index -v -n --stdin 2>/dev/null || true
}

# $1 is the "<source>:<line>:<pattern>" field produced above.
wi_rule_leaves_path_unignored() {
  local pat="${1#*:*:}"
  [[ -z "$pat" || "$pat" == '!'* ]]
}

wi_pattern_ignored() { git -C "$TARGET" check-ignore -q --no-index -- "$1" 2>/dev/null; }
wi_match()           { git -C "$TARGET" check-ignore -v --no-index -- "$1" 2>/dev/null | awk -F'\t' 'NR==1{print $1}'; }
wi_match_source()    { wi_match "$1" | awk -F: 'NR==1{print $1}'; }

# A directory-level negation may leave child paths unmatched; locate its rule for diagnostics.
wi_negation_line() {
  [[ -f "$TARGET/.gitignore" ]] || return 0
  local n=0 line pat hit=""
  while IFS= read -r line; do
    n=$((n + 1))
    case "$line" in
      '!'*) ;;
      *) continue ;;
    esac
    pat="${line#!}"
    pat="${pat#/}"
    pat="${pat%/}"
    [[ -n "$pat" ]] || continue
    case "$1" in
      # Git lets the last matching pattern win, so keep looking instead of
      # reporting the first negation that happens to cover the path.
      $pat | $pat/*) hit=".gitignore:$n:$line" ;;
    esac
  done < "$TARGET/.gitignore"
  if [[ -n "$hit" ]]; then printf '%s\n' "$hit"; fi
  return 0
}

# A literal rule line is already there: never append a second one, even when a
# later negation makes it ineffective. That case is reported, not rewritten.
wi_rule_line_present() {
  [[ -f "$TARGET/.gitignore" ]] && grep -qE '^/?work-items/WI-\*/(\*\*)?$' "$TARGET/.gitignore"
}

# Equivalent protection is already supplied by the versioned .gitignore when every
# record path is ignored, every match comes from that file, and the convention stays
# trackable. This accepts any equivalent spelling while still rejecting exclusion
# from .git/info/exclude or a personal core.excludesFile, which report a different
# source: the project would carry no rule and a fresh clone would be unprotected.
wi_versioned_effect() {
  local line rule
  while IFS= read -r line; do
    [[ -n "$line" ]] || continue
    rule="${line%%$'\t'*}"
    if wi_rule_leaves_path_unignored "$rule"; then return 1; fi
    if [[ "${rule%%:*}" != ".gitignore" ]]; then return 1; fi
  done < <(wi_scan)
  if wi_pattern_ignored 'work-items/AGENTS.md'; then return 1; fi
  return 0
}

if ! wi_rule_line_present && ! wi_versioned_effect; then
  if [[ -f "$TARGET/.gitignore" ]]; then
    # Keep the file newline-terminated so the appended block cannot join a line.
    if [[ -n "$(tail -c 1 "$TARGET/.gitignore")" ]]; then
      printf '\n' >> "$TARGET/.gitignore"
    fi
    printf '\n# Local, disposable Work Item records\n%s\n' "$WI_RULE" >> "$TARGET/.gitignore"
  else
    printf '# Local, disposable Work Item records\n%s\n' "$WI_RULE" > "$TARGET/.gitignore"
  fi
  echo ">f+++++++ .gitignore (Work Item rule)"
fi

# Verify the outcome with Git rather than the presence of a rule line: over every
# record path, and in both directions. check-ignore never reports a tracked path as
# ignored, so the index is consulted separately below.
WI_PROTECTED=true
while IFS= read -r wi_line; do
  [[ -n "$wi_line" ]] || continue
  wi_rule="${wi_line%%$'\t'*}"
  wi_p="${wi_line#*$'\t'}"
  if wi_rule_leaves_path_unignored "$wi_rule"; then
    echo "⚠️  Work Item record path is not ignored: $wi_p"
    # Git names the negation when one matched the path itself; when nothing
    # matched it reports an empty field, and the responsible directory-level
    # negation is then located by scanning the versioned .gitignore.
    WI_M="$wi_rule"
    if [[ -z "${WI_M#*:*:}" ]]; then
      WI_M="$(wi_negation_line "$wi_p" || true)"
    fi
    if [[ -n "$WI_M" ]]; then
      echo "      matched by: $WI_M"
    else
      echo "      no rule matches this path"
    fi
    WI_PROTECTED=false
  fi
done < <(wi_scan)

if wi_pattern_ignored 'work-items/AGENTS.md'; then
  WI_CONV_M="$(wi_match 'work-items/AGENTS.md' || true)"
  echo "⚠️  work-items/AGENTS.md is ignored by ${WI_CONV_M:-an existing rule};"
  echo "    the convention cannot be tracked, so the two-way condition fails."
  WI_PROTECTED=false
fi

if [[ "$WI_PROTECTED" != true ]]; then
  echo "    Existing rules were left unchanged. Work Item ignore protection is NOT in effect."
fi

WI_TRACKED="$(git -C "$TARGET" ls-files -- 'work-items/WI-*' 2>/dev/null || true)"
if [[ -n "$WI_TRACKED" ]]; then
  echo "⚠️  Work Item records are already tracked in Git; protection is not in force for them:"
  while IFS= read -r wi_line; do
    if [[ -n "$wi_line" ]]; then echo "      $wi_line"; fi
  done <<< "$WI_TRACKED"
  echo "    The Git index was not modified. Untrack them yourself if that is intended."
fi

# --- Agent handoff records: versioned ignore rule, effect check, role template seed ---
HO_RULE='/.agent-handoff/'
if ! { [[ -f "$TARGET/.gitignore" ]] && grep -qE '^/?\.agent-handoff/?(\*\*)?$' "$TARGET/.gitignore"; }; then
  if [[ -f "$TARGET/.gitignore" && -n "$(tail -c 1 "$TARGET/.gitignore")" ]]; then
    printf '\n' >> "$TARGET/.gitignore"
  fi
  printf '\n# Local agent handoff records and role templates\n%s\n' "$HO_RULE" >> "$TARGET/.gitignore"
  echo ">f+++++++ .gitignore (agent handoff rule)"
fi
for ho_path in .agent-handoff/roles.yaml .agent-handoff/probe-change/01-implement.yaml; do
  if ! git -C "$TARGET" check-ignore -q --no-index -- "$ho_path" 2>/dev/null; then
    HO_M="$(git -C "$TARGET" check-ignore -v -n --no-index -- "$ho_path" 2>/dev/null | awk -F'\t' 'NR==1{print $1}')"
    echo "⚠️  Agent handoff path is not ignored: $ho_path"
    echo "      matched by: ${HO_M:-no rule}. Existing rules were left unchanged."
  fi
done
HO_TRACKED="$(git -C "$TARGET" ls-files -- '.agent-handoff' 2>/dev/null || true)"
if [[ -n "$HO_TRACKED" ]]; then
  echo "⚠️  Agent handoff files are already tracked in Git; the Git index was not modified:"
  printf '      %s\n' $HO_TRACKED
fi
# Role templates live in the main worktree, also when installing into a linked worktree.
HO_COMMON="$(git -C "$TARGET" rev-parse --path-format=absolute --git-common-dir 2>/dev/null || true)"
HO_MAIN="$TARGET"
if [[ -n "$HO_COMMON" && "$(basename "$HO_COMMON")" == ".git" ]]; then HO_MAIN="$(dirname "$HO_COMMON")"; fi
if [[ -f "$COMMON/skills/agent-handoff/roles.example.yaml" && ! -e "$HO_MAIN/.agent-handoff/roles.yaml" ]]; then
  mkdir -p "$HO_MAIN/.agent-handoff"
  cp "$COMMON/skills/agent-handoff/roles.example.yaml" "$HO_MAIN/.agent-handoff/roles.yaml"
  echo ">f+++++++ .agent-handoff/roles.yaml (example role templates; edit freely, not tracked)"
fi

# --- Activation entry reachability ---
# A tool that reads only AGENTS.md discovers project instructions from the project
# root down to its launch directory, loading at most one file per directory, with an
# override file taking precedence. So check the file that would actually load rather
# than AGENTS.md by name. Provider rules directories do not reach such a tool, and a
# project-owned instruction file is never modified here.
WI_ROOT_INSTRUCTION=""
for wi_candidate in AGENTS.override.md AGENTS.md; do
  if [[ -s "$TARGET/$wi_candidate" ]]; then
    WI_ROOT_INSTRUCTION="$wi_candidate"
    break
  fi
done

if [[ -z "$WI_ROOT_INSTRUCTION" ]]; then
  echo "⚠️  No non-empty root instruction file (AGENTS.override.md or AGENTS.md) was found."
  echo "    Work Item activation is UNVERIFIED for tools that read only AGENTS.md."
elif ! grep -q 'docs/agent-protocol.md' "$TARGET/$WI_ROOT_INSTRUCTION"; then
  echo "⚠️  $WI_ROOT_INSTRUCTION is the root instruction that loads, and it does not point"
  echo "    at docs/agent-protocol.md. Managed files were installed, but Work Item"
  echo "    activation is NOT active for tools that read only AGENTS.md."
  echo "    Installed provider rules do not reach such a tool. Add this section to"
  echo "    $WI_ROOT_INSTRUCTION yourself — the installer does not modify it:"
  echo ""
  echo "      ## Agent Operating Protocol"
  echo "      Before any task, read \`docs/agent-protocol.md\`."
  echo ""
else
  WI_CHAIN_MISSING=""
  for wi_link in docs/agent-protocol.md work-items/AGENTS.md; do
    if [[ ! -f "$TARGET/$wi_link" ]]; then
      WI_CHAIN_MISSING="$WI_CHAIN_MISSING $wi_link"
    fi
  done
  if ! grep -q 'work-items/AGENTS.md' "$TARGET/docs/agent-protocol.md" 2>/dev/null; then
    WI_CHAIN_MISSING="$WI_CHAIN_MISSING protocol-pointer"
  fi
  if [[ -n "$WI_CHAIN_MISSING" ]]; then
    echo "⚠️  Activation chain incomplete; missing:$WI_CHAIN_MISSING"
    echo "    Work Item activation is NOT active for tools that read only AGENTS.md."
  else
    echo "✓ Work Item activation chain: $WI_ROOT_INSTRUCTION → docs/agent-protocol.md → work-items/AGENTS.md"
  fi
fi

# Remove the retired wk-agent-ops mutation skills. Third-party replacements are
# installed below; legacy human triage state is intentionally preserved.
rm -rf "$TARGET/.claude/skills/mutation-setup" \
       "$TARGET/.claude/skills/mutation-check" \
       "$TARGET/.agents/skills/mutation-setup" \
       "$TARGET/.agents/skills/mutation-check"

print_mutation_install_command() {
  printf '   Replay in target:'
  printf ' cd %q &&' "$TARGET"
  printf ' %q' "${MUTATION_INSTALL_CMD[@]}"
  printf '\n'
}

if [[ ${#MUTATION_SKILLS[@]} -gt 0 ]]; then
  MUTATION_INSTALL_CMD=(npx skills add testland/qa)
  for skill in "${MUTATION_SKILLS[@]}"; do
    MUTATION_INSTALL_CMD+=(--skill "$skill")
  done
  MUTATION_INSTALL_CMD+=(
    --agent claude-code
    --agent codex
    --agent antigravity
    --yes
  )

  if ! command -v npx >/dev/null 2>&1; then
    echo "❌ npx is required to install testland/qa mutation skills" >&2
    echo "   Skills not installed: ${MUTATION_SKILLS[*]}" >&2
    print_mutation_install_command >&2
    exit 1
  fi

  echo "🔧 Installing testland/qa mutation skills"
  if ! (cd "$TARGET" && "${MUTATION_INSTALL_CMD[@]}"); then
    echo "❌ Failed to install testland/qa mutation skills" >&2
    echo "   Skills not installed: ${MUTATION_SKILLS[*]}" >&2
    print_mutation_install_command >&2
    exit 1
  fi
fi

# ── Handoff runtime and loop upgrade checks (warnings only) ────────────────
# Both layers must be at the same version: the user-level handoff runtime and these project
# skills. Neither state below blocks the install; installed handoff-author copies are kept.
HANDOFF_RUNTIME_LIB="${HOME:-}/.config/wk-workflow/handoff/lib/handoff.sh"
if [[ -n "${HOME:-}" && -f "$HANDOFF_RUNTIME_LIB" ]] && grep -q 'handoff-author' "$HANDOFF_RUNTIME_LIB" 2>/dev/null; then
  echo ""
  echo "⚠️  The installed handoff runtime predates these skills: its role prompts still ask for handoff-author."
  echo "   Do not start a handoff loop until it is upgraded: bash $SOURCE_REPO/scripts/handoff/install.sh"
fi
warn_loops_in() {
  local wt="$1" loop_file
  for loop_file in "$wt"/.agent-handoff/*/loop.yaml; do
    [[ -f "$loop_file" ]] || continue
    echo ""
    echo "⚠️  A handoff loop is in progress in worktree $wt (change $(basename "$(dirname "$loop_file")")): its roles were started under the earlier rules."
    echo "   Finish it, or end it with handoff-cleanup, and restart it after the upgrade."
  done
}
if git -C "$TARGET" rev-parse --git-dir >/dev/null 2>&1; then
  # Each format is listed once into a file, and only a listing that exited 0 is parsed.
  # Without a usable temporary file the check is skipped with the same warning, never an abort.
  WT_LIST="$(mktemp 2>/dev/null)" || WT_LIST=""
  if [[ -z "$WT_LIST" ]]; then
    echo ""
    echo "⚠️  Could not create a temporary file, so handoff loops in progress were not checked."
    echo "   Look for .agent-handoff/*/loop.yaml in each worktree before starting a loop."
  elif git -C "$TARGET" worktree list --porcelain -z >"$WT_LIST" 2>/dev/null; then
    # NUL-separated (Git 2.36+) so a worktree path containing a newline is read whole.
    while IFS= read -r -d '' field; do
      [[ "$field" == "worktree "* ]] && warn_loops_in "${field#worktree }"
    done <"$WT_LIST"
  elif git -C "$TARGET" worktree list --porcelain >"$WT_LIST" 2>/dev/null; then
    echo ""
    echo "ℹ️  This Git cannot list worktrees NUL-separated (Git 2.36+), so worktree paths containing a newline are not checked for handoff loops."
    while IFS= read -r line; do
      [[ "$line" == "worktree "* ]] && warn_loops_in "${line#worktree }"
    done <"$WT_LIST"
  else
    echo ""
    echo "⚠️  Could not list this repository's worktrees, so handoff loops in progress were not checked."
    echo "   Look for .agent-handoff/*/loop.yaml in each worktree before starting a loop."
  fi
  [[ -n "$WT_LIST" ]] && rm -f "$WT_LIST"
fi

echo ""
echo "✅ Done. Installed profiles: ${PROFILES_DISPLAY}"
echo "   Target: $TARGET"
