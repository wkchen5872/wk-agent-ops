"""Loops for component tests, built with the helpers of tests/handoff/lib.sh, and running a command in-process
the way its entry point would (cwd, environment, PATH with the fake CLIs)."""
import contextlib
import io
import os
import shutil
import subprocess
import tempfile
from typing import Dict, List, Tuple

from handoff_runtime import HandoffError

HERE = os.path.dirname(os.path.abspath(__file__))
LIBSH = os.path.join(HERE, "..", "lib.sh")
FAKES = os.path.abspath(os.path.join(HERE, "..", "fakes"))
# lib.sh made its own $tmp (with its shims) and test HOME when sourced: that $tmp is removed when the script ends,
# while the loops and the test HOME are made in the fixture's directory, which the test removes.
PRELUDE = ('source "$1"; orig="$tmp"; trap \'rm -rf "$orig"\' EXIT; tmp="$2"; TEST_HOME="$tmp/home-test"; '
           'hook_home "$TEST_HOME"; shift 2; out() { printf "%s=%s\\n" "$@"; }; ')


class Fixture:
    """A directory for one test's repositories and fake CLI state, removed with close()."""

    def __init__(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp(prefix="wk-handoff-unit."))

    def close(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def bash(self, script: str) -> Dict[str, str]:
        """Run script after sourcing lib.sh with $tmp set to the fixture's directory; returns what it reported with
        out <name> <value>. Fails the test's setup when the script fails."""
        r = subprocess.run(["bash", "-c", PRELUDE + script, "_", LIBSH, self.tmp], stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8")
        if r.returncode != 0:
            raise AssertionError("fixture script failed (exit %d):\n%s" % (r.returncode, r.stdout))
        return dict(l.split("=", 1) for l in r.stdout.splitlines() if "=" in l)

    def read(self, path: str) -> str:
        try:
            with open(path, encoding="utf-8") as f:
                return f.read()
        except OSError:
            return ""


@contextlib.contextmanager
def entry_point(cwd: str, env: Dict[str, str]):
    """cwd and the environment an entry point runs with: PATH has the fake CLIs first, HC_TERMINAL_ID is unset."""
    saved_cwd, saved_env = os.getcwd(), dict(os.environ)
    os.chdir(cwd)
    os.environ.pop("HC_TERMINAL_ID", None)
    os.environ["PATH"] = FAKES + os.pathsep + saved_env.get("PATH", "")
    os.environ.update(env)
    try:
        yield
    finally:
        os.chdir(saved_cwd)
        os.environ.clear()
        os.environ.update(saved_env)


def run_main(cmd: str, main, args: List[str]) -> Tuple[int, str]:
    """(exit code, stdout and stderr together) of a command's main, with cli.main's error line."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        try:
            rc = main(args)
        except HandoffError as e:
            print("handoff-%s: %s" % (cmd, e), file=buf)
            rc = 1
    return rc, buf.getvalue()
