"""Execute the setup process's external commands."""

from __future__ import annotations

import shutil
import subprocess

from . import NotifyError


def run(args, **kwargs):
    try:
        return subprocess.run(args, **kwargs)
    except OSError as exc:
        raise NotifyError(str(exc)) from exc


def which(command: str) -> str | None:
    return shutil.which(command)
