#!/usr/bin/env bash
# Handoff test section "unit": the Python runtime's tests in tests/handoff/. Run: bash tests/test_agent_handoff.sh unit
# shellcheck source=tests/handoff/lib.sh
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

  printf 'python runtime\n'
  python3 -I -B - "$ROOT/tests/handoff" <<'PYTHON' || fail=1
from pathlib import Path
import sys
import traceback
import unittest

here = Path(sys.argv[1])
sys.path.insert(0, str(here))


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


modules = [path.stem for path in sorted(here.glob("test_*.py"))
           if not path.stem.endswith("_cases") and path.stem != "test_all"]
suite = unittest.defaultTestLoader.loadTestsFromNames(modules)
result = Result()
suite.run(result)
sys.exit(0 if result.wasSuccessful() and result.testsRun else 1)
PYTHON

finish_section unit
