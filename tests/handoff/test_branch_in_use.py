"""handoff-start's _branch_in_use through the shared Git query, with Git that lacks worktree list -z (codex-r02/F-01)."""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import handoffcases as handoffcases
from handoff_runtime import HandoffError
from handoff_runtime.commands import start

FAKE_GIT = """#!/bin/sh
case "$*" in *"worktree list"*)
  [ -n "%s" ] && { echo "fatal: cannot list worktrees" >&2; exit 128; }
  for a in "$@"; do [ "$a" = -z ] && { echo "error: unknown switch" >&2; exit 129; }; done ;;
esac
exec "%s" "$@"
"""


class BranchInUseTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(os.path.realpath(tmp.name))
        self.repo, self.other = self.tmp / "repo", self.tmp / "other"
        env = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@e", "GIT_COMMITTER_NAME": "t",
               "GIT_COMMITTER_EMAIL": "t@e"}
        for args in (["init", "-q", "-b", "main", str(self.repo)], ["-C", str(self.repo), "commit", "-q", "--allow-empty", "-m", "i"],
                     ["-C", str(self.repo), "worktree", "add", "-q", "-b", "feature/x", str(self.other)]):
            subprocess.run(["git"] + args, check=True, env={**os.environ, **env})

    def with_git(self, broken):
        bindir = self.tmp / ("broken" if broken else "old")
        bindir.mkdir()
        (bindir / "git").write_text(FAKE_GIT % ("1" if broken else "", shutil.which("git")))
        (bindir / "git").chmod(0o755)
        return mock.patch.dict(os.environ, {"PATH": "%s:%s" % (bindir, os.environ["PATH"])})

    def test_git_without_nul_output(self):
        with self.with_git(broken=False):
            self.assertEqual(start._branch_in_use(str(self.repo), "feature/x"), str(self.other))

    def test_query_fails(self):
        with self.with_git(broken=True), self.assertRaises(HandoffError) as e:
            start._branch_in_use(str(self.repo), "feature/x")
        self.assertIn("cannot list worktrees", str(e.exception))


if __name__ == "__main__":
    unittest.main()
