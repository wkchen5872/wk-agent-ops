"""handoff-finish: open the finish session for a loop whose newest record is a current passing review, or retry a
blocked finish.

The helpers print the way the bash runtime's did (reasons on stdout, host errors on stderr) and return an exit
status; main reads them through captured, as bash read them through "$(... 2>&1)".
"""
from __future__ import annotations

import contextlib
import glob
import io
import os
import re
import sys
from typing import Callable, List, Optional, Tuple

from agent_runtime import git, proc

from .. import HandoffError, change_from_arg, checks, cp, harness, kvfile, launch, model, os_error_text, worktree
from ..hosts.delivery import Status, guard
from ..model import Loop, Role
from ..prompts import HANDOFF_WRITE_REL
from ..worktree import loop_set

HELP = """Open the finish session for a loop whose newest record is a current passing review.
Usage: handoff-finish <branch>
  <branch>  feature/<change-id>, or the change id alone; no other branch prefix
Requirements: the newest record of the loop is review/done/pass, its head equals the
implementer worktree's HEAD, that worktree is clean, and no finish record exists.
Run again before the finish session writes a record, it reports that session instead of opening another.
After a blocked finish, it retries if the Change is unarchived and the finish worktree is clean
and builds on the passing review. The existing session retries, or a new one opens.
With finish worktree "new", the implementer worktree is detached at the same commit
"""
USAGE = "Usage: handoff-finish <branch>"


def captured(fn: Callable, *args) -> Tuple[object, str]:
    """fn's result and everything it printed on stdout and stderr, without trailing newlines."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        result = fn(*args)
    return result, buf.getvalue().rstrip("\n")


def _err(text: str) -> None:
    print(text, file=sys.stderr)


def _last_line(text: str) -> str:
    return text.rsplit("\n", 1)[-1]


def _rmdir(d: str) -> None:
    try:
        os.rmdir(d)
    except OSError as e:
        _err(os_error_text("rmdir", e))


def _pending(loop_dir: str, role: str) -> bool:
    """An earlier open left the role waiting for its first prompt."""
    return kvfile.load(loop_dir + "/loop.yaml").value(role + ".pending_prompt") == "true"


def _git(d: str, *args: str) -> bool:
    """git -C d <args>, passing its stderr on."""
    r = proc.run(["git", "-C", d] + list(args))
    print(r.stderr, end="", file=sys.stderr)
    return r.returncode == 0


def finish_check(d: str) -> Tuple[bool, str]:
    """(True, the passing head), or (False, the reason the loop cannot finish)."""
    loop_path = d + "/loop.yaml"
    impl = kvfile.load(loop_path).value("implementer.worktree")
    if worktree.has_finish_record(d):
        return False, "the loop already has a finish record (a blocked one is retried with handoff-finish)"
    rec = worktree.newest_in_loop(d)
    if rec is None:
        return False, "the loop has no records"
    r = kvfile.load(rec)
    if r.value("role") != "review":
        return False, "the newest record is %s, not a passing review" % os.path.basename(rec)
    if r.value("status") != "done" or r.value("verdict") != "pass":
        return False, "the newest review is status %s, verdict %s" % (r.value("status"), r.value("verdict"))
    why = harness.record_check(loop_path, rec)
    if why is not None:
        return False, "the passing review %s does not match the Pi review template: %s" % (os.path.basename(rec), why)
    head = r.value("head")
    if git.head(impl) != head:
        return False, "the passing review is for %s but the implementer worktree is at %s" % (head, git.head(impl))
    if not git.clean(impl):
        return False, "the implementer worktree has uncommitted changes"
    return True, head


def unarchived(change: str, wt: str) -> Optional[str]:
    """Manual recovery guidance when the finish worktree wt no longer holds the unarchived Change; None while it does."""
    if os.path.isdir("%s/openspec/changes/%s" % (wt, change)):
        return None
    return ("Change '%s' is already archived (openspec/changes/%s is absent from %s). Complete the remaining steps by hand, "
            "then run handoff-cleanup %s --abandon once the worktrees are clean." % (change, change, wt, change))


def finish_record(d: str, wt: str, change: str) -> bool:
    """Give the finish worktree its own loop.yaml naming itself, then record it in every loop.yaml. Both are attempted;
    either failing fails. The copy alone proves the loop prepared the worktree when the implementer's record cannot
    be written."""
    copy, ok = "%s/.agent-handoff/%s/loop.yaml" % (wt, change), True
    try:
        try:
            os.makedirs(os.path.dirname(copy), exist_ok=True)
        except OSError as e:
            _err(os_error_text("mkdir", e))
            raise
        try:
            cp(d + "/loop.yaml", copy)
        except OSError as e:
            _err(os_error_text("cp", e))
            raise
        kvfile.write_key(copy, "finish.worktree", wt)
    except OSError:
        _err("cannot copy loop.yaml into the finish worktree " + wt)
        ok = False
    if not loop_set(d, "finish.worktree", wt):
        _err("cannot record the finish worktree %s in loop.yaml" % wt)
        ok = False
    return ok


def finish_prepared(loop_path: str, wt: str, change: str, impl: str) -> bool:
    """This loop prepared wt: the implementer's loop.yaml records it, or (when that record could not be written, so it
    still names no finish worktree or the implementer's) wt holds this loop's untracked loop.yaml naming it. A worktree
    made by hand has neither and is never taken over."""
    copy = "%s/.agent-handoff/%s/loop.yaml" % (wt, change)
    recorded = kvfile.load(loop_path).value("finish.worktree")
    if recorded == wt:
        return True
    if recorded not in ("", impl) or not os.path.isfile(copy) or git.tracked(wt, ".agent-handoff/%s/loop.yaml" % change):
        return False
    c = kvfile.load(copy)
    return c.value("change") == change and c.value("implementer.worktree") == impl and c.value("finish.worktree") == wt


def finish_worktree(d: str, wt: str, impl: str, change: str, head: str) -> Optional[str]:
    """The finish worktree wt of a finish role with worktree new. A new one takes over feature/<change> while the
    implementer worktree is detached at head. A retry after a failed open reuses only the clean finish worktree this
    loop prepared on the feature branch at head; anything else is left untouched. The record and the copy are written
    (again) either way. None when it cannot be used (stderr says why)."""
    branch = "feature/" + change
    if os.path.isdir(wt):
        current = proc.run(["git", "-C", wt, "branch", "--show-current"]).stdout.rstrip("\n")
        if not (finish_prepared(d + "/loop.yaml", wt, change, impl) and current == branch and git.head(wt) == head
                and git.clean(wt)):
            _err("cannot reuse the finish worktree " + wt)
            return None
    else:
        # The new worktree checks out the branch: it must be at the commit the finish continues from.
        tip = proc.run(["git", "-C", impl, "rev-parse", "-q", "--verify", "refs/heads/" + branch])
        if tip.stdout.rstrip("\n") != head:
            _err("%s is at %s, not %s; the finish worktree was not created"
                 % (branch, tip.stdout.rstrip("\n") if tip.returncode == 0 else "nothing", head))
            return None
        if not _git(impl, "checkout", "-q", "--detach", head):
            _err("cannot detach the implementer worktree")
            return None
        if proc.run(["git", "-C", impl, "worktree", "add", "-q", wt, branch]).returncode != 0:
            _git(impl, "checkout", "-q", branch)
            _err("cannot create the finish worktree " + wt)
            return None
        # The branch may have moved between the check and the checkout: open only at the expected commit.
        if git.head(wt) != head:
            _err("the finish worktree %s checked out %s, not %s; not opened. Remove that worktree, then run handoff-finish "
                 "again" % (wt, git.head(wt), head))
            return None
    return wt if finish_record(d, wt, change) else None


def open_finish(d: str) -> int:
    """Check the loop, prepare the finish worktree and open the finish session; prints its session."""
    ok, head = finish_check(d)
    if not ok:
        _err("cannot finish: " + head)
        return 1
    # No finish record yet, so a recorded session that still exists is the finish in progress.
    # ponytail: an idle one that died without a record is reused too; delete it in Xirp for a new one.
    kv = kvfile.load(d + "/loop.yaml")
    sid = kv.value("finish.session")
    if sid and not _pending(d, "finish") and launch.exists(d, "finish", sid):
        # An open finish whose first prompt was not confirmed is not taken as started until the user checks it.
        refused = guard(d, "finish", sid)
        if refused:
            _err(refused)
            return 1
        print(sid)
        return 0
    impl, change = kv.value("implementer.worktree"), kv.value("change")
    mode = kv.get("finish_template.worktree")
    mode = "shared" if mode is None else mode
    p = worktree.placement(Loop.from_kv(kv), Role.FINISH, mode, "review/done/pass", head, lambda: git.head(impl))
    wt = p.path
    if p.commit is not None:
        wt = finish_worktree(d, p.path, impl, change, p.commit)
        if wt is None:
            return 1
    # Mark the finish as being opened first: until its session is recorded, cleanup keeps the loop (route.finish_running).
    if not loop_set(d, "finish.opening", "true"):
        _err("cannot write loop.yaml in %s; the finish session was not opened" % d)
        return 1
    newest = worktree.newest_in_loop(d)
    dv = launch.open_role(d, "finish_template", wt, head, kvfile.load(newest).value("round") if newest else "", "")
    if dv.status is not Status.CONFIRMED:
        loop_set(d, "finish.opening", "")
        return 1
    if not loop_set(d, "finish.session", dv.session) or (mode != "new" and not loop_set(d, "finish.worktree", wt)):
        _err("the finish session %s was opened, but loop.yaml in %s could not record it; handoff-cleanup keeps the loop "
             "until the finish writes its record. Let it finish, or close it yourself and run handoff-cleanup %s --abandon"
             % (dv.session, d, kv.value("change")))
        return 1
    loop_set(d, "finish.opening", "")
    print(dv.session)
    return 0


def retry(d: str) -> int:
    """Retry a finish whose newest record is finish/blocked; prints the finish session.

    The finish worktree must be clean, build on the newest passing review and still hold the unarchived Change. Then
    the existing finish session retries, or a new one opens. The retry for one blocked record is submitted once,
    confirmed or not: running handoff-finish again for the same record, even at the same time, reports it (status 3)
    and sends nothing. The gate is a claim directory, created atomically before anything is sent; it is removed only
    when the host reports that nothing was sent, so that case can be retried. finish.retried_for records the result.
    """
    loop_path = d + "/loop.yaml"
    rec = worktree.newest_in_loop(d)
    if rec is None:
        print("the loop has no records")
        return 1
    r = kvfile.load(rec)
    if r.value("role") != "finish" or r.value("status") != "blocked":
        print("the newest record is %s, not a blocked finish" % os.path.basename(rec))
        return 1
    passed, pn = "", -1
    for x in worktree.loop_dirs(d):
        for f in sorted(glob.glob(glob.escape(x) + "/[0-9][0-9]-review.yaml")):
            fr = kvfile.load(f)
            if fr.value("status") != "done" or fr.value("verdict") != "pass" or harness.record_check(loop_path, f) is not None:
                continue
            if int(os.path.basename(f)[:2]) > pn:
                pn, passed = int(os.path.basename(f)[:2]), fr.value("head")
    if not passed:
        print("the loop has no passing review")
        return 1
    kv = kvfile.load(loop_path)
    impl, change = kv.value("implementer.worktree"), kv.value("change")
    wt = kv.value("finish.worktree") or impl
    if not git.is_ancestor(wt, passed, "HEAD"):
        print("%s is at %s, which does not build on the passing review %s" % (wt, git.head(wt), passed))
        return 1
    if not git.clean(wt):
        print("%s has uncommitted changes" % wt)
        return 1
    why = unarchived(change, wt)
    if why:
        print(why)
        return 1
    sid, base = kv.value("finish.session"), os.path.basename(rec)
    claim = "%s/.finish-retry-%s" % (d, base)
    existing = bool(sid) and not _pending(d, "finish") and launch.exists(d, "finish", sid)
    if existing:
        refused = guard(d, "finish", sid)
        if refused:
            _err(refused)
            return 1
    retried = False
    if kvfile.load(loop_path).value("finish.retried_for") != base:
        try:
            os.mkdir(claim)
        except OSError as e:
            # Only an existing claim means another run took it; any other failure sent nothing and stays retryable.
            if not os.path.isdir(claim):
                print("cannot claim the finish retry for %s (%s); nothing was sent" % (base, os_error_text("mkdir", e)))
                return 1
            retried = True
    if retried or kvfile.load(loop_path).value("finish.retried_for") == base:
        print("Finish retry already sent (or being sent) for %s%s; nothing was sent again. Wait for its new record"
              % (base, " to session " + sid if sid else ""))
        return 3
    if existing:
        text = ("[%s] 重試收尾。上次停在：%s。使用者已處理並要求重試：請重新執行 openspec-commit %s。" % (change, r.value("note"), change)
                + "未完成的 task 若都列在最新一份通過的審查報告的「尚待最後驗收」，照常封存並讓它們保持未勾選，在交件單的 note 註明，"
                "不需詢問；有其他未完成的 task 時停下來回報。"
                + "結束時以 %s --change %s --role finish 寫新的交件單，不要改舊的交件單。" % (HANDOFF_WRITE_REL, change))
        dv = launch.message(d, "finish", sid, text)
        if dv.sent:
            loop_set(d, "finish.retried_for", base)
        else:
            _rmdir(claim)
        if dv.status is not Status.CONFIRMED:
            print("could not message finish session " + sid)
            return 1
    else:
        # A finish that ran in the implementer's worktree and now has worktree new moves there with the branch, from a
        # commit that keeps the blocked finish's work (finish_worktree also completes a move cut short). After a move,
        # the finish worktree keeps the usual requirements, and its records are written again in case one was cut short.
        bh, mode = r.value("head"), kv.value("finish_template.worktree")
        p = worktree.placement(Loop.from_kv(kv), Role.FINISH, mode, "finish/blocked/", bh, lambda: git.head(impl))
        if p.commit is not None:
            if not git.is_ancestor(wt, bh, "HEAD"):
                _rmdir(claim)
                print("%s is at %s, which does not hold the blocked finish's commit %s; not moved" % (wt, git.head(wt), bh))
                return 1
            moved, out = captured(finish_worktree, d, p.path, impl, change, p.commit)
            if moved is None:
                _rmdir(claim)
                print(_last_line(out))
                return 1
            wt = moved
        elif mode == "new" and wt == impl + "-finish":
            # Its own copy not naming it means a move into it was cut short: complete it only on the blocked finish's work.
            if (kvfile.load("%s/.agent-handoff/%s/loop.yaml" % (wt, change)).value("finish.worktree") != wt
                    and not git.is_ancestor(wt, bh, "HEAD")):
                _rmdir(claim)
                print("the move to %s was not completed and %s is at %s, which does not hold the blocked finish's commit %s; "
                      "bring %s back to %s, then run handoff-finish again" % (wt, wt, git.head(wt), bh, wt, bh))
                return 1
            recorded, out = captured(finish_record, d, wt, change)
            if not recorded:
                _rmdir(claim)
                print(_last_line(out))
                return 1
        dv = launch.open_role(d, "finish_template", wt, git.head(wt), r.value("round"), "")
        if dv.sent:
            loop_set(d, "finish.retried_for", base)
        else:
            _rmdir(claim)
        if dv.status is not Status.CONFIRMED:
            print("could not open a finish session")
            return 1
        loop_set(d, "finish.session", dv.session)
        sid = dv.session
    print(sid)
    return 0


def main(args: List[str]) -> int:
    first = args[0] if args else ""
    if first in ("-h", "--help"):
        sys.stdout.write(HELP)
        return 0
    if first == "":
        _err(USAGE)
        return 1
    change = change_from_arg(first)
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", change):
        raise HandoffError("change must be a kebab-case id")
    d = worktree.find_loop_dir(change)
    if d is None:
        raise HandoffError("no loop for '%s' in this repository's worktrees" % change)
    if kvfile.load(d + "/loop.yaml").value("phase") == "design":
        raise HandoffError("'%s' has a design loop, which has no finish role; after a pass run handoff-cleanup %s --yes"
                           % (change, change))
    model.legacy_delivery_check(kvfile.load(d + "/loop.yaml"))
    if not checks.preflight_or_refuse("handoff-finish", d + "/loop.yaml", ["finish_template"]):
        return 1
    rec = worktree.newest_in_loop(d)
    if rec is not None and kvfile.load(rec).value("role") == "finish" and kvfile.load(rec).value("status") == "blocked":
        rc, out = captured(retry, d)
        if rc == 3:
            print(out)
            return 0
        if rc != 0:
            raise HandoffError("cannot retry: " + out)
        print("Finish retried for %s: %s" % (change, out))
        return 0
    before = kvfile.load(d + "/loop.yaml").value("finish.session")
    rc, out = captured(open_finish, d)
    if rc != 0:
        raise HandoffError(out[len("cannot finish: "):] if out.startswith("cannot finish: ") else out)
    print(("Finish session already open for %s: %s" if out == before else "Finish session opened for %s: %s") % (change, out))
    return 0
