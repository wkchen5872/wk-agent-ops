"""The agent handoff runtime. Entry points reach it through the handoff-shim (cli.main)."""
import os
import re
import shutil


def cp(src: str, dst: str) -> None:
    """cp src dst: a new dst is created with src's mode less the umask, never wider; an existing dst keeps its own.
    A dst that is src itself (same path, hard link or symlink) is refused untouched, as cp refuses it."""
    if os.path.exists(dst) and os.path.samefile(src, dst):
        raise OSError("%s and %s are identical (not copied)." % (src, dst))
    with open(src, "rb") as fi:
        fd = os.open(dst, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, os.fstat(fi.fileno()).st_mode & 0o777)
        with open(fd, "wb") as fo:
            shutil.copyfileobj(fi, fo)


class HandoffError(Exception):
    """A failure the user sees: the message is printed as it is, so its text is part of the contract."""


def change_from_arg(arg: str) -> str:
    """feature/<change-id> or <change-id> → <change-id>; any other branch prefix is refused."""
    change = arg[len("feature/"):] if arg.startswith("feature/") else arg
    if "/" in change:
        raise HandoffError("takes feature/<change-id> or a change id, got '%s'" % arg)
    return change


def is_id(s: str) -> bool:
    """s is a kebab-case id (a change id or a task loop's name): lowercase letters and digits joined by single hyphens."""
    return re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", s) is not None


def os_error_text(tool: str, e: OSError) -> str:
    """What the shell tool the bash runtime ran would have printed for e, in BSD wording ("cp: /x: Permission denied")."""
    if isinstance(e, shutil.Error):  # copytree's collected (src, dst, why) failures
        return "\n".join("%s: %s" % (tool, why) for _, _, why in e.args[0])
    return "%s: %s: %s" % (tool, e.filename, e.strerror) if e.filename else "%s: %s" % (tool, e.strerror or e)
