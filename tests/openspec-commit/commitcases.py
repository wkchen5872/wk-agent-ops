"""Helpers shared by two or more tests/openspec-commit test files."""
import difflib
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SKILLS = os.path.join(ROOT, "template", "common", "skills")
ARCHIVE_CHANGE = os.path.join(SKILLS, "openspec-commit", "scripts", "archive-change")
SELECT_CHANGE = os.path.join(SKILLS, "openspec-commit", "scripts", "select-change")
RESOLVE_RANGE = os.path.join(SKILLS, "doc-updater", "scripts", "resolve-range")


def git_env(unset=(), **extra):
    """The test environment: no system or global git config, the C locale, and the named variables removed."""
    env = {k: v for k, v in os.environ.items() if k not in unset}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null", LC_ALL="C")
    env.update(extra)
    return env


class Result:
    """A finished run: rc, raw stdout/stderr bytes, and out/err as text without trailing newlines, as $(...) gives."""

    def __init__(self, done):
        self.rc, self.stdout, self.stderr = done.returncode, done.stdout, done.stderr
        self.out = done.stdout.decode("utf-8", "surrogateescape").rstrip("\n")
        self.err = done.stderr.decode("utf-8", "surrogateescape").rstrip("\n")


def run(argv, cwd, env=None, stdin=None):
    data = b"" if stdin is None else stdin if isinstance(stdin, bytes) else stdin.encode()
    return Result(subprocess.run(argv, cwd=cwd, env=env, input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE))


def check(t, case, result, rc, stdout):
    """The exit code and the complete stdout match: text is compared as $(...) gives it (trailing newlines removed),
    bytes as written. A failure shows a unified diff."""
    want = stdout if isinstance(stdout, bytes) else stdout.encode()
    got = result.stdout if isinstance(stdout, bytes) else result.out.encode("utf-8", "surrogateescape")
    if result.rc != rc or got != want:
        diff = "".join(difflib.unified_diff(want.decode("utf-8", "replace").splitlines(True),
                                            got.decode("utf-8", "replace").splitlines(True), "expected", "actual"))
        t.fail("%s: rc=%s (want %s)\n%s%s" % (case, result.rc, rc, diff, result.err))
