"""Run tests/notify in parallel and print one "  ok   ", "  skip " or "  FAIL " line per unit.

Usage: python3 -I -B tests/notify/test_all.py   (NOTIFY_TEST_JOBS processes at a time; default CPU count, at most 8)
Most of the suite's time is the hook checkers' real one-second polling, so units wait side by side instead of in turn.
A class with its own setUpClass runs as one unit, keeping its shared fixture and order; any other test runs alone.
A unit with a skipped test is "skip"; each skip reason is printed once after the list, then a failing unit's output.
Exit 1 on any failure.
"""
import concurrent.futures
import os
import re
import subprocess
import sys
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
CHILD = ("import sys, unittest; sys.path.insert(0, sys.argv[1]); "
         "r = unittest.main(module=None, argv=['test_all.py', '-v', *sys.argv[2:]], exit=False).result; "
         "sys.exit(0 if r.wasSuccessful() and r.testsRun else 1)")


def units(suite):
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from units(test)
        elif type(test).setUpClass.__func__ is not unittest.TestCase.setUpClass.__func__:
            yield test.id().rsplit(".", 1)[0]
        else:
            yield test.id()


def run(name):
    started = time.monotonic()
    done = subprocess.run([sys.executable, "-I", "-B", "-c", CHILD, HERE, name],
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return name, done.returncode, done.stdout, time.monotonic() - started


def main():
    names = list(dict.fromkeys(units(unittest.defaultTestLoader.discover(HERE, top_level_dir=HERE))))
    # Slowest modules first (measured 2026-12-04), so a long unit never waits for a free slot at the end.
    SLOW = ("test_codex_wait.", "test_authorization_wait.", "test_uninstall.", "test_deploy.", "test_pi_extension_cases.")
    names.sort(key=lambda n: next((i for i, p in enumerate(SLOW) if n.startswith(p)), len(SLOW)))
    jobs = int(os.environ.get("NOTIFY_TEST_JOBS") or min(os.cpu_count() or 4, 8))
    started = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        results = sorted(pool.map(run, names))
    failed = [r for r in results if r[1]]
    skipped = [r for r in results if not r[1] and "skipped=" in r[2]]
    for name, code, output, seconds in results:
        print("  %s %5.1fs  %s" % ("FAIL" if code else "skip" if "skipped=" in output else "ok  ", seconds, name))
    for reason in sorted({m for r in skipped for m in re.findall(r" skipped '(.*)'$", r[2], re.M)}):
        print("\n  skipped: %s" % reason)
    for name, _, output, _ in failed:
        print("\n=== %s\n%s" % (name, output.rstrip()))
    print("\n%d units, %d failed, %d with skips, %d jobs, %.0fs"
          % (len(results), len(failed), len(skipped), jobs, time.monotonic() - started))
    return 1 if failed or not results else 0


if __name__ == "__main__":
    sys.exit(main())
