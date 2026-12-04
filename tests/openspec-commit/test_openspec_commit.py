"""Installation test for the project-owned OpenSpec local completion skill."""
import os
import shutil
import subprocess
import tempfile
import unittest

from commitcases import ROOT, SKILLS

SRC = os.path.join(SKILLS, "openspec-commit")


def diff_r(a, b):
    """diff -r a b >/dev/null 2>&1: true when names and contents match."""
    return subprocess.run(["diff", "-r", a, b], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0


class InstallationTests(unittest.TestCase):
    """installation (5.1): install, make the skill's examples stale, install again."""

    @classmethod
    def setUpClass(cls):
        cls.ti = tempfile.mkdtemp()
        repo = cls.repo = os.path.join(cls.ti, "repo")
        os.makedirs(repo)
        subprocess.run(["git", "init", "-q", "-b", "main", repo], check=True)
        os.makedirs(os.path.join(repo, ".claude/skills/third-party"))
        os.makedirs(os.path.join(repo, "work-items/WI-20260101-keep"))
        with open(os.path.join(repo, ".claude/skills/third-party/SKILL.md"), "w") as f:
            f.write("third\n")
        with open(os.path.join(repo, "work-items/WI-20260101-keep/README.md"), "w") as f:
            f.write("keep\n")
        cls.install()
        try:
            with open(os.path.join(repo, ".claude/skills/openspec-commit/references/examples.md"), "w") as f:
                f.write("stale\n")
        except OSError:
            pass
        cls.install()

    @classmethod
    def install(cls):
        subprocess.run(["bash", os.path.join(ROOT, "scripts/skills/install.sh"), "--target", cls.repo],
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.ti)

    def test_001(self):
        """skill and references reach both skill roots after reinstall"""
        self.assertTrue(diff_r(SRC, os.path.join(self.repo, ".claude/skills/openspec-commit")))
        self.assertTrue(diff_r(SRC, os.path.join(self.repo, ".agents/skills/openspec-commit")))

    def test_002(self):
        """third-party skill and Work Item survive"""
        with open(os.path.join(self.repo, ".claude/skills/third-party/SKILL.md")) as f:
            self.assertEqual("third", f.read().rstrip("\n"))
        self.assertTrue(os.path.isfile(os.path.join(self.repo, "work-items/WI-20260101-keep/README.md")))

    def test_003(self):
        """personal flow doc is not installed"""
        self.assertFalse(os.path.exists(os.path.join(self.repo, "docs/workflow/local-development.md")))
