"""Repository facts the runtime reads through git."""
from __future__ import annotations

import os
from typing import Optional

from . import kvfile, proc


def _out(d: Optional[str], *args: str) -> Optional[str]:
    """git -C <d> <args>'s stdout without trailing newlines, or None when git fails (d defaults to the cwd)."""
    r = proc.run(["git", "-C", d or os.getcwd()] + list(args))
    return r.stdout.rstrip("\n") if r.returncode == 0 else None


def toplevel(d: Optional[str] = None) -> Optional[str]:
    return _out(d, "rev-parse", "--show-toplevel")


def main_worktree(d: Optional[str] = None) -> Optional[str]:
    """The repository's main worktree, seen from any of its worktrees."""
    common = _out(d, "rev-parse", "--path-format=absolute", "--git-common-dir")
    if common is None:
        return None
    return os.path.dirname(common) if os.path.basename(common) == ".git" else toplevel(d)


def tracked(d: str, path: str) -> bool:
    """git ls-files lists path (relative to d)."""
    return proc.run(["git", "-C", d, "ls-files", "--", path]).stdout != ""


def find_loop_dir(change: str, d: Optional[str] = None) -> Optional[str]:
    """The implementer's change directory of <change>'s loop, found from any worktree of the repository."""
    out = proc.run(["git", "-C", d or os.getcwd(), "worktree", "list", "--porcelain"]).stdout
    for line in out.split("\n"):
        if not line.startswith("worktree "):
            continue
        rel = "/.agent-handoff/" + change + "/loop.yaml"
        if not os.path.isfile(line[9:] + rel):
            continue
        impl = kvfile.load(line[9:] + rel).value("implementer.worktree")
        if impl and os.path.isfile(impl + rel):
            return impl + "/.agent-handoff/" + change
    return None


def find_any_loop(change: str, d: Optional[str] = None) -> Optional[str]:
    """The first change directory of <change> holding a loop.yaml, in any worktree of the repository."""
    out = proc.run(["git", "-C", d or os.getcwd(), "worktree", "list", "--porcelain"]).stdout
    for line in out.split("\n"):
        if line.startswith("worktree ") and os.path.isfile(line[9:] + "/.agent-handoff/" + change + "/loop.yaml"):
            return line[9:] + "/.agent-handoff/" + change
    return None


def clean(d: str) -> bool:
    """git status --porcelain prints nothing (also when git fails, as the bash runtime read it)."""
    return proc.run(["git", "-C", d, "status", "--porcelain"]).stdout == ""


def head(d: str) -> str:
    """The commit d is at, or "" when git cannot say."""
    return _out(d, "rev-parse", "HEAD") or ""


def is_ancestor(d: str, commit: str, of: str) -> bool:
    return proc.run(["git", "-C", d, "merge-base", "--is-ancestor", commit, of]).returncode == 0
