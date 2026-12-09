"""handoff-write: write one agent-handoff record, .agent-handoff/<change>/<NN>-<role>.yaml in this worktree (design D1).
Every refusal raises HandoffError with the bash writer's message; nothing is written then."""
from __future__ import annotations

import datetime
import os
import tempfile
from typing import List

from agent_runtime import git, proc

from .. import HandoffError, is_id
from ..harness import agent_block
from ..model import Loop
from ..workflows import RESERVED, stage_name_ok
from ..worktree import RECORD, change_dir, load_loop, loop_dirs, loop_yaml, stage_counts

USAGE = """Write one agent-handoff record: .agent-handoff/<change>/<NN>-<role>.yaml in this worktree.
Usage: handoff-write --change <id> --role <stage> --status done|failure|blocked
                     --head <commit> --note <text> [--report <path>]
  --role: a stage of the loop's workflow (any stage name when the change directory has no loop.yaml).
  done: the round is finished; failure: finished but not passed (only a stage that sets failure, needs --report);
  blocked: the round cannot go on and the user is needed.
--note is one sentence on what the round did or why it stopped. --report names a file inside this worktree.
Inside a Pi session the record also gets an agent section (provider, model, effort, billing, session)
read from the Pi runtime and `pi auth check`; it cannot be set by arguments."""

OPTIONS = ("change", "role", "status", "head", "report", "note")


def verdict_refusal(status: str, verdict: str) -> HandoffError:
    """The refusal of a removed --verdict, naming the --status that replaces it (unify-handoff-record-status D3)."""
    new = ("blocked" if "blocked" in (status, verdict)
           else {"pass": "done", "changes-required": "failure"}.get(verdict, "done, failure or blocked"))
    return HandoffError("--verdict was removed: rewrite this call with --status %s and --note <text>. When --status or "
                        "--verdict was blocked, use --status blocked; otherwise --verdict pass becomes --status done and "
                        "--verdict changes-required becomes --status failure" % new)


def write(cwd: str, change: str, role: str, status: str, head: str, report: str = "", note: str = "") -> str:
    """Validate, write the record in the worktree holding cwd, and return its path."""
    if not is_id(change):
        raise HandoffError("change must be a kebab-case id, got '%s'" % change)
    if not stage_name_ok(role):
        raise HandoffError("--role must be a stage name: lowercase letters, digits and hyphens, and not %s, got '%s'"
                           % (", ".join(RESERVED), role))
    if status not in ("done", "failure", "blocked"):
        raise HandoffError("--status must be done, failure or blocked")
    if status == "failure" and not report:
        raise HandoffError("a failure record needs --report")
    if not note.strip():
        raise HandoffError("--note is required: one sentence on what this round did or why it stopped")
    if not head:
        raise HandoffError("--head is required")
    root = git.toplevel(cwd)
    if root is None:
        raise HandoffError("not inside a Git worktree")
    r = proc.run(["git", "-C", root, "rev-parse", "--verify", "--quiet", head + "^{commit}"])
    if r.returncode != 0:
        raise HandoffError("head '%s' is not a commit in this repository" % head)
    sha = r.stdout.rstrip("\n")

    if report:
        report = _report_path(root, report)

    d = change_dir(root, change)
    # The loop's own stages decide which roles and statuses it takes (design D3); with no loop.yaml there are none.
    if os.path.isfile(loop_yaml(d)):
        loop = Loop.from_kv(load_loop(d))
        if loop.start and role not in loop.stages:
            raise HandoffError("--role %s is not a stage of this loop; its stages are: %s" % (role, ", ".join(loop.stages)))
        if loop.start and status == "failure" and not loop.stages[role].failure:
            raise HandoffError("the %s stage has no failure route and can record only done or blocked" % role)
    try:
        os.makedirs(d, exist_ok=True)
    except OSError:
        raise HandoffError("cannot create " + d)

    # Numbering counts this directory plus the loop's other worktrees, each real directory once; a stage's round is
    # its own records, this one included.
    top = 0
    for x in {os.path.realpath(x): x for x in loop_dirs(d)}.values():
        for name in os.listdir(x):
            if RECORD.fullmatch(name) and os.path.exists(x + "/" + name):
                top = max(top, int(name[:2]))
    rounds = stage_counts(d).get(role, 0) + 1
    # Record numbers have two digits: a 100th record would be one the router never reads.
    if top >= 99:
        raise HandoffError("the loop already holds 99 records, the most it can hold; nothing was written. End it with "
                           "handoff-cleanup %s --abandon, then start a new loop" % change)
    target = "%s/%02d-%s.yaml" % (d, top + 1, role)
    if os.path.lexists(target):
        raise HandoffError("record %s already exists" % target)

    at = datetime.datetime.now().astimezone().strftime("%Y-%m-%dT%H:%M:%S%z")
    lines = ["change: " + change, "round: %d" % rounds, "role: " + role, "status: " + status, "head: " + sha]
    lines += ["report: " + report] if report else []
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


def _report_path(root: str, report: str) -> str:
    """The path, relative to the worktree root, of the file the report argument opens; raises HandoffError unless it
    is an existing file inside the worktree. Symbolic links are resolved before any "..", as opening the path does,
    so the record names the very file that was checked (codex-status-impl-r01/F-02)."""
    path = report if os.path.isabs(report) else os.path.join(root, report)
    real, real_root = os.path.realpath(path), os.path.realpath(root)
    if not real.startswith(real_root + os.sep):
        raise HandoffError("--report '%s': the report must be inside this worktree" % report)
    # The path as given must open: realpath also resolves a missing directory or a file followed by ..
    # (codex-status-impl-r01/F-02).
    if not os.path.isfile(path) or not os.path.isfile(real):
        raise HandoffError("--report '%s' does not exist in this worktree" % report)
    return os.path.relpath(real, real_root)


def main(args: List[str]) -> int:
    values = dict.fromkeys(OPTIONS, "")
    verdict = None
    i = 0
    while i < len(args):
        a = args[i]
        if a in ("-h", "--help"):
            print(USAGE)
            return 0
        value = args[i + 1] if i + 1 < len(args) else ""
        if a == "--verdict":
            verdict = value
        elif not a.startswith("--") or a[2:] not in OPTIONS:
            raise HandoffError("unknown argument: " + a)
        else:
            values[a[2:]] = value
        i += 2
    if verdict is not None:
        raise verdict_refusal(values["status"], verdict)
    print(write(os.getcwd(), **values))
    return 0
