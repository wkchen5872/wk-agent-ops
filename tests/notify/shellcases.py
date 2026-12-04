"""Helpers for the cases moved from the former Bash suite, equivalent to its helpers.

Commands run with the caller's environment minus the notify and host variables, HOME set to a shared
temporary default-home, and TELEGRAM_DRY_RUN=true unless asked otherwise. Only stdout is kept, without its
trailing newlines, as Bash's $(...) does.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2] / "scripts" / "notify"
SCRIPT_DIR = ROOT / "telegram"
HOOK = SCRIPT_DIR / "hook.py"
ENV = {key: value for key, value in os.environ.items()
       if not key.startswith(("TELEGRAM_", "NOTIFY_", "CLAUDE_", "GITHUB_COPILOT_", "GEMINI_", "CODEX_", "PI_"))
       and key not in ("BASH_ENV", "ENV")}
PATH = ENV.get("PATH", os.defpath)
CODEX_STOP_PAYLOAD = ('{"hook_event_name":"Stop","session_id":"a1b2c3d4-e5f6-7890-abcd-ef1234567890",'
                      '"cwd":"/tmp/codex-project"}')
AGY_ERROR_PAYLOAD = ('{"terminationReason":"error","error":"token leaked at /private/secret","fullyIdle":true,'
                     '"conversationId":"agy-error","workspacePaths":["/tmp/agy-project"]}')


def bre(pattern: str) -> str:
    r"""A grep basic regular expression as a Python one: \| \( \) are special, + ? { } | ( ) are literal."""
    out, i = [], 0
    while i < len(pattern):
        char = pattern[i]
        if char == "\\" and i + 1 < len(pattern):
            following = pattern[i + 1]
            out.append(following if following in "|()" else re.escape(following))
            i += 2
            continue
        if char == "[":
            end = pattern.index("]", i + 2 if pattern[i + 1:i + 2] in ("]", "^") else i + 1)
            out.append(pattern[i:end + 1])
            i = end + 1
            continue
        if char == "^" and i == 0 or char == "$" and i == len(pattern) - 1 or char in ".*":
            out.append(char)
        else:
            out.append(re.escape(char))
        i += 1
    return "".join(out)


def grep(text: str, pattern: str, *, fixed: bool = False, extended: bool = False, line: bool = False) -> list[str]:
    """The lines of text that grep selects (-F fixed, -E extended, -x whole line); text is one echoed value."""
    if fixed:
        return [item for item in text.split("\n") if (item == pattern if line else pattern in item)]
    regex = re.compile(pattern if extended else bre(pattern))
    match = regex.fullmatch if line else regex.search
    return [item for item in text.split("\n") if match(item)]


def flag(value: bool) -> str:
    """Bash's `&& echo true || echo false`."""
    return "true" if value else "false"


def has(text: str, part: str) -> str:
    """the Bash suite's has: grep -qF as true or false."""
    return flag(grep(text, part, fixed=True))


def sized(path) -> str:
    """[[ -s path ]] as true or false."""
    return flag(os.path.exists(path) and os.path.getsize(path) > 0)


def jq_c(value) -> str:
    """jq -c output: compact JSON, non-ASCII kept, without the trailing newline."""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def codex_model(model) -> str:
    """A Stop payload carrying model."""
    return jq_c({"hook_event_name": "Stop", "session_id": "s", "cwd": "/tmp/p", "model": model})


def pi_payload(event: str, reason: str = "", model: str = "") -> str:
    """An event as the Pi extension sends it, plus private fields it never sends."""
    payload = {"hook_event_name": event, "session_id": "c0ffee12-3456-7890-abcd-ef1234567890", "cwd": "/tmp/pi-project",
               "message": "PRIVATE-PI-MESSAGE", "errorMessage": "PRIVATE-PI-ERROR at /secret/path: 500 upstream"}
    if reason:
        payload["stop_reason"] = reason
    if model:
        payload["model"] = model
    return jq_c(payload)


def jq_r(value) -> str:
    """jq -r output of one value: strings raw, null as null, everything else as compact JSON."""
    return value if isinstance(value, str) else jq_c(value)


def jq_empty(value) -> bool:
    """Whether jq's `// empty` drops value: only null (or a missing field) and false; 0, "" and "  " stay."""
    return value is None or value is False


def jq_join(value) -> str:
    """One element as jq's join writes it: null as empty."""
    return "" if value is None else jq_r(value)


def objects(value):
    """jq's `.. | objects`: every object in value, parents before children."""
    if isinstance(value, dict):
        yield value
        children = value.values()
    elif isinstance(value, list):
        children = value
    else:
        return
    for child in children:
        yield from objects(child)


def load(path: Path):
    return json.loads(Path(path).read_text())


def line(text: str, number: int) -> str:
    """sed -n <number>p of a value."""
    lines = text.split("\n")
    return lines[number - 1] if len(lines) >= number else ""


def add_case(cls, name: str, doc: str):
    """Attach a function as cls.<name> with doc as its docstring: one method for one original case."""
    def attach(function):
        function.__name__, function.__qualname__, function.__doc__ = name, f"{cls.__name__}.{name}", doc
        setattr(cls, name, function)
        return function
    return attach


def hook_layout(directory: Path, name: str) -> Path:
    """Copy the hook as <directory>/<name>.py with notify_runtime/ beside it; return its path."""
    shutil.copy(HOOK, directory / f"{name}.py")
    shutil.copytree(ROOT / "notify_runtime", directory / "notify_runtime")
    return directory / f"{name}.py"


class ShellCase(unittest.TestCase):
    """A class-wide temporary root, as the Bash suite's TEST_TMP_ROOT, with its helpers."""

    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.tmp = Path(temp.name).resolve()
        cls.default_home = cls.tmp / "default-home"
        # Setup uses the real interpreter; its optional venv setup must stay offline.
        cls.setup_bin = cls.tmp / "setup-bin"
        cls.setup_bin.mkdir()
        (cls.setup_bin / "python3").write_text(f'#!/bin/sh\n[ "$1 $2" = "-m venv" ] && exit 1\n'
                                               f'exec "{sys.executable}" "$@"\n')
        (cls.setup_bin / "python3").chmod(0o755)
        # For fixtures that must detect hosts only by their configuration directories.
        cls.no_hosts_bin = cls.tmp / "no-hosts-bin"
        cls.no_hosts_bin.mkdir()
        (cls.no_hosts_bin / "git").symlink_to(shutil.which("git"))
        # A temporary Git repository as the working directory of setup and registry calls, so repo-scoped
        # settings (Copilot) come from the fixture, never from the caller's checkout.
        cls.repo = cls.tmp / "fix-hooks-repo"
        cls.repo.mkdir()
        subprocess.run(["git", "-C", str(cls.repo), "init", "-q"], env=ENV, check=True)

    @classmethod
    def run_cmd(cls, argv, *, stdin: str = "", env: dict | None = None, home: Path | None = None,
                dry_run: bool = True, clean: bool = False, cwd: Path | None = None, stderr: bool = False) -> str:
        """stdout of argv, trailing newlines removed; clean starts from PATH alone, as env -i PATH=... does."""
        base = {"PATH": PATH} if clean else dict(ENV)
        environment = {**base, "HOME": str(home or cls.default_home)}
        if dry_run:
            environment["TELEGRAM_DRY_RUN"] = "true"
        environment.update(env or {})
        result = subprocess.run([str(arg) for arg in argv], input=stdin, text=True, env=environment, cwd=cwd,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT if stderr else subprocess.DEVNULL,
                                timeout=60)
        cls.returncode = result.returncode
        return result.stdout.rstrip("\n")

    @classmethod
    def hook(cls, *args, hook: Path = HOOK, **kwargs) -> str:
        """Run a hook with this interpreter, as ${HOOK_RUN} "${HOOK}" does."""
        return cls.run_cmd([sys.executable, hook, *args], **kwargs)

    @classmethod
    def notify_setup(cls, home: Path, *args, stdin: str = "", path: str = PATH) -> str:
        """setup.py run in the temporary repo with the offline python3 first on PATH; stdout and stderr together."""
        return cls.run_cmd([sys.executable, SCRIPT_DIR / "setup.py", *args], stdin=stdin, home=home, dry_run=False,
                           env={"PATH": f"{cls.setup_bin}{os.pathsep}{path}"}, cwd=cls.repo, stderr=True)

    @classmethod
    def notify_registry(cls, home: Path, hook, *operations, path: str = PATH, env: dict | None = None,
                        stderr_only: bool = False) -> str:
        """Call notify_runtime.hosts operations in the temporary repo with the hook (empty for no argument); stdout
        and stderr together, or stderr alone with stderr_only."""
        code = ("import sys\nsys.path.insert(0, sys.argv[1])\nfrom notify_runtime import hosts\n\n"
                "hook, *operations = sys.argv[2:]\nfor operation in operations:\n"
                "    getattr(hosts, operation)(*([hook] if hook else []))\n")
        environment = {**ENV, "HOME": str(home), "PATH": path, **(env or {})}
        result = subprocess.run([sys.executable, "-I", "-B", "-c", code, str(ROOT), str(hook), *operations],
                                env=environment, cwd=cls.repo, capture_output=True, text=True, timeout=60)
        return (result.stderr if stderr_only else result.stdout + result.stderr).rstrip("\n")

    def assertGrep(self, output: str, pattern: str, **options):
        """run_test: some line of output matches the grep pattern."""
        self.assertTrue(grep(output, pattern, **options), f"pattern {pattern!r} not in:\n{output}")

    def assertNotGrep(self, output: str, pattern: str, **options):
        """run_test_absent: no line of output matches the grep pattern."""
        self.assertFalse(grep(output, pattern, **options), f"pattern {pattern!r} found in:\n{output}")
