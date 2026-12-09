"""handoff-set: change the role or the round limit of a stage of a running loop.

A role change runs the handoff-doctor checks for that role and the one-Pi-role-per-worktree check, and changes nothing
unless all pass; roles.yaml is never changed. A round limit change (--max-round) continues a loop stopped at the limit
when the new one allows another round.
"""
from __future__ import annotations

import contextlib
import os
import re
import sys
import tempfile
from typing import List, Optional

from agent_runtime import git

from .. import HandoffError, change_from_arg, checks, cp, harness, is_id, kvfile, launch, os_error_text, route, worktree
from ..hosts import HOSTS
from ..hosts.delivery import Status
from ..model import Loop, Record, RoleTemplate, session_sec, template_sec
from ..workflows import MAX_ROUND, max_round_ok
from ..notify import log, notify
from ..prompts import apply_override
from . import route as route_cmd
from .start import FIRST_REPORT

HELP = """Change the role or the round limit of a stage of a running loop.
Usage: handoff-set <branch> <stage> [<override>] [--worktree new] [--replace]
       handoff-set <branch> <stage> --max-round <n>
  <branch>         feature/<change-id>, or the change id alone; no other branch prefix
  <stage>          any stage of the loop's workflow
  <override>: %s
  --worktree new   run a stage other than the start stage in a worktree of its own instead of the start worktree
  --replace        replace a role whose session is open: delete that session first, then hand the
                   new role the record waiting for it, if any (make sure the old role has stopped)
  --max-round <n>  set the stage's round limit (1 to %d); a loop stopped at the limit continues
                   when the new limit allows another round
A role change runs the handoff-doctor checks for that role and the one-Pi-role-per-worktree check,
and changes nothing unless all pass. roles.yaml is never changed.
""" % (harness.OVERRIDE_FORMAT, MAX_ROUND)
USAGE = ("usage: handoff-set <branch> <stage> [<override>] [--worktree new] [--replace]\n"
         "       handoff-set <branch> <stage> --max-round <n>")
SNAPSHOT_KEYS = ("harness", "provider", "model", "effort", "billing")
RERUN = "fix that, then run the same handoff-set command again (with --replace)"


class Change:
    """One role change: the new settings and the record the template being replaced answered to so far."""

    def __init__(self, stage: str, override: str, new_worktree: bool, until: str):
        self.stage, self.override, self.new_worktree, self.until = stage, override, new_worktree, until
        self.tsec = template_sec(stage)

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


def _waiting(d: str, rec: Optional[str], stage: str) -> Optional[route.Decision]:
    """The route's decision for the newest record (its checks taken as passed), or None without a record."""
    if rec is None:
        return None
    rdir = os.path.dirname(rec)
    r = Record.from_kv(kvfile.load(rec))
    return route.decide(os.path.basename(rec), r, Loop.from_kv(worktree.load_loop(rdir)),
                        route.Facts(rdir, r.head, True, None, worktree.stage_counts(d)))


def _role_change_files(d: str, loop_path: str, scratch: str, stage: str, old: str, rec: Optional[str]) -> Optional[str]:
    """Before anything changes: the old role's file to delete once its session is closed (None when none). Raises
    HandoffError when the new role cannot use the worktree it would open in: the start worktree as it is, or a
    worktree of its own at the commit the waiting record hands it (as it is when already there), else at a commit not
    known yet."""
    drop = _drop_file(loop_path, session_sec(stage)) if old else None
    skv = kvfile.load(scratch)
    t = RoleTemplate.from_kv(skv, template_sec(stage))
    h = harness.HARNESSES.get(t.harness)
    if h is not None:
        loop = Loop.from_kv(skv)
        path = worktree.stage_worktree(loop, stage)
        commit: Optional[str] = None
        if path != loop.start_worktree:
            dec = _waiting(d, rec, stage)
            head = Record.from_kv(kvfile.load(rec)).head if rec else ""
            if dec is not None and dec.step is route.Step.HAND_OVER and dec.target == stage:
                commit = None if os.path.isdir(path) and git.head(path) == head else head
            else:
                commit = ""
        h_why = h.role_worktree_error(t, path, commit, loop.start_worktree, drop)
        if h_why:
            raise HandoffError(h_why)
    return drop


def _close_old(loop_dir: str, stage: str, old: str) -> Optional[str]:
    """Delete the old session (design D2); why not when the host could not do it or confirm it gone."""
    t = RoleTemplate.from_kv(worktree.load_loop(loop_dir), template_sec(stage))
    host = HOSTS.get(t.host)
    if host is None:
        return "unknown host: " + t.host
    return host.close_role(loop_dir, stage, old, t.harness)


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
                raise HandoffError("only --worktree new is supported (a stage cannot move back to the start worktree), "
                                   "got '%s'" % v)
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
    change, stage, override = change_from_arg(positional[0]), positional[1], positional[2] if len(positional) == 3 else ""
    if not is_id(change):
        raise HandoffError("change must be a kebab-case id")
    if max_round is not None:
        if override or new_worktree or replace:
            raise HandoffError("change the role and the round limit separately: run handoff-set once for each")
        if not max_round_ok(max_round):
            raise HandoffError("--max-round must be an integer from 1 to %d, got '%s'" % (MAX_ROUND, max_round))
    elif not override and not new_worktree:
        raise HandoffError(USAGE)
    if override and harness.parse_override(override) is None:
        raise HandoffError("override must be %s, got '%s'" % (harness.OVERRIDE_FORMAT, override))
    d = worktree.find_loop_dir(change)
    if d is None:
        raise HandoffError("no loop for '%s' in this repository's worktrees" % change)
    kv = worktree.load_loop(d)
    loop = Loop.from_kv(kv)
    if not loop.start:
        raise HandoffError("the loop of '%s' was started by an earlier runtime (its loop.yaml has no start); clean it up "
                           "with handoff-cleanup %s --abandon and start it again" % (change, change))
    if stage not in loop.stages:
        raise HandoffError("'%s' is not a stage of the loop of '%s' (its stages: %s)" % (stage, change, ", ".join(loop.stages)))
    if max_round is not None:
        return _set_max_round(d, change, stage, max_round)
    # A design loop takes only round limits (move-design-review-to-workflow D7).
    if kv.value("phase") == "design":
        raise HandoffError("'%s' has a design loop, whose roles cannot be changed; to change a role, run "
                           "handoff-cleanup %s --abandon --yes and start the design loop again" % (change, change))
    # Every stage of a task loop works in the loop's checkout, which holds the task (add-handoff-task-loop D6).
    if kv.value("phase") == "task" and new_worktree:
        raise HandoffError("'%s' is a task loop, every stage of which works in the loop's checkout; --worktree new is "
                           "not supported" % change)
    if stage == loop.start and new_worktree:
        raise HandoffError("the start stage %s keeps the loop's start worktree; --worktree new is for the other stages"
                           % stage)
    try:
        fd, scratch = tempfile.mkstemp()
    except OSError:
        raise HandoffError("cannot create a temporary file; nothing was changed")
    os.close(fd)
    try:
        return _change(d, change, loop, stage, override, new_worktree, replace, scratch)
    finally:
        os.remove(scratch)


def _change(d: str, change: str, loop: Loop, stage: str, override: str, new_worktree: bool, replace: bool,
            scratch: str) -> int:
    loop_path, key = worktree.loop_yaml(d), session_sec(stage)
    kv = kvfile.load(loop_path)
    rec = worktree.newest_in_loop(d)
    until = ""
    if rec is not None:
        # Records written so far answer to the template being replaced (harness.record_section).
        until = "%02d" % (int(os.path.basename(rec)[:2]) + 1)
    old = kv.value(key + ".session")
    # A new role whose pane stopped at a dialog is not open yet: rerunning the command without --replace sends it the
    # first prompt in that same pane (codex-handoff-set-impl-r01/F-03). With --replace the pane is closed like any open
    # session, so a new model never reuses the program started for the old one (codex-handoff-set-impl-r03/F-06).
    pending = kv.value(key + ".pending_prompt") == "true" and not replace
    if pending:
        # The pane already runs the program it was started with, so a rerun must ask for those same settings.
        o, sec = harness.parse_override(override), template_sec(stage)
        if o is None or any(getattr(o, k) != kv.value(sec + "." + k) for k in SNAPSHOT_KEYS):
            raise HandoffError("the %s pane %s waits at a dialog and runs %s / %s / %s; rerun with those settings to send "
                               "it the first prompt, or add --replace to close it and open the new role"
                               % (stage, old, kv.value(sec + ".harness"), kv.value(sec + ".model"), kv.value(sec + ".effort")))
        old = ""
    if old and not replace:
        raise HandoffError("the %s session is already open (%s); add --replace to delete it and use the new role in its place"
                           % (stage, old))
    ch = Change(stage, override, new_worktree, until)
    try:
        cp(loop_path, scratch)
        ch.apply(scratch)
    except OSError:
        raise HandoffError("cannot prepare the new settings from %s; nothing was changed" % loop_path)
    if not checks.preflight_or_refuse("handoff-set", scratch, [ch.tsec]):
        return 1
    # What the harnesses require of the worktrees: one Pi role per worktree, and the files the new role finds in its own.
    skv = kvfile.load(scratch)
    why = harness.shared_worktree_error(skv, harness.loop_secs(skv))
    if why:
        raise HandoffError(why)
    drop = _role_change_files(d, loop_path, scratch, stage, old, rec)

    # Delete the old session before writing: an old role must not record a round after the change (design D2).
    if old:
        why = _close_old(d, stage, old)
        if why:
            raise HandoffError("the old %s session %s was not closed (%s); the role's settings were not changed" % (stage, old, why))
        if drop:
            with contextlib.suppress(OSError):
                os.remove(drop)
            with contextlib.suppress(OSError):
                os.rmdir(os.path.dirname(drop))

    # Write every other copy first and the start worktree's loop.yaml last: until it is written it still names the old
    # session, so running the same command again finishes the job.
    clear: List[str] = []
    if old:
        clear = ["session", "native_session", "herdr_tab", "happ_tab", "pending_prompt", "pi_settings", "adopted"]
    deleted = "the old %s session %s was deleted, but " % (stage, old) if old else ""
    dirs = worktree.loop_dirs(d)
    # Each copy is replaced whole (written to a temporary file, then renamed), so a failure leaves it as it was.
    for x in dirs[1:]:
        try:
            _replace_from(worktree.loop_yaml(x), worktree.loop_yaml(x), "%s/loop.yaml.new.%d" % (x, os.getpid()),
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
    print("%s role for %s: %s / %s / %s (worktree %s)" % (stage, change, kv.value(ch.tsec + ".harness"),
                                                       kv.value(ch.tsec + ".model"), kv.value(ch.tsec + ".effort"),
                                                       "shared" if wmode is None or not wmode else wmode))
    if old:
        _forget_old(d, dirs, stage, old)
    if old or pending or (rec is None and stage == loop.start):
        return _hand_waiting(d, change, stage, rec)
    return 0


def _forget_old(d: str, dirs: List[str], stage: str, old: str) -> None:
    # A prompt to the old session that herdr did not confirm no longer holds back the new one.
    for x in dirs:
        with contextlib.suppress(OSError):
            os.remove("%s/%s-unconfirmed.txt" % (x, stage))
    log(d, "handoff-set replaced the %s session %s" % (stage, old))
    print("Deleted the old %s session %s" % (stage, old))


def _hand_waiting(d: str, change: str, stage: str, rec: Optional[str]) -> int:
    """Give the new role the work that waited for the stage (design D11), through the single hand-over: round 1 when the
    loop has no record and the stage is its start; else the newest record when the route already handed it to this
    stage (it is processed, or its failed delivery was notified), or when it is the stage's own blocked record. A record
    stopped at a round limit is not handed over; anything else reaches the new role when its turn comes."""
    if rec is None:
        wt = worktree.load_loop(d).value(session_sec(stage) + ".worktree")
        dv, out = route_cmd.captured(launch.open_role, d, stage, wt, git.head(wt), "1", FIRST_REPORT)
        if dv.status is Status.CONFIRMED and worktree.loop_set(d, session_sec(stage) + ".session", dv.session):
            log(d, "handoff-set opened the %s role %s for round 1" % (stage, dv.session))
            print("Opened the new %s role %s for round 1" % (stage, dv.session))
            return 0
        if dv.status is Status.FAILED:
            raise HandoffError("the %s role was replaced, but no new role opened (%s); fix that, then run the same "
                               "handoff-set command again without --replace" % (stage, out.rsplit("\n", 1)[-1]))
        raise HandoffError("the new %s role may have received the round 1 prompt, but it is not confirmed or not recorded "
                           "(%s); check its session and record it as %s.session in %s/loop.yaml"
                           % (stage, dv.session or out.rsplit("\n", 1)[-1], session_sec(stage), d))
    base, rdir = os.path.basename(rec), os.path.dirname(rec)
    r = Record.from_kv(kvfile.load(rec))
    dec = _waiting(d, rec, stage)
    if dec.action == "user:round-limit" and dec.target == stage:
        print("%s was stopped at the round limit of %s, so no role opened; to continue, raise the limit with: "
              "handoff-set %s %s --max-round <n>" % (base, stage, change, stage))
        return 0
    # The route already handed it to the old role, or tried to: it is processed or its failed delivery was notified,
    # and its last action is not a stop for the user (only "user:" is read from the log, never a stage name).
    handled = ((_has_line(rdir + "/.routed", base) or _has_line(rdir + "/.notified", base))
               and not _last_action(rec).startswith("user:"))
    own_blocked = (r.role, r.status) == (stage, "blocked")
    if not (own_blocked or (dec.step is route.Step.HAND_OVER and dec.target == stage and handled)):
        return 0
    # The record passed the route's checks when it was handed to the old role, so they are not run again: the old
    # role's uncommitted work or new commits stay for the new one (codex-handoff-set-impl-r01/F-01).
    wt = os.path.normpath(os.path.join(rdir, "..", ".."))
    o = route_cmd.hand_over(rdir, wt, stage, r, rec, check_head=False)
    if o is None:
        raise HandoffError("the %s role was replaced, but its host is not installed, so %s was not handed to it"
                           % (stage, base))
    log(rdir, "%s action=%s trigger=handoff-set" % (base, o.action))
    # As the route marks a record it routed: a record whose first send had failed is not sent again
    # (codex-handoff-set-impl-r03/F-05). A failed or stopped hand-over leaves it unprocessed, so the route retries it
    # once the cause is cleared; one that may have arrived (unconfirmed, unrecorded) stays processed.
    if o.outcome == "retry" or o.action.startswith("user:"):
        if not _unmark(rdir + "/.routed", base):
            raise HandoffError("%s was not handed to the new %s role, and %s/.routed could not be updated: remove the line "
                               "%s there, then retry with handoff-route --foreground" % (base, stage, rdir, base))
    elif not _has_line(rdir + "/.routed", base):
        try:
            with open(rdir + "/.routed", "a", encoding="utf-8") as f:
                f.write(base + "\n")
        except OSError:
            raise HandoffError("the new %s role may have received %s (%s), but %s/.routed could not be updated: add the "
                               "line %s there so that it is not sent again" % (stage, base, o.action, rdir, base))
    if o.outcome == "delivered":
        print("Handed %s to the new %s role (%s)" % (base, stage, o.action))
        return 0
    # One attention notice for the record, as the route gives one (a retry's is not repeated).
    if not (o.outcome == "retry" and _has_line(rdir + "/.notified", base)):
        if o.outcome == "retry":
            with contextlib.suppress(OSError), open(rdir + "/.notified", "a", encoding="utf-8") as f:
                f.write(base + "\n")
        notify({"change": change, "round": r.round, "commit": r.head[:7], "agent": "", "session_id": "", "cwd": wt,
                "stage": r.role, "target": stage}, "attention", o.next, o.detail)
    if o.action.startswith("user:"):
        then = "%s The record stays unprocessed: once that is done, retry with handoff-route --foreground." % o.next
    elif o.outcome == "stop":
        then = o.next
    else:
        then = ("fix that, then run the same handoff-set command again without --replace, or retry with handoff-route "
                "--foreground")
    raise HandoffError("the %s role was replaced, but %s was not handed to it (%s). %s %s"
                       % (stage, base, o.action, o.detail, then))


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
            route_cmd.captured(route_cmd.run, wt, True, route_cmd.Stop())
    found = [l for l in (_lines(rdir + "/routing.log") or [])[n0:] if " %s action=" % base in l]
    m = re.match(r".* action=([^ ]*)", found[-1]) if found else None
    action = m.group(1) if m else ""
    if action.split(":")[1:2] in (["messaged"], ["opened"]):
        print("Handed %s on (%s)" % (base, action))
        return 0
    retry = "" if _has_line(rdir + "/.routed", base) else ", then retry in %s with: python3 %s --foreground" % (wt, route)
    raise HandoffError("%s, but %s was not handed on (%s); see %s/routing.log%s"
                       % (what, base, action or "no route result", rdir, retry))


def _set_max_round(d: str, change: str, stage: str, n: str) -> int:
    """Write the stage's round limit to every loop.yaml copy; then resume the loop's newest record when the routing log
    shows it stopped at a round limit and the limit now in loop.yaml allows another round (design D3)."""
    kv = worktree.load_loop(d)
    key = "stage_%s.max_round" % stage
    old = kv.value(key)
    for x in worktree.loop_dirs(d):
        try:
            kvfile.write_key(worktree.loop_yaml(x), key, n)
        except OSError:
            raise HandoffError("%s/loop.yaml could not be written; fix that, then run the same command again" % x)
    print("%s round limit for %s: %s -> %s" % (stage, change, old or "none", n))
    rec = worktree.newest_in_loop(d)
    if rec is None or _last_action(rec) != "user:round-limit":
        return 0
    base, rdir = os.path.basename(rec), os.path.dirname(rec)
    r = Record.from_kv(kvfile.load(rec))
    dec = route.decide(base, r, Loop.from_kv(worktree.load_loop(rdir)),
                       route.Facts(rdir, r.head, True, None, worktree.stage_counts(d)))
    if dec.action == "user:round-limit":
        print("The %s stage has already reached the limit, so nothing was handed on: %s" % (dec.target, dec.detail))
        return 0
    return _reroute(rec, "the round limit was raised")
