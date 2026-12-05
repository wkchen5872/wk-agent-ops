"""Session hosts, picked by a role template's host. Each module's check(kv, templates, roles, main) gives
handoff-doctor's host lines once its command was found; open, message, exists and close come with the commands
that use them."""
from __future__ import annotations

import os
from typing import Optional, Tuple

from . import herdr, herdr_app, xirp

HOSTS = {"xirp": xirp, "herdr": herdr, "herdr-app": herdr_app}


def current() -> Optional[Tuple[str, str]]:
    """The host and session running this command, or None outside any host session. A herdr pane does not own an
    inherited CHIRP_SESSION_ID, so the Herdr app and herdr come first (route.run's order)."""
    env = os.environ.get
    if env("HC_TERMINAL_ID"):
        return "herdr-app", env("HC_TERMINAL_ID", "")
    if env("HERDR_ENV") == "1" and env("HERDR_PANE_ID"):
        return "herdr", env("HERDR_PANE_ID", "")
    if env("CHIRP_SESSION_ID"):
        return "xirp", env("CHIRP_SESSION_ID", "")
    return None
