"""Branch names and worktree paths (design D3, D4). Pure functions: the caller reads Git."""
from __future__ import annotations

import os
from typing import Iterable, Optional, Tuple

from . import AgentError

PREFIXES = ("feature/", "fix/", "session/")


def resolve(name: str, branches: Iterable[str]) -> Tuple[str, bool]:
    """(branch, create): the local branch named name, else the one prefixed branch matching it; a missing name with
    a "/" is to be created. Raises AgentError for several matches or a missing bare name."""
    have = set(branches)
    if name in have:
        return name, False
    found = [p + name for p in PREFIXES if p + name in have]
    if len(found) > 1:
        raise AgentError("several branches match %s: %s" % (name, ", ".join(found)))
    if found:
        return found[0], False
    if "/" in name:
        return name, True
    raise AgentError("no branch matches %s; give the full name (for example fix/%s) to create it" % (name, name))


def short_name(branch: str) -> str:
    """The branch without its first feature/, fix/ or session/ prefix, with "/" replaced by "-"."""
    for p in PREFIXES:
        if branch.startswith(p):
            branch = branch[len(p):]
            break
    return branch.replace("/", "-")


def worktree_path(main: str, value: Optional[str], branch: str) -> str:
    """Where --worktree[=value] puts the worktree: <main>-<short name> without a value, a value without a path
    separator beside main, any other value as a path."""
    parent = os.path.dirname(main)
    if value is None:
        if not branch:
            raise AgentError("--worktree without a value needs a branch; use --worktree=DIR")
        return os.path.join(parent, os.path.basename(main) + "-" + short_name(branch))
    if os.sep not in value:
        return os.path.join(parent, value)
    return os.path.abspath(os.path.expanduser(value))
