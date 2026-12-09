"""Repository facts read through git."""
from __future__ import annotations

import os
import subprocess
from typing import Dict, List, Optional, Tuple

from . import AgentError, proc


def _out(d: Optional[str], *args: str) -> Optional[str]:
    """git -C <d> <args>'s stdout without trailing newlines, or None when git fails (d defaults to the cwd)."""
    r = proc.run(["git", "-C", d or os.getcwd()] + list(args))
    return r.stdout.rstrip("\n") if r.returncode == 0 else None


_answers: Dict[Tuple[str, ...], str] = {}


def _fixed(d: Optional[str], *args: str) -> Optional[str]:
    """_out for an answer that cannot change during one command once git gives it, asked once per directory.
    A failure is not kept: the directory may become a worktree later in the same command."""
    key = (d or os.getcwd(),) + args
    if key not in _answers:
        answer = _out(d, *args)
        if answer is None:
            return None
        _answers[key] = answer
    return _answers[key]


def toplevel(d: Optional[str] = None) -> Optional[str]:
    return _fixed(d, "rev-parse", "--show-toplevel")


def main_worktree(d: Optional[str] = None) -> Optional[str]:
    """The repository's main worktree, seen from any of its worktrees."""
    common = _fixed(d, "rev-parse", "--path-format=absolute", "--git-common-dir")
    if common is None:
        return None
    return os.path.dirname(common) if os.path.basename(common) == ".git" else toplevel(d)


def tracked(d: str, path: str) -> bool:
    """git ls-files lists path (relative to d)."""
    return proc.run(["git", "-C", d, "ls-files", "--", path]).stdout != ""


def clean(d: str) -> bool:
    """git status --porcelain prints nothing (also when git fails, as the bash runtime read it)."""
    return proc.run(["git", "-C", d, "status", "--porcelain"]).stdout == ""


def head(d: str) -> str:
    """The commit d is at, or "" when git cannot say."""
    return _out(d, "rev-parse", "HEAD") or ""


def is_ancestor(d: str, commit: str, of: str) -> bool:
    return proc.run(["git", "-C", d, "merge-base", "--is-ancestor", commit, of]).returncode == 0


def current_branch(d: str) -> str:
    """The branch d has checked out, or "" when detached or git cannot say."""
    return _out(d, "branch", "--show-current") or ""


def local_branches(d: str) -> List[str]:
    # Full ref names: refname:short turns a branch that shares its name with a tag into heads/<name>.
    refs = (_out(d, "for-each-ref", "--format=%(refname)", "refs/heads/") or "").split("\n")
    return [r[len("refs/heads/"):] for r in refs if r.startswith("refs/heads/")]


def _worktrees(d: str) -> List[Tuple[str, str]]:
    """(path, branch) of each worktree of the repository; branch is "" when detached. Read NUL-separated, so a path
    may hold a newline; Git before 2.36 has no -z, and then lines are read. Raises AgentError when Git cannot list."""
    r = proc.run(["git", "-C", d, "worktree", "list", "--porcelain", "-z"])
    sep = "\0"
    if r.returncode != 0:
        r, sep = proc.run(["git", "-C", d, "worktree", "list", "--porcelain"]), "\n"
    if r.returncode != 0:
        raise AgentError("git worktree list failed: %s" % ((r.stderr or r.stdout).strip() or "exit %d" % r.returncode))
    out: List[Tuple[str, str]] = []
    for field in r.stdout.split(sep):
        if field.startswith("worktree "):
            out.append((field[9:], ""))
        elif field.startswith("branch refs/heads/") and out:
            out[-1] = (out[-1][0], field[len("branch refs/heads/"):])
    return out


def worktrees(d: str) -> List[str]:
    return [p for p, _ in _worktrees(d)]


def branch_worktrees(d: str, branch: str) -> List[str]:
    """The worktrees that have branch checked out."""
    return [p for p, b in _worktrees(d) if b == branch]


def worktree_add(d: str, path: str, branch: str = "", create: bool = False) -> subprocess.CompletedProcess:
    """git worktree add at path: on branch (created from d's HEAD when create), or detached at d's HEAD without one."""
    where = (["-b", branch, path] if create else [path, branch]) if branch else ["--detach", path]
    return proc.run(["git", "-C", d, "worktree", "add", "-q"] + where)


def switch(d: str, branch: str, create: bool = False) -> subprocess.CompletedProcess:
    return proc.run(["git", "-C", d, "switch", "-q"] + (["-c"] if create else []) + [branch])
