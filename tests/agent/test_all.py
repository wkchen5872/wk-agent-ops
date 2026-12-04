"""Run the agent-start tests: every tests/agent/test_<name>.py, or only the names given.

Usage: python3 -I -B tests/agent/test_all.py [name ...]
"""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "scripts" / "agent")]


def main():
    available = sorted(p.stem[len("test_"):] for p in HERE.glob("test_*.py") if p.stem != "test_all")
    requested = sys.argv[1:] or available
    unknown = sorted(set(requested) - set(available))
    if unknown:
        print("agent tests: unknown name(s) %s; choose from: %s" % (", ".join(unknown), ", ".join(available)),
              file=sys.stderr)
        return 2
    suite = unittest.defaultTestLoader.loadTestsFromNames("test_" + n for n in requested)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() and result.testsRun else 1


if __name__ == "__main__":
    sys.exit(main())
