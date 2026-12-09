"""handoff-doctor: check that this machine can run an agent handoff loop, before any session opens."""
from __future__ import annotations

import os
import sys
import tempfile
from typing import List

from agent_runtime import git

from .. import HandoffError, change_from_arg, checks, is_id, kvfile, workflows, worktree
from ..model import HOST_NAMES, Loop, check_line, moved_settings_check, no_host_error, template_sec

HELP = """Check that this machine can run an agent handoff loop, before any session opens.
Usage: handoff-doctor [branch]
       handoff-doctor --host <host>
  branch:       feature/<change-id>, or the change id alone; no other branch prefix
  no change id: check <main worktree>/.agent-handoff/workflows.yaml (a missing file fails), the roles.yaml
                sections the default workflow's stages name, and design_review when a design workflow of the
                file names it, on the hosts handoff-start would use from this session
  --host xirp|herdr|herdr-app
                without a change id: check every role on that host, as handoff-start --host would use it
  change id:    check the role recorded for every stage of that loop (a design loop: every stage but the start
                stage, which the author holds)
Prints one line per check: <ok|warn|fail> <base|host|harness|role|notify> <message>.
Exits non-zero when any check fails. Changes no file and touches no session.
handoff-start, handoff-set and handoff-finish run the same checks and refuse on a failure.
"""


def _check_repo(main_wt: str, host: str = "") -> int:
    roles = main_wt + "/.agent-handoff/roles.yaml"
    has = os.path.isfile(roles)
    try:
        if has:
            moved_settings_check(kvfile.load(roles))
    except HandoffError as e:
        print("\n".join(checks.check_base(roles) + [check_line("fail", "role", str(e))]))
        return 1
    try:
        wf = workflows.select(main_wt, "", kvfile.load(roles) if has else None)
    except HandoffError as e:
        print("\n".join(checks.check_base(roles) + [check_line("fail", "base", str(e))]))
        return 1
    # The sections stage_roles writes: one per stage the loop opens (a design loop's start stage is the author's).
    secs = [workflows.scratch_sec(wf, s) for s in workflows.opened_stages(wf)]
    if not has:
        return checks.preflight(roles, secs)
    # design_review is checked as the file's design workflow would open it, when one names it.
    design = None
    if kvfile.load(roles).section("design_review") and not wf.design:
        design = next((w for w in workflows.load(main_wt).flows.values()
                       if w.design and any(st.role == "design_review" for st in w.stages.values())), None)
    fd, scratch = tempfile.mkstemp()
    os.close(fd)
    try:
        kv = kvfile.load(roles)
        try:
            workflows.stage_roles(kv, wf, scratch, host=host)
        except workflows.NoHostError as e:
            print("\n".join(checks.check_base(roles) + [check_line("fail", "host", str(e))]))
            return 1
        except HandoffError as e:
            print("\n".join(checks.check_base(roles) + [check_line("fail", "role", str(e))]))
            return 1
        if design is not None:
            try:
                workflows.stage_roles(kv, design, scratch + ".design", host=host)
            except workflows.NoHostError:
                checks.preflight(scratch, secs, roles)
                print(check_line("fail", "host", no_host_error("design_review")))
                return 1
            except HandoffError as e:
                print("\n".join(checks.check_base(roles) + [check_line("fail", "role", str(e))]))
                return 1
            # The design_review role as the design workflow's first stage naming it stages it.
            staged = kvfile.load(scratch + ".design")
            sec = next(workflows.scratch_sec(design, s) for s in workflows.opened_stages(design)
                       if design.stages[s].role == "design_review")
            with open(scratch, "a", encoding="utf-8", errors="surrogateescape") as f:
                f.write("design_review:\n" + "".join('  %s: "%s"\n' % kv for kv in staged.section(sec).items()))
            secs.append("design_review")
        return checks.preflight(scratch, secs, roles)
    finally:
        os.remove(scratch)
        if os.path.exists(scratch + ".design"):
            os.remove(scratch + ".design")


def main(args: List[str]) -> int:
    if args and args[0] in ("-h", "--help"):
        sys.stdout.write(HELP)
        return 0
    host = None
    if "--host" in args:
        i = args.index("--host")
        host = args[i + 1] if i + 1 < len(args) else ""
        args = args[:i] + args[i + 2:]
        if host not in HOST_NAMES:
            raise HandoffError("--host must be one of %s, got '%s'" % (", ".join(HOST_NAMES), host))
    if len(args) > 1:
        raise HandoffError("usage: handoff-doctor [branch] | handoff-doctor --host <host>")
    if not args or not args[0]:
        main_wt = git.main_worktree()
        if main_wt is None:
            raise HandoffError("not inside a Git repository")
        return _check_repo(main_wt, host or "")
    if host is not None:
        raise HandoffError("--host is not taken with a change id: a loop's hosts are the ones recorded in its "
                           "loop.yaml")
    change = change_from_arg(args[0])
    if not is_id(change):
        raise HandoffError("change must be a kebab-case id")
    d = worktree.find_loop_dir(change)
    if d is None:
        raise HandoffError("no loop for '%s' in this repository's worktrees" % change)
    loop = Loop.from_kv(worktree.load_loop(d))
    if not loop.start:
        raise HandoffError("the loop of '%s' was started by an earlier runtime (its loop.yaml has no start); clean it up "
                           "with handoff-cleanup %s --abandon and start it again" % (change, change))
    stages = [s for s in loop.stages if not (loop.phase == "design" and s == loop.start)]
    return checks.preflight(worktree.loop_yaml(d), [template_sec(s) for s in stages])
