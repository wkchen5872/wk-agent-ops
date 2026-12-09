"""Run all handoff tests or specified sections with HANDOFF_TEST_JOBS workers.

Usage: python3 -I -B tests/handoff/test_all.py [section ...]
Use "unit" to run the runtime tests. Classes with shared setup run as one unit.
"""
import concurrent.futures
import os
import re
import subprocess
import sys
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Start the modules holding the longest units first, from the runs after the long classes were split.
SLOW = ("test_install_cases", "test_cleanup_cases", "test_route_cases", "test_pi_cases", "test_notify_cases",
        "test_hookinstall_cases", "test_design_cases", "test_mixed_cases", "test_finish_cases",
        "test_herdr_cases", "test_happ_cases", "test_hostorder_cases", "test_task_cases",
        "test_role", "test_finish", "test_route_cmd", "test_start")
CHILD = ("import sys, unittest; sys.path.insert(0, sys.argv[1]); "
         "result = unittest.main(module=None, argv=['test_all.py', '-v', sys.argv[2]], exit=False).result; "
         "sys.exit(0 if result.wasSuccessful() and result.testsRun else 1)")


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
    result = subprocess.run([sys.executable, "-I", "-B", "-c", CHILD, str(HERE), name],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8")
    return name, result.returncode, result.stdout, time.monotonic() - started


def section(module):
    if module.endswith("_cases"):
        return module.removeprefix("test_").removesuffix("_cases")
    return "unit"


def main():
    available = sorted({section(path.stem) for path in HERE.glob("test_*.py") if path.stem != "test_all"})
    requested = set(sys.argv[1:])
    unknown = requested.difference(available)
    if unknown:
        print(f"handoff tests: unknown section(s) {', '.join(sorted(unknown))}; "
              f"choose from: {', '.join(available)}", file=sys.stderr)
        return 2

    loader = unittest.TestLoader()
    suite = loader.discover(str(HERE), top_level_dir=str(HERE))
    if loader.errors:
        print("\n".join(loader.errors), file=sys.stderr)
        return 1
    names = list(dict.fromkeys(name for name in units(suite) if not requested or section(name.split(".")[0]) in requested))
    priority = {module: index for index, module in enumerate(SLOW)}
    names.sort(key=lambda name: priority.get(name.split(".")[0], len(priority)))
    try:
        jobs = int(os.environ.get("HANDOFF_TEST_JOBS") or min(os.cpu_count() or 4, 8))
        if jobs < 1:
            raise ValueError
    except ValueError:
        print("handoff tests: HANDOFF_TEST_JOBS must be a positive integer", file=sys.stderr)
        return 2

    started = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        results = sorted(pool.map(run, names))
    failed = [result for result in results if result[1]]
    skipped = [result for result in results if not result[1] and "skipped=" in result[2]]
    for name, code, output, seconds in results:
        status = "FAIL" if code else "skip" if "skipped=" in output else "ok  "
        print(f"  {status} {seconds:5.1f}s  {name}")
    for reason in sorted({reason for result in skipped for reason in re.findall(r" skipped '(.*)'$", result[2], re.M)}):
        print(f"\n  skipped: {reason}")
    for name, _, output, _ in failed:
        print(f"\n=== {name}\n{output.rstrip()}")
    print(f"\n{len(results)} units, {len(failed)} failed, {len(skipped)} with skips, {jobs} jobs, "
          f"{time.monotonic() - started:.0f}s")
    return 1 if failed or not results else 0


if __name__ == "__main__":
    sys.exit(main())
