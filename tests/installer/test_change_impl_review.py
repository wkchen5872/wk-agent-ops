"""Verifies the change-impl-review skill's installation (openspec/changes/split-change-review). Structure and installer
behaviour only: no assertion checks the skill's wording. Role prompts are reported by handoff-doctor --config
(tests/installer/test_handoff_config.py).
"""
import os
import subprocess
import unittest

from installcases import TEMPLATE, Sandbox, install

EXAMPLES = os.path.join(TEMPLATE, "skills/change-impl-review/references/examples.md")


def read(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return None


def diff_r(a, b):
    return subprocess.run(["diff", "-r", a, b], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0


class InstallationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.t = cls.box.path("repo")
        subprocess.run(["git", "init", "-q", "-b", "main", cls.t], check=True)
        os.makedirs(os.path.join(cls.t, ".claude/skills/third-party"))
        with open(os.path.join(cls.t, ".claude/skills/third-party/SKILL.md"), "w") as f:
            f.write("third\n")
        install(cls.t)

    @classmethod
    def tearDownClass(cls):
        cls.box.close()

    def reaches(self, s):
        src = os.path.join(TEMPLATE, "skills", s)
        self.assertTrue(diff_r(src, os.path.join(self.t, ".claude/skills", s)))
        self.assertTrue(diff_r(src, os.path.join(self.t, ".agents/skills", s)))

    def test_001(self):
        """change-impl-review reaches both skill directories"""
        self.reaches("change-impl-review")

    def test_002(self):
        """change-design-review reaches both skill directories"""
        self.reaches("change-design-review")

    def test_003(self):
        """a second install refreshes the examples"""
        path = os.path.join(self.t, ".claude/skills/change-impl-review/references/examples.md")
        with open(path, "w") as f:
            f.write("stale\n")
        install(self.t)
        self.assertEqual(read(EXAMPLES), read(path))

    def test_004(self):
        """unrelated skills are untouched"""
        self.assertEqual(b"third\n", read(os.path.join(self.t, ".claude/skills/third-party/SKILL.md")))
