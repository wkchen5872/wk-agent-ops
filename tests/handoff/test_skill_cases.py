import os
import unittest

from handoffcases import WRITE


class SkillCases(unittest.TestCase):

    def test_skill_01(self):
        """handoff-write is executable"""
        self.assertTrue(os.access(WRITE, os.X_OK))
