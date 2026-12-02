#!/usr/bin/env bash
set -euo pipefail

temp="$(mktemp -d)"
trap 'rm -rf -- "$temp"' EXIT
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_OPTIONAL_LOCKS=0
export GIT_LITERAL_PATHSPECS=1

fixture() {
  git init -q -b main "$temp/$1"
  cd "$temp/$1"
  git config user.name Fixture
  git config user.email fixture@example.invalid
  git config core.hooksPath .git/hooks
  mkdir docs scripts
  printf 'guide baseline\n' > docs/guide.md
  printf 'document to remove\n' > docs/remove.md
  printf 'script baseline\n' > scripts/run.sh
  git add -A
  git commit -qm 'test: baseline'
  baseline="$(git rev-parse HEAD)"
  printf 'guide update\n' > docs/guide.md
  printf 'new documentation\n' > docs/new.md
  rm docs/remove.md
  printf 'outside update\n' > scripts/run.sh
}

commit_scoped() {
  git add -A -- docs/
  git commit --cleanup=verbatim -qm 'docs: update the guide' -- docs/
  test "$(git rev-parse HEAD^)" = "$baseline"
}

fixture plain
git add -- scripts/run.sh
staged="$(git ls-files --stage -- scripts/run.sh)"
commit_scoped
git show --name-only --format= HEAD |
  diff - <(printf '%s\n' docs/guide.md docs/new.md docs/remove.md)
test "$(git diff --cached --name-only)" = scripts/run.sh
test "$(git ls-files --stage -- scripts/run.sh)" = "$staged"

fixture successful-hook
printf '%s\n' '#!/bin/sh' 'git add -- scripts/run.sh' > .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit
commit_scoped
outside="$(comm -23 \
  <(git show --name-only --format= HEAD | LC_ALL=C sort) \
  <(git show --name-only --format= HEAD -- docs/ | LC_ALL=C sort))"
test "$outside" = scripts/run.sh
printf 'PASS native scoped commits preserve prior staging and identify hook-added paths\n'
