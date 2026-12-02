"""What came of opening a role or messaging it (design D6), and the prompts a host could not confirm, which every host
and handoff-finish share.

A prompt a host did not confirm may have arrived, so it is never sent again: it is kept in <role>-unconfirmed.txt
for the user to check against the session. While that file exists the role gets no prompt and is never taken as
started. The messages say herdr on every host (a known wording issue, left for a later change).
"""
from __future__ import annotations

import enum
import os
from dataclasses import dataclass
from typing import Optional

from .. import worktree


class Status(enum.Enum):
    CONFIRMED = "confirmed"
    UNCONFIRMED = "unconfirmed"  # it may have arrived; never sent again
    FAILED = "failed"  # nothing was sent; a later attempt may retry


@dataclass(frozen=True)
class Delivery:
    status: Status
    session: str = ""  # open: the role's session
    reason: str = ""  # what the user is told: why it failed, or where an unconfirmed prompt is kept ("" for nothing)

    @property
    def sent(self) -> bool:
        """The prompt went out, confirmed or not."""
        return self.status is not Status.FAILED


class Failed(Exception):
    """Raised inside a host's open or message, which returns it as a FAILED Delivery with this reason."""


def create_wait() -> int:
    """Seconds a host waits for a session it asked for (HANDOFF_CREATE_WAIT, default 60)."""
    try:
        return int(os.environ.get("HANDOFF_CREATE_WAIT") or 60)
    except ValueError:
        return 0


def keep(loop_dir: str, role: str, session: str, text: str, code: str) -> str:
    """Keep a prompt the host did not confirm (code says why) where the user can check it; returns the message."""
    f = "%s/%s-unconfirmed.txt" % (loop_dir, role)
    try:
        with open(f, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    except OSError:
        pass
    return ("herdr did not confirm the prompt to pane %s (%s); it may have arrived, so it is not sent again. Check that "
            "pane, paste the text from %s if it is missing, then delete %s" % (session, code or "no answer", f, f))


def pending_file(loop_dir: str, role: str) -> Optional[str]:
    """The file of a prompt to the role that still waits for the user's check."""
    return next((f for f in (d + "/" + role + "-unconfirmed.txt" for d in worktree.loop_dirs(loop_dir))
                 if os.path.isfile(f)), None)


def guard(loop_dir: str, role: str, session: str) -> Optional[str]:
    """Why nothing may be sent to the role while pending_file exists; None when sending may go ahead."""
    f = pending_file(loop_dir, role)
    if f is None:
        return None
    return ("herdr did not confirm an earlier prompt to the %s (pane %s); nothing is sent until you check that pane, "
            "paste the text from %s if it is missing, and delete %s" % (role, session, f, f))
