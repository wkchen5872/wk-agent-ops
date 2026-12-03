"""The notification hook under test and its deployed layout.

NOTIFY_HOOK_IMPL selected between the Bash and Python hooks while both existed; only python remains.
"""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
IMPL = os.environ.get("NOTIFY_HOOK_IMPL") or "python"
if IMPL != "python":
    raise SystemExit(f"NOTIFY_HOOK_IMPL must be python, not {IMPL!r}")


def source_hook() -> Path:
    """The hook in the source tree."""
    return ROOT / "telegram/hook.py"


def command(hook: Path | str) -> list[str]:
    """The argv prefix that runs a hook the way its host command does."""
    return [sys.executable if str(hook).endswith(".py") else "bash", str(hook)]


def deploy(root: Path) -> Path:
    """Deploy the hook into root (~/.config/ai-notify) and return the hook to run.

    telegram-notify.sh is the forwarder the Codex checker and the handoff runtime reach it through.
    """
    hooks = root / "hooks"
    hooks.mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / "telegram/events.tsv", hooks / "events.tsv")
    shutil.copytree(ROOT / "telegram/templates", hooks / "templates")
    shutil.copytree(ROOT / "notify_runtime", hooks / "notify_runtime",
                    ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(ROOT / "codex/wait.py", hooks / "codex-wait.py")
    shutil.copy(ROOT / "telegram/hook.py", hooks / "telegram-notify.py")
    shutil.copy(ROOT / "telegram/forwarder.sh", hooks / "telegram-notify.sh")
    return hooks / "telegram-notify.py"
