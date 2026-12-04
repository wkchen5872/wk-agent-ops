"""opsx-branch zsh completion: _opsx-branch loaded with `zsh -fc` from a copied site directory.

#26 and #28 also check that no retired wt-*/pm-start command or option is offered (coverage.md).
"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

from workflowcases import WORKFLOW, new_repo, run

COMPS = ('fpath=("$1" ${^fpath}/compinit(N:h)); autoload -Uz compinit; compinit -u -d "$2/zcompdump"\n'
         '    for c in opsx-branch wt-work wt-resume wt-done pm-start; do print -r -- "$c=${_comps[$c]-}"; done')
COMPLETE = ('fpath=("$1" $fpath); _arguments() { print -r -- "$@"; }\n'
            '      autoload -Uz _opsx-branch; _opsx-branch')


class CompletionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="wk-workflow-completion.")
        cls.site = os.path.join(cls.tmp, "site")
        os.makedirs(cls.site)
        try:
            shutil.copy(os.path.join(WORKFLOW, "_opsx-branch"), cls.site)
        except OSError:
            pass  # cp ... || true

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def complete_in(self, directory, **extra):
        """(cd <dir> && zsh -fc '<stub _arguments; run _opsx-branch>' _ <site>) 2>&1"""
        return run(["zsh", "-fc", COMPLETE, "_", self.site], cwd=directory, merge=True, env=dict(os.environ, **extra))

    def test_026(self):
        """completion registers only opsx-branch"""
        comps = run(["zsh", "-fc", COMPS, "_", self.site, self.tmp], merge=True).out
        self.assertIn("opsx-branch=_opsx-branch", comps)
        self.assertEqual([], [line for line in comps.split("\n") if re.match(r"(wt-work|wt-resume|wt-done|pm-start)=.+", line)])

    def test_027(self):
        """completion suggests each local feature ID once"""
        repo = os.path.join(self.tmp, "repo")
        new_repo(repo)
        for branch in ["feature/alpha", "feature/beta", "other/skip"]:
            subprocess.run(["git", "-C", repo, "branch", branch], check=True)
        subprocess.run(["git", "-C", repo, "worktree", "add", "-q", "-b", "feature/gamma", os.path.join(self.tmp, "gamma")],
                       check=True)
        candidates = self.complete_in(repo).out
        self.assertIn("1:change ID:(alpha beta gamma)", candidates)

    def test_028(self):
        """completion offers no retired commands or options"""
        path = os.path.join(self.site, "_opsx-branch")
        self.assertTrue(os.path.isfile(path))
        with open(path, encoding="utf-8") as f:
            lines = f.read().split("\n")
        self.assertEqual([], [line for line in lines if re.search(r"--(agent|session|path|base)|claude|codex|wt-", line)])

    def test_029(self):
        """completion is silent outside a repository"""
        norepo = os.path.join(self.tmp, "norepo")
        os.makedirs(norepo)
        out = self.complete_in(norepo, GIT_CEILING_DIRECTORIES=self.tmp)
        self.assertEqual(0, out.rc, out.out)
        self.assertEqual("1:change ID:()", out.out)
