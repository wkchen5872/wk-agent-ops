#!/usr/bin/env bash
# gen-retired-rename-manifest.sh [ref] — print the shipped-version record of the entries retired by
# the github-* → repo-* rename (neutralize-repo-skills, design D8) and of the change-review skill split
# into change-design-review and change-impl-review (split-change-review, design D7), plus the
# retired handoff guidance. Default ref: main.
#
#   bash scripts/skills/gen-retired-rename-manifest.sh main > scripts/skills/retired-rename-manifest.txt
#
# A shipped version of a path is its content at every commit in <ref>'s history that changed it,
# read from its template/common/ source. Lines:
#   F <target path> <mode> <blob>                  one shipped version of a single file
#   S <skill> <version> <relative path> <mode> <blob>  one file of a whole shipped skill directory
#   X <skill> <relative path> <mode> <blob>         a file once shipped at that path and later dropped
# <version> is the abbreviated commit. Output is sorted so a regeneration diffs line by line.
set -euo pipefail
ref="${1:-main}"
cd "$(dirname "$0")/../.."

single() {  # $1 target path, $2 source path
  local c
  for c in $(git log --format=%H "$ref" -- "$2"); do
    git ls-tree "$c" -- "$2" | awk -v t="$1" '$2 == "blob" { print "F", t, $1, $3 }'
  done
}

printf '%s\n' \
  '# Shipped versions of the entries retired by the github-* -> repo-* rename (neutralize-repo-skills D8)' \
  '# and of the change-review skill split in two (split-change-review D7), plus retired handoff guidance.' \
  '# Generated; do not edit. Regenerate with:' \
  '#   bash scripts/skills/gen-retired-rename-manifest.sh main > scripts/skills/retired-rename-manifest.txt' \
  '# F <target path> <mode> <blob> | S <skill> <version> <relative path> <mode> <blob> | X <skill> <relative path> <mode> <blob>'
{
  for k in issue pr; do
    single ".claude/agents/github-$k-agent.md" "template/common/.claude/agents/github-$k-agent.md"
    single ".codex/agents/github-$k-agent.toml" "template/common/.codex/agents/github-$k-agent.toml"
  done
  single .claude/rules/github-handoff.md template/common/.claude/rules/github-handoff.md
  single .agents/rules/github-handoff.md template/common/.claude/rules/github-handoff.md
  single .claude/rules/repo-handoff.md template/common/.claude/rules/repo-handoff.md
  single .agents/rules/repo-handoff.md template/common/.claude/rules/repo-handoff.md
  single docs/github-handoff.md template/common/docs/github-handoff.md
  single docs/diagrams/github-handoff.svg template/common/docs/diagrams/github-handoff.svg
  single docs/repo-handoff.md template/common/docs/repo-handoff.md
  single docs/diagrams/repo-handoff.svg template/common/docs/diagrams/repo-handoff.svg
  single docs/repo-handoff/README.md template/common/docs/repo-handoff/README.md
  single docs/repo-handoff/diagrams/repo-handoff.svg template/common/docs/repo-handoff/diagrams/repo-handoff.svg

  for s in github-issue github-pr change-review; do
    src="template/common/skills/$s/"
    snaps="$(for c in $(git log --format=%H "$ref" -- "$src"); do
      git ls-tree -r "$c" -- "$src" | awk -v s="$s" -v v="${c:0:12}" -v p="$src" \
        '$2 == "blob" { r = substr($0, index($0, "\t") + 1); sub("^" p, "", r); print "S", s, v, r, $1, $3 }'
    done)"
    [[ -n "$snaps" ]] || continue
    printf '%s\n' "$snaps"
    # The newest version is the last commit in which the directory still had files.
    last=""
    for c in $(git log --format=%H "$ref" -- "$src"); do
      if [[ -n "$(git ls-tree "$c" -- "$src")" ]]; then last="${c:0:12}"; break; fi
    done
    live="$(awk -v v="$last" '$3 == v { print $4 }' <<<"$snaps" | sort -u)"
    awk '{ print "X", $2, $4, $5, $6 }' <<<"$snaps" | while read -r _ sk rel mode blob; do
      grep -qxF -- "$rel" <<<"$live" || echo "X $sk $rel $mode $blob"
    done
  done
} | LC_ALL=C sort -u
