"""handoff-set when a write fails (component tests against the fake CLIs, design D11). Each case was a bash case in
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

from handoffcases import FAKES
from handoff_runtime import kvfile
from handoff_runtime.commands import role
from loopfixture import IMPLEMENT_DONE, Fixture, run_main

ROLES = """engineer:
  host: xirp
  harness: codex
  model: gpt-6.1-sol
  effort: high
  name: "codex - implement - {{change}}"
  instructions: "do {{change}} {{author}}"

reviewer:
  host: xirp
  harness: codex
  model: gpt-6.1-sol
  effort: high
  name: "codex - review - {{change}}"
  instructions: "do {{change}} {{author}}"

closer:
  host: xirp
  harness: codex
  model: gpt-5.6-terra
  effort: medium
  name: "codex - finish - {{change}}"
  instructions: "do {{change}} {{author}}"

"""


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
        return {"HOME": v["HOME"], "HANDOFF_CREATE_WAIT": "2", "HANDOFF_NOTIFY": str(FAKES / "notify.py"),
                "FAKE_XIRP_DIR": v["STATE"], "FAKE_PROJECT_PATH": v["PROJECT"], "FAKE_PI_DIR": v["FAKE_PI_DIR"]}

    def role(self, v, args, patches=()):
        with self.fx.entry_point(v["PW"], self.env(v)), contextlib.ExitStack() as stack:
            for p in patches:
                stack.enter_context(p)
            return run_main("set", role.main, ["add-export"] + args)

    def route_fg(self, v):
        """ROUTE_FG of pi.sh: the route run in the foreground in the implementer worktree."""
        env = {**self.env(v), "CLAUDE_PROJECT_DIR": v["PW"]}
        self.fx.run_entry("route", v["PW"], ("--foreground",), env, stderr=subprocess.DEVNULL)

    def open_reviewer(self, mode):
        fx = self.fx
        fx.pi_state("base")
        project = fx.tmp / "pi-p"
        worktree = f"{project}-add-export"
        fx.new_project(project)
        fx.use_project(project)
        fx.fresh_state("pip")
        (project / ".agent-handoff/roles.yaml").write_text(ROLES.format(), encoding="utf-8")
        fx.stage_set(project, "review", "worktree", mode)
        home = fx.pi_home("p", project)
        fx.start_in(project, "add-export", env={"HOME": home}, stderr=subprocess.STDOUT, check=True)
        fx.commit_in(worktree, "impl")
        fx.hw(worktree, *IMPLEMENT_DONE).check_returncode()
        fx.route_in(worktree, env={"HOME": home}, stderr=subprocess.STDOUT)
        return fx.values(home=home, PW=worktree)

    def reviewed_in_own_worktree(self):
        v = self.open_reviewer("new")
        review = v["PW"] + "-review"
        self.fx.wrpt(review)
        self.fx.hw(review, "--role", "review", "--status", "done", "--verdict", "changes-required", "--head",
                   "HEAD", "--report", "r.md").check_returncode()
        return v

    def created(self, v):
        return self.fx.read(v["STATE"] + "/count").strip() or "0"

    def test_routed_marker_not_cleared(self):
        """a hand-off marker that cannot be cleared is reported, and the documented steps complete it (codex-role-review-r02/F-03)"""
        v = self.open_reviewer("shared")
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
        v = self.reviewed_in_own_worktree()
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
        v = self.reviewed_in_own_worktree()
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
        v = self.open_reviewer("shared")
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
