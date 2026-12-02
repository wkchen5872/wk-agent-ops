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
  mkdir -p "$dst" || return
  rsync -a --itemize-changes "$src/" "$dst/"
}

check_rules_destination() (
  local dst="$1" source_root="$2" destination_dir
  if [[ -d "$dst" ]]; then
    cd -P -- "$dst" || return
    destination_dir="$PWD"
  else
    cd -P -- "${dst%/*}" || return
    destination_dir="${PWD%/}/${dst##*/}"
  fi
  # Compare directory identities so case aliases and separators in names do not affect the check.
  while [[ ! . -ef "$source_root" ]]; do
    [[ . -ef .. ]] && return 0
    cd -P .. || return
  done
  printf '❌ Rules destination %q resolves to %q and overlaps source rules tree %q.\n' \
    "$dst" "$destination_dir" "$PWD" >&2
  return 1
)

sync_rules() (
  local src="$1" dst="$2" entry source_root="${4:-$1}"
  local entries=()
  [[ -d "$src" ]] || return 0
  [[ "$src" -ef "$dst" ]] && return 0
  check_rules_destination "$dst" "$source_root" || return
  mkdir -p "$dst" || return
  shopt -s dotglob nullglob
  for entry in "$src"/*; do
    case "${3:-}:${entry##*/}" in
      --omit-retired:github-handoff.md|--omit-retired:repo-handoff.md) continue ;;
    esac
    if [[ -d "$entry" && ! -L "$entry" ]]; then
      sync_rules "$entry" "$dst/${entry##*/}" "" "$source_root" || return
    else
      entries+=("$entry")
    fi
  done
  [[ -n "${entries[0]:-}" ]] || return 0
  # Transfer leaves only. Recursive rsync can relax receiving directory modes.
  if ! rsync -ltD --itemize-changes -- "${entries[@]}" "$dst/"; then
    echo "❌ Rules could not be synced into $dst." >&2
    return 1
  fi
)

# rr_link <rel>: the first symlinked path component at or above <rel>, inside the target.
rr_link() {
  local walk="$TARGET" part
  for part in ${1//\// }; do
    walk="$walk/$part"
    if [[ -L "$walk" ]]; then printf '%s' "${walk#"$TARGET"/}"; return; fi
  done
}

LEGACY_AGENT_PATHS=(
  .claude/agents/git-commit-writer.md .claude/agents/doc-updater.md
  .codex/agents/git-commit-writer.toml .codex/agents/doc-updater.toml
)
LEGACY_RULE_PATHS=(.claude/rules/openspec-commits.md .agents/rules/openspec-commits.md)
LEGACY_ID_SCRIPT=scripts/github/check-identity.sh
LEGACY_ENTROPY_PATHS=(.claude/skills/entropy-check .agents/skills/entropy-check)
LEGACY_ENTROPY_STATE=openspec/.entropy-state
LEGACY_MUTATION_PATHS=(
  .claude/skills/mutation-setup .claude/skills/mutation-check
  .agents/skills/mutation-setup .agents/skills/mutation-check
)

legacy_referenced_paths=()
legacy_referencing_links=()
collect_legacy_link_paths() {
  local rest="$1" link="$2" path="${TARGET%/}" part next destination hops=0
  while [[ -n "$rest" ]]; do
    part="${rest%%/*}"
    if [[ "$rest" == */* ]]; then rest="${rest#*/}"; else rest=""; fi
    case "$part" in
      ''|.) ;;
      ..) path="${path%/*}" ;;
      *)
        next="$path/$part"
        if [[ -L "$next" ]]; then
          (( hops < 40 )) || break
          hops=$((hops + 1))
          # Preserve trailing newlines in the link target during command substitution.
          destination="$(readlink -n -- "$next" && printf '.')" || return 1
          destination="${destination%.}"
          if [[ "$destination" == /* ]]; then path=""; fi
          rest="$destination${rest:+/$rest}"
          continue
        fi
        path="$next"
        ;;
    esac
    [[ -e "${path:-/}" ]] || break
    if (( hops > 0 )); then
      legacy_referenced_paths+=("${path:-/}")
      legacy_referencing_links+=("$link")
    fi
  done
}

legacy_same_entry() {
  local candidate="$1" reference="$2" parent="${1%/*}"
  [ "$candidate" = "$reference" ] && return 0
  [[ "$candidate" -ef "$reference" ]] || return 1
  [[ -d "$candidate" ]] && return 0
  [[ "$parent" -ef "${reference%/*}" ]] || return 1
  [ "${candidate##*/}" = "${reference##*/}" ] && return 0
  (
    local entry names=() candidate_path reference_path candidate_name reference_name
    local candidate_found=false reference_found=false
    shopt -s dotglob nullglob
    # Only actual hardlink names make same-inode lookups ambiguous.
    for entry in "$parent"/*; do
      if [[ ! -L "$entry" && "$entry" -ef "$candidate" ]]; then
        names+=("${entry##*/}")
      fi
    done
    [[ -n "${names[1]:-}" ]] || return 0

    # Check native canonical spellings against the directory entries before deleting.
    candidate_path="$(command -p readlink -f -n -- "$candidate" 2>/dev/null && printf '.')" || candidate_path="$candidate."
    reference_path="$(command -p readlink -f -n -- "$reference" 2>/dev/null && printf '.')" || reference_path="$reference."
    candidate_name="${candidate_path##*/}"
    reference_name="${reference_path##*/}"
    candidate_name="${candidate_name%.}"
    reference_name="${reference_name%.}"
    for entry in "${names[@]}"; do
      if [ "$entry" = "$candidate_name" ]; then candidate_found=true; fi
      if [ "$entry" = "$reference_name" ]; then reference_found=true; fi
    done
    [[ "$candidate_found" == false || "$reference_found" == false ]] || [ "$candidate_name" = "$reference_name" ]
  )
}

legacy_cleanup_allowed() {
  local rel="$1" link index
  link="$(rr_link "$rel")"
  if [[ -n "$link" ]]; then
    echo "⚠️  left $rel in place: $link is a symlink."
    return 1
  fi
  [[ -e "$TARGET/$rel" ]] || return 0
  for index in "${!legacy_referenced_paths[@]}"; do
    if legacy_same_entry "$TARGET/$rel" "${legacy_referenced_paths[index]}"; then
      echo "⚠️  left $rel in place: it is needed by symlink ${legacy_referencing_links[index]}."
      return 1
    fi
  done
  return 0
}

remove_legacy_paths() {
  local mode="$1" rel status=0
  shift
  for rel in "$@"; do
    if legacy_cleanup_allowed "$rel"; then
      rm "$mode" -- "$TARGET/$rel" || status=$?
    fi
  done
  return "$status"
}

refresh_legacy_link_paths() {
  local rel link
  legacy_referenced_paths=()
  legacy_referencing_links=()
  for rel in "${LEGACY_AGENT_PATHS[@]}" "${LEGACY_RULE_PATHS[@]}" "$LEGACY_ID_SCRIPT" \
    "${LEGACY_ENTROPY_PATHS[@]}" "$LEGACY_ENTROPY_STATE" "${LEGACY_MUTATION_PATHS[@]}"; do
    link="$(rr_link "$rel")"
    [[ -n "$link" && -e "$TARGET/$link" ]] || continue
    if [[ ! -e "$TARGET/$rel" ]]; then rel="$link"; fi
    collect_legacy_link_paths "$rel" "$link"
  done
}

# --- Install common ---
# Targets: Claude Code (.claude/) and Antigravity (.agents/ — flat rules/workflows).

# skills/ → .claude/skills/ and .agents/skills/
sync_dir "$COMMON/skills" "$TARGET/.claude/skills"
sync_dir "$COMMON/skills" "$TARGET/.agents/skills"

# shared-scripts/resolve-repo → scripts/resolve-repo inside repo-issue and repo-pr
if [[ -f "$COMMON/shared-scripts/resolve-repo" ]]; then
  for resolver_root in "$TARGET/.claude/skills" "$TARGET/.agents/skills"; do
    for resolver_skill in repo-issue repo-pr; do
      mkdir -p "$resolver_root/$resolver_skill/scripts"
      rsync -a --itemize-changes "$COMMON/shared-scripts/resolve-repo" \
        "$resolver_root/$resolver_skill/scripts/resolve-repo"
    done
  done
fi

# .claude/ and .agents/ (excluding skills/)
mkdir -p "$TARGET/.claude" "$TARGET/.agents"
# Remove only the project-owned agent names retired by the `-agent` migration.
refresh_legacy_link_paths
remove_legacy_paths -f "${LEGACY_AGENT_PATHS[@]}"
rsync -a --itemize-changes --exclude 'skills/' --exclude '/rules/' "$COMMON/.claude/" "$TARGET/.claude/"
if ! sync_rules "$COMMON/.claude/rules" "$TARGET/.claude/rules"; then
  echo "❌ Claude Code common rules could not be installed in .claude/rules. Antigravity rules were not mirrored." >&2
  printf '    %s\n' "$COMMON"/.claude/rules/*.md >&2
  exit 1
fi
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
  work-items/AGENTS.md
)
for f in "${MANAGED_FILES[@]}"; do
  [[ -f "$COMMON/$f" ]] || continue
  mkdir -p "$TARGET/$(dirname "$f")"
  rsync -a --itemize-changes "$COMMON/$f" "$TARGET/$f"
done
if [[ -d "$COMMON/docs" ]]; then
  mkdir -p "$TARGET/docs"
  # A leftover empty source directory can replace a symlink on the receiving side.
  rsync -a --ignore-existing --itemize-changes --exclude '/repo-handoff/' "$COMMON/docs/" "$TARGET/docs/"
fi

# --- Install requested profiles ---

for profile in "${PROFILES[@]+"${PROFILES[@]}"}"; do
  PROFILE_DIR="$TEMPLATE/$profile"
  sync_rules "$PROFILE_DIR/.claude/rules" "$TARGET/.claude/rules"
  if [[ -d "$PROFILE_DIR/hooks" ]]; then
    GIT_HOOKS_DIR="$(git -C "$TARGET" rev-parse --git-path hooks)"
    if [[ "$GIT_HOOKS_DIR" != /* ]]; then
      GIT_HOOKS_DIR="$TARGET/$GIT_HOOKS_DIR"
    fi
    sync_dir "$PROFILE_DIR/hooks" "$GIT_HOOKS_DIR"
    find "$GIT_HOOKS_DIR" -maxdepth 1 -type f -exec chmod +x {} +
  fi
done

# --- Mirror active rules to Antigravity's flat .agents/rules/ ---
# Claude Code reads .claude/rules/; Antigravity reads flat .agents/rules/*.md.
# Retired rules must keep their own contents in each provider until checked below.
if ! sync_rules "$TARGET/.claude/rules" "$TARGET/.agents/rules" --omit-retired; then
  echo "❌ Antigravity rules could not be mirrored into .agents/rules." >&2
  exit 1
fi

# Remove the retired OpenSpec commit rule from existing installations.
refresh_legacy_link_paths
remove_legacy_paths -f "${LEGACY_RULE_PATHS[@]}"

# Retire the GitHub handoff identity-check script. Only a byte-identical copy of
# a version this installer shipped is removed; a modified or unknown file may hold
# local work, so it is left in place and reported. Nothing reads its contents.
LEGACY_ID_BLOBS=" e43ee68edf95d5a408df8687764d573a9414efae "
if ! legacy_cleanup_allowed "$LEGACY_ID_SCRIPT"; then
  echo "    The GitHub handoff no longer uses it."
elif [[ -f "$TARGET/$LEGACY_ID_SCRIPT" ]]; then
  legacy_blob="$(git hash-object --no-filters -- "$TARGET/$LEGACY_ID_SCRIPT" 2>/dev/null || true)"
  if [[ -n "$legacy_blob" && "$LEGACY_ID_BLOBS" == *" $legacy_blob "* ]]; then
    rm -f "$TARGET/$LEGACY_ID_SCRIPT"
    for legacy_parent in scripts/github scripts; do
      if legacy_cleanup_allowed "$legacy_parent"; then
        rmdir "$TARGET/$legacy_parent" 2>/dev/null || true
      fi
    done
    echo "ℹ️  removed retired $LEGACY_ID_SCRIPT (unmodified managed copy)"
  else
    echo "⚠️  left $LEGACY_ID_SCRIPT in place: it differs from every shipped version."
    echo "    The GitHub handoff no longer uses it; delete it yourself if it is not needed."
  fi
fi

# Retire the acceptance-case banks that used to ship inside these skills; they now
# live in the wk-agent-ops repository's tests/acceptance/. Only a byte-identical
# copy of a version this installer shipped is removed; a modified or unknown file,
# or a symlink, may hold local work, so it is left in place and reported. The blob
# list is every version of these files in Git history (2 + 1). The banks of the
# earlier github-pr, github-issue and change-review skills are judged with their whole
# directory by the retirement step below, never on their own.
RETIRED_CASE_SKILLS="openspec-commit git-commit-writer"
RETIRED_CASE_BLOBS=(
  149b06563d173c56456ea9001a77391406d90f2d
  666de00a99bfd8f1c37bd0a1907b9826a5b1e029
  893e863b4c9abf3fcd085a8e1db390b4d6d4cb65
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

# Retire the renamed github-* entries, the split change-review skill, and the handoff guidance. A copy is
# removed only when it matches a version this installer shipped at that same path, content and
# executable bit both, as recorded in retired-rename-manifest.txt. A skill directory is judged as a
# whole against one shipped version. Anything that cannot be shown to match may hold local work, so
# it is left in place and reported.
RETIRED_RENAME_MANIFEST="$SOURCE_REPO/scripts/skills/retired-rename-manifest.txt"
rr_new_name() {
  local b="${1##*/}"
  if [[ "$b" == change-review ]]; then printf 'change-design-review and change-impl-review'; else printf '%s' "${b/github-/repo-}"; fi
}
rr_status() {
  local n
  case "$1" in
    */github-handoff.md|*/repo-handoff.md|*/github-handoff.svg|*/repo-handoff.svg|docs/repo-handoff/README.md)
      printf 'handoff guidance is retired'
      return
      ;;
  esac
  n="$(rr_new_name "$1")"
  if [[ "$n" == *" and "* ]]; then printf '%s replace it' "$n"; else printf '%s replaces it' "$n"; fi
}
rr_sig() {
  local permissions mode blob
  permissions="$(stat -c %a -- "$1" 2>/dev/null || stat -f %Lp -- "$1" 2>/dev/null)" || return 1
  [[ "$permissions" =~ ^[0-7]{1,4}$ ]] || return 1
  case "$(( 8#$permissions & 0111 ))" in
    0) mode=100644 ;;
    "$((0111))") mode=100755 ;;
    *) mode=partial-exec ;;
  esac
  # The manifest contains SHA-1 blobs. Bypass repository discovery when hashing.
  blob="$(GIT_DEFAULT_HASH=sha1 git --git-dir=/dev/null hash-object --no-filters -- "$1" 2>/dev/null)" || return 1
  [[ "$blob" =~ ^[0-9a-f]{40}$ ]] || return 1
  printf '%s %s' "$mode" "$blob"
}
rr_keep() { echo "⚠️  left $1 in place: $2. $(rr_status "$1"); review the retained copy.${3:+ $3}"; }
# rr_skill_matches <skill> <dir>: success when the directory equals one shipped version, plus only
# files once shipped at the same path and later dropped, and no subdirectory of its own.
# Returns 1 for a mismatch and 2 when the comparison could not be completed.
rr_skill_matches() {
  local skill="$1" dir="$2" files dirs specials v vfiles extra rel signature ok
  specials="$(find "$dir" -mindepth 1 ! -type f ! -type d 2>/dev/null)" || return 2
  [[ -z "$specials" ]] || return 1
  files="$(cd "$dir" && find . -type f | sed 's|^\./||' | LC_ALL=C sort | while IFS= read -r rel; do
    signature="$(rr_sig "$rel")" || exit 1
    printf '%s %s\n' "$rel" "$signature"
  done)" || return 2
  dirs="$(cd "$dir" && find . -mindepth 1 -type d | sed 's|^\./||')" || return 2
  while IFS= read -r rel; do
    [[ -n "$rel" ]] || continue
    awk -v p="$rel/" 'index($0, p) == 1 { f = 1 } END { exit !f }' <<<"$files" || return 1
  done <<<"$dirs"
  for v in $(awk -v s="$skill" '$1 == "S" && $2 == s { print $3 }' "$RETIRED_RENAME_MANIFEST" | LC_ALL=C sort -u); do
    vfiles="$(awk -v s="$skill" -v v="$v" '$1 == "S" && $2 == s && $3 == v { print $4, $5, $6 }' "$RETIRED_RENAME_MANIFEST" | LC_ALL=C sort)"
    [[ -z "$(comm -23 <(printf '%s\n' "$vfiles") <(printf '%s\n' "$files"))" ]] || continue
    ok=1
    extra="$(comm -13 <(printf '%s\n' "$vfiles") <(printf '%s\n' "$files"))"
    while IFS= read -r rel; do
      [[ -n "$rel" ]] || continue
      awk -v s="$skill" -v line="$rel" '$1 == "X" && $2 == s && ($3 " " $4 " " $5) == line { f = 1 } END { exit !f }' \
        "$RETIRED_RENAME_MANIFEST" || { ok=0; break; }
    done <<<"$extra"
    [[ "$ok" == 1 ]] && return 0
  done
  return 1
}
if [[ -f "$RETIRED_RENAME_MANIFEST" ]]; then
  rr_single_files=(
    .claude/agents/github-issue-agent.md .claude/agents/github-pr-agent.md
    .codex/agents/github-issue-agent.toml .codex/agents/github-pr-agent.toml
    .claude/rules/github-handoff.md .agents/rules/github-handoff.md
    .claude/rules/repo-handoff.md .agents/rules/repo-handoff.md
    docs/github-handoff.md docs/diagrams/github-handoff.svg
    docs/repo-handoff.md docs/diagrams/repo-handoff.svg
    docs/repo-handoff/README.md docs/repo-handoff/diagrams/repo-handoff.svg
  )
  # Collect the linked paths before deleting any of their referents.
  rr_linked_files=()
  for rr_rel in "${rr_single_files[@]}"; do
    if [[ -f "$TARGET/$rr_rel" && -n "$(rr_link "$rr_rel")" ]]; then
      rr_linked_files+=("$rr_rel")
    fi
  done
  for rr_rel in "${rr_single_files[@]}"; do
    rr_path="$TARGET/$rr_rel"
    [[ -e "$rr_path" || -L "$rr_path" ]] || continue
    rr_l="$(rr_link "$rr_rel")"
    if [[ -z "$rr_l" && -f "$rr_path" ]]; then
      for rr_alias in ${rr_linked_files[@]+"${rr_linked_files[@]}"}; do
        if [[ "$rr_path" -ef "$TARGET/$rr_alias" ]]; then
          rr_l="$(rr_link "$rr_alias")"
          break
        fi
      done
    fi
    if [[ -n "$rr_l" ]]; then
      rr_keep "$rr_rel" "$rr_l is a symlink"
    elif [[ ! -f "$rr_path" ]]; then
      rr_keep "$rr_rel" "it differs from every shipped version"
    elif ! rr_signature="$(rr_sig "$rr_path")"; then
      rr_keep "$rr_rel" "could not complete the shipped-version comparison"
    elif grep -qxF "F $rr_rel $rr_signature" "$RETIRED_RENAME_MANIFEST"; then
      rm -f "$rr_path"
      echo "ℹ️  removed retired $rr_rel (unmodified shipped copy; $(rr_status "$rr_rel"))"
    else
      rr_keep "$rr_rel" "it differs from every shipped version"
    fi
  done
  for rr_root in .claude/skills .agents/skills; do
    for rr_skill in github-issue github-pr change-review; do
      rr_rel="$rr_root/$rr_skill"
      rr_path="$TARGET/$rr_rel"
      [[ -e "$rr_path" || -L "$rr_path" ]] || continue
      rr_l="$(rr_link "$rr_rel")"
      rr_trig="The earlier skill can still be triggered until it is deleted."
      if [[ -n "$rr_l" ]]; then
        rr_keep "$rr_rel" "$rr_l is a symlink" "$rr_trig"
      elif [[ -d "$rr_path" ]] && rr_skill_matches "$rr_skill" "$rr_path"; then
        rm -rf "$rr_path"
        echo "ℹ️  removed retired $rr_rel (unmodified shipped copy; $(rr_status "$rr_rel"))"
      else
        if [[ "$?" == 2 ]]; then
          rr_keep "$rr_rel" "could not complete the shipped-version comparison" "$rr_trig"
        else
          rr_keep "$rr_rel" "it differs from every shipped version" "$rr_trig"
        fi
      fi
    done
  done
fi

# Remove recognized copies of the scoped Git helper, including the interrupted review build.
for old_scoped_root in .claude .agents; do
  old_scoped_rel="$old_scoped_root/skills/git-commit-writer/scripts/commit-scoped"
  old_scoped_path="$TARGET/$old_scoped_rel"
  [[ -e "$old_scoped_path" || -L "$old_scoped_path" ]] || continue
  if [[ -f "$old_scoped_path" && -z "$(rr_link "$old_scoped_rel")" ]]; then
    if ! rr_signature="$(rr_sig "$old_scoped_path")"; then
      echo "⚠️  left $old_scoped_rel in place: could not complete the shipped-version comparison."
      continue
    fi
    case "$rr_signature" in
      '100755 0c706eda568822e3b6da8d2da74938e7b23c409f'|'100755 453e59b3be79bb268c58f904209cb45d6ed2c0b4'|'100755 105268ef1edcfad30cb2126c57dcba505d7e95f4')
        rm -f -- "$old_scoped_path"
        echo "ℹ️  removed retired $old_scoped_rel (native Git replaces it)"
        continue
        ;;
    esac
  fi
  echo "⚠️  left $old_scoped_rel in place: it is a symlink or differs from the managed copies."
done

# Remove the retired entropy audit from existing installations.
refresh_legacy_link_paths
remove_legacy_paths -rf "${LEGACY_ENTROPY_PATHS[@]}"
remove_legacy_paths -f "$LEGACY_ENTROPY_STATE"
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
# An acceptance drill installs into a disposable worktree without seeding the main checkout.
if [[ "${WK_AGENT_OPS_SKIP_HANDOFF_ROLE_SEED:-}" != 1 \
  && -f "$COMMON/skills/agent-handoff/roles.example.yaml" && ! -e "$HO_MAIN/.agent-handoff/roles.yaml" ]]; then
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

if [[ -n "$WI_ROOT_INSTRUCTION" ]]; then
  while IFS= read -r stale_path; do
    echo "⚠️  $WI_ROOT_INSTRUCTION still references retired handoff guidance: $stale_path"
  done < <(
    {
      grep -oE "[^][[:space:]<>()\"'\`#?]+" "$TARGET/$WI_ROOT_INSTRUCTION"
      # Strip sentence-ending full stops from prose tokens, without rewriting link destinations.
      awk '{ for (i = 1; i <= NF; i++) if (sub(/(\.|。)$/, "", $i)) print $i }' "$TARGET/$WI_ROOT_INSTRUCTION"
    } | grep -xE '@?(\./|/)?docs/(github-handoff\.md|repo-handoff(/?|\.md|/README\.md|/diagrams/repo-handoff\.svg)|diagrams/(github|repo)-handoff\.svg)' \
      | LC_ALL=C sort -u
  )
fi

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
refresh_legacy_link_paths
remove_legacy_paths -rf "${LEGACY_MUTATION_PATHS[@]}"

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
HANDOFF_RUNTIME_ROUTE="${HOME:-}/.config/wk-workflow/handoff/handoff-route"
if [[ -n "${HOME:-}" && -f "$HANDOFF_RUNTIME_LIB" ]] && grep -q 'handoff-author' "$HANDOFF_RUNTIME_LIB" 2>/dev/null; then
  echo ""
  echo "⚠️  The installed handoff runtime predates these skills: its role prompts still ask for handoff-author."
  echo "   Do not start a handoff loop until it is upgraded: bash $SOURCE_REPO/scripts/handoff/install.sh"
elif [[ -n "${HOME:-}" && -f "$HANDOFF_RUNTIME_LIB" ]] && grep -qE 'github-(pr|issue)' "$HANDOFF_RUNTIME_LIB" 2>/dev/null; then
  echo ""
  echo "⚠️  The installed handoff runtime predates the renamed entries: its finish prompt still names github-pr, now repo-pr."
  echo "   Do not start a handoff loop until it is upgraded: bash $SOURCE_REPO/scripts/handoff/install.sh"
elif [[ -n "${HOME:-}" && -f "$HANDOFF_RUNTIME_ROUTE" ]] && grep -qE '請以 change-review 審查' "$HANDOFF_RUNTIME_ROUTE" 2>/dev/null; then
  echo ""
  echo "⚠️  The installed handoff runtime predates the split review skills: its review message still names change-review, now change-impl-review."
  echo "   Do not start a handoff loop until it is upgraded: bash $SOURCE_REPO/scripts/handoff/install.sh"
fi
# The project's own role prompts are never edited here; earlier entry names are only reported.
if [[ -f "$HO_MAIN/.agent-handoff/roles.yaml" ]] && grep -qE 'github-(pr|issue)' "$HO_MAIN/.agent-handoff/roles.yaml" 2>/dev/null; then
  echo ""
  echo "⚠️  .agent-handoff/roles.yaml names an earlier entry: github-pr is now repo-pr and github-issue is now repo-issue."
  echo "   The installer does not edit this file; update its prompts yourself."
fi
# Role prompts are the only text that matters: comment lines and other keys are ignored.
# ho_prompt_lines <file>: every role's prompt line. ho_role_prompt <file> <role>: that role's prompt line.
ho_prompt_lines() { awk '/^[[:space:]]*#/ { next } /^[[:space:]]+prompt:/' "$1" 2>/dev/null; }
ho_role_prompt() {
  awk -v r="$2" '/^[[:space:]]*#/ { next } /^[^[:space:]]/ { insec = ($0 ~ "^" r ":") } insec && /^[[:space:]]+prompt:/ { print; exit }' "$1" 2>/dev/null
}
HO_ROLES="$HO_MAIN/.agent-handoff/roles.yaml"
# Warnings only: read a regular file once, and otherwise or on any failure print one line and go on (a named pipe
# is never opened). Matching the captured text needs no pipe.
HO_PROMPTS=""; ho_rp=""
if [[ -e "$HO_ROLES" ]] && ! { [[ -f "$HO_ROLES" ]] && HO_PROMPTS="$(ho_prompt_lines "$HO_ROLES")" && ho_rp="$(ho_role_prompt "$HO_ROLES" review)"; }; then
  HO_PROMPTS=""; ho_rp=""
  echo "⚠️  無法檢查 .agent-handoff/roles.yaml；安裝照常繼續。"
fi
# A skill call to the earlier review skill ($change-review, /change-review, /skill:change-review); the new
# names do not contain the string change-review.
if [[ -n "$HO_PROMPTS" ]] && grep -qE '(\$|/|/skill:)change-review([^[:alnum:]_-]|$)' <<<"$HO_PROMPTS"; then
  echo ""
  echo "⚠️  .agent-handoff/roles.yaml calls change-review, which is now split: the review role must call change-impl-review."
  echo "   The installer does not edit this file; update its review prompt yourself before starting a loop."
fi
# The review role's prompt that already calls change-impl-review must also give the loop round what it needs: the
# report directory, the previous report ({report}) and the handoff writer. Renaming an earlier prompt is not enough.
if [[ -n "$ho_rp" ]]; then
  HO_RP_MISSING=0
  if grep -qE '(\$|/|/skill:)change-impl-review([^[:alnum:]_-]|$)' <<<"$ho_rp"; then
    for ho_need in '.agent-handoff/{change}/reviews/' '{report}' '{handoff_write}'; do
      [[ "$ho_rp" == *"$ho_need"* ]] || HO_RP_MISSING=1
    done
  fi
  if [[ "$HO_RP_MISSING" == 1 ]]; then
    echo ""
    echo "⚠️  .agent-handoff/roles.yaml has a change-impl-review review prompt that lacks the report directory"
    echo "   .agent-handoff/{change}/reviews/, the previous report {report} or the writer {handoff_write}."
    echo "   Copy the review prompt line from .agents/skills/agent-handoff/roles.example.yaml over it: Codex as is; Claude Code"
    echo "   with its leading \$ changed to /; Pi from the commented /skill: line, without '# ' and keeping the two-space indent."
    echo "   Keep your other settings. Steps: scripts/handoff/README.md (Upgrading the review prompt). This file is not edited."
  fi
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
