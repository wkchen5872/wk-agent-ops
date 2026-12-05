"""handoff-write: write one agent-handoff record, .agent-handoff/<change>/<NN>-<role>.yaml in this worktree (design D1).
Every refusal raises HandoffError with the bash writer's message; nothing is written then."""
from __future__ import annotations

import datetime
import os
import re
import tempfile
from typing import List

from agent_runtime import git, proc

from .. import HandoffError
from ..harness import agent_block
from ..worktree import RECORD, loop_dirs

USAGE = """Write one agent-handoff record: .agent-handoff/<change>/<NN>-<role>.yaml in this worktree.
Usage: handoff-write --change <id> --role implement|review|finish --status done|blocked
                     --head <commit> [--verdict pass|changes-required|blocked] [--report <path>] [--note <text>]
Inside a Pi session the record also gets an agent section (provider, model, effort, billing, session)
read from the Pi runtime and `pi auth check`; it cannot be set by arguments."""

OPTIONS = ("change", "role", "status", "head", "verdict", "report", "note")


def write(cwd: str, change: str, role: str, status: str, head: str, verdict: str = "", report: str = "",
          note: str = "") -> str:
    """Validate, write the record in the worktree holding cwd, and return its path."""
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", change):
        raise HandoffError("change must be a kebab-case id, got '%s'" % change)
    if role not in ("implement", "review", "finish"):
        raise HandoffError("role must be implement, review or finish")
    if status not in ("done", "blocked"):
        raise HandoffError("status must be done or blocked")
    if not head:
        raise HandoffError("--head is required")
    root = git.toplevel(cwd)
    if root is None:
        raise HandoffError("not inside a Git worktree")
    r = proc.run(["git", "-C", root, "rev-parse", "--verify", "--quiet", head + "^{commit}"])
    if r.returncode != 0:
        raise HandoffError("head '%s' is not a commit in this repository" % head)
    sha = r.stdout.rstrip("\n")

    if role == "review":
        if verdict not in ("pass", "changes-required", "blocked"):
            raise HandoffError("review verdict must be pass, changes-required or blocked")
        if not report:
            raise HandoffError("a review record needs --report")
        if report.startswith("/"):
            if not report.startswith(root + "/"):
                raise HandoffError("report must be inside this worktree")
            report = report[len(root) + 1:]
        if not os.path.isfile(root + "/" + report):
            raise HandoffError("report '%s' does not exist in this worktree" % report)
    elif verdict:
        raise HandoffError("only review records carry a verdict")

    d = "%s/.agent-handoff/%s" % (root, change)
    try:
        os.makedirs(d, exist_ok=True)
    except OSError:
        raise HandoffError("cannot create " + d)

    # Numbering and rounds count this directory plus the loop's other worktrees, each real directory once.
    seen, top, implements = set(), 0, 0
    for x in loop_dirs(d):
        real = os.path.realpath(x)
        if real in seen:
            continue
        seen.add(real)
        for name in os.listdir(x):
            m = RECORD.fullmatch(name)
            if m and os.path.exists(x + "/" + name):
                top = max(top, int(m.group(1)))
                implements += m.group(2) == "implement"
    implements = max(implements + (role == "implement"), 1)
    # Record numbers have two digits: a 100th record would be one the router never reads.
    if top >= 99:
        raise HandoffError("the loop already holds 99 records, the most it can hold; nothing was written. End it with "
                           "handoff-cleanup %s --abandon, then start a new loop" % change)
    target = "%s/%02d-%s.yaml" % (d, top + 1, role)
    if os.path.lexists(target):
        raise HandoffError("record %s already exists" % target)

    at = datetime.datetime.now().astimezone().strftime("%Y-%m-%dT%H:%M:%S%z")
    lines = ["change: " + change, "round: %d" % implements, "role: " + role, "status: " + status]
    lines += ["verdict: " + verdict] if role == "review" else []
    lines += ["head: " + sha]
    lines += ["report: " + report] if role == "review" else []
    lines += ["note: " + note.replace("\n", " "), "at: %s:%s" % (at[:-2], at[-2:])]
    text = "\n".join(lines) + "\n" + agent_block()

    try:
        fd, tmp = tempfile.mkstemp(prefix=".write.", dir=d)
    except OSError:
        raise HandoffError("cannot create a temporary file")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", errors="surrogateescape") as f:
            f.write(text)
    except OSError:
        os.remove(tmp)
        raise HandoffError("cannot write the record")
    try:
        os.link(tmp, target)  # never replaces a record that appeared meanwhile
    except FileExistsError:
        raise HandoffError("record %s appeared while writing" % target)
    except OSError as e:
        raise HandoffError("cannot write the record %s: %s" % (target, e.strerror or e))
    finally:
        os.remove(tmp)
    return target


def main(args: List[str]) -> int:
    values = dict.fromkeys(OPTIONS, "")
    i = 0
    while i < len(args):
        a = args[i]
        if a in ("-h", "--help"):
            print(USAGE)
            return 0
        if not a.startswith("--") or a[2:] not in OPTIONS:
            raise HandoffError("unknown argument: " + a)
        values[a[2:]] = args[i + 1] if i + 1 < len(args) else ""
        i += 2
    print(write(os.getcwd(), **values))
    return 0
