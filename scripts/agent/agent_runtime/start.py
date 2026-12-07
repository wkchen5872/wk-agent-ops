"""agent-start: resolve the branch, prepare the worktree, then open the agent in place or through a session host."""
from __future__ import annotations

import argparse
import dataclasses
import os
import shlex
import sys
from typing import List, Optional, Tuple

from . import AgentError, branch, git, hosts, settings
from .agents import AGENTS, Launch
from .hosts import xirp

USAGE = """agent-start [<branch>] --agent <claude|codex|pi|agy> [--model M] [--effort E] [--worktree[=DIR]]
                   [--prompt P] [--host <herdr-app|herdr|xirp>]"""


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="agent-start", usage=USAGE, description=(
        "Open one coding agent with an explicit model and effort. A branch name may leave out its feature/, fix/ "
        "or session/ prefix; a missing branch is created from HEAD only when the name has a '/'."))
    p.add_argument("branch", nargs="?", help="check out this branch (in place, or in the --worktree)")
    p.add_argument("--agent", required=True, help="one of " + ", ".join(AGENTS))
    p.add_argument("--model", help="the model (pi: <provider>/<model>)")
    p.add_argument("--effort", help="the effort")
    p.add_argument("--worktree", nargs="?", const="", metavar="DIR", help=(
        "work in a worktree: <repo>-<branch> beside the main worktree, or --worktree=DIR (a name beside it, or a path)"))
    p.add_argument("--prompt", default="", help="the agent's first message (required on Xirp)")
    p.add_argument("--host", help="open through this host even in a terminal: " + ", ".join(hosts.HOSTS))
    return p


def _fail(r, what: str) -> AgentError:
    return AgentError((r.stderr or r.stdout).strip() or what)


def _in_place(name: str) -> Tuple[str, str]:
    """Check the branch out in the current checkout: (directory, branch)."""
    top = git.toplevel()
    if top is None:
        raise AgentError("not inside a Git repository")
    b, create = branch.resolve(name, git.local_branches(top))
    if git.current_branch(top) != b:
        r = git.switch(top, b, create)
        if r.returncode != 0:
            raise _fail(r, "git switch %s failed" % b)
    return top, b


def _worktree(name: Optional[str], value: str) -> Tuple[str, str]:
    """Create or reuse the worktree: (directory, branch); branch is "" without one."""
    top, main = git.toplevel(), git.main_worktree()
    if top is None or main is None:
        raise AgentError("not inside a Git repository")
    b, create = branch.resolve(name, git.local_branches(top)) if name else ("", False)
    path = branch.worktree_path(main, value or None, b)
    known = {os.path.realpath(w): w for w in git.worktrees(top)}
    if os.path.exists(path):
        if os.path.realpath(path) not in known:
            raise AgentError("%s exists and is not a worktree of %s" % (path, main))
        if b and git.current_branch(path) != b:
            raise AgentError("%s exists and is not on %s" % (path, b))
        return path, b
    in_use = git.branch_worktrees(top, b) if b and not create else []
    if in_use:
        raise AgentError("%s is already checked out in %s" % (b, ", ".join(in_use)))
    r = git.worktree_add(top, path, b, create)
    if r.returncode != 0:
        raise _fail(r, "cannot create worktree " + path)
    return path, b


def main(args: List[str]) -> int:
    a = _parser().parse_args(args)
    try:
        s = settings.choose(a.agent, a.model, a.effort)
        terminal = sys.stdin.isatty() and sys.stdout.isatty()
        host = hosts.choose(a.host, terminal, os.environ)
        project = ""
        if host == "xirp":
            # Xirp's limits come before any Git write.
            why = xirp.refusal(a.agent, a.prompt)
            if why:
                raise AgentError(why)
            where = git.main_worktree() or os.getcwd()
            project = xirp.project_id(where)
            if not project:
                raise AgentError("no Xirp project is registered for %s (xirp project add %s)" % (where, where))
        if a.worktree is not None:
            cwd, b = _worktree(a.branch, a.worktree)
        elif a.branch:
            cwd, b = _in_place(a.branch)
        else:
            cwd, b = os.getcwd(), ""
        name = "%s - %s" % (a.agent, branch.short_name(b) if b else os.path.basename(cwd))
        launch = Launch(s.model, s.effort, name, cwd, s.provider)
        if host == "xirp":
            xirp.open(a.agent, launch, cwd, name, a.prompt, project)
        elif host:
            hosts.MODULES[host].open(a.agent, launch, cwd, name, a.prompt)
        else:
            argv = AGENTS[a.agent].argv(dataclasses.replace(launch, prompt=a.prompt))
            if not terminal:
                print("No terminal and no session host; run it yourself:\n  cd %s && %s"
                      % (shlex.quote(cwd), shlex.join(argv)))
                return 1
            os.chdir(cwd)
            try:
                os.execvp(argv[0], argv)
            except OSError as e:
                raise AgentError("cannot run %s: %s" % (argv[0], e.strerror or e))
    except AgentError as e:
        print("agent-start: %s" % e, file=sys.stderr)
        return 1
    print(cwd)
    return 0
