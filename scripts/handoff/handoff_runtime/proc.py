"""The one way the runtime runs an external CLI, so tests replace a CLI with a fake on PATH."""
from __future__ import annotations

import subprocess
from typing import Dict, Optional, Sequence


def run(argv: Sequence[str], input: Optional[str] = None, cwd: Optional[str] = None,
        merge_stderr: bool = False, env: Optional[Dict[str, str]] = None) -> subprocess.CompletedProcess:
    """Run argv to completion, capturing stdout and stderr as text; never raises for a non-zero exit.

    Without input, stdin is /dev/null. merge_stderr captures stderr into stdout, like 2>&1. env replaces the environment.
    A program that cannot be started answers like a shell would: exit 127, no output.
    """
    try:
        return subprocess.run(list(argv), input=input, cwd=cwd, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT if merge_stderr else subprocess.PIPE, encoding="utf-8",
                              errors="surrogateescape", env=env, stdin=subprocess.DEVNULL if input is None else None)
    except OSError:
        return subprocess.CompletedProcess(list(argv), 127, "", "")
