"""handoff-set: change the role or the round limit of a stage of a running loop.

A role change runs the handoff-doctor checks for that role and the one-Pi-role-per-worktree check, and changes nothing
unless all pass; roles.yaml is never changed. A round limit change (--max-round) continues a loop stopped at the limit
when the new one allows another round.
"""
from __future__ import annotations

import contextlib
import glob
import io
import os
import re
import sys
import tempfile
from typing import List, Optional, Tuple

from agent_runtime import git

from .. import HandoffError, change_from_arg, checks, cp, harness, kvfile, launch, os_error_text, route, worktree
from ..hosts import HOSTS
from ..hosts.delivery import Status
from ..model import Loop, Record, Role, RoleTemplate, legacy_delivery_check
from ..workflows import MAX_ROUND, max_round_ok
from ..notify import log, notify
from ..prompts import apply_override
from . import finish
from . import route as route_cmd
from .start import FIRST_REPORT

HELP = """Change the role or the round limit of a stage of a running loop.
Usage: handoff-set <branch> <implement|review|finish> [<override>] [--worktree new] [--replace]
       handoff-set <branch> <implement|review> --max-round <n>
  <branch>         feature/<change-id>, or the change id alone; no other branch prefix
  <override>: %s
  --worktree new   run a review or finish role in a worktree of its own instead of the implementer's
  --replace        replace a role whose session is open: delete that session first, then hand the
                   new role the record waiting for it, if any (make sure the old role has stopped)
  --max-round <n>  set the stage's round limit (1 to %d); a loop stopped at the limit continues
                   when the new limit allows another round
A role change runs the handoff-doctor checks for that role and the one-Pi-role-per-worktree check,
and changes nothing unless all pass. roles.yaml is never changed.
""" % (harness.OVERRIDE_FORMAT, MAX_ROUND)
USAGE = ("usage: handoff-set <branch> <implement|review|finish> [<override>] [--worktree new] [--replace]\n"
         "       handoff-set <branch> <implement|review> --max-round <n>")
SNAPSHOT_KEYS = ("harness", "provider", "model", "effort", "billing")
RERUN = "fix that, then run the same handoff-set command again (with --replace)"


class Change:
    """One role change: the new settings and the record the template being replaced answered to so far."""

    def __init__(self, role: Role, override: str, new_worktree: bool, until: str):
        self.role, self.override, self.new_worktree, self.until = role, override, new_worktree, until
        self.tsec = role.template_section

    def apply(self, path: str) -> None:
        """Keep the current template for the records so far (<tsec>_until_<NN>), then apply the new settings."""
        kv, snap = kvfile.load(path), "%s_until_%s" % (self.tsec, self.until)
        if self.until and not all(kv.get(snap + "." + k) is not None for k in SNAPSHOT_KEYS):
            for k in SNAPSHOT_KEYS:
                v = kv.value(self.tsec + "." + k)
                kvfile.write_key(path, snap + "." + k, '"%s"' % v if v else "")
        if self.override:
            apply_override(path, self.tsec, self.override)
        if self.new_worktree:
            kvfile.write_key(path, self.tsec + ".worktree", "new")


def _clear(path: str, key: str, keys: List[str]) -> None:
    """Empty each of the role's keys the file has."""
    kv = kvfile.load(path)
    for k in keys:
        if kv.get(key + "." + k) is not None:
            kvfile.write_key(path, key + "." + k, "")


def _replace_from(src: str, dst: str, tmp: str, edit, copy_tool: Optional[str] = None) -> None:
    """Write dst whole: a copy of src at tmp, edited, then renamed over dst; tmp is removed when anything fails. A
    failed copy is reported as copy_tool reported it, when given."""
    try:
        try:
            cp(src, tmp)
        except OSError as e:
            if copy_tool:
                print(os_error_text(copy_tool, e), file=sys.stderr)
            raise
        edit(tmp)
        os.replace(tmp, dst)
    except OSError:
        with contextlib.suppress(OSError):
            os.remove(tmp)
        raise


def _drop_file(loop_path: str, key: str) -> Optional[str]:
    """The old role's .pi/settings.json to delete with its session: only when the loop wrote it and nobody changed it."""
    f = kvfile.load(loop_path).value(key + ".pi_settings")
    suffix = "/.pi/settings.json"
    if f and harness.owned_files(loop_path, f[:-len(suffix)] if f.endswith(suffix) else f) == f:
        return f
    return None


def _role_change_files(loop_path: str, scratch: str, role: Role, old: str, rec: Optional[str], rstate: str) -> Optional[str]:
    """Before anything changes: the old role's file to delete once its session is closed (None when none). Raises
    HandoffError when the new role cannot use the worktree it would open in."""
    drop = _drop_file(loop_path, role.loop_key) if old else None
    t = RoleTemplate.from_kv(kvfile.load(scratch), role.template_section)
    h = harness.HARNESSES.get(t.harness)
    if h is not None:
        kv = kvfile.load(loop_path)
        impl = kv.value("implementer.worktree")
        rhead = kvfile.load(rec).value("head") if rec else ""
        p = worktree.placement(Loop.from_kv(kv), role, t.worktree, rstate, rhead, lambda: git.head(impl))
        why = h.role_worktree_error(t, p.path, p.commit, impl, drop)
        if why:
            raise HandoffError(why)
    return drop


def _close_old(loop_dir: str, role: Role, old: str) -> Optional[str]:
    """Delete the old session (design D2); why not when the host could not do it or confirm it gone."""
    t = RoleTemplate.from_kv(kvfile.load(loop_dir + "/loop.yaml"), role.template_section)
    host = HOSTS.get(t.host)
    if host is None:
        return "unknown host: " + t.host
    return host.close_role(loop_dir, role.loop_key, old, t.harness)


def _lines(path: str) -> Optional[List[str]]:
    try:
        with open(path, encoding="utf-8", errors="surrogateescape") as f:
            text = f.read()
    except OSError:
        return None
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()
    return lines


def _has_line(path: str, line: str) -> bool:
    return line in (_lines(path) or [])


def _unmark(path: str, base: str) -> bool:
    """Drop the record from a route marker file; False when the file could not be rewritten."""
    lines = _lines(path)
    if lines is None:
        return not os.path.isfile(path)
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8", errors="surrogateescape") as f:
            f.write("".join(l + "\n" for l in lines if l != base))
        os.replace(tmp, path)
    except OSError:
        with contextlib.suppress(OSError):
            os.remove(tmp)
        return False
    return True


def _received_by(log_path: str, base: str, old: str) -> bool:
    """The routing log shows that very session received the record: opened with it (recorded or not) or messaged it."""
    try:
        pattern = re.compile(" %s action=reviewer:(opened|opened-unrecorded|messaged):%s( |$)" % (base, old))
    except re.error:
        return False
    return any(pattern.search(l) for l in _lines(log_path) or [])


def _route(here: str) -> str:
    if os.path.isfile(here + "/handoff-route"):
        return here + "/handoff-route"
    return os.environ.get("HOME", "") + "/.config/wk-workflow/handoff/handoff-route"


@contextlib.contextmanager
def _in_worktree(wt: str):
    """The working directory and the CLAUDE_PROJECT_DIR and PWD the CLIs the route runs get, as for a route run in wt."""
    saved_cwd, saved = os.getcwd(), {k: os.environ.get(k) for k in ("CLAUDE_PROJECT_DIR", "PWD")}
    os.chdir(wt)
    os.environ.update(CLAUDE_PROJECT_DIR=wt, PWD=wt)
    try:
        yield
    finally:
        os.chdir(saved_cwd)
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def _hand_review(loop_dir: str, rec: str, base: str) -> int:
    """Hand the new reviewer the round that waited for the old one (design D3), through the route."""
    loop_path, rdir = loop_dir + "/loop.yaml", os.path.dirname(rec)
    wt = os.path.normpath(os.path.join(rdir, "..", ".."))
    route = _route(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    manual = "remove the line %s from %s/.routed, then run in %s: bash %s --foreground" % (base, rdir, wt, route)
    if not _unmark(rdir + "/.routed", base):
        raise HandoffError("the review role was replaced, but %s is still marked as processed; %s" % (base, manual))
    if not _unmark(rdir + "/.notified", base):
        raise HandoffError("the review role was replaced, but %s/.notified could not be updated; fix that, then run in %s: "
                           "bash %s --foreground" % (rdir, wt, route))
    n0 = len(_lines(rdir + "/routing.log") or [])
    # The route runs as `handoff-route --foreground` would in the record's worktree, its output dropped.
    if os.path.isdir(wt):
        with _in_worktree(wt):
            finish.captured(route_cmd.run, wt, True, "")
    found = [l for l in (_lines(rdir + "/routing.log") or [])[n0:] if " %s action=" % base in l]
    m = re.match(r".* action=([^ ]*)", found[-1]) if found else None
    action = m.group(1) if m else ""
    # Whether the round may have reached a reviewer is read from every trace this run left, so that a lost write never
    # turns a delivered round into a pending one: a recorded session whose first prompt is not pending (opened with the
    # round on Xirp, or sent it on herdr), a logged reviewer action other than a failed open, or, with no result
    # logged, the route marking the record processed again. Such a record stays processed and is not sent again.
    kv = kvfile.load(loop_path)
    sess = kv.value("reviewer.session")
    reached = ((bool(sess) and kv.value("reviewer.pending_prompt") != "true")
               or (action.startswith("reviewer:") and not action.startswith("reviewer:open-failed"))
               or (not action and _has_line(rdir + "/.routed", base)))
    if reached:
        if not sess:
            sess = action.rsplit(":", 1)[-1]
            if not (action.startswith("reviewer:") and sess):
                sess = "unknown"
        if not _has_line(rdir + "/.routed", base):
            try:
                with open(rdir + "/.routed", "a", encoding="utf-8") as f:
                    f.write(base + "\n")
            except OSError:
                raise HandoffError("the new reviewer session %s may have received %s, but %s/.routed could not be updated: "
                                   "add the line %s there so that it is not sent again" % (sess, base, rdir, base))
        if action.startswith("reviewer:opened:") and sess == action.rsplit(":", 1)[-1]:
            print("Handed %s to the new reviewer (%s)" % (base, action))
            return 0
        raise HandoffError("the review role was replaced and a new reviewer (session %s) may have received %s, but the "
                           "hand-off is not confirmed (%s); it is not sent again. Find or check that session as the attention "
                           "notice says, and record it as reviewer.session in %s if it is missing"
                           % (sess, base, action or "no result logged", loop_path))
    # Nothing was sent: the record stays unprocessed so that a retry hands it over.
    if not _unmark(rdir + "/.routed", base):
        raise HandoffError("the review role was replaced, but %s did not reach the new reviewer (%s) and is still marked as "
                           "processed; %s" % (base, action or "no route result", manual))
    raise HandoffError("the review role was replaced, but %s did not reach the new reviewer (%s); see %s/routing.log, then "
                       "retry in %s with: bash %s --foreground" % (base, action or "no route result", rdir, wt, route))


def _run_finish(change: str) -> Tuple[int, str]:
    """handoff-finish's exit code and everything it printed, without trailing newlines."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        try:
            rc = finish.main([change])
        except HandoffError as e:
            print("handoff-finish: %s" % e, file=sys.stderr)
            rc = 1
    return rc, buf.getvalue().rstrip("\n")


def _hand_finish(loop_dir: str, change: str, rec: str, base: str) -> int:
    for d in glob.glob(glob.escape(loop_dir) + "/.finish-retry-*"):
        with contextlib.suppress(OSError):
            os.rmdir(d)
    rc, out = _run_finish(change)
    if rc == 0:
        log(loop_dir, "%s action=finish:opened:%s trigger=handoff-set" % (base, out.rsplit(" ", 1)[-1]))
        print(out)
        return 0
    log(loop_dir, "%s action=finish:open-failed trigger=handoff-set" % base)
    r, last = kvfile.load(rec), out.rsplit("\n", 1)[-1]
    notify({"change": change, "round": r.value("round"), "commit": r.value("head")[:7], "agent": "", "session_id": "",
            "cwd": loop_dir}, "attention", "", "原因排除後執行：handoff-finish %s" % change, "已更換收尾角色，但無法開啟新的收尾 Session：%s" % last)
    raise HandoffError("the finish role was replaced, but no finish session opened (%s); retry with: handoff-finish %s"
                       % (last, change))


def main(args: List[str]) -> int:
    positional, replace, new_worktree, max_round = [], False, False, None
    i = 0
    while i < len(args):
        a = args[i]
        if a in ("-h", "--help"):
            sys.stdout.write(HELP)
            return 0
        if a == "--replace":
            replace = True
        elif a == "--worktree":
            v = args[i + 1] if i + 1 < len(args) else ""
            if v != "new":
                raise HandoffError("only --worktree new is supported (a role cannot move back to the implementer's "
                                   "worktree), got '%s'" % v)
            new_worktree = True
            i += 1
        elif a == "--max-round":
            max_round = args[i + 1] if i + 1 < len(args) else ""
            i += 1
        elif a.startswith("-"):
            raise HandoffError("unknown option: " + a)
        else:
            positional.append(a)
        i += 1
    if len(positional) not in (2, 3):
        raise HandoffError(USAGE)
    change, name, override = change_from_arg(positional[0]), positional[1], positional[2] if len(positional) == 3 else ""
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", change):
        raise HandoffError("change must be a kebab-case id")
    if name not in ("implement", "review", "finish"):
        raise HandoffError("stage must be implement, review or finish, got '%s'" % name)
    role = Role(name)
    if max_round is not None:
        if override or new_worktree or replace:
            raise HandoffError("change the role and the round limit separately: run handoff-set once for each")
        if role is Role.FINISH:
            raise HandoffError("the finish stage has no round limit")
        if not max_round_ok(max_round):
            raise HandoffError("--max-round must be an integer from 1 to %d, got '%s'" % (MAX_ROUND, max_round))
    elif role is Role.IMPLEMENT and new_worktree:
        raise HandoffError("the implement stage keeps the loop's worktree; --worktree new is for review and finish")
    elif not override and not new_worktree:
        raise HandoffError(USAGE)
    if override and harness.parse_override(override) is None:
        raise HandoffError("override must be %s, got '%s'" % (harness.OVERRIDE_FORMAT, override))
    d = worktree.find_loop_dir(change)
    if d is None:
        raise HandoffError("no loop for '%s' in this repository's worktrees" % change)
    kv = kvfile.load(d + "/loop.yaml")
    # A design loop takes only the implement stage's round limit (move-design-review-to-workflow D7).
    if kv.value("phase") == "design" and (max_round is None or role is not Role.IMPLEMENT):
        if max_round is not None:
            raise HandoffError("the review stage of a design loop has no round limit; change the author's limit "
                               "with: handoff-set %s implement --max-round <n>" % change)
        raise HandoffError("'%s' has a design loop, whose roles cannot be changed; to change the reviewer, run "
                           "handoff-cleanup %s --abandon --yes and start the design loop again" % (change, change))
    # A task loop's reviewer works in the loop's checkout, which holds the task (add-handoff-task-loop D6).
    if kv.value("phase") == "task" and new_worktree:
        raise HandoffError("'%s' is a task loop, whose reviewer works in the loop's checkout; --worktree new is not "
                           "supported" % change)
    if role is Role.FINISH and kv.value("workflow") and "finish" not in Loop.from_kv(kv).stages:
        raise HandoffError("the workflow of '%s' has no finish stage" % change)
    if max_round is not None:
        return _set_max_round(d, change, name, max_round)
    try:
        fd, scratch = tempfile.mkstemp()
    except OSError:
        raise HandoffError("cannot create a temporary file; nothing was changed")
    os.close(fd)
    try:
        return _change(d, change, role, override, new_worktree, replace, scratch)
    finally:
        os.remove(scratch)


def _change(d: str, change: str, role: Role, override: str, new_worktree: bool, replace: bool, scratch: str) -> int:
    loop_path, key = d + "/loop.yaml", role.loop_key
    kv = kvfile.load(loop_path)
    if role is Role.FINISH:
        legacy_delivery_check(kv)
    rec = worktree.newest_in_loop(d)
    rstate, until = "", ""
    if rec is not None:
        r = kvfile.load(rec)
        rstate = "%s/%s/%s" % (r.value("role"), r.value("status"), r.value("verdict"))
        # Records written so far answer to the template being replaced (harness.record_section).
        until = "%02d" % (int(os.path.basename(rec)[:2]) + 1)
    if role is Role.FINISH and rstate.startswith("finish/blocked/"):
        why = finish.unarchived(change, kv.value("finish.worktree") or kv.value("implementer.worktree"))
        if why:
            raise HandoffError(why)
    old = kv.value(key + ".session")
    # A new implementer whose pane stopped at a dialog is not open yet: rerunning the command without --replace sends it
    # the first prompt in that same pane (codex-handoff-set-impl-r01/F-03). With --replace the pane is closed like any
    # open session, so a new model never reuses the program started for the old one (codex-handoff-set-impl-r03/F-06).
    if role is Role.IMPLEMENT and kv.value(key + ".pending_prompt") == "true" and not replace:
        # The pane already runs the program it was started with, so a rerun must ask for those same settings.
        o, sec = harness.parse_override(override), role.template_section
        if o is None or any(getattr(o, k) != kv.value(sec + "." + k) for k in SNAPSHOT_KEYS):
            raise HandoffError("the implement pane %s waits at a dialog and runs %s / %s / %s; rerun with those settings "
                               "to send it the first prompt, or add --replace to close it and open the new role"
                               % (old, kv.value(sec + ".harness"), kv.value(sec + ".model"), kv.value(sec + ".effort")))
        old = ""
    if old and not replace:
        raise HandoffError("the %s session is already open (%s); add --replace to delete it and use the new role in its place"
                           % (role.value, old))
    ch = Change(role, override, new_worktree, until)
    try:
        cp(loop_path, scratch)
        ch.apply(scratch)
    except OSError:
        raise HandoffError("cannot prepare the new settings from %s; nothing was changed" % loop_path)
    if not checks.preflight_or_refuse("handoff-set", scratch, [ch.tsec]):
        return 1
    # What the harnesses require of the worktrees: one Pi role per worktree, and the files the new role finds in its own.
    why = harness.shared_worktree_error(kvfile.load(scratch), "_template")
    if why:
        raise HandoffError(why)
    drop = _role_change_files(loop_path, scratch, role, old, rec, rstate)

    # Delete the old session before writing: an old reviewer must not record a review after the change (design D2).
    if old:
        why = _close_old(d, role, old)
        if why:
            raise HandoffError("the old %s session %s was not closed (%s); the role's settings were not changed" % (role.value, old, why))
        if drop:
            with contextlib.suppress(OSError):
                os.remove(drop)
            with contextlib.suppress(OSError):
                os.rmdir(os.path.dirname(drop))

    # Write every other copy first and the implementer's loop.yaml last: until it is written it still names the old
    # session, so running the same command again finishes the job.
    clear: List[str] = []
    if old:
        # The new session is the loop's own, also when the old one was reused (codex-handoff-task-loop-impl-r01/F-02).
        clear = ["session", "native_session", "herdr_tab", "pending_prompt", "pi_settings", "adopted"]
        if role is Role.FINISH:
            clear.append("retried_for")
        # A reviewer moving out of the implementer's worktree gets <root>-review from the route.
        if role is Role.REVIEW and kv.value(ch.tsec + ".worktree") != "new" and new_worktree:
            clear.append("worktree")
    deleted = "the old %s session %s was deleted, but " % (role.value, old) if old else ""
    dirs = worktree.loop_dirs(d)
    # Each copy is replaced whole (written to a temporary file, then renamed), so a failure leaves it as it was.
    for x in dirs[1:]:
        try:
            _replace_from(x + "/loop.yaml", x + "/loop.yaml", "%s/loop.yaml.new.%d" % (x, os.getpid()),
                          lambda t: (ch.apply(t), _clear(t, key, clear)), "cp")
        except OSError:
            raise HandoffError("%s%s/loop.yaml could not be written; %s" % (deleted, x, RERUN))
    try:
        _clear(scratch, key, clear)
        _replace_from(scratch, loop_path, "%s.new.%d" % (loop_path, os.getpid()), lambda t: None)
    except OSError:
        raise HandoffError("%s%s could not be written; %s" % (deleted, loop_path, RERUN))
    kv = kvfile.load(loop_path)
    wmode = kv.get(ch.tsec + ".worktree")
    print("%s role for %s: %s / %s / %s (worktree %s)" % (role.value, change, kv.value(ch.tsec + ".harness"),
                                                       kv.value(ch.tsec + ".model"), kv.value(ch.tsec + ".effort"),
                                                       "shared" if wmode is None else wmode))
    if role is Role.IMPLEMENT:
        if old:
            _forget_old(d, dirs, key, role, old)
        return _hand_implement(d, change, rec)
    if not old:
        return 0
    _forget_old(d, dirs, key, role, old)

    # Hand the new role the record that waited for the old one (design D3), through the usual paths. A review round
    # waits for the old reviewer when the log shows that very session received it: opened with it (recorded or not)
    # or messaged it.
    if rec is None:
        return 0
    base, rdir = os.path.basename(rec), os.path.dirname(rec)
    if (role is Role.REVIEW and rstate.startswith("implement/done/") and _has_line(rdir + "/.routed", base)
            and _received_by(rdir + "/routing.log", base, old)):
        return _hand_review(d, rec, base)
    if role is Role.FINISH and (rstate.startswith("finish/blocked/") or rstate == "review/done/pass"):
        return _hand_finish(d, change, rec, base)
    return 0


def _forget_old(d: str, dirs: List[str], key: str, role: Role, old: str) -> None:
    # A prompt to the old session that herdr did not confirm no longer holds back the new one.
    for x in dirs:
        with contextlib.suppress(OSError):
            os.remove("%s/%s-unconfirmed.txt" % (x, key))
    log(d, "handoff-set replaced the %s session %s" % (role.value, old))
    print("Deleted the old %s session %s" % (role.value, old))


def _last_action(rec: str) -> str:
    """The routing log's last action for the record, "" when it has none."""
    base, rdir = os.path.basename(rec), os.path.dirname(rec)
    found = [l for l in _lines(rdir + "/routing.log") or [] if " %s action=" % base in l]
    m = re.match(r".* action=([^ ]*)", found[-1]) if found else None
    return m.group(1) if m else ""


def _reroute(rec: str, what: str) -> int:
    """Route the record again from its own directory, as handoff-route --foreground would there, once its marks are
    removed; the route's own outcome rules then apply (design D3)."""
    base, rdir = os.path.basename(rec), os.path.dirname(rec)
    wt = os.path.normpath(os.path.join(rdir, "..", ".."))
    route = _route(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    for mark in (".routed", ".notified"):
        if not _unmark(rdir + "/" + mark, base):
            raise HandoffError("%s, but %s/%s could not be updated; fix that, then run the same command again"
                               % (what, rdir, mark))
    n0 = len(_lines(rdir + "/routing.log") or [])
    if os.path.isdir(wt):
        with _in_worktree(wt):
            finish.captured(route_cmd.run, wt, True, route_cmd.Stop())
    found = [l for l in (_lines(rdir + "/routing.log") or [])[n0:] if " %s action=" % base in l]
    m = re.match(r".* action=([^ ]*)", found[-1]) if found else None
    action = m.group(1) if m else ""
    if action.split(":")[1:2] in (["messaged"], ["opened"]):
        print("Handed %s on (%s)" % (base, action))
        return 0
    retry = "" if _has_line(rdir + "/.routed", base) else ", then retry in %s with: python3 %s --foreground" % (wt, route)
    raise HandoffError("%s, but %s was not handed on (%s); see %s/routing.log%s"
                       % (what, base, action or "no route result", rdir, retry))


def _hand_implement(d: str, change: str, rec: Optional[str]) -> int:
    """The new implementer's first round (design D4): round 1 now when the loop has no record; the next round now when
    a changes-required review was handed to the old one; otherwise when a review hands the work back."""
    if rec is None:
        wt = kvfile.load(d + "/loop.yaml").value("implementer.worktree")
        dv, out = finish.captured(launch.open_role, d, "implement_template", wt, git.head(wt), "1", FIRST_REPORT)
        if dv.status is Status.CONFIRMED and worktree.loop_set(d, "implementer.session", dv.session):
            log(d, "handoff-set opened the implementer %s for round 1" % dv.session)
            print("Opened the new implementer %s for round 1" % dv.session)
            return 0
        if dv.status is Status.FAILED:
            raise HandoffError("the implementer was replaced, but no new implementer opened (%s); fix that, then run "
                               "the same handoff-set command again without --replace" % out.rsplit("\n", 1)[-1])
        raise HandoffError("the new implementer may have received the round 1 prompt, but it is not confirmed or not "
                           "recorded (%s); check its session and record it as implementer.session in %s/loop.yaml"
                           % (dv.session or out.rsplit("\n", 1)[-1], d))
    r = kvfile.load(rec)
    if (r.value("role"), r.value("status"), r.value("verdict")) != ("review", "done", "changes-required"):
        return 0
    action = _last_action(rec)
    if action == "user:round-limit":
        print("The round %s review was stopped at the round limit, so no implementer opened; to continue, raise the "
              "limit with: handoff-set %s implement --max-round <n>" % (r.value("round"), change))
        return 0
    if action.startswith("implementer:"):
        return _repair_now(rec, change)
    return 0


def _repair_now(rec: str, change: str) -> int:
    """Give the new implementer the repair round the old one had (design D4). The record passed the route's checks
    when it was handed to the old implementer, so they are not run again: the old one's uncommitted work or new
    commits stay for the new one (codex-handoff-set-impl-r01/F-01). The record stays processed; the result is logged
    for it, and a failure is retried by running the same handoff-set command again, without --replace."""
    base, rdir = os.path.basename(rec), os.path.dirname(rec)
    wt = os.path.normpath(os.path.join(rdir, "..", ".."))
    r = Record.from_kv(kvfile.load(rec))
    o = route_cmd.to_implementer(rdir, wt, change, r.head, r.round, r.report)
    if o is None:
        raise HandoffError("the implementer was replaced, but its host is not installed, so %s was not handed to it"
                           % base)
    log(rdir, "%s action=%s trigger=handoff-set" % (base, o.action))
    # As the route marks a record it routed: a record whose first send had failed is not sent again
    # (codex-handoff-set-impl-r03/F-05). A failure leaves the marks as they were, for a rerun.
    if o.outcome != "retry" and not _has_line(rdir + "/.routed", base):
        try:
            with open(rdir + "/.routed", "a", encoding="utf-8") as f:
                f.write(base + "\n")
        except OSError:
            raise HandoffError("the new implementer may have received %s (%s), but %s/.routed could not be updated: add "
                               "the line %s there so that it is not sent again" % (base, o.action, rdir, base))
    if o.outcome == "delivered":
        print("Handed %s to the new implementer (%s)" % (base, o.action))
        return 0
    then = (o.next if o.outcome == "stop" else
            "fix that, then run the same handoff-set command again without --replace")
    raise HandoffError("the implementer was replaced, but %s was not handed to it (%s). %s %s"
                       % (base, o.action, o.detail, then))


def _set_max_round(d: str, change: str, stage: str, n: str) -> int:
    """Write the stage's round limit to every loop.yaml copy; then resume the loop's newest record when the routing log
    shows it stopped at a round limit and the limit now in loop.yaml allows another round (design D3)."""
    kv = kvfile.load(d + "/loop.yaml")
    if not kv.value("workflow"):
        raise HandoffError("the loop of '%s' started before workflows; edit max_rounds in %s/loop.yaml instead"
                           % (change, d))
    key = "stage_%s.max_round" % stage
    old = kv.value(key)
    for x in worktree.loop_dirs(d):
        try:
            kvfile.write_key(x + "/loop.yaml", key, n)
        except OSError:
            raise HandoffError("%s/loop.yaml could not be written; fix that, then run the same command again" % x)
    print("%s round limit for %s: %s -> %s" % (stage, change, old or "none", n))
    rec = worktree.newest_in_loop(d)
    if rec is None or _last_action(rec) != "user:round-limit":
        return 0
    base, rdir = os.path.basename(rec), os.path.dirname(rec)
    r = Record.from_kv(kvfile.load(rec))
    dec = route.decide(base, r, Loop.from_kv(kvfile.load(rdir + "/loop.yaml")), route.Facts(rdir, r.head, True, None))
    if dec.action == "user:round-limit":
        print("Round %s has already reached the limit, so nothing was handed on: %s" % (r.round, dec.detail))
        return 0
    return _reroute(rec, "the round limit was raised")
