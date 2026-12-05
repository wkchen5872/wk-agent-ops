"""handoff-start <change-id> --design: a design review loop between the session running the command (the author)
and a design reviewer opened from roles.yaml's design_review (agent-handoff-design-loop)."""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass

from agent_runtime import git, proc

from .. import HandoffError, checks, kvfile, worktree
from ..harness import HARNESSES
from ..hosts import HOSTS, herdr
from ..kvfile import KV
from ..model import Loop, RoleTemplate
from ..prompts import HANDOFF_WRITE_REL

# A design loop's round limit (agent-handoff-design-loop); not read from roles.yaml or workflows.yaml.
DESIGN_MAX_ROUNDS = 3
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
    """The host and session running this command, in route.run's order: a herdr pane does not own an inherited
    CHIRP_SESSION_ID."""
    env = os.environ.get
    if env("HC_TERMINAL_ID"):
        return "herdr-app", env("HC_TERMINAL_ID")
    if env("HERDR_ENV") == "1" and env("HERDR_PANE_ID"):
        return "herdr", env("HERDR_PANE_ID")
    if env("CHIRP_SESSION_ID"):
        return "xirp", env("CHIRP_SESSION_ID")
    raise HandoffError("--design must run in the author's own session: a Herdr app terminal, a herdr pane or a Xirp "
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
    if Loop.from_kv(kvfile.load(d + "/loop.yaml")).phase == "design":
        raise HandoffError("a design loop for %s already exists (%s). To retry routing its newest record, run in %s: "
                           "python3 ~/.config/wk-workflow/handoff/handoff-route --foreground; to drop it: "
                           "handoff-cleanup %s --abandon" % (change, d, os.path.dirname(os.path.dirname(d)), change))
    raise HandoffError("a loop for %s already exists: %s (clean it up with handoff-cleanup %s first)" % (change, d, change))


def _checks(change: str, wt: str, roles: KV, has_design_review: bool) -> None:
    """Everything about the checkout and design_review that can be checked before the hosts (design D5)."""
    branch = "feature/" + change
    current = proc.run(["git", "-C", wt, "branch", "--show-current"]).stdout.rstrip("\n")
    if current != branch:
        raise HandoffError("--design needs the author's checkout on %s; %s is on %s" % (branch, wt, current or "no branch"))
    if not git.clean(wt):
        raise HandoffError("%s has uncommitted changes; commit the planning artifacts first (no push needed)" % wt)
    if proc.run(["git", "-C", wt, "cat-file", "-e", "HEAD:openspec/changes/" + change]).returncode != 0:
        raise HandoffError("HEAD has no openspec/changes/%s; commit the change's artifacts first" % change)
    _refuse_existing(change, wt)
    if not has_design_review:
        raise HandoffError("roles.yaml has no design_review section; copy it from roles.example.yaml "
                           "(.agents/skills/agent-handoff/roles.example.yaml) into .agent-handoff/roles.yaml")
    if roles.value("design_review.worktree") not in ("", "shared"):
        raise HandoffError("design_review.worktree must be shared: the design reviewer works in the author's checkout")


def _write_loop(change: str, wt: str, roles: KV, a: Author, reviewer: str, reviewer_native: str) -> str:
    """loop.yaml in design D2's shape; its path."""
    from .start import _copy_template  # start imports this module
    d = "%s/.agent-handoff/%s" % (wt, change)
    loop = d + "/loop.yaml"
    os.makedirs(d, exist_ok=True)
    host = RoleTemplate.from_kv(roles, "design_review").host
    with open(loop, "w", encoding="utf-8") as f:
        f.write("change: %s\nphase: design\nmax_rounds: %s\n" % (change, DESIGN_MAX_ROUNDS)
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
    _copy_template(roles, "design_review", loop, "review_template")
    kvfile.write_key(loop, "review_template.host", host)
    return d


def start_design(change: str, main: str, scratch: str, tfile: str, reviewer: str, has_design_review: bool) -> int:
    """handoff-start <change> --design: check, write loop.yaml and the author's round 1 record, then route it at once
    as the Stop hook would (design D5)."""
    from .route import Stop, route_dir
    wt = git.toplevel()
    if wt is None:
        raise HandoffError("not inside a Git worktree")
    roles = kvfile.load(scratch) if os.path.isfile(tfile) and tfile == scratch else KV("")
    _checks(change, wt, roles, has_design_review)
    if not checks.preflight_or_refuse("handoff-start", tfile, ["design_review"]):
        return 1
    a = author()
    reviewer_native = _check_reviewer(roles, a, reviewer, wt) if reviewer else ""

    d = "%s/.agent-handoff/%s" % (wt, change)
    before = set(os.listdir(d)) if os.path.isdir(d) else None
    try:
        d = _write_loop(change, wt, roles, a, reviewer, reviewer_native)
        r = proc.run([wt + "/" + HANDOFF_WRITE_REL, "--change", change, "--role", "implement", "--status", "done",
                      "--head", "HEAD"], cwd=wt)
        sys.stderr.write(r.stderr)
        if r.returncode != 0:
            raise HandoffError("%s failed (exit %d); nothing was started" % (HANDOFF_WRITE_REL, r.returncode))
    except (OSError, HandoffError) as e:
        # Back to no loop at all: only what this run wrote is removed.
        if os.path.isdir(d):
            for n in set(os.listdir(d)) - (before or set()):
                os.remove(d + "/" + n)
            if before is None:
                os.rmdir(d)
        raise HandoffError(str(e) if isinstance(e, HandoffError) else "cannot write %s/loop.yaml" % d)
    route_dir(d, wt, True, Stop())
    loop = kvfile.load(d + "/loop.yaml")
    print("Design loop started for %s\n  author:   %s %s (%s)\n  worktree: %s\n  loop:     %s/loop.yaml\n  reviewer: %s"
          % (change, a.host, a.session, a.harness, wt, d, loop.value("reviewer.session") or "not opened (see the notice)"))
    return 0


def _check_reviewer(roles: KV, a: Author, reviewer: str, wt: str) -> str:
    """A reused design reviewer (design D4): not the author, running the design review tool in the author's checkout, as
    its host reports for the session itself. The native session a herdr reviewer runs, when herdr reports one."""
    t = RoleTemplate.from_kv(roles, "design_review")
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
