"""Where a loop's directories and worktrees are, and removing a loop worktree."""
from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass
from typing import Callable, List, Optional

from . import kvfile, proc
from .model import Loop, Role

ROLE_WORKTREES = ("implementer.worktree", "reviewer.worktree", "finish.worktree")
_RECORD = re.compile(r"([0-9]{2})-(implement|review|finish)\.yaml")


def loop_dirs(d: str) -> List[str]:
    """Every change directory of a loop, starting with d (the implementer's): one per role worktree that has one."""
    change, kv, out = os.path.basename(d), kvfile.load(d + "/loop.yaml"), [d]
    for k in ROLE_WORKTREES:
        wt = kv.value(k)
        if wt and os.path.isdir(wt + "/.agent-handoff/" + change) and wt + "/.agent-handoff/" + change not in out:
            out.append(wt + "/.agent-handoff/" + change)
    return out


def _newest_in(d: str) -> Optional[str]:
    """The record with the highest number in one directory."""
    try:
        names = sorted(os.listdir(d))
    except OSError:
        return None
    best, bn = None, -1
    for name in names:
        m = _RECORD.fullmatch(name)
        if m and int(m.group(1)) > bn and os.path.exists(d + "/" + name):
            best, bn = d + "/" + name, int(m.group(1))
    return best


def newest_in_loop(d: str) -> Optional[str]:
    """The newest record across the whole loop."""
    best, bn = None, -1
    for x in loop_dirs(d):
        f = _newest_in(x)
        if f is not None and int(os.path.basename(f)[:2]) > bn:
            best, bn = f, int(os.path.basename(f)[:2])
    return best


@dataclass(frozen=True)
class Placement:
    """Where a role opens: path, used as it is (commit None), or first checked out at commit, or at a commit not
    known yet (commit "", decided when it opens)."""

    path: str
    commit: Optional[str] = None


def placement(loop: Loop, role: Role, mode: str, record_state: str, record_head: str,
              impl_head: Callable[[], str]) -> Placement:
    """The worktree a role opens in, for template worktree mode (shared or new), given the newest record as
    "<role>/<status>/<verdict>" and its head. A review or finish with mode new gets its own worktree beside the
    implementer's, checked out at the record's head once it is the one the role continues from. A blocked finish
    stays where it ran, except that a finish that ran in the implementer's worktree and now has mode new moves to
    its own, from the implementer's HEAD (impl_head, read only then)."""
    impl = loop.roles[Role.IMPLEMENT].worktree
    if role is Role.REVIEW and mode == "new":
        return Placement(impl + "-review", record_head if record_state.startswith("implement/done/") else "")
    if role is Role.FINISH and record_state.startswith("finish/blocked/"):
        wt = loop.roles[Role.FINISH].worktree or impl
        return Placement(impl + "-finish", impl_head()) if mode == "new" and wt == impl else Placement(wt)
    if role is Role.FINISH and mode == "new":
        return Placement(impl + "-finish", record_head if record_state == "review/done/pass" else "")
    return Placement(impl)


def remove(main: str, wt: str) -> bool:
    """git worktree remove, passing git's output on."""
    r = proc.run(["git", "-C", main, "worktree", "remove", wt])
    print(r.stdout, end="", flush=True)
    print(r.stderr, end="", file=sys.stderr, flush=True)
    return r.returncode == 0
