"""Session hosts that open one agent, outside any handoff loop (design D6). Each module has
open(agent, launch, cwd, name, prompt), which raises AgentError with the host's message when it cannot."""
from __future__ import annotations

from typing import Mapping, Optional

from .. import AgentError
from . import herdr, herdr_app, xirp

HOSTS = ("herdr-app", "herdr", "xirp")


def detect(environ: Mapping[str, str]) -> Optional[str]:
    """The host whose terminal this process runs in. herdr panes inherit Xirp's CHIRP_SESSION_ID, so herdr comes first."""
    if environ.get("HC_TERMINAL_ID"):
        return "herdr-app"
    if environ.get("HERDR_ENV") == "1" and environ.get("HERDR_PANE_ID"):
        return "herdr"
    if environ.get("CHIRP_SESSION_ID"):
        return "xirp"
    return None


def choose(forced: Optional[str], terminal: bool, environ: Mapping[str, str]) -> Optional[str]:
    """The host to open through, or None to start in place (with a terminal) or to print the command (without)."""
    if forced is not None:
        if forced not in HOSTS:
            raise AgentError("unknown host %s; choose one of %s" % (forced, ", ".join(HOSTS)))
        return forced
    return None if terminal else detect(environ)


MODULES = {"herdr-app": herdr_app, "herdr": herdr, "xirp": xirp}
