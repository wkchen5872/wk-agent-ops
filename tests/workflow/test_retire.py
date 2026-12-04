"""legacy helper retirement: install.sh removes recognised wt-*/pm-start copies and keeps everything else.

Every case here belongs to the wt-*/pm-start retirement kept until about 2027-03-04; test_020 also checks the
opsx-branch deployment, which stays when the retirement is removed (coverage.md).
"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

from workflowcases import ROOT, contents, new_repo, run

FIXTURES = os.path.join(ROOT, "tests/fixtures/workflow-legacy")
RETIRED_CMDS = ["wt-work", "wt-resume", "wt-done", "pm-start", "wk-workflow-runtime", "wt-new"]


def p(*parts):
    return os.path.join(*parts)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def cat(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read().rstrip("\n")
    except OSError:
        return None


def is_exec(path):
    return os.path.isfile(path) and os.access(path, os.X_OK)


def seed_work_data(home):
    os.makedirs(p(home, ".local/bin"), exist_ok=True)
    os.makedirs(p(home, "work/.worktrees/keep"), exist_ok=True)
    write(p(home, ".local/bin/my-tool"), "custom\n")
    write(p(home, ".config/wk-workflow/settings"), "token=keep\n")
    write(p(home, ".zshrc"), 'export PATH="$PATH:/opt/keep"\n')


def work_data_intact(home):
    return (cat(p(home, ".local/bin/my-tool")) == "custom" and cat(p(home, ".config/wk-workflow/settings")) == "token=keep"
            and os.path.isdir(p(home, "work/.worktrees/keep")) and "/opt/keep" in (cat(p(home, ".zshrc")) or ""))


class RetireTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="wk-workflow-retire.")
        cls.repo = p(cls.tmp, "repo")
        new_repo(cls.repo)
        shutil.copytree(p(ROOT, "scripts"), p(cls.repo, "scripts"), symlinks=True)
        subprocess.run(["git", "-C", cls.repo, "add", "scripts"], check=True)
        subprocess.run(["git", "-C", cls.repo, "commit", "-qm", "scripts"], check=True)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def run_install(self, home):
        """(cd repo && HOME=<home> SHELL=/bin/zsh bash scripts/workflow/install.sh 2>&1)"""
        return run(["bash", "scripts/workflow/install.sh"], cwd=self.repo, merge=True,
                   env=dict(os.environ, HOME=home, SHELL="/bin/zsh"))

    def test_020(self):
        """fresh install deploys only opsx-branch and its completion"""
        home = p(self.tmp, "fresh")
        os.makedirs(home)
        out = self.run_install(home)
        self.assertEqual(0, out.rc, out.out)
        self.assertTrue(is_exec(p(home, ".local/bin/opsx-branch")))
        self.assertTrue(os.path.isfile(p(home, ".local/share/zsh/site-functions/_opsx-branch")))
        self.assertFalse(os.path.exists(p(home, ".local/share/zsh/site-functions/_wt")))
        try:
            names = os.listdir(p(home, ".local/bin"))
        except OSError:
            names = []
        self.assertEqual([], [n for n in names if re.fullmatch("wt-work|wt-resume|wt-done|pm-start|wk-workflow-runtime|wt-new", n)])

    def test_021(self):
        """upgrade removes and reports recognized legacy copies"""
        home = type(self).upgrade_home = p(self.tmp, "upgrade")
        seed_work_data(home)
        os.makedirs(p(home, ".local/share/zsh/site-functions"))
        for cmd in RETIRED_CMDS:
            shutil.copy(p(FIXTURES, cmd), p(home, ".local/bin", cmd))
        shutil.copy(p(FIXTURES, "_wt"), p(home, ".local/share/zsh/site-functions/_wt"))
        out = self.run_install(home)  # || true
        left = [cmd for cmd in RETIRED_CMDS if os.path.exists(p(home, ".local/bin", cmd))]
        if os.path.exists(p(home, ".local/share/zsh/site-functions/_wt")):
            left.append("_wt")
        self.assertEqual([], left)
        self.assertIn("Removed legacy", out.out)
        self.assertIn("wt-work", out.out)

    def test_022(self):
        """upgrade leaves work data and unrelated files untouched"""
        self.assertTrue(work_data_intact(self.upgrade_home))

    def test_023(self):
        """repeat install after upgrade is idempotent"""
        home = self.upgrade_home
        out = self.run_install(home)
        self.assertEqual(0, out.rc, out.out)
        self.assertTrue(is_exec(p(home, ".local/bin/opsx-branch")))
        lines = (cat(p(home, ".zshrc")) or "").split("\n")
        self.assertEqual(1, sum(1 for line in lines if "# wk-agent-ops workflow helpers PATH" in line))
        self.assertTrue(work_data_intact(home))

    def test_024(self):
        """modified, unknown, and symlinked legacy entries are preserved"""
        home = type(self).custom_home = p(self.tmp, "custom")
        seed_work_data(home)
        bin_dir, site = p(home, ".local/bin"), p(home, ".local/share/zsh/site-functions")
        os.makedirs(site)
        os.makedirs(p(home, "elsewhere"))
        with open(p(FIXTURES, "wt-work")) as f:
            write(p(bin_dir, "wt-work"), f.read() + "# local edit\n")
        write(p(bin_dir, "wt-new"), "#!/bin/sh\necho mine\n")
        write(p(bin_dir, "wt-resume"), "#!/bin/sh\necho mine\n")
        shutil.copy(p(FIXTURES, "wt-done"), p(home, "elsewhere/wt-done"))
        os.symlink(p(home, "elsewhere/wt-done"), p(bin_dir, "wt-done"))
        os.symlink(p(home, "missing-target"), p(bin_dir, "pm-start"))
        with open(p(FIXTURES, "_wt")) as f:
            write(p(site, "_wt"), f.read() + "# local edit\n")
        files = [p(bin_dir, "wt-work"), p(bin_dir, "wt-new"), p(bin_dir, "wt-resume"), p(site, "_wt"), p(home, "elsewhere/wt-done")]
        before = contents(*files)
        type(self).custom_out = self.run_install(home).out  # || true
        self.assertEqual(before, contents(*files))
        self.assertTrue(os.path.islink(p(bin_dir, "wt-done")) and os.path.islink(p(bin_dir, "pm-start")))
        self.assertEqual(p(home, "missing-target"), os.readlink(p(bin_dir, "pm-start")))

    def test_025(self):
        """preserved legacy entries are reported for manual cleanup"""
        home = self.custom_home
        bin_dir, site = p(home, ".local/bin"), p(home, ".local/share/zsh/site-functions")
        entries = [p(bin_dir, n) for n in ("wt-work", "wt-new", "wt-resume", "wt-done", "pm-start")] + [p(site, "_wt")]
        self.assertEqual([], [os.path.basename(e) for e in entries if e not in self.custom_out], self.custom_out)
        self.assertIn("manual cleanup", self.custom_out)
        self.assertTrue(work_data_intact(home))
