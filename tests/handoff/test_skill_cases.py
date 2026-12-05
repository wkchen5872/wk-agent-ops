import unittest

from handoffcases import SKILL


class SkillCases(unittest.TestCase):

    def test_skill_01(self):
        """the agent-handoff skill ships no script: handoff-write is the runtime's"""
        self.assertTrue((SKILL / "SKILL.md").is_file())
        self.assertFalse((SKILL / "scripts").exists())
