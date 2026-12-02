"""handoff-finish when a write fails (component tests against the fake CLIs, design D11). Each case was a bash case
that made the write fail with a fake mkdir, cp or mv on PATH; here unittest.mock fails the same write in-process,
each case checks that the injection hit that write, and the recovery assertions are the original ones.

Moved from tests/handoff/herdr.sh (codex-herdr-r06/F-01), tests/handoff/pi.sh (codex-pi-handoff-r08/F-01) and
tests/handoff/finish.sh (codex-role-review-r02/F-08, pi-role-review-r04/F-08); the names are unchanged.
"""
import contextlib
import errno
import fnmatch
import glob
import json
import os
import unittest
from unittest import mock

from handoff_runtime import kvfile
from handoff_runtime.commands import finish, role
from loopfixture import FAKES, Fixture, entry_point, run_main

# Helpers of tests/handoff/herdr.sh, pi.sh and finish.sh the fixtures below use.
HERDR_LOOP = '''herdr_loop() {
  herdr_project "$1"; fresh_state "$2"; start_in "$1" add-export >/dev/null 2>&1; HL="$1-add-export"
  local c; c="$(git -C "$HL" rev-parse --path-format=absolute --git-common-dir)"; mkdir -p "$c/info"; printf '/r.md\\n' >> "$c/info/exclude"; printf 'r\\n' > "$HL/r.md"
  commit_in "$HL" impl; hw "$HL" --role implement --status done --head HEAD; route_in "$HL"
}
'''
PI_LOOP = '''pi_auth() { printf '{"status":"%s","provider":"%s","authType":"%s","token":"tok-SECRET-1"}\\n' "$2" "$1" "$3" > "$FAKE_PI_DIR/auth-$1.json"; }
pi_state() {
  export FAKE_PI_DIR="$tmp/fakepi-$1"; rm -rf "$FAKE_PI_DIR"; mkdir -p "$FAKE_PI_DIR"
  printf '%s\\n' 'openai gpt-6.2-sol yes' 'openai-codex gpt-6.2-sol yes' 'openai-codex gpt-6.1-terra yes' 'openai gpt-api-only yes' \\
    'anthropic claude-opus-4-7 yes' 'openai-codex plain-1 no' > "$FAKE_PI_DIR/models"
  pi_auth openai-codex ready oauth; pi_auth openai ready api_key; pi_auth anthropic ready api_key
}
pi_home() {
  local h="$tmp/home-pi-$1" j='{}' d; shift; rm -rf "$h"; mkdir -p "$h/.pi/agent/extensions"; : > "$h/.pi/agent/extensions/wk-handoff.ts"
  for d in "$@"; do j="$(jq --arg d "$d" '. + {($d): true}' <<<"$j")"; done
  printf '%s\\n' "$j" > "$h/.pi/agent/trust.json"; hook_home "$h"; export PI_HOME="$h"
}
pi_template() { local l="$1/.agent-handoff/add-export/loop.yaml" kv; for kv in harness=pi provider=openai-codex model=gpt-6.2-sol effort=high billing=subscription; do lset "$l" "$2.${kv%%=*}" "${kv#*=}"; done; }
PIENV=(PI_CODING_AGENT=true PI_PROVIDER=openai-codex PI_MODEL=gpt-6.2-sol PI_REASONING_LEVEL=high PI_SESSION_ID=pi-sess-1)
'''
RETRY_LOOP = '''passing_loop() {
  local d="$1" fmode="${2:-shared}"
  new_loop "$d" shared ask
  awk -v m="$fmode" '/^finish_template:/{f=1} f && /^  worktree:/{print "  worktree: " m; f=0; next} {print}' "$d/.agent-handoff/add-export/loop.yaml" > "$d/l.tmp" \\
    && mv "$d/l.tmp" "$d/.agent-handoff/add-export/loop.yaml"
  printf 'r\\n' > "$d/r.md"; mkdir -p "$d/.git/info"; printf '/r.md\\n/l.tmp\\n' >> "$d/.git/info/exclude"
  commit_in "$d" impl; hw "$d" --role implement --status done --head HEAD
  hw "$d" --role review --status done --verdict pass --head HEAD --report r.md
}
retry_loop() {
  passing_loop "$1"; commit_in "$1" before-archive
  awk -v s="$2" '/^finish:/{f=1} f&&/^  session:/{print "  session: " s; f=0; next} {print}' "$1/.agent-handoff/add-export/loop.yaml" > "$1/l.tmp" && mv "$1/l.tmp" "$1/.agent-handoff/add-export/loop.yaml"
  hw "$1" --role finish --status blocked --head HEAD --note "step 3: spec sync failed"
}
'''
# kvfile.write_key's temporary file (tempfile.mkstemp: eight characters), not handoff-role's loop.yaml.new.<pid>.
KV_TEMP = "*/loop.yaml." + "[a-z0-9_]" * 8


def failing(name, path_glob, src_glob="*"):
    """Patch os.<name> (mkdir, or replace, given a destination and a source) to fail for a path matching path_glob;
    the list holds each path it failed."""
    real, hits = getattr(os, name), []

    def fake(src, *args, **kwargs):
        path = args[0] if name == "replace" else src
        if fnmatch.fnmatchcase(str(path), path_glob) and (name != "replace" or fnmatch.fnmatchcase(str(src), src_glob)):
            hits.append(str(path))
            raise PermissionError(errno.EACCES, "Permission denied", str(path))
        return real(src, *args, **kwargs)

    return mock.patch("os." + name, fake), hits


class FinishWriteFailureTest(unittest.TestCase):
    def setUp(self):
        self.fx = Fixture()
        self.addCleanup(self.fx.close)

    def finish(self, d, v, patches=()):
        env = {"HOME": v["HOME"], "HANDOFF_CREATE_WAIT": "2", "FAKE_XIRP_DIR": v["STATE"], "FAKE_PROJECT_PATH": v["PROJECT"]}
        env.update({k: v[k] for k in ("FAKE_PI_DIR",) if k in v})
        with entry_point(d, env), contextlib.ExitStack() as stack:
            for p in patches:
                stack.enter_context(p)
            return run_main("finish", finish.main, ["add-export"])

    def role(self, d, v, patches=()):
        """handoff-role moving the blocked finish to a worktree of its own; it runs handoff-finish itself."""
        env = {"HOME": v["HOME"], "HANDOFF_CREATE_WAIT": "2", "HANDOFF_NOTIFY": FAKES + "/notify.sh",
               "FAKE_XIRP_DIR": v["STATE"], "FAKE_PROJECT_PATH": v["PROJECT"]}
        with entry_point(d, env), contextlib.ExitStack() as stack:
            for p in patches:
                stack.enter_context(p)
            return run_main("role", role.main, ["add-export", "finish", "claude:sonnet:high", "--worktree", "new", "--replace"])

    def created(self, v):
        return self.fx.read(v["STATE"] + "/count").strip() or "0"

    def test_claim_mkdir_fails(self):
        """a finish retry claim that cannot be created fails, sends nothing, and can be retried (codex-herdr-r06/F-01)"""
        v = self.fx.bash(HERDR_LOOP + '''herdr_loop "$tmp/herdr-r6a" h51; hw "$HL" --role review --status done --verdict pass --head HEAD --report r.md
finish_in "$HL" add-export >/dev/null 2>&1; commit_in "$HL" archive; hw "$HL" --role finish --status blocked --head HEAD --note "push rejected"
out HL "$HL" STATE "$FAKE_XIRP_DIR" PROJECT "$FAKE_PROJECT_PATH" HOME "$TEST_HOME"''')
        hl = v["HL"]
        retries = lambda: sum(1 for l in self.fx.read(v["STATE"] + "/herdr/prompts").splitlines()
                              if l.startswith("w2:p3") and "重試收尾" in l)
        patch, hits = failing("mkdir", "*.finish-retry-*")
        rc, out = self.finish(hl, v, [patch])
        n1 = retries()
        rc2, out2 = self.finish(hl, v)
        self.assertEqual(hits, [hl + "/.agent-handoff/add-export/.finish-retry-03-finish.yaml"])
        self.assertTrue(rc != 0 and n1 == 0 and rc2 == 0 and retries() == 1, (rc, n1, rc2, retries(), out, out2))
        self.assertIn("Permission denied", out)
        self.assertNotIn("already sent", out)

    def test_pi_unprepared_worktree(self):
        """a finish worktree with neither the loop's record nor its loop.yaml is not reused"""
        v = self.fx.bash(PI_LOOP + '''LD="$tmp/pi-pf"; new_loop "$LD"; use_project "$LD"; fresh_state pipf; pi_state pf; pi_home pf "$LD"
pi_template "$LD" review_template; rpt "$LD"; hw "$LD" --role implement --status done --head HEAD
pi_template "$LD" finish_template; lset "$LD/.agent-handoff/add-export/loop.yaml" finish_template.worktree new
(cd "$LD" && env PATH="$FAKES:$PATH" "${PIENV[@]}" "$WRITE" --change add-export --role review --status done --verdict pass --head HEAD --report r.md) >/dev/null 2>&1
out LD "$LD" STATE "$FAKE_XIRP_DIR" PROJECT "$FAKE_PROJECT_PATH" HOME "$PI_HOME" FAKE_PI_DIR "$FAKE_PI_DIR"''')
        ld = v["LD"]
        lf = ld + "/.agent-handoff/add-export/loop.yaml"
        real_copy, cp_hits = finish.shutil.copyfile, []

        def copyfile(src, dst, *a, **k):
            if "-finish/" in dst:
                cp_hits.append(dst)
                raise PermissionError(errno.EACCES, "Permission denied", dst)
            return real_copy(src, dst, *a, **k)

        mv, mv_hits = failing("replace", glob.escape(lf))
        self.finish(ld, v, [mock.patch("shutil.copyfile", copyfile), mv])
        rc, out = self.finish(ld, v)
        self.assertEqual(cp_hits, [ld + "-finish/.agent-handoff/add-export/loop.yaml"])
        self.assertEqual(mv_hits, [lf])
        self.assertTrue(rc != 0 and self.created(v) == "0", (rc, self.created(v), out))
        self.assertIn("cannot reuse", out)

    def move_cut_short(self, name, setup="", mv_glob="*-finish/.agent-handoff/add-export/loop.yaml", src_glob="*"):
        """The loop R and handoff-role moving its blocked finish to a worktree of its own, whose handoff-finish write
        fails; returns (fixture values, handoff-role's exit code and output, the failed writes)."""
        v = self.fx.bash(RETRY_LOOP + 'R="$tmp/%s"; retry_loop "$R" fin-9; use_project "$R"; fresh_state f; %s\nout B "$(git -C "$R" rev-parse HEAD)"\n'
                         % (name, setup) + 'out R "$R" STATE "$FAKE_XIRP_DIR" PROJECT "$FAKE_PROJECT_PATH" HOME "$TEST_HOME"')
        patch, hits = failing("replace", mv_glob.replace("$R", glob.escape(v["R"])), src_glob)
        rc, out = self.role(v["R"], v, [patch])
        return v, rc, out, hits

    def test_move_copy_failed(self):
        """a move whose finish-worktree copy failed is completed by handoff-finish (codex-role-review-r02/F-08)"""
        v, rc, out, hits = self.move_cut_short("fin-move-copy")
        r = v["R"]
        frc, fout = self.finish(r, v)
        copy = r + "-finish/.agent-handoff/add-export/loop.yaml"
        self.assertEqual(hits, [copy])
        self.assertTrue(rc != 0 and frc == 0 and self.created(v) == "1"
                        and kvfile.load(copy).value("finish.worktree") == r + "-finish", (v, out, fout))

    def test_move_pointer_failed(self):
        """a move whose loop.yaml pointer failed reuses its finish worktree on retry (codex-role-review-r02/F-08)"""
        v, rc, out, hits = self.move_cut_short(
            "fin-move-ptr", 'lset "$R/.agent-handoff/add-export/loop.yaml" finish.worktree "$R"',
            "$R/.agent-handoff/add-export/loop.yaml", KV_TEMP)
        r = v["R"]
        frc, fout = self.finish(r, v)
        self.assertEqual(hits, [r + "/.agent-handoff/add-export/loop.yaml"])
        self.assertTrue(rc != 0 and frc == 0 and self.created(v) == "1"
                        and kvfile.load(r + "/.agent-handoff/add-export/loop.yaml").value("finish.worktree") == r + "-finish"
                        and json.loads(self.fx.read(v["STATE"] + "/create-1.json"))["worktreePath"] == r + "-finish", (v, out, fout))

    def test_move_rewound(self):
        """completing a move cut short refuses a finish worktree without the blocked finish's commit (pi-role-review-r04/F-08)"""
        v, rc, out, hits = self.move_cut_short("fin-move-rewound")
        r = v["R"]
        self.fx.bash('git -C "%s-finish" reset -q --hard HEAD~1' % r)
        frc, fout = self.finish(r, v)
        self.assertEqual(hits, [r + "-finish/.agent-handoff/add-export/loop.yaml"])
        self.assertTrue(rc != 0 and frc != 0 and self.created(v) == "0", (out, fout))
        self.assertIn(v["B"][:7], fout)

