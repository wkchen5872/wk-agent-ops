"""Run scripts/notify/tests in parallel and print one "  ok   <test>" or "  FAIL <test>" line per unit.

Usage: python3 -I -B scripts/notify/tests/run.py   (NOTIFY_TEST_JOBS processes at a time; default CPU count, at most 8)
Most of the suite's time is the hook checkers' real one-second polling, so units wait side by side instead of in turn.
A class with its own setUpClass runs as one unit, keeping its shared fixture and order; any other test runs alone.
Prints a failing unit's output after the list. Exit 1 on any failure.
"""
import concurrent.futures
import os
import subprocess
import sys
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
CHILD = ("import sys, unittest; sys.path.insert(0, sys.argv[1]); "
         "r = unittest.main(module=None, argv=['run.py', *sys.argv[2:]], exit=False).result; "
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


names = list(dict.fromkeys(units(unittest.defaultTestLoader.discover(HERE, top_level_dir=HERE))))
# Slowest modules first (measured 2026-12-04), so a long unit never waits for a free slot at the end.
SLOW = ("test_codex_wait.", "test_authorization_wait.", "test_uninstall.", "test_deploy.", "test_pi_extension_cases.")
names.sort(key=lambda n: next((i for i, p in enumerate(SLOW) if n.startswith(p)), len(SLOW)))
jobs = int(os.environ.get("NOTIFY_TEST_JOBS") or min(os.cpu_count() or 4, 8))
started = time.monotonic()
with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
    results = sorted(pool.map(run, names))
failed = [r for r in results if r[1]]
for name, code, _, seconds in results:
    print("  %s %5.1fs  %s" % ("FAIL" if code else "ok  ", seconds, name))
for name, _, output, _ in failed:
    print("\n=== %s\n%s" % (name, output.rstrip()))
print("\n%d units, %d failed, %d jobs, %.0fs" % (len(results), len(failed), jobs, time.monotonic() - started))
sys.exit(1 if failed or not results else 0)
