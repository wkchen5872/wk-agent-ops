#!/usr/bin/env bash
# Handoff test section "kv". Run: bash tests/test_agent_handoff.sh kv
# shellcheck source=tests/handoff/lib.sh
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

# ---------------------------------------------------------------- kv parser
  printf 'kv parser\n'
  f="$tmp/sample.yaml"
  cat > "$f" <<'YAML'
# comment line
change: add-export
note: review says: fix the time zone
empty:
implement:
  harness: claude
  prompt: "/openspec-apply-change {change}: then commit"
review:
  harness: codex
  model: gpt-6.1-sol
YAML
  # shellcheck source=/dev/null
  if [[ -f "$KV" ]] && source "$KV" 2>/dev/null; then
    [[ "$(kv_get "$f" change)" == "add-export" ]]; check "reads a top-level value"
    [[ "$(kv_get "$f" note)" == "review says: fix the time zone" ]]; check "keeps colons inside a value"
    [[ "$(kv_get "$f" implement.harness)" == "claude" ]]; check "reads a nested value"
    [[ "$(kv_get "$f" review.harness)" == "codex" ]]; check "keeps sections apart"
    [[ "$(kv_get "$f" implement.prompt)" == "/openspec-apply-change {change}: then commit" ]]; check "strips surrounding double quotes"
    ! kv_get "$f" missing >/dev/null 2>&1; check "missing key fails"
    ! kv_get "$f" implement.model >/dev/null 2>&1; check "missing nested key fails"
    [[ -z "$(kv_get "$f" empty)" ]]; check "empty value reads as empty"
  else
    bad "kv.sh exists and can be sourced"
  fi

# ---------------------------------------------------------------- kv.sh and the Python runtime agree (design D5)
  printf 'kv files: kv_get and handoff_runtime.kvfile\n'
  # The fixtures were written by the bash runtime's kv_set from seed files; backslash.yaml holds the
  # control characters awk -v made of \t and \n.
  KVF="$ROOT/tests/handoff/kv-fixtures"
  PYKV='import sys; sys.path.insert(0, sys.argv[1]); from handoff_runtime import kvfile'
  # shkv / pykv <file> <key...>: "<key><TAB>1<TAB><value>" for a key that is there, "<key><TAB>0" for one that is not.
  shkv() { local f="$1" k v; shift; for k in "$@"; do if v="$(kv_get "$f" "$k")"; then printf '%s\t1\t%s\n' "$k" "$v"; else printf '%s\t0\n' "$k"; fi; done; }
  pykv() { python3 -I -B -c "$PYKV"'
kv = kvfile.load(sys.argv[2])
for k in sys.argv[3:]:
    v = kv.get(k)
    print(k + ("\t0" if v is None else "\t1\t" + v))' "$ROOT/scripts/handoff" "$@"; }
  pyset() { python3 -I -B -c "$PYKV; kvfile.write_key(*sys.argv[2:5])" "$ROOT/scripts/handoff" "$@"; }
  # fkeys <file>: every key a line of the file names (top-level, and section.key under the last top-level key),
  # each top-level key's section with an absent key, and one absent top-level key.
  fkeys() { awk '/^[[:space:]]*$/ { next }
    { s = $0; sub(/^[[:space:]]+/, "", s); n = index(s, ":"); if (n == 0) next; k = substr(s, 1, n - 1)
      if ($0 ~ /^[[:space:]]/) print last "." k; else { print k; print k ".nosuch"; last = k } }
    END { print "nosuch" }' "$1"; }
  kv_ok=1 nf=0
  for f in "$KVF"/*.yaml; do
    nf=$((nf + 1)); keys=(); while IFS= read -r k; do keys+=("$k"); done < <(fkeys "$f")
    d="$(diff <(shkv "$f" "${keys[@]}") <(pykv "$f" "${keys[@]}"))" || { kv_ok=0; printf '    %s:\n%s\n' "$(basename "$f")" "$d"; }
  done
  (( kv_ok && nf == 7 )); check "every key of the 7 fixtures reads the same value, or is absent, in kv_get and python"

  w="$tmp/kvw.yaml"; cp "$KVF/comments.yaml" "$w"
  pyset "$w" implementer.session impl-9
  [[ "$(kv_get "$w" implementer.session)" == impl-9 && "$(diff "$KVF/comments.yaml" "$w" | grep -c '^[<>]')" == 2 ]] \
    && diff "$KVF/comments.yaml" "$w" | grep -q '^7c7$'; check "python updates a key in place and leaves every other line where it was"
  cp "$KVF/comments.yaml" "$w"; pyset "$w" implementer.worktree /w/impl
  [[ "$(kv_get "$w" implementer.worktree)" == /w/impl && "$(grep -vxF '  worktree: /w/impl' "$w")" == "$(cat "$KVF/comments.yaml")" ]] \
    && [[ "$(shkv "$w" implementer.session reviewer.session note)" == "$(shkv "$KVF/comments.yaml" implementer.session reviewer.session note)" ]]; check "python adds a key to its section and only adds that line"
  cp "$KVF/comments.yaml" "$w"; pyset "$w" finish.trigger ask
  [[ "$(kv_get "$w" finish.trigger)" == ask && "$(head -n "$(wc -l < "$KVF/comments.yaml")" "$w")" == "$(cat "$KVF/comments.yaml")" \
    && "$(tail -n 2 "$w")" == "$(printf 'finish:\n  trigger: ask')" ]]; check "python adds a missing section at the end of the file"
  cp "$KVF/backslash.yaml" "$w"
  # shellcheck disable=SC1003
  pyset "$w" note 'C:\temp\new' && pyset "$w" finish.path 'a\tb\\c' && pyset "$w" finish.re '^x\n$'
  [[ "$(kv_get "$w" note)" == 'C:\temp\new' && "$(kv_get "$w" finish.path)" == 'a\tb\\c' && "$(kv_get "$w" finish.re)" == '^x\n$' ]]; check "python writes backslashes as they are and kv_get reads them back"

finish_section kv
