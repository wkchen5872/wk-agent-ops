"""Loop notices to the user's notifier, and the loop's routing log."""
from __future__ import annotations

import json
import os
import sys
import time

from agent_runtime import proc


def notifier() -> str:
    """HANDOFF_NOTIFY when set, else the installed telegram-notify.py."""
    return os.environ.get("HANDOFF_NOTIFY") or os.environ.get("HOME", "") + "/.config/ai-notify/hooks/telegram-notify.py"


def _compact(value: dict) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n"


def notify(ctx: dict, kind: str, next: str, detail: str) -> None:
    """kind: next, failure, end (progress, by the record's outcome) or attention (the loop waits for the user); ctx
    carries stage (the record's) and target (the stage given the work, "" for none) (design D8). The notifier runs
    with this Python, gets the structured handoff event and applies its own switches. No notifier installed: nothing
    is sent. Failures never reach the caller; what the notifier prints on stdout is passed on."""
    n = notifier()
    if not os.path.isfile(n):
        return
    event = dict({"stage": "", "target": ""}, **ctx, kind=kind, next=next, detail=detail)
    r = proc.run([sys.executable, n, "handoff"], input=_compact(event))
    sys.stdout.write(r.stdout)
    sys.stdout.flush()


def log(loop_dir: str, text: str) -> None:
    """Append a timestamped line to the loop's routing.log; a failed write is ignored."""
    try:
        with open(loop_dir + "/routing.log", "a", encoding="utf-8", errors="surrogateescape") as f:
            f.write("%s %s\n" % (time.strftime("%Y-%m-%dT%H:%M:%S%z"), text))
    except OSError:
        pass
