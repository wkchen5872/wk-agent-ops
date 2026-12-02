"""The agent handoff runtime. Entry points reach it through the handoff-shim (cli.main)."""
import shutil


class HandoffError(Exception):
    """A failure the user sees: the message is printed as it is, so its text is part of the contract."""


def os_error_text(tool: str, e: OSError) -> str:
    """What the shell tool the bash runtime ran would have printed for e, in BSD wording ("cp: /x: Permission denied")."""
    if isinstance(e, shutil.Error):  # copytree's collected (src, dst, why) failures
        return "\n".join("%s: %s" % (tool, why) for _, _, why in e.args[0])
    return "%s: %s: %s" % (tool, e.filename, e.strerror) if e.filename else "%s: %s" % (tool, e.strerror or e)
