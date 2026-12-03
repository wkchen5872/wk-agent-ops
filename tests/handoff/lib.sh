#!/usr/bin/env bash
# Shared setup and helpers for the handoff test sections (tests/handoff/<section>.sh), sourced by each section.
# Every section runs in its own process with its own $tmp. Run sections through tests/test_agent_handoff.sh.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SKILL="$ROOT/template/common/skills/agent-handoff"
KV="$SKILL/scripts/kv.sh"
WRITE="$SKILL/scripts/handoff-write"
fail=0
# Run inside a Herdr app terminal, the route would name that terminal as the stopping session.
unset HC_TERMINAL_ID

ok() { printf '  ok   %s\n' "$1"; }
bad() { printf '  FAIL %s\n' "$1"; fail=1; }
# check <name>: ok or FAIL from the exit status of the command just before it; returns 1 on FAIL for a diagnostic.
check() { local rc=$? name="$1"; if (( rc == 0 )); then ok "$name"; else bad "$name"; return 1; fi; }

new_repo() {
  local dir="$1"
  git init -q -b main "$dir"
  git -C "$dir" config user.email test@example.com
  git -C "$dir" config user.name "Handoff Test"
  git -C "$dir" config commit.gpgsign false
  printf '/.agent-handoff/\n' > "$dir/.gitignore"
  printf 'seed\n' > "$dir/README.md"
  git -C "$dir" add .gitignore README.md
  git -C "$dir" commit -qm seed
}

tmp="$(cd "$(mktemp -d "${TMPDIR:-/tmp}/wk-handoff.XXXXXX")" && pwd -P)"
trap 'rm -rf "$tmp"' EXIT
# A version-manager shim for python3 (pyenv: about 0.17 s per start) dominated the run time. Resolve it once and put
# a python3 that execs the interpreter it picks first on PATH. A wrapper, not a symlink: a virtualenv's python is
# only recognized under its own path. PATHs a test builds itself (nopy_path, path_without) are not affected.
if py="$(python3 -I -B -c 'import sys; print(sys.executable)' 2>/dev/null)" && [[ -x "$py" ]]; then
  mkdir "$tmp/python-bin" && printf '#!/bin/sh\nexec %s "$@"\n' "$(printf '%q' "$py")" > "$tmp/python-bin/python3" \
    && chmod +x "$tmp/python-bin/python3" && PATH="$tmp/python-bin:$PATH"
fi

# ---------------------------------------------------------------- test doubles for xirp, gh and notify
ROUTE="$ROOT/scripts/handoff/handoff-route"
# Fake CLIs (one file each; see the header of each file for what it models and its switches).
FAKES="$ROOT/tests/handoff/fakes"
# hook_home <dir>: a HOME where handoff-route is registered for Claude Code and Codex.
hook_home() {
  mkdir -p "$1/.claude" "$1/.codex"
  jq -n '{hooks:{Stop:[{matcher:"",hooks:[{type:"command",command:"bash \"~/.config/wk-workflow/handoff/handoff-route\""}]}]}}' | tee "$1/.claude/settings.json" > "$1/.codex/hooks.json"
}
REAL_HOME="$HOME"; TEST_HOME="$tmp/home-test"; hook_home "$TEST_HOME"
# Commands run with the test HOME, unless a test sets its own HOME for the call.
thome() { if [[ "$HOME" == "$REAL_HOME" ]]; then printf '%s' "$TEST_HOME"; else printf '%s' "$HOME"; fi; }
herdr_calls() { cat "$FAKE_XIRP_DIR/herdr/calls" 2>/dev/null; }
herdr_prompts() { cat "$FAKE_XIRP_DIR/herdr/prompts" 2>/dev/null; }

# new_loop <dir> [review-mode] [finish-trigger] [max] : repo with a loop for change add-export
new_loop() {
  local d="$1" mode="${2:-shared}" trig="${3:-ask}" max="${4:-3}"
  new_repo "$d"; add_change "$d"; git -C "$d" switch -q -c feature/add-export
  mkdir -p "$d/.agent-handoff/add-export"
  cat > "$d/.agent-handoff/add-export/loop.yaml" <<YAML
change: add-export
max_rounds: $max
implementer:
  session: impl-1
  worktree: $d
reviewer:
  session:
  worktree:
finish:
  session:
  worktree:
  trigger: $trig
review_template:
  worktree: $mode
  harness: codex
  model: gpt-6.1-sol
  effort: high
  name: "codex - review - {change}"
  prompt: "\$change-impl-review {change} commit {head} round {round} reports .agent-handoff/{change}/reviews/ previous {report} {author}"
finish_template:
  worktree: shared
  harness: codex
  model: gpt-5.6-terra
  effort: medium
  name: "codex - finish - {change}"
  prompt: "\$openspec-commit {change}"
YAML
}
fresh_state() { export FAKE_XIRP_DIR="$tmp/state-$1"; rm -rf "$FAKE_XIRP_DIR"; mkdir -p "$FAKE_XIRP_DIR/herdr" "$FAKE_XIRP_DIR/happ" "$FAKE_XIRP_DIR/hc"; }
use_project() { export FAKE_PROJECT_PATH="$(dirname "$(git -C "$1" rev-parse --path-format=absolute --git-common-dir)")"; }
# Hook mode run synchronously (HANDOFF_ROUTE_WAIT=1), as when an agent stops.
route_in() { (cd "$1" && PATH="$FAKES:$PATH" HANDOFF_NOTIFY="$FAKES/notify.sh" HANDOFF_CREATE_WAIT=2 HANDOFF_ROUTE_WAIT=1 CHIRP_SESSION_ID="${T_SID-chirp-1}" "$ROUTE" </dev/null); }
hw() { local d="$1"; shift; (cd "$d" && "$WRITE" --change add-export "$@") >/dev/null 2>&1; }
commit_in() { printf '%s\n' "$2" > "$1/work.txt"; git -C "$1" add work.txt; git -C "$1" commit -qm "$2"; }
msgs() { cat "$FAKE_XIRP_DIR/messages" 2>/dev/null; }
notes() { cat "$FAKE_XIRP_DIR/notified" 2>/dev/null; }
created() { cat "$FAKE_XIRP_DIR/count" 2>/dev/null || echo 0; }

# ---------------------------------------------------------------- handoff notifications
jl() { cat "$FAKE_XIRP_DIR/handoff.jsonl" 2>/dev/null; }
kinds() { jl | jq -r .kind 2>/dev/null | paste -sd' ' -; }
jt() { jl | tail -1 | jq -e "$@" >/dev/null 2>&1; }
ncount() { if [[ -f "$FAKE_XIRP_DIR/notified" ]]; then wc -l < "$FAKE_XIRP_DIR/notified" | tr -d ' '; else echo 0; fi; }
routed() { grep -qxF "$2" "$1/.agent-handoff/add-export/.routed" 2>/dev/null; }
# lset <file> <key> <value>: write one key as the runtime does (kvfile.write_key).
lset() { python3 -I -B -c 'import sys; sys.path.insert(0, sys.argv[1]); from handoff_runtime import kvfile; kvfile.write_key(*sys.argv[2:])' "$ROOT/scripts/handoff" "$@"; }
# mode_of <file>: its permission bits in octal (600); stat's flags differ between BSD and GNU.
mode_of() { python3 -I -B -c 'import os, sys; print("%o" % (os.stat(sys.argv[1]).st_mode & 0o7777))' "$1"; }
rpt() { printf 'r\n' > "$1/r.md"; mkdir -p "$1/.git/info"; printf '/r.md\n' >> "$1/.git/info/exclude"; }
# one_record <dir> <state> <handoff-write args...>: fresh loop and state with one record written
one_record() { local d="$1" s="$2"; shift 2; new_loop "$d"; use_project "$d"; fresh_state "$s"; rpt "$d"; hw "$d" "$@"; }

# ---------------------------------------------------------------- launcher (handoff-start)
START="$ROOT/scripts/handoff/handoff-start"
FINISH="$ROOT/scripts/handoff/handoff-finish"
add_change() {
  mkdir -p "$1/openspec/changes/add-export"; printf 'p\n' > "$1/openspec/changes/add-export/proposal.md"
  git -C "$1" add openspec; git -C "$1" commit -qm change
}
# new_project <dir>: main worktree on main, with an active change, its branch and role templates
new_project() {
  local d="$1"; new_repo "$d"; add_change "$d"; git -C "$d" branch feature/add-export
  mkdir -p "$d/.agent-handoff"; cp "$SKILL/roles.example.yaml" "$d/.agent-handoff/roles.yaml"
}
start_in() { local d="$1"; shift; (cd "$d" && HOME="$(thome)" PATH="${PF_PATH:-$FAKES:$PATH}" HANDOFF_CREATE_WAIT=2 "$START" "$@" </dev/null); }
finish_in() { local d="$1"; shift; (cd "$d" && HOME="$(thome)" PATH="${PF_PATH:-$FAKES:$PATH}" HANDOFF_CREATE_WAIT=2 "$FINISH" "$@" </dev/null); }
role_in() { local d="$1"; shift; (cd "$d" && HOME="$(thome)" PATH="${PF_PATH:-$FAKES:$PATH}" HANDOFF_NOTIFY="$FAKES/notify.sh" HANDOFF_CREATE_WAIT=2 "$ROOT/scripts/handoff/handoff-role" "$@" </dev/null); }
deleted() { cat "$FAKE_XIRP_DIR/deleted" 2>/dev/null; }
# git that moves feature/add-export to $FAKE_GIT_MOVE_TO just before "worktree add" (test-only race injection).
REAL_GIT="$(command -v git)"; GITSHIM="$tmp/gitshim"; mkdir -p "$GITSHIM"
cat > "$GITSHIM/git" <<SH
#!/usr/bin/env bash
if [[ -n "\${FAKE_GIT_MOVE_TO:-}" && "\$1" == -C && " \$* " == *" worktree add "* ]]; then "$REAL_GIT" -C "\$2" update-ref refs/heads/feature/add-export "\$FAKE_GIT_MOVE_TO"; fi
exec "$REAL_GIT" "\$@"
SH
chmod +x "$GITSHIM/git"
# wrpt <worktree>: an ignored review report r.md in a linked worktree
wrpt() { local i; i="$(git -C "$1" rev-parse --path-format=absolute --git-common-dir)/info"; printf 'r\n' > "$1/r.md"; mkdir -p "$i"; printf '/r.md\n' >> "$i/exclude"; }

# ---------------------------------------------------------------- environment checks (checks.preflight, handoff-doctor)
DOCTOR="$ROOT/scripts/handoff/handoff-doctor"
# pf <dir> <file> <sections...>: run checks.preflight in <dir> with the test HOME and the fakes
pf() {
  local d="$1"; shift
  (cd "$d" && export HOME="$(thome)" PATH="${PF_PATH:-$FAKES:$PATH}" HANDOFF_NOTIFY="${PF_NOTIFY-$FAKES/notify.sh}"
   python3 -I -B -c 'import sys; sys.path.insert(0, sys.argv[1]); from handoff_runtime import checks; sys.exit(checks.preflight(sys.argv[2], sys.argv[3:]))' \
     "$ROOT/scripts/handoff" "$@")
}
doctor_in() { local d="$1"; shift; (cd "$d" && HOME="$(thome)" PATH="${PF_PATH:-$FAKES:$PATH}" HANDOFF_NOTIFY="${PF_NOTIFY-$FAKES/notify.sh}" "$DOCTOR" "$@" </dev/null); }
# A PATH with every fake but one tool, and nothing that could hold the real one.
path_without() { local b="$tmp/bin-without-$1"; rm -rf "$b"; cp -R "$FAKES" "$b"; rm -f "$b/$1"; ln -sf "$(command -v jq)" "$b/jq"; printf '%s' "$b:/usr/bin:/bin"; }

# ---------------------------------------------------------------- Python availability (handoff-shim, design D2)
# nopy_path: a PATH of one directory holding the fakes and links to the commands the entry points and fakes run,
# and no python3 (/usr/bin may hold one, so it is not on this PATH).
nopy_path() {
  local b="$tmp/bin-nopython" c p
  if [[ ! -d "$b" ]]; then
    cp -R "$FAKES" "$b"
    for c in bash sh env git jq awk sed grep head tail cat cut tr sort uniq wc mkdir rmdir rm mv cp ln ls dirname basename \
      date mktemp sleep touch chmod find readlink uname tee paste xargs install diff comm id; do
      p="$(command -v "$c")" && [[ "$p" == /* ]] && ln -sf "$p" "$b/$c"
    done
  fi
  printf '%s' "$b"
}
# A fake python3 that answers from files in $FAKE_PY_DIR: version (printed by the version probe; absent: nothing),
# probe-rc and run-rc (exit codes of the probe and of a runtime call, default 0), delay (seconds slept before
# every call). Every call is logged to $FAKE_PY_DIR/calls as "probe <args>" or "run <args>"; the probe is
# "python3 ... -c <code>" with nothing after the code.
PYSHIM="$tmp/pyshim"; mkdir -p "$PYSHIM"
cat > "$PYSHIM/python3" <<'SH'
#!/usr/bin/env bash
D="${FAKE_PY_DIR:?}"
sleep "$(cat "$D/delay" 2>/dev/null || echo 0)"
c=0; for ((i = 1; i <= $#; i++)); do [[ "${!i}" == -c ]] && { c=$i; break; }; done
if (( c && $# == c + 1 )); then
  printf 'probe %s\n' "$*" >> "$D/calls"; cat "$D/version" 2>/dev/null; exit "$(cat "$D/probe-rc" 2>/dev/null || echo 0)"
fi
printf 'run %s\n' "$*" >> "$D/calls"; exit "$(cat "$D/run-rc" 2>/dev/null || echo 0)"
SH
chmod +x "$PYSHIM/python3"
# py_unusable <missing|exit-nonzero|no-version|3.8>: set PY_PATH to a PATH where python3 is unusable that way,
# with a fresh $FAKE_PY_DIR (exported).
py_unusable() {
  export FAKE_PY_DIR="$tmp/fakepy-$1"; rm -rf "$FAKE_PY_DIR"; mkdir -p "$FAKE_PY_DIR"
  PY_PATH="$PYSHIM:$(nopy_path)"
  case "$1" in
    missing) PY_PATH="$(nopy_path)" ;;
    exit-nonzero) printf '3\n' > "$FAKE_PY_DIR/probe-rc" ;;
    3.8) printf '3.8.18\n' > "$FAKE_PY_DIR/version" ;;
  esac
}
# py_only_probed <condition>: the fake python3 was asked for its version once and never ran the runtime.
py_only_probed() { [[ "$1" == missing ]] || [[ "$(grep -c . "$FAKE_PY_DIR/calls" 2>/dev/null)" == 1 && "$(grep -c '^probe ' "$FAKE_PY_DIR/calls")" == 1 ]]; }

# ---------------------------------------------------------------- herdr host
HS() { printf '%s' "$FAKE_XIRP_DIR/herdr"; }
# herdr_project <dir> [roles.yaml lines...]: project whose roles all run on herdr (plus the given lines)
herdr_project() {
  local d="$1" l; shift; new_project "$d"; use_project "$d"
  { printf 'host: herdr\n'; for l in "$@"; do printf '%s\n' "$l"; done; cat "$d/.agent-handoff/roles.yaml"; } > "$d/r.tmp" && mv "$d/r.tmp" "$d/.agent-handoff/roles.yaml"
}

# ---------------------------------------------------------------- herdr-app host (Herdr desktop app)
HA() { printf '%s' "$FAKE_XIRP_DIR/happ"; }
HC() { printf '%s' "$FAKE_XIRP_DIR/hc"; }
# happ_do <command>: the recorded herdr-app do calls of that command, one JSON array each
happ_do() { jq -c --arg c "$1" 'select(.[0] == "do" and .[1] == $c)' "$(HA)/calls" 2>/dev/null; }
# happ_opt <call-json> <option>: that option's value in one recorded call
happ_opt() { jq -r --arg k "--$2" '. as $a | [range(length) | select($a[.] == $k) | $a[. + 1]][0] // empty' <<<"$1"; }
hc_sends() { cat "$(HC)/sends" 2>/dev/null; }
# happ_project <dir> [roles.yaml lines...]: project whose roles all run on the Herdr app (plus the given lines)
happ_project() {
  local d="$1" l; shift; new_project "$d"; use_project "$d"
  { printf 'host: herdr-app\n'; for l in "$@"; do printf '%s\n' "$l"; done; cat "$d/.agent-handoff/roles.yaml"; } > "$d/r.tmp" && mv "$d/r.tmp" "$d/.agent-handoff/roles.yaml"
}
# happ_loop <dir> <state>: a herdr-app loop with the reviewer opened for round 1; sets AL (worktree) and ALL (loop.yaml)
happ_loop() {
  happ_project "$1"; fresh_state "$2"; start_in "$1" add-export >/dev/null 2>&1; AL="$1-add-export"; ALL="$AL/.agent-handoff/add-export/loop.yaml"
  wrpt "$AL"; commit_in "$AL" impl; hw "$AL" --role implement --status done --head HEAD; route_in "$AL"
}
hclean() { local d="$1"; shift; (cd "$d" && PATH="$FAKES:$PATH" "$ROOT/scripts/handoff/handoff-cleanup" "$@" </dev/null); }


# ---------------------------------------------------------------- design loop (handoff-start --design)
# design_project <dir> [roles.yaml lines...]: a checkout on feature/add-export with the change and the installed
# handoff-write committed, and every role on the Herdr app.
design_project() {
  local d="$1" l; shift; new_repo "$d"; git -C "$d" switch -q -c feature/add-export; add_change "$d"
  mkdir -p "$d/.agents/skills/agent-handoff"; cp -R "$SKILL/scripts" "$d/.agents/skills/agent-handoff/scripts"
  git -C "$d" add .agents; git -C "$d" commit -qm skill
  mkdir -p "$d/.agent-handoff"
  { printf 'host: herdr-app\n'; for l in "$@"; do printf '%s\n' "$l"; done; cat "$SKILL/roles.example.yaml"; } > "$d/.agent-handoff/roles.yaml"
  use_project "$d"
}
# author_term <terminal> <program> <cwd>: a live terminal the fake hc reports
author_term() { jq -n --arg t "$1" --arg p "$2" --arg c "$3" '{address:$t, state:"live", argv:[$p], turn:1, cwd:$c}' > "$(HC)/term-$1"; }
dstart() { local d="$1"; shift; (cd "$d" && HOME="$(thome)" PATH="$FAKES:$PATH" HANDOFF_NOTIFY="$FAKES/notify.sh" HANDOFF_CREATE_WAIT=2 \
  HC_TERMINAL_ID="${AUTHOR-tA}" CHIRP_SESSION_ID="${T_CHIRP-}" "$START" add-export --design "$@" </dev/null); }

# finish_section <name>: end the section, exiting 1 if any assertion failed. Run directly (not through
# tests/test_agent_handoff.sh), it also prints the section result.
finish_section() {
  if [[ -z "${HANDOFF_TEST_RUNNER:-}" ]]; then
    if (( fail )); then printf 'handoff/%s: FAILED\n' "$1"; else printf 'handoff/%s: ok\n' "$1"; fi
  fi
  exit "$fail"
}
