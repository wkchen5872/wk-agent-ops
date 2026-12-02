"""The one way the runtime runs an external CLI, so tests replace a CLI with a fake on PATH."""
from __future__ import annotations

import subprocess
from typing import Optional, Sequence


def run(argv: Sequence[str], input: Optional[str] = None, cwd: Optional[str] = None) -> subprocess.CompletedProcess:
    """Run argv to completion, capturing stdout and stderr as text; never raises for a non-zero exit."""
    return subprocess.run(list(argv), input=input, cwd=cwd, capture_output=True, text=True)
