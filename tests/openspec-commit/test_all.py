"""Run the tests/openspec-commit tests in order, verbosely.

Usage: python3 -I -B tests/openspec-commit/test_all.py [name...]
A name runs only test_<name>.py (for example select_change or doc_range_resolver). Exit 1 on any failure, 2 on an unknown name.
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))


def main(names):
    sys.path.insert(0, HERE)  # -I leaves the script's directory off sys.path
    known = sorted(f[len("test_"):-len(".py")] for f in os.listdir(HERE)
                   if f.startswith("test_") and f.endswith(".py") and f != "test_all.py")
    unknown = [n for n in names if n not in known]
    if unknown:
        print("unknown test file: %s\navailable: %s" % (" ".join(unknown), " ".join(known)), file=sys.stderr)
        return 2
    loader = unittest.defaultTestLoader
    if names:
        suite = unittest.TestSuite(loader.loadTestsFromName("test_" + n) for n in names)
    else:
        suite = loader.discover(HERE, top_level_dir=HERE)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() and result.testsRun else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
