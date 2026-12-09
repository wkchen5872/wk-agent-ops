"""handoff-start <change-id> --workflow <name>, when the workflow's implement role is starter: a design review loop
between the session running the command (the author) and a design reviewer opened from the role of the workflow's
review stage, design_review in the example design-review-flow (agent-handoff-design-loop)."""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass

from agent_runtime import git, proc

from .. import HandoffError, checks, kvfile, worktree
from ..harness import HARNESSES
from ..hosts import HOSTS, current, herdr
from ..kvfile import KV
from ..model import Loop, RoleTemplate
from ..workflows import Workflow
from . import write

# The tools an author may run (a Pi author is refused, design non-goal).
AUTHOR_HARNESSES = tuple(n for n, h in HARNESSES.items() if h.can_author)


@dataclass(frozen=True)
class Author:
    host: str
    session: str
    harness: str
    native: str = ""  # herdr: the agent's native session ID
    herdr_session: str = ""


def _host_session() -> tuple:
    """The host and session running this command (hosts.current)."""
    here = current()
    if here is not None:
        return here
    raise HandoffError("a design loop must be started in the author's own session: a Herdr app terminal, a herdr pane or a Xirp "
                       "session (none of HC_TERMINAL_ID, HERDR_PANE_ID, CHIRP_SESSION_ID is set)")


def author() -> Author:
    """The session running this command, with the tool its host reports for it (design D3)."""
    host, session = _host_session()
    hs = herdr.session_choice(KV("")) if host == "herdr" else ""
    agent = HOSTS[host].agent_of(session, hs)
    if agent not in AUTHOR_HARNESSES:
        raise HandoffError("the %s session %s reports agent %s; a design loop's author must run %s"
                           % (host, session, agent or "(none)", ", ".join(AUTHOR_HARNESSES)))
    return Author(host, session, agent, herdr.native_of(session, hs) if host == "herdr" else "", hs)


def _refuse_existing(change: str, wt: str) -> None:
    """Any loop of the change, in any worktree, refuses a new design loop (design D5)."""
    d = worktree.find_any_loop(change, wt)
    if d is None:
        return
    phase = Loop.from_kv(worktree.load_loop(d)).phase
    if phase == "task":
        raise HandoffError("the task loop %s exists (%s); run handoff-cleanup %s first" % (change, d, change))
    if phase == "design":
        raise HandoffError("a design loop for %s already exists (%s). To retry routing its newest record, run in %s: "
                           "python3 ~/.config/wk-workflow/handoff/handoff-route --foreground; to drop it: "
                           "handoff-cleanup %s --abandon" % (change, d, os.path.dirname(os.path.dirname(d)), change))
    raise HandoffError("a loop for %s already exists: %s (clean it up with handoff-cleanup %s first)" % (change, d, change))


def _checks(change: str, wt: str, roles: KV, has_roles: bool, rsec: str) -> None:
    """Everything about the checkout and the review role that can be checked before the hosts (design D5)."""
    branch = "feature/" + change
    current = proc.run(["git", "-C", wt, "branch", "--show-current"]).stdout.rstrip("\n")
    if current != branch:
        raise HandoffError("a design loop needs the author's checkout on %s; %s is on %s"
                           % (branch, wt, current or "no branch"))
    if not git.clean(wt):
        raise HandoffError("%s has uncommitted changes; commit the planning artifacts first (no push needed)" % wt)
    if proc.run(["git", "-C", wt, "cat-file", "-e", "HEAD:openspec/changes/" + change]).returncode != 0:
        raise HandoffError("HEAD has no openspec/changes/%s; commit the change's artifacts first" % change)
    _refuse_existing(change, wt)
    # With roles.yaml the workflow's roles were checked when it was selected; without it there is no section at all.
    if not has_roles:
        raise HandoffError("roles.yaml has no %s section; copy design_review from roles.example.yaml "
                           "(.agents/skills/agent-handoff/roles.example.yaml) into .agent-handoff/roles.yaml" % rsec)
    if roles.value(rsec + ".worktree") not in ("", "shared"):
        raise HandoffError("%s.worktree must be shared: the design reviewer works in the author's checkout" % rsec)


def _write_loop(change: str, wt: str, roles: KV, a: Author, reviewer: str, reviewer_native: str, wf: Workflow) -> str:
    """loop.yaml: phase design with the workflow's stages, and the author as the implementer and the starter
    (move-design-review-to-workflow D3, D6); its path."""
    from .start import _copy_template, stage_lines  # start imports this module
    rsec = wf.stages["review"].role
    d = worktree.change_dir(wt, change)
    loop = worktree.loop_yaml(d)
    os.makedirs(d, exist_ok=True)
    host = RoleTemplate.from_kv(roles, rsec).host
    with open(loop, "w", encoding="utf-8") as f:
        f.write("change: %s\nphase: design\nworkflow: %s\n" % (change, wf.name) + stage_lines(wf)
                + "starter:\n  session: %s\n" % a.session
                + ("  herdr_session: %s\n" % a.herdr_session if a.herdr_session else "")
                + "starter_template:\n  host: %s\n  harness: %s\n" % (a.host, a.harness)
                + "implementer:\n  session: %s\n  worktree: %s\n  adopted: true\n" % (a.session, wt)
                + "reviewer:\n  session: %s\n  worktree: %s\n" % (reviewer, wt)
                + "implement_template:\n  host: %s\n  harness: %s\n" % (a.host, a.harness))
    if a.host == "herdr":
        kvfile.write_key(loop, "implementer.herdr_session", a.herdr_session)
        if a.native:
            kvfile.write_key(loop, "implementer.native_session", a.native)
    if reviewer:
        kvfile.write_key(loop, "reviewer.adopted", "true")
    if reviewer_native:
        kvfile.write_key(loop, "reviewer.native_session", reviewer_native)
    if host == "herdr":
        kvfile.write_key(loop, "reviewer.herdr_session", herdr.session_choice(roles))
    _copy_template(roles, rsec, loop, "review_template")
    kvfile.write_key(loop, "review_template.host", host)
    # The author's message after a failed review is the implement stage's prompt (design D7).
    if wf.stages["implement"].prompt:
        kvfile.write_key(loop, "implement_template.prompt", '"%s"' % wf.stages["implement"].prompt)
    return d


def start_design(change: str, main: str, scratch: str, tfile: str, reviewer: str, has_roles: bool, wf: Workflow) -> int:
    """handoff-start <change> --workflow <a starter workflow>: check, write loop.yaml and the author's round 1 record,
    then route it at once as the Stop hook would (design D5)."""
    from .route import Stop, route_dir
    wt = git.toplevel()
    if wt is None:
        raise HandoffError("not inside a Git worktree")
    rsec = wf.stages["review"].role
    roles = kvfile.load(scratch) if os.path.isfile(tfile) and tfile == scratch else KV("")
    _checks(change, wt, roles, has_roles, rsec)
    if not checks.preflight_or_refuse("handoff-start", tfile, [rsec]):
        return 1
    a = author()
    reviewer_native = _check_reviewer(roles, a, reviewer, wt, rsec) if reviewer else ""

    d = worktree.change_dir(wt, change)
    before = set(os.listdir(d)) if os.path.isdir(d) else None
    try:
        d = _write_loop(change, wt, roles, a, reviewer, reviewer_native, wf)
        try:
            write.write(wt, change, "implement", "done", "HEAD", note="design start: the author hands this commit to the design review")
        except (HandoffError, OSError) as e:
            # An OSError the writer did not turn into a reason of its own (reading the change directory, say).
            print("handoff-write: %s" % (e if isinstance(e, HandoffError) else e.strerror or e), file=sys.stderr)
            raise HandoffError("handoff-write failed; nothing was started")
    except (OSError, HandoffError) as e:
        # Back to no loop at all: only what this run wrote is removed.
        if os.path.isdir(d):
            for n in set(os.listdir(d)) - (before or set()):
                os.remove(d + "/" + n)
            if before is None:
                os.rmdir(d)
        raise HandoffError(str(e) if isinstance(e, HandoffError) else "cannot write %s/loop.yaml" % d)
    route_dir(d, wt, True, Stop())
    loop = worktree.load_loop(d)
    print("Design loop started for %s\n  author:   %s %s (%s)\n  worktree: %s\n  loop:     %s/loop.yaml\n  reviewer: %s"
          % (change, a.host, a.session, a.harness, wt, d, loop.value("reviewer.session") or "not opened (see the notice)"))
    return 0


def _check_reviewer(roles: KV, a: Author, reviewer: str, wt: str, rsec: str) -> str:
    """A reused design reviewer (design D4): not the author, running the design review tool in the author's checkout, as
    its host reports for the session itself. The native session a herdr reviewer runs, when herdr reports one."""
    t = RoleTemplate.from_kv(roles, rsec)
    if t.host == a.host and reviewer == a.session:
        raise HandoffError("--reviewer-session %s is the author's own session" % reviewer)
    host, hs = HOSTS[t.host], herdr.session_choice(roles) if t.host == "herdr" else ""
    agent = host.agent_of(reviewer, hs)
    if agent != t.harness:
        raise HandoffError("the %s session %s reports agent %s, not the design review tool %s"
                           % (t.host, reviewer, agent or "(none)", t.harness))
    cwd = host.cwd_of(reviewer, hs)
    if cwd is None:
        raise HandoffError("%s does not report the working directory of session %s, so it cannot be checked to be the "
                           "author's checkout %s; let the loop open the reviewer instead" % (t.host, reviewer, wt))
    if os.path.realpath(cwd) != os.path.realpath(wt):
        raise HandoffError("the %s session %s works in %s, not in the author's checkout %s" % (t.host, reviewer, cwd, wt))
    return herdr.native_of(reviewer, hs) if t.host == "herdr" else ""
