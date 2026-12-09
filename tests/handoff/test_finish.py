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
import subprocess
import unittest
from unittest import mock

from handoffcases import FAKES
from handoff_runtime import kvfile
from handoff_runtime.commands import finish, role
from loopfixture import IMPLEMENT_DONE, REVIEW_PASS, Fixture, run_main

# kvfile.write_key's temporary file (tempfile.mkstemp: eight characters), not handoff-set's loop.yaml.new.<pid>.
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
        with self.fx.entry_point(d, env), contextlib.ExitStack() as stack:
            for p in patches:
                stack.enter_context(p)
            return run_main("finish", finish.main, ["add-export"])

    def role(self, d, v, patches=()):
        """handoff-set moving the blocked finish to a worktree of its own; it runs handoff-finish itself."""
        env = {"HOME": v["HOME"], "HANDOFF_CREATE_WAIT": "2", "HANDOFF_NOTIFY": str(FAKES / "notify.py"),
               "FAKE_XIRP_DIR": v["STATE"], "FAKE_PROJECT_PATH": v["PROJECT"]}
        with self.fx.entry_point(d, env), contextlib.ExitStack() as stack:
            for p in patches:
                stack.enter_context(p)
            return run_main("set", role.main, ["add-export", "finish", "claude:sonnet:high", "--worktree", "new", "--replace"])

    def created(self, v):
        return self.fx.read(v["STATE"] + "/count").strip() or "0"

    def test_claim_mkdir_fails(self):
        """a finish retry claim that cannot be created fails, sends nothing, and can be retried (codex-herdr-r06/F-01)"""
        fx = self.fx
        worktree = fx.herdr_loop(fx.tmp / "herdr-r6a", "h51")
        fx.hw(worktree, *REVIEW_PASS).check_returncode()
        fx.finish_in(worktree, "add-export", stderr=subprocess.STDOUT, check=True)
        fx.commit_in(worktree, "archive")
        fx.hw(worktree, "--role", "finish", "--status", "blocked", "--head", "HEAD",
              "--note", "push rejected").check_returncode()
        v = fx.values(HL=worktree)
        hl = v["HL"]
        # The finish pane's messages that carry the finish record line; the first opened it.
        retries = lambda: sum(1 for l in self.fx.read(v["STATE"] + "/herdr/prompts").splitlines()
                              if l.startswith("w2:p3") and "--role finish" in l) - 1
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
        directory, home = self.fx.pi_finish_loop()
        self.fx.pi_review_pass(directory)
        v = self.fx.values(home=home, LD=directory)
        ld = v["LD"]
        lf = ld + "/.agent-handoff/add-export/loop.yaml"
        real_copy, cp_hits = finish.cp, []

        def copyfile(src, dst):
            if "-finish/" in dst:
                cp_hits.append(dst)
                raise PermissionError(errno.EACCES, "Permission denied", dst)
            return real_copy(src, dst)

        mv, mv_hits = failing("replace", glob.escape(lf))
        self.finish(ld, v, [mock.patch.object(finish, "cp", copyfile), mv])
        rc, out = self.finish(ld, v)
        self.assertEqual(cp_hits, [ld + "-finish/.agent-handoff/add-export/loop.yaml"])
        self.assertEqual(mv_hits, [lf])
        self.assertTrue(rc != 0 and self.created(v) == "0", (rc, self.created(v), out))
        self.assertIn("cannot reuse", out)

    def move_cut_short(self, name, reuse_current=False, mv_glob="*-finish/.agent-handoff/add-export/loop.yaml", src_glob="*"):
        """The loop R and handoff-set moving its blocked finish to a worktree of its own, whose handoff-finish write
        fails; returns (fixture values, handoff-set's exit code and output, the failed writes)."""
        fx = self.fx
        directory = fx.tmp / name
        fx.new_loop(directory)
        loop = directory / ".agent-handoff/add-export/loop.yaml"
        fx.rpt(directory)
        with (directory / ".git/info/exclude").open("a", encoding="utf-8") as stream:
            stream.write("/l.tmp\n")
        fx.commit_in(directory, "impl")
        fx.hw(directory, *IMPLEMENT_DONE).check_returncode()
        fx.hw(directory, *REVIEW_PASS).check_returncode()
        fx.commit_in(directory, "before-archive")
        fx.lset(loop, "finish.session", "fin-9")
        fx.hw(directory, "--role", "finish", "--status", "blocked", "--head", "HEAD",
              "--note", "step 3: spec sync failed").check_returncode()
        fx.use_project(directory)
        fx.fresh_state("f")
        if reuse_current:
            fx.lset(loop, "finish.worktree", directory)
        v = fx.values(R=directory, B=fx.git(directory, "rev-parse", "HEAD"))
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
            "fin-move-ptr", True,
            "$R/.agent-handoff/add-export/loop.yaml", KV_TEMP)
        r = v["R"]
        frc, fout = self.finish(r, v)
        self.assertEqual(hits, [r + "/.agent-handoff/add-export/loop.yaml"])
        self.assertTrue(rc != 0 and frc == 0 and self.created(v) == "1"
                        and kvfile.load(r + "/.agent-handoff/add-export/loop.yaml").value("finish.worktree") == r + "-finish"
                        and json.loads(self.fx.read(v["STATE"] + "/create-1.json"))["placement"]["path"] == r + "-finish", (v, out, fout))

    def test_move_rewound(self):
        """completing a move cut short refuses a finish worktree without the blocked finish's commit (pi-role-review-r04/F-08)"""
        v, rc, out, hits = self.move_cut_short("fin-move-rewound")
        r = v["R"]
        self.fx.git(r + "-finish", "reset", "-q", "--hard", "HEAD~1")
        frc, fout = self.finish(r, v)
        self.assertEqual(hits, [r + "-finish/.agent-handoff/add-export/loop.yaml"])
        self.assertTrue(rc != 0 and frc != 0 and self.created(v) == "0", (out, fout))
        self.assertIn(v["B"][:7], fout)
