#!/usr/bin/env bash
# Handoff test section "cleanup". Run: bash tests/test_agent_handoff.sh cleanup
# shellcheck source=tests/handoff/lib.sh
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

# ---------------------------------------------------------------- handoff-cleanup
  printf 'handoff-cleanup\n'
  source "$KV"
  CLEAN="$ROOT/scripts/handoff/handoff-cleanup"
  clean_in() { local d="$1"; shift; (cd "$d" && PATH="$FAKES:$PATH" "$CLEAN" "$@" </dev/null); }
  deleted() { cat "$FAKE_XIRP_DIR/deleted" 2>/dev/null; }
  # A full new-mode loop: implementer A, review worktree B, finish worktree F, all from the main worktree P.
  P="$tmp/clean-p"; new_project "$P"; use_project "$P"; fresh_state c1
  awk '/^  worktree: shared$/{print "  worktree: new"; next} {print}' "$P/.agent-handoff/roles.yaml" > "$P/r.tmp" && mv "$P/r.tmp" "$P/.agent-handoff/roles.yaml"
  start_in "$P" add-export >/dev/null 2>&1
  A="$P-add-export"; B="$A-review"; F="$A-finish"
  pcommon="$(git -C "$P" rev-parse --path-format=absolute --git-common-dir)"; mkdir -p "$pcommon/info"; printf '/rv/\n' >> "$pcommon/info/exclude"
  commit_in "$A" impl; hw "$A" --role implement --status done --head HEAD; route_in "$A" >/dev/null 2>&1
  mkdir -p "$B/rv"; printf 'review\n' > "$B/rv/r01.md"
  hw "$B" --role review --status done --verdict pass --head HEAD --report rv/r01.md
  finish_in "$A" add-export >/dev/null 2>&1
  if [[ ! -d "$B" || ! -d "$F" ]]; then bad "cleanup fixture has review and finish worktrees"; fi
  # A Work Item in the implementer worktree, ignored like the project's /work-items/WI-*/ rule.
  printf '/work-items/WI-*/\n' >> "$pcommon/info/exclude"
  mkdir -p "$A/work-items/WI-20261119-x/agents"; printf 'drill\n' > "$A/work-items/WI-20261119-x/agents/drill.md"

  out="$(clean_in "$A" add-export --yes 2>&1)"; rc=$?
  [[ "$rc" != 0 && -z "$(deleted)" && -d "$A" && -d "$B" && -d "$F" ]] && grep -q 'review' <<<"$out"; check "an unfinished loop is refused and the newest record named" || { printf '       %s\n' "$out"; }

  hw "$F" --role finish --status done --head HEAD
  printf 'x\n' > "$B/stray.txt"
  out="$(clean_in "$P" add-export --yes 2>&1)"; rc=$?
  [[ "$rc" != 0 && -z "$(deleted)" && -d "$A" && -d "$B" && -d "$F" ]] && grep -q "$B" <<<"$out"; check "a worktree with uncommitted changes stops cleanup and is named" || { printf '       %s\n' "$out"; }
  rm "$B/stray.txt"

  out="$(clean_in "$P" add-export 2>&1)"; rc=$?
  [[ "$rc" == 0 && -z "$(deleted)" && -d "$A" && -d "$B" && -d "$F" ]] && grep -q 'sess-1' <<<"$out" && grep -q 'sess-2' <<<"$out" && grep -q 'sess-3' <<<"$out" \
    && grep -q "$A" <<<"$out" && grep -q "$B" <<<"$out" && grep -q "$F" <<<"$out" && grep -q -- '--yes' <<<"$out"; check "without --yes it lists the sessions and worktrees and changes nothing" || { printf '       %s\n' "$out"; }
  grep -q "work-items/WI-20261119-x" <<<"$out" && [[ -f "$A/work-items/WI-20261119-x/agents/drill.md" ]]; check "the preview names the Work Items it will archive" || { printf '       %s\n' "$out"; }

  out="$(clean_in "$P" add-export --yes 2>&1)"; rc=$?
  arc="$P/.agent-handoff/archive/add-export"
  [[ "$rc" == 0 && -f "$arc/$(basename "$A")/01-implement.yaml" && -f "$arc/$(basename "$B")/02-review.yaml" && -f "$arc/$(basename "$B")/rv/r01.md" \
    && -n "$(ls "$arc/$(basename "$F")"/*-finish.yaml 2>/dev/null)" ]]; check "records and review reports are archived in the main worktree" || { printf '       %s\n' "$out"; }
  [[ -f "$arc/$(basename "$A")/work-items/WI-20261119-x/agents/drill.md" && ! -e "$A" ]]; check "a Work Item in a removed worktree is archived with its files" || { printf '       %s\n' "$out"; }
  [[ "$(deleted | sort | tr '\n' ' ')" == "sess-1 sess-2 sess-3 " ]]; check "each loop session is deleted once" || printf '       %s\n' "($(deleted | tr '\n' ' '))"
  [[ ! -e "$A" && ! -e "$B" && ! -e "$F" && "$(git -C "$P" worktree list | wc -l | tr -d ' ')" == 1 ]] && git -C "$P" show-ref --verify --quiet refs/heads/feature/add-export \
    && ! grep -q -- '--force' "$FAKE_XIRP_DIR/calls" 2>/dev/null; check "loop worktrees are removed and the feature branch is kept" || { git -C "$P" worktree list | sed 's/^/       /'; }
  [[ "$(git -C "$P" status --short | wc -l | tr -d ' ')" == 0 ]]; check "the archive stays out of Git"

  # Implementer in the main worktree: cleanup keeps it.
  H="$tmp/clean-here"; new_project "$H"; use_project "$H"; fresh_state c2; git -C "$H" switch -q feature/add-export
  start_in "$H" add-export --worktree here >/dev/null 2>&1
  printf 'r\n' > "$H/.agent-handoff/r.md"
  hw "$H" --role implement --status done --head HEAD
  hw "$H" --role review --status done --verdict pass --head HEAD --report .agent-handoff/r.md
  hw "$H" --role finish --status done --head HEAD
  awk '/^reviewer:/{r=1} r&&/^  session:/{print "  session: rev-2"; r=0; next} {print}' "$H/.agent-handoff/add-export/loop.yaml" > "$H/l.tmp" && mv "$H/l.tmp" "$H/.agent-handoff/add-export/loop.yaml"
  hcommon="$(git -C "$H" rev-parse --path-format=absolute --git-common-dir)"; mkdir -p "$hcommon/info"; printf '/work-items/WI-*/\n' >> "$hcommon/info/exclude"
  mkdir -p "$H/work-items/WI-20261119-x"; printf 'wi\n' > "$H/work-items/WI-20261119-x/README.md"
  out="$(clean_in "$H" add-export --yes 2>&1)"; rc=$?
  [[ "$rc" == 0 && -d "$H/.git" && "$(deleted | sort | tr '\n' ' ')" == "rev-2 sess-1 " && -f "$H/.agent-handoff/archive/add-export/$(basename "$H")/03-finish.yaml" ]]; check "an implementer in the main worktree keeps the main worktree" || { printf '       %s\n' "$out"; }
  [[ -f "$H/work-items/WI-20261119-x/README.md" ]]; check "a Work Item in the kept main worktree stays in place"
  # Abandoned loop: no finish record; --abandon cleans it with the same safety checks.
  Q="$tmp/clean-abandon"; new_project "$Q"; use_project "$Q"; fresh_state c3
  start_in "$Q" add-export >/dev/null 2>&1; QA="$Q-add-export"
  commit_in "$QA" impl; hw "$QA" --role implement --status done --head HEAD
  out="$(clean_in "$Q" add-export --abandon 2>&1)"; rc=$?
  [[ "$rc" == 0 && -d "$QA" && -z "$(deleted)" ]] && grep -qi 'abandon' <<<"$out"; check "--abandon without --yes lists the plan for an unfinished loop and changes nothing" || { printf '       %s\n' "$out"; }
  printf 'x\n' > "$QA/stray.txt"
  out="$(clean_in "$Q" add-export --abandon --yes 2>&1)"; rc=$?
  [[ "$rc" != 0 && -d "$QA" && -z "$(deleted)" ]]; check "--abandon still refuses a worktree with uncommitted changes" || { printf '       %s\n' "$out"; }
  rm "$QA/stray.txt"
  out="$(clean_in "$Q" add-export --abandon --yes 2>&1)"; rc=$?
  [[ "$rc" == 0 && ! -e "$QA" && "$(deleted)" == sess-1 && -f "$Q/.agent-handoff/archive/add-export/$(basename "$QA")/01-implement.yaml" ]] \
    && git -C "$Q" show-ref --verify --quiet refs/heads/feature/add-export; check "--abandon --yes archives, deletes the sessions and worktrees, and keeps the branch" || { printf '       %s\n' "$out"; }
  # codex-handoff-python-impl-r01/F-03: a rerun after a failed worktree removal archives the same symlink again.
  # git that refuses "worktree remove" once, while $tmp/refuse-remove exists.
  RG="$tmp/git-refuse-remove"; mkdir -p "$RG"
  printf '#!/usr/bin/env bash\nif [[ -e "%s" && " $* " == *" worktree remove "* ]]; then rm -f "%s"; echo "fatal: refused" >&2; exit 1; fi\nexec "%s" "$@"\n' \
    "$tmp/refuse-remove" "$tmp/refuse-remove" "$REAL_GIT" > "$RG/git"; chmod +x "$RG/git"
  # rerun_case <name> <link path in the worktree> <target> <link path in the archive>: one symlink, two cleanups.
  rerun_case() {
    local S="$tmp/clean-$1" SA out1 out2 rc1 rc2 sarc c
    new_project "$S"; use_project "$S"; fresh_state "c-$1"
    start_in "$S" add-export >/dev/null 2>&1; SA="$S-add-export"
    commit_in "$SA" impl; hw "$SA" --role implement --status done --head HEAD
    c="$(git -C "$S" rev-parse --path-format=absolute --git-common-dir)"; mkdir -p "$c/info"; printf '/work-items/WI-*/\n' >> "$c/info/exclude"
    mkdir -p "$SA/work-items/WI-20261203-l"; printf 'wi\n' > "$SA/work-items/WI-20261203-l/README.md"
    ln -s "$3" "$SA/$2"; : > "$tmp/refuse-remove"
    out1="$(PATH="$RG:$PATH" clean_in "$S" add-export --abandon --yes 2>&1)"; rc1=$?
    [[ "$rc1" != 0 && -d "$SA" && ! -e "$tmp/refuse-remove" && "$(readlink "$SA/$2")" == "$3" ]]; check "$1: a refused worktree removal fails cleanup and leaves the worktree and its symlink" || printf '       %s\n' "rc $rc1" "$out1"
    out2="$(PATH="$RG:$PATH" clean_in "$S" add-export --abandon --yes 2>&1)"; rc2=$?
    sarc="$S/.agent-handoff/archive/add-export/$(basename "$SA")"
    [[ "$rc2" == 0 && ! -e "$SA" ]] && git -C "$S" show-ref --verify --quiet refs/heads/feature/add-export; check "$1: the rerun completes, removes the worktree and keeps the branch" || printf '       %s\n' "rc $rc2" "$out2"
    [[ -L "$sarc/$4" && "$(readlink "$sarc/$4")" == "$3" && -f "$sarc/$4" ]]; check "$1: the symlink stays a symlink with its target in the archive" || ls -l "$(dirname "$sarc/$4")"
  }
  rerun_case rerun-records .agent-handoff/add-export/latest 01-implement.yaml latest
  rerun_case rerun-work-item work-items/WI-20261203-l/readme-link README.md work-items/WI-20261203-l/readme-link
  # codex-handoff-python-impl-r02/F-03: a file archived by the failed run that became a symlink is replaced on the rerun.
  # relink_case <name> <path in the worktree> <target> <path in the archive>: a file, a failed cleanup, then a symlink.
  relink_case() {
    local S="$tmp/clean-$1" SA out1 out2 rc1 rc2 sarc c
    new_project "$S"; use_project "$S"; fresh_state "c-$1"
    start_in "$S" add-export >/dev/null 2>&1; SA="$S-add-export"
    commit_in "$SA" impl; hw "$SA" --role implement --status done --head HEAD
    c="$(git -C "$S" rev-parse --path-format=absolute --git-common-dir)"; mkdir -p "$c/info"; printf '/work-items/WI-*/\n' >> "$c/info/exclude"
    mkdir -p "$SA/work-items/WI-20261203-l"; printf 'wi\n' > "$SA/work-items/WI-20261203-l/README.md"
    printf 'old\n' > "$SA/$2"; : > "$tmp/refuse-remove"
    out1="$(PATH="$RG:$PATH" clean_in "$S" add-export --abandon --yes 2>&1)"; rc1=$?
    sarc="$S/.agent-handoff/archive/add-export/$(basename "$SA")"
    [[ "$rc1" != 0 && -d "$SA" && -f "$sarc/$4" && ! -L "$sarc/$4" ]]; check "$1: the failed run archived the file" || printf '       %s\n' "rc $rc1" "$out1"
    rm "$SA/$2"; ln -s "$3" "$SA/$2"
    out2="$(PATH="$RG:$PATH" clean_in "$S" add-export --abandon --yes 2>&1)"; rc2=$?
    [[ "$rc2" == 0 && ! -e "$SA" ]] && git -C "$S" show-ref --verify --quiet refs/heads/feature/add-export; check "$1: the rerun completes, removes the worktree and keeps the branch" || printf '       %s\n' "rc $rc2" "$out2"
    [[ -L "$sarc/$4" && "$(readlink "$sarc/$4")" == "$3" && -f "$sarc/$4" ]]; check "$1: the archive holds the symlink with its target" || ls -l "$(dirname "$sarc/$4")"
  }
  relink_case relink-records .agent-handoff/add-export/latest 01-implement.yaml latest
  relink_case relink-work-item work-items/WI-20261203-l/readme-link README.md work-items/WI-20261203-l/readme-link
  # codex-handoff-python-impl-r03: a symlink archived by the failed run that became a file must not be written through.
  # unlink_case <name> <path in the worktree> <target> <path in the archive> <archive path of the target>
  unlink_case() {
    local S="$tmp/clean-$1" SA out1 out2 rc1 rc2 sarc c before
    new_project "$S"; use_project "$S"; fresh_state "c-$1"
    start_in "$S" add-export >/dev/null 2>&1; SA="$S-add-export"
    commit_in "$SA" impl; hw "$SA" --role implement --status done --head HEAD
    c="$(git -C "$S" rev-parse --path-format=absolute --git-common-dir)"; mkdir -p "$c/info"; printf '/work-items/WI-*/\n' >> "$c/info/exclude"
    mkdir -p "$SA/work-items/WI-20261203-l"; printf 'wi\n' > "$SA/work-items/WI-20261203-l/README.md"
    ln -s "$3" "$SA/$2"; : > "$tmp/refuse-remove"
    out1="$(PATH="$RG:$PATH" clean_in "$S" add-export --abandon --yes 2>&1)"; rc1=$?
    sarc="$S/.agent-handoff/archive/add-export/$(basename "$SA")"
    before="$(cat "$sarc/$5")"
    [[ "$rc1" != 0 && -d "$SA" && -L "$sarc/$4" ]]; check "$1: the failed run archived the symlink" || printf '       %s\n' "rc $rc1" "$out1"
    rm "$SA/$2"; printf 'new content\n' > "$SA/$2"
    out2="$(PATH="$RG:$PATH" clean_in "$S" add-export --abandon --yes 2>&1)"; rc2=$?
    [[ "$rc2" == 0 && ! -e "$SA" ]] && git -C "$S" show-ref --verify --quiet refs/heads/feature/add-export; check "$1: the rerun completes, removes the worktree and keeps the branch" || printf '       %s\n' "rc $rc2" "$out2"
    [[ -f "$sarc/$4" && ! -L "$sarc/$4" && "$(cat "$sarc/$4")" == "new content" ]]; check "$1: the archive holds a regular file with the new content" || ls -l "$(dirname "$sarc/$4")"
    [[ "$(cat "$sarc/$5")" == "$before" ]]; check "$1: the former link target in the archive is untouched" || cat "$sarc/$5"
  }
  unlink_case unlink-records .agent-handoff/add-export/latest 01-implement.yaml latest 01-implement.yaml
  unlink_case unlink-work-item work-items/WI-20261203-l/readme-link README.md work-items/WI-20261203-l/readme-link work-items/WI-20261203-l/README.md
  # codex-handoff-python-impl-r04/F-05: a symlink to a directory archived by the failed run that became a real directory is refused (cp: Not a directory).
  # dirlink_case <name> <path prefix in the worktree> <path prefix in the archive, or empty>
  dirlink_case() {
    local S="$tmp/clean-$1" SA out1 out2 rc1 rc2 sarc c before ap="$3"
    new_project "$S"; use_project "$S"; fresh_state "c-$1"
    start_in "$S" add-export >/dev/null 2>&1; SA="$S-add-export"
    commit_in "$SA" impl; hw "$SA" --role implement --status done --head HEAD
    c="$(git -C "$S" rev-parse --path-format=absolute --git-common-dir)"; mkdir -p "$c/info"; printf '/work-items/WI-*/\n' >> "$c/info/exclude"
    mkdir -p "$SA/work-items/WI-20261203-l"; printf 'wi\n' > "$SA/work-items/WI-20261203-l/README.md"
    mkdir -p "$SA/$2/dd"; printf 'kept\n' > "$SA/$2/dd/a.txt"; ln -s dd "$SA/$2/ll"; : > "$tmp/refuse-remove"
    out1="$(PATH="$RG:$PATH" clean_in "$S" add-export --abandon --yes 2>&1)"; rc1=$?
    sarc="$S/.agent-handoff/archive/add-export/$(basename "$SA")"; [[ -n "$ap" ]] && ap="$ap/"
    before="$(cd "$sarc/${ap}dd" && ls -l . && cat a.txt)"
    [[ "$rc1" != 0 && -d "$SA" && -L "$sarc/${ap}ll" ]]; check "$1: the failed run archived the directory and its symlink" || printf '       %s\n' "rc $rc1" "$out1"
    rm "$SA/$2/ll"; mkdir "$SA/$2/ll"; printf 'new\n' > "$SA/$2/ll/b.txt"
    out2="$(PATH="$RG:$PATH" clean_in "$S" add-export --abandon --yes 2>&1)"; rc2=$?
    [[ "$rc2" != 0 && -d "$SA" ]] && git -C "$S" show-ref --verify --quiet refs/heads/feature/add-export && grep -q 'could not archive' <<<"$out2" && grep -q 'Not a directory' <<<"$out2"; check "$1: the rerun is refused, naming the archive failure, and keeps the worktree and branch" || printf '       %s\n' "rc $rc2" "$out2"
    [[ -L "$sarc/${ap}ll" && "$(readlink "$sarc/${ap}ll")" == dd && "$(cd "$sarc/${ap}dd" && ls -l . && cat a.txt)" == "$before" ]]; check "$1: the archive is unchanged and the link target was not written through" || ls -lR "$sarc/${ap}dd"
  }
  dirlink_case dirlink-records .agent-handoff/add-export ""
  dirlink_case dirlink-work-item work-items/WI-20261203-l work-items/WI-20261203-l
  # codex-handoff-python-impl-r05/F-05: the archive destination root itself is a symlink. The records archived on the
  # first run put a symlink where a Work Item added before the rerun is archived; the rerun must refuse, not write through.
  rootlink_case() {
    local S="$tmp/clean-rootlink" SA out1 out2 rc1 rc2 sarc c before
    new_project "$S"; use_project "$S"; fresh_state c-rootlink
    start_in "$S" add-export >/dev/null 2>&1; SA="$S-add-export"
    commit_in "$SA" impl; hw "$SA" --role implement --status done --head HEAD
    c="$(git -C "$S" rev-parse --path-format=absolute --git-common-dir)"; mkdir -p "$c/info"; printf '/work-items/WI-*/\n' >> "$c/info/exclude"
    mkdir -p "$SA/.agent-handoff/add-export/work-items/dd"; printf 'kept\n' > "$SA/.agent-handoff/add-export/work-items/dd/a.txt"
    ln -s dd "$SA/.agent-handoff/add-export/work-items/WI-20261203-r"; : > "$tmp/refuse-remove"
    out1="$(PATH="$RG:$PATH" clean_in "$S" add-export --abandon --yes 2>&1)"; rc1=$?
    sarc="$S/.agent-handoff/archive/add-export/$(basename "$SA")"
    before="$(cd "$sarc/work-items/dd" && ls -l . && cat a.txt)"
    [[ "$rc1" != 0 && -d "$SA" && -L "$sarc/work-items/WI-20261203-r" ]]; check "rootlink: the failed run archived a symlink where the Work Item's archive will go" || printf '       %s\n' "rc $rc1" "$out1"
    mkdir -p "$SA/work-items/WI-20261203-r"; printf 'new\n' > "$SA/work-items/WI-20261203-r/README.md"
    out2="$(PATH="$RG:$PATH" clean_in "$S" add-export --abandon --yes 2>&1)"; rc2=$?
    [[ "$rc2" != 0 && -d "$SA" ]] && grep -q 'could not archive' <<<"$out2" && grep -q 'Not a directory' <<<"$out2"; check "rootlink: the rerun is refused and keeps the worktree" || printf '       %s\n' "rc $rc2" "$out2"
    [[ -L "$sarc/work-items/WI-20261203-r" && "$(cd "$sarc/work-items/dd" && ls -l . && cat a.txt)" == "$before" ]]; check "rootlink: the archived directory the symlink points to is unchanged" || ls -lR "$sarc/work-items"
  }
  rootlink_case
  [[ -x "$ROOT/scripts/handoff/handoff-cleanup" ]] && grep -q 'handoff-cleanup' "$ROOT/scripts/handoff/install.sh" && grep -q 'handoff-cleanup' "$ROOT/docs/agent-handoff/README.md"; check "handoff-cleanup is installed and documented"

finish_section cleanup
