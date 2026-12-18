"""Verifies Antigravity .agents/rules/*.md frontmatter injection when mirroring from .claude/rules/."""
import os
import subprocess
import unittest

from installcases import TEMPLATE, Sandbox, install

AGY_HEADER = b"---\ntrigger: always_on\n---\n\n"


def read_bytes(path):
    with open(path, "rb") as f:
        return f.read()


def write_bytes(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


class AntigravityRulesFrontmatterTests(unittest.TestCase):
    """Mirroring .claude/rules -> .agents/rules ensures Antigravity trigger frontmatter."""

    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.target = cls.box.mkdtemp()
        subprocess.run(["git", "init", "-q"], cwd=cls.target, check=True)
        # Seed custom rules covering every frontmatter branch before installing.
        write_bytes(
            os.path.join(cls.target, ".claude/rules/custom-plain.md"),
            b"# Plain Custom Rule\n\nBody.\n",
        )
        write_bytes(
            os.path.join(cls.target, ".claude/rules/custom-paths-only.md"),
            b"---\npaths:\n  - \"src/**\"\n---\n\n# Scoped Rule\n",
        )
        write_bytes(
            os.path.join(cls.target, ".claude/rules/custom-model-decision.md"),
            b"---\ntrigger: model_decision\ndescription: Custom trigger\n---\n\n# Decision Rule\n",
        )
        write_bytes(
            os.path.join(cls.target, ".claude/rules/custom-hr-first-line.md"),
            b"---\n\n# Starts With Horizontal Rule\n",
        )
        write_bytes(
            os.path.join(cls.target, ".claude/rules/.gitkeep"),
            b"",
        )
        cls.rc, cls.out = install(cls.target)

    @classmethod
    def tearDownClass(cls):
        cls.box.close()

    def test_001_install_succeeds(self):
        self.assertEqual(0, self.rc, self.out)

    def test_002_template_rules_stay_clean_in_claude_and_get_trigger_in_agents(self):
        src = read_bytes(os.path.join(TEMPLATE, ".claude/rules/tdd-enforcement.md"))
        claude_dst = read_bytes(os.path.join(self.target, ".claude/rules/tdd-enforcement.md"))
        agents_dst = read_bytes(os.path.join(self.target, ".agents/rules/tdd-enforcement.md"))
        self.assertEqual(src, claude_dst)
        self.assertEqual(AGY_HEADER + src, agents_dst)

    def test_003_plain_custom_rule_gets_always_on_frontmatter(self):
        self.assertEqual(
            b"# Plain Custom Rule\n\nBody.\n",
            read_bytes(os.path.join(self.target, ".claude/rules/custom-plain.md")),
        )
        self.assertEqual(
            AGY_HEADER + b"# Plain Custom Rule\n\nBody.\n",
            read_bytes(os.path.join(self.target, ".agents/rules/custom-plain.md")),
        )

    def test_004_frontmatter_without_trigger_gets_trigger_inserted(self):
        self.assertEqual(
            b"---\ntrigger: always_on\npaths:\n  - \"src/**\"\n---\n\n# Scoped Rule\n",
            read_bytes(os.path.join(self.target, ".agents/rules/custom-paths-only.md")),
        )

    def test_005_existing_trigger_is_preserved(self):
        self.assertEqual(
            b"---\ntrigger: model_decision\ndescription: Custom trigger\n---\n\n# Decision Rule\n",
            read_bytes(os.path.join(self.target, ".agents/rules/custom-model-decision.md")),
        )

    def test_006_unclosed_leading_dashes_treated_as_no_frontmatter(self):
        self.assertEqual(
            AGY_HEADER + b"---\n\n# Starts With Horizontal Rule\n",
            read_bytes(os.path.join(self.target, ".agents/rules/custom-hr-first-line.md")),
        )

    def test_007_non_markdown_files_left_unmodified(self):
        self.assertEqual(b"", read_bytes(os.path.join(self.target, ".agents/rules/.gitkeep")))

    def test_008_reinstall_is_idempotent_without_double_frontmatter(self):
        rc2, out2 = install(self.target)
        self.assertEqual(0, rc2, out2)
        src = read_bytes(os.path.join(TEMPLATE, ".claude/rules/tdd-enforcement.md"))
        self.assertEqual(AGY_HEADER + src, read_bytes(os.path.join(self.target, ".agents/rules/tdd-enforcement.md")))
        self.assertEqual(
            b"---\ntrigger: always_on\npaths:\n  - \"src/**\"\n---\n\n# Scoped Rule\n",
            read_bytes(os.path.join(self.target, ".agents/rules/custom-paths-only.md")),
        )
