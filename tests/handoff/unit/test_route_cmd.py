"""handoff-route when a write fails (component tests against the fake CLIs, design D11). Each pair was a bash case in
tests/handoff/pi.sh (codex-pi-handoff-r06/F-01, r07/F-01) that made the write fail with a fake cp or mv on PATH, followed
by the retry; here unittest.mock fails the same write in-process, each case checks that the injection hit that write,
and the assertions are the original ones. The names are unchanged.
"""
import contextlib
import errno
import fnmatch
import json
import os
import subprocess
import unittest
from unittest import mock

from handoff_runtime import kvfile
from handoff_runtime.commands import finish, route
from loopfixture import FAKES, HERE, Fixture, entry_point, run_main

TRUST = os.path.abspath(os.path.join(HERE, "..", "..", "..", "scripts", "handoff", "handoff-pi-trust"))
# Helpers of tests/handoff/pi.sh the fixtures below use.
PI_LOOPS = '''pi_auth() { printf '{"status":"%s","provider":"%s","authType":"%s","token":"tok-SECRET-1"}\\n' "$2" "$1" "$3" > "$FAKE_PI_DIR/auth-$1.json"; }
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
pi_review_template() { local l="$1/.agent-handoff/add-export/loop.yaml" kv; for kv in harness=pi provider=openai-codex model=gpt-6.2-sol effort=high billing=subscription; do lset "$l" "review_template.${kv%%=*}" "${kv#*=}"; done; }
pi_finish_template() { local l="$1/.agent-handoff/add-export/loop.yaml" kv; for kv in harness=pi provider=openai-codex model=gpt-6.2-sol effort=high billing=subscription; do lset "$l" "finish_template.${kv%%=*}" "${kv#*=}"; done; }
REC_ARGS=(--role implement --status done --head HEAD)
PIENV=(PI_CODING_AGENT=true PI_PROVIDER=openai-codex PI_MODEL=gpt-6.2-sol PI_REASONING_LEVEL=high PI_SESSION_ID=pi-sess-1)
pf_loop() { LD="$tmp/pi-pf"; new_loop "$LD"; use_project "$LD"; fresh_state pipf; pi_state pf; pi_home pf "$LD"; pi_review_template "$LD"; rpt "$LD"; hw "$LD" "${REC_ARGS[@]}"; }
pi_review_rec() { local d="$1"; shift; (cd "$d" && env PATH="$FAKES:$PATH" "$@" "$WRITE" --change add-export --role review --status done --verdict pass --head HEAD --report r.md) >/dev/null 2>&1; }
# A loop whose passing Pi review opens a Pi finish role with worktree new automatically.
auto_finish_loop() { pf_loop; pi_finish_template "$LD"; lf="$LD/.agent-handoff/add-export/loop.yaml"; lset "$lf" finish_template.worktree new; lset "$lf" finish.trigger auto; pi_review_rec "$LD" "${PIENV[@]}"; }
# A loop whose implement record opens a Pi reviewer with worktree new.
new_review_loop() { LD="$tmp/pi-rn"; new_loop "$LD" new; use_project "$LD"; fresh_state pirn; pi_state rn; pi_home rn "$LD"; pi_review_template "$LD"; hw "$LD" "${REC_ARGS[@]}"; }
'''
OUT = '\nout LD "$LD" STATE "$FAKE_XIRP_DIR" PROJECT "$FAKE_PROJECT_PATH" HOME "$PI_HOME" FAKE_PI_DIR "$FAKE_PI_DIR"'


def copy_failing(part):
    """Patch the route's and the finish's cp to fail for a destination containing part (the fake cp's CP_FAIL_MATCH)."""
    real, hits = route.cp, []

    def fake(src, dst):
        if part in str(dst):
            hits.append(str(dst))
            raise PermissionError(errno.EACCES, "Permission denied", str(dst))
        return real(src, dst)

    @contextlib.contextmanager
    def patch():
        with mock.patch.object(route, "cp", fake), mock.patch.object(finish, "cp", fake):
            yield

    return patch(), hits


def replace_failing(target):
    """Patch os.replace to fail for exactly this destination (the fake mv's MV_FAIL_TARGET)."""
    real, hits = os.replace, []

    def fake(src, dst, *args, **kwargs):
        if fnmatch.fnmatchcase(str(dst), target.replace("[", "[[]")):
            hits.append(str(dst))
            raise PermissionError(errno.EACCES, "Permission denied", str(dst))
        return real(src, dst, *args, **kwargs)

    return mock.patch("os.replace", fake), hits


class RouteWriteFailureTest(unittest.TestCase):
    def setUp(self):
        self.fx = Fixture()
        self.addCleanup(self.fx.close)

    def croute(self, v, patches=()):
        """croute of pi.sh: the hook run synchronously in the loop's worktree as the Xirp session chirp-1."""
        env = {"HOME": v["HOME"], "HANDOFF_CREATE_WAIT": "2", "HANDOFF_NOTIFY": FAKES + "/notify.sh", "CHIRP_SESSION_ID": "chirp-1",
               "FAKE_XIRP_DIR": v["STATE"], "FAKE_PROJECT_PATH": v["PROJECT"], "FAKE_PI_DIR": v["FAKE_PI_DIR"]}
        with entry_point(v["LD"], env), contextlib.ExitStack() as stack:
            for p in patches:
                stack.enter_context(p)
            return run_main("route", lambda args: route.run(v["LD"], False, "") or 0, [])

    def created(self, v):
        return self.fx.read(v["STATE"] + "/count").strip() or "0"

    def kinds(self, v):
        return " ".join(json.loads(l).get("kind", "") for l in self.fx.read(v["STATE"] + "/handoff.jsonl").splitlines() if l)

    def routed(self, v, base):
        return base in self.fx.read(v["LD"] + "/.agent-handoff/add-export/.routed").splitlines()

    def trusted(self, v, wt):
        env = dict(os.environ, HOME=v["HOME"])
        return subprocess.run(["bash", TRUST, wt], env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL).returncode == 0

    def test_finish_copy_fails(self):
        """a failed loop.yaml copy into a new finish worktree opens no session and leaves the review unprocessed"""
        v = self.fx.bash(PI_LOOPS + "auto_finish_loop" + OUT)
        ld = v["LD"]
        patch, hits = copy_failing("-finish/")
        self.croute(v, [patch])
        self.assertEqual(hits, [ld + "-finish/.agent-handoff/add-export/loop.yaml"])
        self.assertTrue(self.created(v) == "0" and self.kinds(v) == "attention" and not self.routed(v, "02-review.yaml")
                        and "finish:open-failed" in self.fx.read(ld + "/.agent-handoff/add-export/routing.log"),
                        (self.created(v), self.kinds(v)))

    def test_finish_copy_retried(self):
        """the retry completes the finish worktree's loop.yaml, opens one finish session and the trust check passes"""
        v = self.fx.bash(PI_LOOPS + "auto_finish_loop" + OUT)
        ld = v["LD"]
        patch, hits = copy_failing("-finish/")
        self.croute(v, [patch])
        self.croute(v)
        fl = kvfile.load(ld + "-finish/.agent-handoff/add-export/loop.yaml")
        self.assertEqual(hits, [ld + "-finish/.agent-handoff/add-export/loop.yaml"])
        self.assertTrue(self.created(v) == "1" and fl.value("change") == "add-export" and fl.value("implementer.worktree") == ld
                        and fl.value("finish_template.harness") == "pi" and fl.value("finish.worktree") == ld + "-finish"
                        and self.routed(v, "02-review.yaml") and self.trusted(v, ld + "-finish"), self.created(v))

    def test_review_copy_fails(self):
        """a failed loop.yaml copy into a new review worktree opens no reviewer and leaves the record unprocessed"""
        v = self.fx.bash(PI_LOOPS + "new_review_loop" + OUT)
        patch, hits = copy_failing("-review/")
        self.croute(v, [patch])
        self.assertEqual(hits, [v["LD"] + "-review/.agent-handoff/add-export/loop.yaml"])
        self.assertTrue(self.created(v) == "0" and self.kinds(v) == "attention" and not self.routed(v, "01-implement.yaml"),
                        (self.created(v), self.kinds(v)))

    def test_review_copy_retried(self):
        """the retry copies loop.yaml into the review worktree and opens the reviewer once"""
        v = self.fx.bash(PI_LOOPS + "new_review_loop" + OUT)
        ld = v["LD"]
        patch, hits = copy_failing("-review/")
        self.croute(v, [patch])
        self.croute(v)
        self.assertEqual(hits, [ld + "-review/.agent-handoff/add-export/loop.yaml"])
        self.assertTrue(self.created(v) == "1" and self.routed(v, "01-implement.yaml")
                        and kvfile.load(ld + "-review/.agent-handoff/add-export/loop.yaml").value("reviewer.worktree") == ld + "-review",
                        self.created(v))

    def test_finish_pointer_fails(self):
        """a failed write of finish.worktree into loop.yaml opens no finish session and leaves the review unprocessed"""
        v = self.fx.bash(PI_LOOPS + "auto_finish_loop" + OUT)
        lf = v["LD"] + "/.agent-handoff/add-export/loop.yaml"
        patch, hits = replace_failing(lf)
        self.croute(v, [patch])
        self.assertEqual(hits, [lf])
        self.assertTrue(self.created(v) == "0" and self.kinds(v) == "attention" and not self.routed(v, "02-review.yaml"),
                        (self.created(v), self.kinds(v)))

    def test_finish_pointer_retried(self):
        """after the write succeeds the prepared finish worktree is reused, trusted and opened once"""
        v = self.fx.bash(PI_LOOPS + "auto_finish_loop" + OUT)
        ld = v["LD"]
        lf = ld + "/.agent-handoff/add-export/loop.yaml"
        patch, hits = replace_failing(lf)
        self.croute(v, [patch])
        self.croute(v)
        self.assertEqual(hits, [lf])
        self.assertTrue(self.created(v) == "1" and kvfile.load(lf).value("finish.worktree") == ld + "-finish"
                        and kvfile.load(ld + "-finish/.agent-handoff/add-export/loop.yaml").value("finish.worktree") == ld + "-finish"
                        and self.routed(v, "02-review.yaml") and self.trusted(v, ld + "-finish"), self.created(v))

    def test_review_pointer_fails(self):
        """a failed write of reviewer.worktree into loop.yaml opens no reviewer and leaves the record unprocessed"""
        v = self.fx.bash(PI_LOOPS + "new_review_loop" + OUT)
        lf = v["LD"] + "/.agent-handoff/add-export/loop.yaml"
        patch, hits = replace_failing(lf)
        self.croute(v, [patch])
        self.assertEqual(hits, [lf])
        self.assertTrue(self.created(v) == "0" and self.kinds(v) == "attention" and not self.routed(v, "01-implement.yaml"),
                        (self.created(v), self.kinds(v)))

    def test_review_pointer_retried(self):
        """after the write succeeds the reviewer opens once in a trusted review worktree"""
        v = self.fx.bash(PI_LOOPS + "new_review_loop" + OUT)
        ld = v["LD"]
        lf = ld + "/.agent-handoff/add-export/loop.yaml"
        patch, hits = replace_failing(lf)
        self.croute(v, [patch])
        self.croute(v)
        self.assertEqual(hits, [lf])
        self.assertTrue(self.created(v) == "1" and self.routed(v, "01-implement.yaml")
                        and kvfile.load(ld + "-review/.agent-handoff/add-export/loop.yaml").value("reviewer.worktree") == ld + "-review"
                        and self.trusted(v, ld + "-review"), self.created(v))


if __name__ == "__main__":
    unittest.main()
