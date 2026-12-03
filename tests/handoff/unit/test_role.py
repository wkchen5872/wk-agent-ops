"""handoff-role when a write fails (component tests against the fake CLIs, design D11). Each case was a bash case in
tests/handoff/pi.sh that made the write fail with a fake mv on PATH; here unittest.mock fails the same write in-process,
each case checks which writes the injection matched, and the recovery assertions are the original ones. The names are
unchanged.
"""
import contextlib
import errno
import fnmatch
import os
import subprocess
import unittest
from unittest import mock

from handoff_runtime import kvfile
from handoff_runtime.commands import role
from loopfixture import FAKES, HERE, Fixture, entry_point, run_main

ROUTE = os.path.abspath(os.path.join(HERE, "..", "..", "..", "scripts", "handoff", "handoff-route"))
# Helpers of tests/handoff/pi.sh the fixtures below use.
PI_PROJECT = '''pi_auth() { printf '{"status":"%s","provider":"%s","authType":"%s","token":"tok-SECRET-1"}\\n' "$2" "$1" "$3" > "$FAKE_PI_DIR/auth-$1.json"; }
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
role_block() {
  local sec="$1" h="$2" m="$3" e="$4" kv; shift 4
  printf '%s:\\n  harness: %s\\n  model: %s\\n  effort: %s\\n  name: "%s - %s - {change}"\\n  prompt: "do {change} {author}"\\n' "$sec" "$h" "$m" "$e" "$h" "$sec"
  for kv in "$@"; do printf '  %s: %s\\n' "${kv%%=*}" "${kv#*=}"; done
}
pi_roles() { { printf 'max_rounds: 3\\n\\n'; printf '%s\\n\\n' "$2" "$3" "$4"; } > "$1/.agent-handoff/roles.yaml"; }
CX_IMPL="$(role_block implement codex gpt-6.1-sol high)"
CX_REV="$(role_block review codex gpt-6.1-sol high worktree=shared)"
CX_FIN="$(role_block finish codex gpt-5.6-terra medium worktree=shared)"
pi_state base
pi_project() { PD="$tmp/pi-p"; PW="$PD-add-export"; new_project "$PD"; use_project "$PD"; fresh_state pip; pi_roles "$PD" "$1" "$2" "$3"; pi_home p "$PD"; }
# A Codex loop whose Codex reviewer (sess-2) received round 1, the review worktree given (shared or new).
open_reviewer() {
  pi_project "$CX_IMPL" "$(role_block review codex gpt-6.1-sol high worktree=$1)" "$CX_FIN"; HOME="$PI_HOME" start_in "$PD" add-export >/dev/null 2>&1
  commit_in "$PW" impl; hw "$PW" --role implement --status done --head HEAD; HOME="$PI_HOME" route_in "$PW" >/dev/null 2>&1
}
'''
OUT = 'out PW "$PW" STATE "$FAKE_XIRP_DIR" PROJECT "$FAKE_PROJECT_PATH" HOME "$PI_HOME" FAKE_PI_DIR "$FAKE_PI_DIR"'
# A loop whose reviewer runs in its own worktree and asked for changes, so nothing waits for the reviewer.
REVIEWED_IN_OWN_WORKTREE = PI_PROJECT + '''open_reviewer new
wrpt "$PW-review"; hw "$PW-review" --role review --status done --verdict changes-required --head HEAD --report r.md
''' + OUT


def _holds(path, text):
    try:
        with open(path, encoding="utf-8", errors="surrogateescape") as f:
            return text in f.read()
    except OSError:
        return False


def replace_failing(dst_glob, after=0, contains=None):
    """Patch os.replace to fail for a destination matching dst_glob, after letting `after` matching calls through
    (FAKE_MV_AFTER); with contains (FAKE_MV_IF), only when the source file holds that text. The list holds each
    matching destination, failed or not."""
    real, hits = os.replace, []

    def fake(src, dst, *args, **kwargs):
        if fnmatch.fnmatchcase(str(dst), dst_glob) and (contains is None or _holds(src, contains)):
            hits.append(str(dst))
            if len(hits) > after:
                raise PermissionError(errno.EACCES, "Permission denied", str(dst))
        return real(src, dst, *args, **kwargs)

    return mock.patch("os.replace", fake), hits


class RoleWriteFailureTest(unittest.TestCase):
    def setUp(self):
        self.fx = Fixture()
        self.addCleanup(self.fx.close)

    def env(self, v):
        return {"HOME": v["HOME"], "HANDOFF_CREATE_WAIT": "2", "HANDOFF_NOTIFY": FAKES + "/notify.py",
                "FAKE_XIRP_DIR": v["STATE"], "FAKE_PROJECT_PATH": v["PROJECT"], "FAKE_PI_DIR": v["FAKE_PI_DIR"]}

    def role(self, v, args, patches=()):
        with entry_point(v["PW"], self.env(v)), contextlib.ExitStack() as stack:
            for p in patches:
                stack.enter_context(p)
            return run_main("role", role.main, ["add-export"] + args)

    def route_fg(self, v):
        """ROUTE_FG of pi.sh: the route run in the foreground in the implementer worktree."""
        env = dict(os.environ, PATH=FAKES + os.pathsep + os.environ.get("PATH", ""), CLAUDE_PROJECT_DIR=v["PW"],
                   **self.env(v))
        env.pop("HC_TERMINAL_ID", None)
        subprocess.run(["bash", ROUTE, "--foreground"], cwd=v["PW"], env=env, stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def created(self, v):
        return self.fx.read(v["STATE"] + "/count").strip() or "0"

    def test_routed_marker_not_cleared(self):
        """a hand-off marker that cannot be cleared is reported, and the documented steps complete it (codex-role-review-r02/F-03)"""
        v = self.fx.bash(PI_PROJECT + "open_reviewer shared\n" + OUT)
        routed = v["PW"] + "/.agent-handoff/add-export/.routed"
        patch, hits = replace_failing("*/.routed")
        rc, out = self.role(v, ["review", "codex:gpt-6.2-sol:high", "--replace"], [patch])
        with open(routed) as f:
            kept = [l for l in f.read().splitlines() if l != "01-implement.yaml"]
        with open(routed, "w") as f:
            f.write("".join(l + "\n" for l in kept))
        self.route_fg(v)
        self.assertEqual(hits, [routed])
        self.assertTrue(rc != 0 and kvfile.load(v["PW"] + "/.agent-handoff/add-export/loop.yaml").value("reviewer.session")
                        == "sess-3", (rc, out))
        self.assertIn(".routed", out)
        self.assertIn("handoff-route --foreground", out)

    def copies_ok(self, v, rvl, check):
        return all(check(kvfile.load(f)) for f in (v["PW"] + "/.agent-handoff/add-export/loop.yaml", rvl))

    def test_copy_write_fails(self):
        """a loop.yaml copy whose write fails stays whole, and a rerun completes every copy (codex-role-review-r02/F-04)"""
        v = self.fx.bash(REVIEWED_IN_OWN_WORKTREE)
        rvl = v["PW"] + "-review/.agent-handoff/add-export/loop.yaml"
        c0 = self.fx.read(rvl)
        args = ["review", "pi:openai/gpt-6.2-sol:medium:api", "--replace"]
        patch, hits = replace_failing(rvl)
        rc, out = self.role(v, args, [patch])
        c1 = self.fx.read(rvl)
        rc2, out2 = self.role(v, args)
        ok = self.copies_ok(v, rvl, lambda kv: kv.value("review_template_until_03.harness") == "codex"
                            and kv.value("review_template_until_03.model") == "gpt-6.1-sol"
                            and kv.value("review_template_until_03.effort") == "high"
                            and kv.value("review_template.harness") == "pi")
        self.assertEqual(hits, [rvl])
        self.assertTrue(rc != 0 and c1 == c0 and rc2 == 0 and ok, (out, out2))

    def test_copy_second_write_fails(self):
        """a copy write interrupted after its first change never leaves a partial earlier template (codex-role-review-r02/F-04)"""
        v = self.fx.bash(REVIEWED_IN_OWN_WORKTREE)
        rvl = v["PW"] + "-review/.agent-handoff/add-export/loop.yaml"
        c0 = self.fx.read(rvl)
        args = ["review", "pi:openai/gpt-6.2-sol:medium:api", "--replace"]
        patch, hits = replace_failing(rvl, after=1)
        rc, out = self.role(v, args, [patch])
        c1 = self.fx.read(rvl)
        out2 = "" if rc == 0 else self.role(v, args)[1]

        def whole(kv):
            return (kv.value("review_template_until_03.harness") == "codex"
                    and kv.value("review_template_until_03.model") == "gpt-6.1-sol"
                    and kv.value("review_template_until_03.effort") == "high"
                    and kv.get("review_template_until_03.provider") is not None
                    and kv.get("review_template_until_03.billing") is not None)
        # The copy is renamed into place once, whole: the one matching write is the one FAKE_MV_AFTER=1 lets through.
        self.assertEqual(hits, [rvl])
        self.assertTrue((rc == 0 or c1 == c0) and self.copies_ok(v, rvl, whole), (out, out2))

    def unrecorded_reviewer(self):
        """open_reviewer, then a replacement whose new reviewer (sess-3) opens but whose session ID cannot be written to
        loop.yaml (FAKE_MV_FAIL='*/loop.yaml' FAKE_MV_IF='session: sess-3'), then ROUTE_FG."""
        v = self.fx.bash(PI_PROJECT + "open_reviewer shared\n" + OUT)
        patch, hits = replace_failing("*/loop.yaml", contains="session: sess-3")
        rc, out = self.role(v, ["review", "codex:gpt-6.2-sol:high", "--replace"], [patch])
        self.route_fg(v)
        return v, hits, rc, out

    def test_reviewer_opened_unrecorded(self):
        """a reviewer opened whose session ID could not be recorded is named, and no second reviewer opens (pi-role-review-r04/F-03)"""
        v, hits, rc, out = self.unrecorded_reviewer()
        # The one write holding the new session ID is the route's, to the implementer's loop.yaml (the only copy).
        self.assertEqual(hits, [v["PW"] + "/.agent-handoff/add-export/loop.yaml"])
        routed = self.fx.read(v["PW"] + "/.agent-handoff/add-export/.routed").splitlines()
        self.assertTrue(rc != 0 and self.created(v) == "3" and "01-implement.yaml" in routed and "sess-3" in out, (rc, out))

    def test_unrecorded_reviewer_replaced(self):
        """replacing a reviewer that was opened unrecorded hands the waiting round to the new one once (pi-role-review-r05/F-01)"""
        v, hits, _, _ = self.unrecorded_reviewer()
        rl = v["PW"] + "/.agent-handoff/add-export/loop.yaml"
        self.assertEqual(hits, [rl])
        kvfile.write_key(rl, "reviewer.session", "sess-3")
        rc, out = self.role(v, ["review", "codex:gpt-6.2-sol:high", "--replace"])
        self.route_fg(v)
        deleted = self.fx.read(v["STATE"] + "/deleted").splitlines()
        self.assertTrue(rc == 0 and deleted[-1:] == ["sess-3"] and self.created(v) == "4"
                        and kvfile.load(rl).value("reviewer.session") == "sess-4", (rc, out))
