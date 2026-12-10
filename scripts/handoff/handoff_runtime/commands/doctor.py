"""handoff-doctor: check that this machine can run an agent handoff loop, before any session opens."""
from __future__ import annotations

import dataclasses
import os
import sys
import tempfile
from typing import List

from agent_runtime import git

from .. import HandoffError, change_from_arg, checks, is_id, kvfile, workflows, worktree
from ..harness import HARNESSES, check_template, design_pi_error, shared_worktree_error
from ..model import (HOST_NAMES, Loop, RoleTemplate, check_line, moved_settings_check, no_host_error, role_prompt_check,
                     template_sec, unused_settings)

HELP = """Check that this machine can run an agent handoff loop, before any session opens.
Usage: handoff-doctor [branch]
       handoff-doctor --host <host>
       handoff-doctor --config
  branch:       feature/<change-id>, or the change id alone; no other branch prefix
  no change id: check <main worktree>/.agent-handoff/workflows.yaml (a missing file fails), the roles.yaml
                sections the default workflow's stages name, and design_review when a design workflow of the
                file names it, on the hosts handoff-start would use from this session
  --host xirp|herdr|herdr-app
                without a change id: check every role on that host, as handoff-start --host would use it
  change id:    check the role recorded for every stage of that loop (a design loop: every stage but the start
                stage, which the author holds)
  --config      check only <main worktree>/.agent-handoff/workflows.yaml and roles.yaml, as handoff-start reads
                them, without hosts, harness commands or notifications: one "fail config" line per file (its first
                problem), a "warn config" line per setting no longer used, else "ok config"; exits 1 on a fail
Prints one line per check: <ok|warn|fail> <base|host|harness|role|notify> <message>.
Exits non-zero when any check fails. Changes no file and touches no session.
handoff-start, handoff-set and handoff-finish run the same checks and refuse on a failure.
"""


def _workflow_roles_check(kv: kvfile.KV, wf: workflows.Workflow, source: str) -> None:
    """What handoff-start --workflow <wf> refuses from the two files alone (D2 step 3): the roles its stages name, as
    stage_roles composes them (the stage's name and worktree over the role's) without deciding a host, a design loop's
    worktrees, and two Pi roles in one worktree (start stage first, as handoff-start checks them)."""
    workflows.check_roles(wf, source, kv)
    stages = workflows.opened_stages(wf)
    staged = []
    for s in stages:
        sec, st = wf.stages[s].role, wf.stages[s]
        t = RoleTemplate.from_kv(kv, sec)
        t = dataclasses.replace(t, name=st.name or t.name, worktree=st.worktree or t.worktree)
        h = HARNESSES.get(t.harness)
        missing = [k for k in ("harness", "model", "effort", "name") + (h.fields if h else ()) if not getattr(t, k)]
        if missing:
            raise HandoffError("%s template is missing: %s" % (sec, " ".join(missing)))
        if h is None:
            raise HandoffError("%s template harness must be one of %s, got '%s'" % (sec, ", ".join(HARNESSES), t.harness))
        if t.host and t.host not in HOST_NAMES:
            raise HandoffError("%s host must be one of %s, got '%s'" % (sec, ", ".join(HOST_NAMES), t.host))
        check_template(t, sec)
        if wf.design and t.worktree not in ("", "shared"):
            raise HandoffError("%s.worktree must be shared: every stage of a design loop works in the author's checkout"
                               % sec)
        if t.worktree not in ("", "shared", "new"):
            raise HandoffError("%s worktree must be shared or new, got '%s'" % (sec, t.worktree))
        staged.append('%s:\n  harness: "%s"\n  worktree: "%s"' % (s, t.harness, t.worktree))
    staged_kv = kvfile.KV("\n".join(staged) + "\n")
    if wf.design:
        why = design_pi_error(staged_kv, stages)
    else:
        why = shared_worktree_error(staged_kv, [wf.start] + [s for s in stages if s != wf.start])
    if why:
        raise HandoffError("workflow '%s': %s" % (wf.name, why))


def _check_config(main_wt: str) -> int:
    """handoff-doctor --config (handoff-config-examples-and-notices D2): the first problem of each file, then the
    settings no longer used."""
    roles = main_wt + "/.agent-handoff/roles.yaml"
    fails: List[str] = []
    wfs = None
    try:
        wfs = workflows.load(main_wt)
    except HandoffError as e:
        # Every fail line starts with the file to change (the installer lists the files from it).
        path = workflows.path_of(main_wt)
        fails.append(str(e) if str(e).startswith(path + ": ") else "%s: %s" % (path, e))
    warns: List[str] = []
    try:
        if not os.path.isfile(roles):
            raise HandoffError("role templates not found (run the wk-agent-ops installer, or copy roles.example.yaml "
                               "there)")
        try:  # read once here: kvfile.load reads an unreadable file as empty
            with open(roles, encoding="utf-8", errors="surrogateescape") as f:
                kv = kvfile.KV(f.read(), roles)
        except OSError as e:
            raise HandoffError("cannot read: %s" % e.strerror)
        warns = unused_settings(kv)
        moved_settings_check(kv)
        for sec in kv.keys():
            if not kv.value(sec):
                role_prompt_check(kv, sec)
        if wfs is not None:
            for wf in wfs.flows.values():
                _workflow_roles_check(kv, wf, wfs.source)
    except HandoffError as e:
        fails.append("%s: %s" % (roles, e))
    lines = [check_line("fail", "config", m) for m in fails] + [check_line("warn", "config", m) for m in warns]
    print("\n".join(lines or [check_line("ok", "config", "")]).rstrip())
    return 1 if fails else 0


def _check_repo(main_wt: str, host: str = "") -> int:
    roles = main_wt + "/.agent-handoff/roles.yaml"
    has = os.path.isfile(roles)
    if has:
        for m in unused_settings(kvfile.load(roles)):
            print(check_line("warn", "config", m))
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
    config = "--config" in args
    if config:
        args = [a for a in args if a != "--config"]
        if "--host" in args or [a for a in args if a]:
            raise HandoffError("--config is not taken with %s: it checks only roles.yaml and workflows.yaml of the main "
                               "worktree" % ("--host" if "--host" in args else "a change id"))
        main_wt = git.main_worktree()
        if main_wt is None:
            raise HandoffError("not inside a Git repository")
        return _check_config(main_wt)
    host = None
    if "--host" in args:
        i = args.index("--host")
        host = args[i + 1] if i + 1 < len(args) else ""
        args = args[:i] + args[i + 2:]
        if host not in HOST_NAMES:
            raise HandoffError("--host must be one of %s, got '%s'" % (", ".join(HOST_NAMES), host))
    if len(args) > 1:
        raise HandoffError("usage: handoff-doctor [branch] | handoff-doctor --host <host> | handoff-doctor --config")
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
    main_wt = git.main_worktree()
    if main_wt is not None and os.path.isfile(main_wt + "/.agent-handoff/roles.yaml"):
        for m in unused_settings(kvfile.load(main_wt + "/.agent-handoff/roles.yaml")):
            print(check_line("warn", "config", m))
    return checks.preflight(worktree.loop_yaml(d), [template_sec(s) for s in stages])
