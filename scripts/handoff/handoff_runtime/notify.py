"""Loop notices to the user's notifier, and the loop's routing log."""
from __future__ import annotations

import json
import os
import sys
import time

from . import proc

CAPABILITY = "# ai-notify-capability: handoff-events"


def notifier() -> str:
    return os.environ.get("HANDOFF_NOTIFY") or os.environ.get("HOME", "") + "/.config/ai-notify/hooks/telegram-notify.sh"


def _compact(value: dict) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n"


def notify(ctx: dict, kind: str, verdict: str, next: str, detail: str) -> None:
    """kind: implement, review, finish (progress) or attention (the loop waits for the user). A notifier that declares
    handoff events gets the structured event and applies its own switches; an older one gets attention as the previous
    generic notice and no progress. No notifier installed: nothing is sent. Failures never reach the caller; what the
    notifier prints on stdout is passed on."""
    n = notifier()
    if not os.path.isfile(n):
        return
    try:
        with open(n, encoding="utf-8", errors="surrogateescape") as f:
            capable = CAPABILITY in f.read().split("\n")
    except OSError:
        capable = False
    if capable:
        event = dict(ctx, kind=kind, verdict=verdict, next=next, detail=detail)
        r = proc.run(["bash", n, "handoff"], input=_compact(event))
    elif kind == "attention":
        notice = {"hook_event_name": "Notification", "message": "[%s] %s %s" % (ctx.get("change"), detail, next),
                  "cwd": ctx.get("cwd")}
        r = proc.run(["bash", n, "notification", "Agent Handoff"], input=_compact(notice),
                     env=dict(os.environ, NOTIFY_ACTION_REQUIRED="true"))
    else:
        return
    sys.stdout.write(r.stdout)
    sys.stdout.flush()


def log(loop_dir: str, text: str) -> None:
    """Append a timestamped line to the loop's routing.log; a failed write is ignored."""
    try:
        with open(loop_dir + "/routing.log", "a", encoding="utf-8", errors="surrogateescape") as f:
            f.write("%s %s\n" % (time.strftime("%Y-%m-%dT%H:%M:%S%z"), text))
    except OSError:
        pass
