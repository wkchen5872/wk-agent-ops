"""Verifies the portable TDD policy, provider entrypoints, and installer mapping (openspec/specs/tdd-enforcement-rules)."""
import filecmp
import os
import subprocess
import unittest

from installcases import TEMPLATE, Sandbox, install

RULE = os.path.join(TEMPLATE, ".claude/rules/tdd-enforcement.md")
PLAYBOOK = os.path.join(TEMPLATE, "docs/openspec-workflow.md")


def same(a, b):
    return os.path.isfile(a) and os.path.isfile(b) and filecmp.cmp(a, b, shallow=False)


class TddEnforcementTests(unittest.TestCase):
    """Scratch install proves managed policy + native rule delivery."""

    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.target = cls.box.mkdtemp()
        subprocess.run(["git", "init", "-q"], cwd=cls.target, check=True)
        install(cls.target)

    @classmethod
    def tearDownClass(cls):
        cls.box.close()

    def test_001(self):
        """OpenSpec playbook installed exactly"""
        self.assertTrue(same(PLAYBOOK, os.path.join(self.target, "docs/openspec-workflow.md")))

    def test_002(self):
        """OpenSpec playbook refreshed on reinstall"""
        # A re-install must refresh this playbook, not treat it as a seed document.
        with open(os.path.join(self.target, "docs/openspec-workflow.md"), "w") as f:
            f.write("stale playbook\n")
        install(self.target)
        self.assertTrue(same(PLAYBOOK, os.path.join(self.target, "docs/openspec-workflow.md")))

    def test_003(self):
        """Claude receives thin entrypoint"""
        self.assertTrue(same(RULE, os.path.join(self.target, ".claude/rules/tdd-enforcement.md")))

    def test_004(self):
        """Antigravity receives thin entrypoint with trigger: always_on frontmatter"""
        with open(RULE, "rb") as f:
            expected = b"---\ntrigger: always_on\n---\n\n" + f.read()
        with open(os.path.join(self.target, ".agents/rules/tdd-enforcement.md"), "rb") as f:
            self.assertEqual(expected, f.read())

    def test_005(self):
        """installed AGENTS.md keeps portable pointer"""
        try:
            with open(os.path.join(self.target, "AGENTS.md"), encoding="utf-8") as f:
                text = f.read()
        except OSError:
            text = ""
        self.assertIn("docs/agent-protocol.md", text)

    def test_006(self):
        """installer does not invent .codex/rules"""
        self.assertFalse(os.path.isdir(os.path.join(self.target, ".codex/rules")))
