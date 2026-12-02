"""Run tests/handoff/unit/test_*.py and print one "  ok   <case>" or "  FAIL <case>" line per case.

Usage: python3 -I -B tests/handoff/unit/run.py <scripts/handoff>
A case is a test's docstring (first line), or a subTest's message for tests that use subTest. Exit 1 on any failure.
"""
import os
import sys
import traceback
import unittest

sys.path.insert(0, os.path.abspath(sys.argv[1]))
HERE = os.path.dirname(os.path.abspath(__file__))


class Result(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.with_subtests = set()

    @staticmethod
    def _name(test):
        return test.shortDescription() or test.id()

    def _fail(self, name, err):
        print("  FAIL %s" % name)
        for line in "".join(traceback.format_exception(*err)).rstrip().splitlines():
            print("       %s" % line)

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        self.with_subtests.add(test.id())
        if err is None:
            print("  ok   %s" % subtest._message)
        else:
            self._fail(subtest._message, err)

    def addSuccess(self, test):
        super().addSuccess(test)
        if test.id() not in self.with_subtests:
            print("  ok   %s" % self._name(test))

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self._fail(self._name(test), err)

    def addError(self, test, err):
        super().addError(test, err)
        self._fail(self._name(test), err)


suite = unittest.defaultTestLoader.discover(HERE, pattern="test_*.py", top_level_dir=HERE)
result = Result()
suite.run(result)
sys.exit(0 if result.wasSuccessful() and result.testsRun else 1)
