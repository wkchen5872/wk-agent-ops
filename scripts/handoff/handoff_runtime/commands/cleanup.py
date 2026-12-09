"""handoff-cleanup: archive a finished loop's records, delete or close what it opened, then remove its worktrees."""
from __future__ import annotations

import errno
import glob
import os
import shutil
import sys
import tempfile
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from agent_runtime import git

from .. import HandoffError, change_from_arg, harness, is_id, kvfile, os_error_text, route, worktree
from ..hosts import HOSTS, herdr, herdr_app
from ..model import Loop, Record, RoleTemplate, session_sec, stage_names, template_sec

HELP = """Clean up a finished handoff loop: archive its records, delete its sessions (Xirp) or close what it
opened (herdr, the Herdr app), then remove its worktrees.
Usage: handoff-cleanup <branch> [--abandon] [--yes]
  <branch>    feature/<change-id>, the change id alone, or a task loop's name; no other branch prefix
  --yes       act; without it the command only lists what it would remove
  --abandon   clean up a loop that will not finish (no completing record needed)
Requirements: the loop is complete (unless --abandon): its newest record is done and the next of that record's
stage is end; and every loop worktree is clean. A session opened outside the loop (handoff-finish, handoff-start
--role) does not count and is not closed.
A design loop (--workflow design-review-flow) keeps the author's session and checkout and a session given with
--session, and is archived to a new archive/<change-id>/design-NN/.
A task loop (handoff-start --name) takes its loop name; it keeps its checkout, the checkout's branch and a session
given with --session, and is archived with its task.md to a new archive/<loop-name>/task-NN/.
Records and the reports they reference move to <main worktree>/.agent-handoff/archive/<change-id>/ (a report
outside the loop directory under <worktree>/worktree/<its path>), and so do
the work-items/WI-* directories of every worktree that is removed.
The main worktree and the feature branch are never removed; merging stays separate.
"""


_LEGACY_COPIES: dict = {}


def _hosts_dir(d: str) -> str:
    """The change directory hosts and harness checks read loop.yaml from: d itself, or for a loop started before
    stages were named a scratch copy of its loop.yaml read as stage sections (worktree.legacy_text)."""
    path = worktree.loop_yaml(d)
    try:
        with open(path, encoding="utf-8", errors="surrogateescape") as f:
            text = f.read()
    except OSError:
        return d
    converted = worktree.legacy_text(text)
    if converted == text:
        return d
    if d not in _LEGACY_COPIES:
        holder = tempfile.TemporaryDirectory(prefix="handoff-legacy.")
        with open(worktree.loop_yaml(holder.name), "w", encoding="utf-8", errors="surrogateescape") as f:
            f.write(converted)
        _LEGACY_COPIES[d] = holder
    return _LEGACY_COPIES[d].name


def _worktree_of(d: str) -> str:
    """The worktree a change directory <worktree>/.agent-handoff/<change> is in, with symlinks resolved."""
    return os.path.realpath(os.path.dirname(os.path.dirname(d)))


# The archive steps ran mkdir -p and cp, which say why they failed before the command's own error; so do these.
def _makedirs(d: str) -> None:
    try:
        os.makedirs(d, exist_ok=True)
    except OSError as e:
        print(os_error_text("mkdir", e), file=sys.stderr)
        raise


def _copy(copy, src: str, dst: str) -> None:
    try:
        copy(src, dst)
    except OSError as e:
        print(os_error_text("cp", e), file=sys.stderr)
        raise


def _copy_tree(src: str, dst: str) -> None:
    """cp -R src/. dst/: merge src's contents into dst, copying symlinks as symlinks. Whatever non-directory dst already
    holds where src has a symlink is replaced, as cp replaces it; copytree alone fails on it, so a rerun could never
    archive again. A symlink dst where src now has a regular file is removed too, so the copy cannot write through it.
    A src directory whose dst is a symlink or a file is refused before anything changes, as cp does (Not a directory)."""
    def copy(s: str, d: str) -> None:
        for top, _, _ in os.walk(s):
            t = os.path.normpath(os.path.join(d, os.path.relpath(top, s)))
            if os.path.lexists(t) and (os.path.islink(t) or not os.path.isdir(t)):
                raise NotADirectoryError(errno.ENOTDIR, os.strerror(errno.ENOTDIR), t)
        for top, dirs, files in os.walk(s):
            for n in dirs + files:
                t = os.path.join(d, os.path.relpath(top, s), n)
                u = os.path.join(top, n)
                if os.path.islink(u) and os.path.isfile(t) or os.path.islink(t) and (os.path.islink(u) or os.path.isfile(u)):
                    os.remove(t)
        shutil.copytree(s, d, symlinks=True, dirs_exist_ok=True)
    _copy(copy, src, dst)


def _new_numbered_dir(arc: str, kind: str) -> str:
    """archive/<change>/<kind>-NN for the first NN from 01 that does not exist yet, created here (never merged into)."""
    _makedirs(arc)
    n = 1
    while True:
        to = "%s/%s-%02d" % (arc, kind, n)
        try:
            os.mkdir(to)
            return to
        except FileExistsError:
            n += 1
        except OSError as e:
            print(os_error_text("mkdir", e), file=sys.stderr)
            raise HandoffError("could not archive to %s; nothing was removed" % to)


@dataclass
class _Plan:
    """What cleanup touches, read from every copy of loop.yaml. Xirp sessions are deleted one by one; for herdr roles
    cleanup closes what the loop opened: its workspace, or the role's tab."""
    wts: List[str] = field(default_factory=list)  # every loop worktree
    kept: List[str] = field(default_factory=list)  # the ones that stay
    wis: List[str] = field(default_factory=list)  # Work Items of the worktrees that go
    sessions: List[str] = field(default_factory=list)  # Xirp
    herdr_items: List[str] = field(default_factory=list)
    herdr_roles: List[Tuple[str, str]] = field(default_factory=list)  # (change directory, role key), one per herdr item
    happ_items: List[str] = field(default_factory=list)
    happ_roles: List[Tuple[str, str]] = field(default_factory=list)


def _options(args: List[str]) -> Optional[Tuple[str, bool, bool]]:
    """(change, yes, abandon), or None once the help was printed."""
    change, yes, abandon = "", False, False
    for a in args:
        if a in ("-h", "--help"):
            sys.stdout.write(HELP)
            return None
        if a == "--yes":
            yes = True
        elif a == "--abandon":
            abandon = True
        elif a.startswith("-"):
            raise HandoffError("unknown option: " + a)
        elif change:
            raise HandoffError("only one change id is allowed")
        else:
            change = a
    change = change_from_arg(change)
    if not is_id(change):
        raise HandoffError("usage: handoff-cleanup <branch> [--abandon] [--yes]")
    return change, yes, abandon


def _require_finished(d: str, rec: Optional[str], phase: str) -> None:
    """Raise HandoffError unless the loop's newest record completes it: done, with its stage's next end (design D11)."""
    if rec is None:
        raise HandoffError("the loop has no records yet (use --abandon to drop it)")
    loop, record = Loop.from_kv(worktree.load_loop(d)), Record.from_kv(kvfile.load(rec))
    if not route.complete(record, loop):
        what = "the design review has not passed" if phase == "design" else "the loop is not complete"
        raise HandoffError("%s: the newest record is %s (status %s), and only a done record of a stage whose next is end "
                           "completes it; use --abandon to drop the loop"
                           % (what, os.path.basename(rec), record.status or "unreadable"))


def _plan(dirs: List[str], main_wt: str, in_place: bool) -> _Plan:
    """Read what the loop opened from each of its change directories. Raises HandoffError when a loop worktree has
    uncommitted changes."""
    p = _Plan()
    # The app's layout decides whether a loop space holds anything else (then only the loop's tabs close).
    ls = herdr_app.layout() if shutil.which("herdr-app") else None
    for x in dirs:
        wt = _worktree_of(x)
        if wt not in p.wts:
            p.wts.append(wt)
        x = _hosts_dir(x)
        loop = worktree.load_loop(x)
        for k in stage_names(loop):
            s = loop.value(session_sec(k) + ".session")
            # A session the loop did not open (a design loop's author or reused reviewer) is never closed.
            if not s or loop.value(session_sec(k) + ".adopted") == "true":
                continue
            host = RoleTemplate.from_kv(loop, template_sec(k)).host
            if host == "herdr":
                t = herdr.close_target(x, k)
                if t is None or t in p.herdr_items:
                    continue
                p.herdr_items.append(t)
                p.herdr_roles.append((x, k))
            elif host == "herdr-app":
                # Every role is closed (a space already closed is skipped) so that each terminal is removed; listed once.
                t = herdr_app.close_target(loop, k, ls)
                if t is None or k in (rk for _, rk in p.happ_roles):
                    continue
                p.happ_roles.append((x, k))
                targets = [t]
                # Tabs the role had before it was reopened close with it: by the app's layout, alone or with their whole space.
                for tab in loop.value(session_sec(k) + ".happ_stale_tabs").split():
                    if ls is None:
                        targets.append("tab " + tab)
                    else:
                        y = herdr_app.stale_target(loop, tab, ls)
                        if y is not None:
                            targets.append(y)
                for y in targets:
                    if y not in p.happ_items:
                        p.happ_items.append(y)
            elif s not in p.sessions:
                p.sessions.append(s)

    for wt in p.wts:
        if not git.clean(wt):
            raise HandoffError("%s has uncommitted changes; commit or clean them first" % wt)

    # A design or task loop works only in a checkout it did not create, which is kept like the main worktree.
    p.kept = p.wts if in_place else [main_wt]
    # Work Items of the worktrees that will be removed; a kept worktree keeps its own.
    p.wis = [w[:-1] for wt in p.wts if wt not in p.kept
             for w in sorted(glob.glob(glob.escape(wt) + "/work-items/WI-*/")) if os.path.isdir(w)]
    return p


def _print_plan(p: _Plan, change: str, phase: str, arc: str, abandoned_at: Optional[str]) -> None:
    """List what --yes would do. abandoned_at names the newest record of a loop being abandoned."""
    if abandoned_at is not None:
        print("Cleanup for %s (abandon: newest record %s)" % (change, abandoned_at))
    else:
        print("Cleanup for " + change)
    print("  sessions to delete:")
    for s in p.sessions:
        print("    " + s)
    if p.herdr_items:
        print("  herdr to close:")
        for t in p.herdr_items:
            print("    herdr " + t)
    if p.happ_items:
        print("  Herdr app to close:")
        for t in p.happ_items:
            print("    herdr-app " + t)
    if phase == "task":
        print("  worktrees to remove: (none)")
        for wt in p.wts:
            print("  kept: the loop's checkout " + wt)
    else:
        print("  worktrees to remove:")
        whose = "author's checkout" if phase == "design" else "main worktree"
        for wt in p.wts:
            print("    %s (%s: kept)" % (wt, whose) if wt in p.kept else "    " + wt)
    for wt in p.kept:
        if wt in p.wts:
            owned = harness.owned_files(worktree.loop_yaml(_hosts_dir(worktree.change_dir(wt, change))), wt)
            if owned:
                print("  Pi settings to remove: " + owned)
    in_place = phase in ("design", "task")
    print("  records archived to: %s/%s" % (arc, "%s-NN/ (the next unused number)" % phase if in_place else ""))
    if p.wis:
        print("  Work Items archived with them:")
        for w in p.wis:
            print("    " + w)
    print("  kept: " + ("the checkout's branch" if phase == "task" else "branch feature/" + change))


# Where a worktree's archive keeps the reports that lay outside the loop directory, by their worktree path.
ARCHIVED_REPORTS = "worktree"


def _archive(dirs: List[str], wis: List[str], arc: str) -> None:
    """Copy the records, the reports they reference and the Work Items into arc."""
    for x in dirs:
        wt = _worktree_of(x)
        to = arc + "/" + os.path.basename(wt)
        try:
            _makedirs(to)
            _copy_tree(x, to)
        except OSError:
            raise HandoffError("could not archive %s; nothing was removed" % x)
        # A report that is a plain file inside the loop directory was copied with it. Any other report goes, as
        # the content its recorded path opens, under worktree/<the file's real path in the worktree>, which the loop
        # directory never holds: it cannot replace a loop file such as task.md, and neither a link nor a ".."
        # through one is folded away before the file is found (codex-status-impl-r01/F-01).
        real_wt, loop_real = os.path.realpath(wt), os.path.realpath(x) + "/"
        for f in sorted(glob.glob(glob.escape(x) + "/[0-9][0-9]-*.yaml")):
            r = kvfile.load(f).value("report")
            src = wt + "/" + r
            if not r or not os.path.isfile(src):
                continue
            real = os.path.realpath(src)
            if real.startswith(loop_real) and real == os.path.normpath(os.path.join(real_wt, r)):
                continue
            rel = os.path.relpath(real, real_wt)
            dst = "%s/%s/%s" % (to, ARCHIVED_REPORTS, rel)
            try:
                if rel.startswith("../") or os.path.isabs(r):
                    raise OSError("outside the worktree")
                _makedirs(os.path.dirname(dst))
                _copy(shutil.copy, src, dst)
            except OSError:
                raise HandoffError("could not archive %s/%s; nothing was removed" % (wt, r))
    for w in wis:
        to = "%s/%s/work-items" % (arc, os.path.basename(w[:w.rfind("/work-items/")]))
        try:
            _makedirs(to)
            _copy_tree(w, to + "/" + os.path.basename(w))
        except OSError:
            raise HandoffError("could not archive %s; nothing was removed" % w)
    print("Archived records in " + arc)


def _close(p: _Plan, change: str) -> None:
    """Delete the Xirp sessions and close what the loop opened in herdr and the Herdr app. Raises HandoffError when a
    host does not confirm: the worktrees and loop records then stay for a rerun
    (codex-handoff-task-loop-impl-r01/F-06)."""
    failed = False
    if shutil.which("xirp"):
        for s in p.sessions:
            why = HOSTS["xirp"].close_role("", "", s, "")
            if why is None:
                print("Deleted session %s (or Xirp no longer lists it)" % s)
            else:
                print(why, file=sys.stderr)
                failed = True
    elif p.sessions:
        print("xirp not found: sessions were not deleted", file=sys.stderr)
        failed = True
    # herdr: close before the worktrees go, or herdr would resume the agents in them on a server restart.
    for t, (x, k) in zip(p.herdr_items, p.herdr_roles):
        if not shutil.which("herdr"):
            print("herdr not found: herdr %s was not closed" % t, file=sys.stderr)
            failed = True
        elif HOSTS["herdr"].close(x, k, ""):
            print("Closed herdr " + t)
        else:
            failed = True
    for x, k in p.happ_roles:
        if not shutil.which("herdr-app") or not shutil.which("hc"):
            print("herdr-app or hc not found: the Herdr app spaces and tabs were not closed", file=sys.stderr)
            failed = True
            break
        if not HOSTS["herdr-app"].close(x, k, ""):
            failed = True
            break
        print("Closed the Herdr app tab or space of the %s stage" % k)
    if failed:
        raise HandoffError("Xirp, herdr or the Herdr app did not confirm closing what the loop opened; no worktree was "
                           "removed. Start the host (or close the sessions yourself), then run handoff-cleanup %s --yes "
                           "again" % change)


def _remove(p: _Plan, main_wt: str, change: str) -> int:
    """Remove the loop worktrees; a kept one keeps its files, minus the moved records. 1 when a removal failed."""
    rc = 0
    for wt in p.wts:
        if wt in p.kept:
            harness.cleanup_files(worktree.loop_yaml(_hosts_dir(worktree.change_dir(wt, change))), wt)
            shutil.rmtree(worktree.change_dir(wt, change), ignore_errors=True)
        elif worktree.remove(main_wt, wt):
            print("Removed worktree " + wt)
        else:
            print("Could not remove worktree " + wt, file=sys.stderr)
            rc = 1
    return rc


def main(args: List[str]) -> int:
    options = _options(args)
    if options is None:
        return 0
    change, yes, abandon = options

    d = worktree.find_loop_dir(change)
    if d is None:
        raise HandoffError("no loop for '%s' in this repository's worktrees" % change)
    main_wt = git.main_worktree(d)
    if main_wt is None or not os.path.isdir(main_wt):
        raise HandoffError("cannot find the main worktree")
    main_wt = os.path.realpath(main_wt)

    rec = worktree.newest_in_loop(d)
    phase = worktree.load_loop(d).value("phase")
    in_place = phase in ("design", "task")
    if not abandon:
        _require_finished(d, rec, phase)
    dirs = worktree.loop_dirs(d)
    p = _plan(dirs, main_wt, in_place)
    arc = "%s/.agent-handoff/archive/%s" % (main_wt, change)
    _print_plan(p, change, phase, arc, os.path.basename(rec or "none") if abandon else None)
    if not yes:
        print("\nNothing changed. Run again with --yes to clean up.")
        return 0

    # Each design or task loop is archived in a new <phase>-NN directory.
    if in_place:
        arc = _new_numbered_dir(arc, phase)
    _archive(dirs, p.wis, arc)
    _close(p, change)
    rc = _remove(p, main_wt, change)
    if phase == "task":
        print("The checkout and its branch are kept.")
    else:
        print("Branch feature/%s is kept; merge and delete it separately." % change)
    return rc
