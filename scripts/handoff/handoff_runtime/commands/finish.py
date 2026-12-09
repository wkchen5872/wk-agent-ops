"""handoff-finish: a shortcut that opens the closer role alone, outside the loop, in the worktree where git reports the
loop's branch checked out (generalize-handoff-stages D7). It is handoff-start --role closer --prompt <change> run there:
it checks no record or worktree, writes no record and sends no handoff notice."""
from __future__ import annotations

import os
import sys
from typing import List

from agent_runtime import git

from .. import HandoffError, change_from_arg, is_id, kvfile, worktree
from .start import start_role

HELP = """Open the closer role alone for a change, in the worktree that has its branch checked out.
Usage: handoff-finish <branch>
  <branch>  feature/<change-id>, or the change id alone; no other branch prefix
The same as running handoff-start --role closer --prompt <change-id> in that worktree: its first message is the
closer's instructions followed by the change id. No worktree is created and no branch is moved; the loop's records
and worktrees are not checked, and the role is not part of the loop (it writes no record and sends no handoff notice).
"""
USAGE = "Usage: handoff-finish <branch>"
CLOSER = "closer"  # ponytail: fixed role name; the shortcut may go, so it is not configurable (design Open Questions)


def main(args: List[str]) -> int:
    first = args[0] if args else ""
    if first in ("-h", "--help"):
        sys.stdout.write(HELP)
        return 0
    if first == "":
        print(USAGE, file=sys.stderr)
        return 1
    change = change_from_arg(first)
    if not is_id(change):
        raise HandoffError("change must be a kebab-case id")
    d = worktree.find_any_loop(change)
    if d is None:
        raise HandoffError("no loop for '%s' in this repository's worktrees; to open the closer anyway, run: "
                           "handoff-start --role %s --prompt %s" % (change, CLOSER, change))
    phase = worktree.load_loop(d).value("phase")
    if phase == "task":
        raise HandoffError("'%s' is a task loop, which has no OpenSpec change to finish" % change)
    if phase == "design":
        raise HandoffError("'%s' has a design loop, which has no closer; after a pass run handoff-cleanup %s --yes"
                           % (change, change))
    main_wt = git.main_worktree()
    roles = (main_wt or "") + "/.agent-handoff/roles.yaml"
    if main_wt is None or not kvfile.load(roles).section(CLOSER):
        raise HandoffError("roles.yaml has no %s role (%s); copy it from roles.example.yaml" % (CLOSER, roles))
    branch = "feature/" + change
    wt = worktree.branch_holder(d, branch)
    if wt is None:
        raise HandoffError("no worktree has %s checked out; check it out where the closer should work, then run "
                           "handoff-finish %s again" % (branch, change))
    here = os.getcwd()
    os.chdir(wt)  # start_role without a branch opens the role in the current directory
    try:
        return start_role("", CLOSER, change)
    finally:
        os.chdir(here)
