"""The herdr-app host (the Herdr desktop app and its herdr-core, hc)."""
from __future__ import annotations

import shutil
import sys
import time
from typing import Any, Dict, List, Optional, Tuple

import json
import os

from agent_runtime import proc

from .. import HandoffError, kvfile
from ..harness import HARNESSES, argv
from ..jsonvalues import alt_empty, items, jq_text, json_values, raw, raw_field
from ..kvfile import KV
from ..model import RoleTemplate, check_line, session_sec, stage_names, template_sec
from ..worktree import load_loop, loop_set, loop_yaml
from . import delivery
from .delivery import Delivery, Failed, Status


def _core_version(answer: str) -> str:
    """jq -r '.version // empty', or "" when jq would fail."""
    values, ok = json_values(answer)
    if not ok or any(v is not None and not isinstance(v, dict) for v in values):
        return ""
    return "\n".join(alt_empty(v.get("version")) for v in values if v is not None and alt_empty(v.get("version"))).rstrip("\n")


def _is_object(answer: str) -> bool:
    """jq -e 'type == "object"'."""
    values, ok = json_values(answer)
    return ok and bool(values) and isinstance(values[-1], dict)


def check(kv: KV, templates: Dict[str, RoleTemplate], roles: str, main: str) -> List[str]:
    """herdr-core, then the Herdr app window."""
    if shutil.which("hc") is None:
        return [check_line("fail", "host", "%s: the hc command (herdr-core) was not found; install the Herdr app" % roles)]
    r = proc.run(["hc", "server", "status", "--json"])
    ver = _core_version(r.stdout) if r.returncode == 0 else ""
    if not ver:
        return [check_line("fail", "host", "%s: herdr-core is not running (open the Herdr app, or run: hc server start)" % roles)]
    r = proc.run(["herdr-app", "status"])
    if r.returncode == 0 and _is_object(r.stdout):
        return [check_line("ok", "host", "%s: Herdr app open, herdr-core %s" % (roles, ver))]
    return [check_line("fail", "host", "%s: the Herdr app is not open; open the Herdr app, then run this again" % roles)]


# A role is a herdr-core terminal (<role>.session) in a tab (<role>.happ_tab) of an app space (<role>.happ_space);
# the spaces the loop opened are herdr_app.spaces. Spaces and tabs close only through the app (herdr-app do);
# terminals are removed through hc. A layout is the app's answer to herdr-app ls.
Layout = Dict[str, Any]


def _field(x: Any, k: str) -> Any:
    return x.get(k) if isinstance(x, dict) else None


def layout() -> Optional[Layout]:
    """The app's layout, or None when the app cannot answer."""
    r = proc.run(["herdr-app", "ls"])
    return json_values(r.stdout)[0][-1] if r.returncode == 0 and _is_object(r.stdout) else None


def _do(*args: str) -> Tuple[str, bool]:
    """herdr-app do <args>: (its answer, True), or (the app's error, else its message when there is no window, False)."""
    r = proc.run(["herdr-app", "do"] + list(args), merge_stderr=True)
    out = r.stdout.rstrip("\n")
    if r.returncode == 0:
        return out, True
    err = "\n".join(l for l in raw_field(out, "error").split("\n") if l)
    return err or out, False


def _last_line(text: str) -> str:
    return text.rsplit("\n", 1)[-1]


def owned(kv: KV) -> List[str]:
    """The tabs and terminals the loop opened."""
    ids: List[str] = []
    for r in map(session_sec, stage_names(kv)):
        if not kv.value(r + ".happ_tab"):
            continue
        ids += [kv.value(r + ".happ_tab"), kv.value(r + ".session")]
        ids += kv.value(r + ".happ_stale_tabs").split() + kv.value(r + ".happ_stale_terms").split()
    return ids


def _tabs(ls: Layout, space: Optional[str] = None) -> List[Any]:
    return [t for s in items(_field(ls, "spaces")) if space is None or _field(s, "id") == space for t in items(_field(s, "tabs"))]


def space_closable(kv: KV, space: str, ls: Optional[Layout]) -> bool:
    """The loop opened the space and, as far as the layout (when given) shows, every tab and terminal in it is the loop's."""
    if (" %s " % space) not in (" %s " % kv.value("herdr_app.spaces")):
        return False
    if ls is None:
        return True
    own = owned(kv)
    ids = [x for t in _tabs(ls, space) for x in [_field(t, "id")] + [_field(m, "terminal") for m in items(_field(t, "terminals"))]]
    return all(x in own for x in ids)


def close_target(kv: KV, role: str, ls: Optional[Layout] = None) -> Optional[str]:
    """"space <id>" when the loop opened the role's space and space_closable; else "tab <id>". None for a role the
    loop did not open (no recorded tab)."""
    tab = kv.value(session_sec(role) + ".happ_tab")
    if not tab:
        return None
    sp = kv.value(session_sec(role) + ".happ_space")
    return ("space " + sp) if sp and space_closable(kv, sp, ls) else ("tab " + tab)


def stale_target(kv: KV, tab: str, ls: Layout) -> Optional[str]:
    """What closes for a role's earlier tab the app still shows: "space <id>" when its whole space can close, else
    "tab <id>"; None when the app no longer shows it."""
    sp = next((alt_empty(_field(s, "id")) for s in items(_field(ls, "spaces"))
               if any(_field(t, "id") == tab for t in items(_field(s, "tabs")))), "")
    if not sp:
        return None
    return ("space " + sp) if space_closable(kv, sp, ls) else ("tab " + tab)


def _close_tab(kv: KV, role: str, tab: str, ls: Layout) -> bool:
    """Close a loop tab the app still shows. Closing a tab ends every terminal in it, so a tab that also holds a
    terminal the loop did not open is refused."""
    if tab not in [_field(t, "id") for t in _tabs(ls)]:
        return True
    own = owned(kv)
    foreign = [m for t in _tabs(ls) if _field(t, "id") == tab for m in (_field(x, "terminal") for x in items(_field(t, "terminals")))
               if m not in own]
    if foreign:
        print("the %s's tab %s also holds terminal(s) %s, which the loop did not open; nothing was closed. Move or close "
              "them yourself, then run this again" % (role, tab, " ".join("" if m is None else jq_text(m) for m in foreign)),
              file=sys.stderr)
        return False
    out, ok = _do("tab.close", "--id", tab, "--confirmed", "true")
    if not ok:
        print("the Herdr app could not close tab %s: %s" % (tab, _last_line(out)), file=sys.stderr)
    return ok


def _close_space(space: str) -> bool:
    out, ok = _do("space.close", "--id", space, "--confirmed", "true")
    if not ok:
        print("the Herdr app could not close space %s: %s" % (space, _last_line(out)), file=sys.stderr)
    return ok


def _rm(term: str) -> bool:
    """Remove a finished terminal from herdr-core; one already gone needs nothing. Closed terminals finish a moment later."""
    kind = ""
    for _ in range(5):
        r = proc.run(["hc", "rm", "--json", term], merge_stderr=True)
        if r.returncode == 0:
            return True
        kind = raw_field(r.stdout, "error", "kind")
        if kind == "not_found":
            return True
        if kind != "live":
            break
        time.sleep(1)
    print("herdr-core did not remove terminal %s: %s" % (term, kind), file=sys.stderr)
    return False


def close(loop_dir: str, role: str, session: str) -> bool:
    """Close close_target unless the app no longer shows it (closed earlier, or by an earlier role of this cleanup),
    then remove the role's finished terminals from herdr-core. False unless both are confirmed, so cleanup keeps
    the worktrees."""
    kv = load_loop(loop_dir)
    if close_target(kv, role) is None:
        return True
    ls = layout()
    if ls is None:
        print("the Herdr app is not open, so the %s's %s was not closed; open the Herdr app and run this again"
              % (role, close_target(kv, role)), file=sys.stderr)
        return False
    kind, ident = close_target(kv, role, ls).split(" ", 1)
    if kind == "tab":
        if not _close_tab(kv, role, ident, ls):
            return False
    elif ident in [_field(s, "id") for s in items(_field(ls, "spaces"))] and not _close_space(ident):
        return False
    # Tabs the role had before it was reopened; the layout is read again, as closing a space removes them.
    for tab in kv.value(session_sec(role) + ".happ_stale_tabs").split():
        ls = layout()
        if ls is None:
            print("the Herdr app stopped answering, so the %s's earlier tab %s was not closed; open the Herdr app and run "
                  "this again" % (role, tab), file=sys.stderr)
            return False
        t = stale_target(kv, tab, ls)
        if t is None:
            continue
        if not (_close_tab(kv, role, tab, ls) if t.startswith("tab") else _close_space(t.split(" ", 1)[1])):
            return False
    return all(_rm(x) for x in kv.value(session_sec(role) + ".session").split() + kv.value(session_sec(role) + ".happ_stale_terms").split())


def _hc(*args: str):
    return proc.run(["hc"] + list(args), merge_stderr=True)


def _last(answer: str) -> Any:
    """The value jq -e decides on (the last one), or None when jq would fail on the answer."""
    values, ok = json_values(answer)
    return values[-1] if ok and values else None


def _runs(answer: str, harness: str) -> bool:
    """The terminal is live and its foreground program is that harness (a Node CLI such as pi shows as node with the
    script next). The status report is not evidence: hc keeps an agent's last status when a nested shell takes over."""
    v = _last(answer)
    if not isinstance(v, dict) or v.get("state") != "live":
        return False
    fg = v.get("foreground")
    if fg is not None and not isinstance(fg, dict):
        return False
    fg = fg or {}
    if alt_empty(fg.get("name")) == harness and isinstance(fg.get("name"), str):
        return True
    args = fg.get("argv")
    args = [] if args is None or args is False else args
    return isinstance(args, list) and any(isinstance(a, str) and a.split("/")[-1] == harness for a in args[0:2])


def _started(answer: str) -> bool:
    """.status.state == "working" or (.turn // 0) > 0: the agent took its task."""
    v = _last(answer)
    if not isinstance(v, dict):
        return False
    st = v.get("status")
    if isinstance(st, dict) and st.get("state") == "working":
        return True
    turn = v.get("turn")
    turn = 0 if turn is None or turn is False else turn
    # jq orders values by type first: anything after numbers (strings, arrays, objects) is greater than 0.
    return turn is not True and (isinstance(turn, (str, list, dict)) or turn > 0)


def _dialog(role: str, term: str, answer: str) -> str:
    """Where the user finds a role that waits on a dialog."""
    w, kind = raw_field(answer, "labels", "where"), raw_field(answer, "status", "kind")
    if " / " in w:
        w = 'space "%s", tab "%s"' % tuple(w.rsplit(" / ", 1))
    return "%s waits on a %sdialog in the Herdr app, %s (terminal %s); answer it there" % (
        role, kind + " " if kind else "", w or "an unknown tab", term)


def _space_for(kv: KV, role: str, wt: str) -> Optional[str]:
    """A space the loop opened for another open role in the same worktree."""
    if not os.path.isdir(wt):
        return None
    want = os.path.realpath(wt)
    for r in map(session_sec, stage_names(kv)):
        w, sp = kv.value(r + ".worktree"), kv.value(r + ".happ_space")
        # A role with no session (replaced and not reopened) does not lend its space, which may be gone.
        if r == session_sec(role) or not (kv.value(r + ".session") and w and sp and os.path.isdir(w) and os.path.realpath(w) == want):
            continue
        if (" %s " % sp) in (" %s " % kv.value("herdr_app.spaces")):
            return sp
    return None


def _append(loop_dir: str, key: str, value: str) -> None:
    """Add value to the space-separated list at key in every loop.yaml."""
    cur = load_loop(loop_dir).value(key)
    if not loop_set(loop_dir, key, (cur + " " if cur else "") + value):
        raise Failed("")


def open(loop_dir: str, role: str, wt: str, name: str, prompt: str, t: RoleTemplate) -> Delivery:
    """Open the role in the app with the prompt as its task, then wait for the agent to start on it. A tab left waiting
    on a dialog by an earlier attempt (<role>.pending_prompt) is only checked again: its task is still with the app."""
    loop = loop_yaml(loop_dir)
    kv = kvfile.load(loop)
    term = kv.value(session_sec(role) + ".session")
    try:
        refused = delivery.guard(loop_dir, role, term)
        if refused:
            raise Failed(refused)
        reopen = True
        if term and kv.value(session_sec(role) + ".pending_prompt") == "true":
            # A new tab only when hc says the waiting one is gone; an unknown answer keeps it and its task.
            r = _hc("get", "--json", term)
            if r.returncode == 0:
                reopen = raw_field(r.stdout, "state") == "finished"
            else:
                kind = raw_field(r.stdout, "error", "kind")
                if kind != "not_found":
                    raise Failed("herdr-core could not say whether terminal %s still waits for the %s's first prompt (%s); "
                                 "nothing was opened" % (term, role, kind or "no answer"))
        if reopen:
            try:
                command = json.dumps(argv(t, name, wt), separators=(",", ":"), ensure_ascii=False)
            except HandoffError as e:
                raise Failed(str(e))
            # A tab and terminal the role had before stay the loop's, so cleanup still closes and removes them.
            if kv.value(session_sec(role) + ".happ_tab"):
                _append(loop_dir, session_sec(role) + ".happ_stale_tabs", kv.value(session_sec(role) + ".happ_tab"))
                if term:
                    _append(loop_dir, session_sec(role) + ".happ_stale_terms", term)
            sp = _space_for(kvfile.load(loop), role, wt)
            if sp:
                out, ok = _do("tab.new", "--space", sp, "--name", name, "--argv", command, "--task", prompt, "--focus", "false")
                if not ok:
                    raise Failed("the Herdr app could not open a tab in space %s: %s" % (sp, _last_line(out)))
            else:
                kv = kvfile.load(loop)
                label = kv.value("change") + ("" if wt == kv.value(session_sec(kv.value("start")) + ".worktree") else " " + role)
                out, ok = _do("space.new", "--name", label, "--folder", wt, "--tab", name, "--argv", command, "--task", prompt,
                              "--focus", "false")
                if not ok:
                    raise Failed("the Herdr app could not open a space for %s: %s (is the Herdr app open?)" % (wt, _last_line(out)))
                if raw_field(out, "space"):
                    _append(loop_dir, "herdr_app.spaces", raw_field(out, "space"))
            term = raw_field(out, "terminal")
            if not term:
                raise Failed("the Herdr app did not say which terminal it opened: " + out)
            if not (loop_set(loop_dir, session_sec(role) + ".happ_space", raw_field(out, "space"))
                    and loop_set(loop_dir, session_sec(role) + ".happ_tab", raw_field(out, "tab"))
                    and loop_set(loop_dir, session_sec(role) + ".session", term) and loop_set(loop_dir, session_sec(role) + ".pending_prompt", "true")):
                raise Failed("")
        # A new terminal starts at turn 0; working, or any finished turn, means the agent took the task.
        waited = 0
        while True:
            r = _hc("get", "--json", term)
            if r.returncode == 0:
                if raw_field(r.stdout, "status", "state") == "blocked":
                    raise Failed(_dialog(role, term, r.stdout))
                if _started(r.stdout):
                    loop_set(loop_dir, session_sec(role) + ".pending_prompt", "")
                    return Delivery(Status.CONFIRMED, term)
            if waited >= delivery.create_wait():
                break
            time.sleep(1)
            waited += 1
    except Failed as e:
        return Delivery(Status.FAILED, reason=str(e))
    loop_set(loop_dir, session_sec(role) + ".pending_prompt", "")
    code = "no turn started within %ds" % delivery.create_wait()
    return Delivery(Status.UNCONFIRMED, term, delivery.keep(loop_dir, role, term, prompt, code))


def exists(loop_dir: str, role: str, term: str) -> bool:
    """The terminal is live and runs the role's harness."""
    r = _hc("get", "--json", term)
    return r.returncode == 0 and _runs(r.stdout, load_loop(loop_dir).value(
        template_sec(role) + ".harness"))


def _answer(term: str) -> str:
    """hc get's answer about the terminal, or "" when hc get failed (its output is then no evidence)."""
    r = _hc("get", "--json", term)
    return r.stdout if r.returncode == 0 else ""


# The statuses a message is sent at: Claude Code and Codex take input while working and queue it to the turn's end.
_SENDABLE = ("idle", "done", "working")


def message(loop_dir: str, role: str, term: str, text: str) -> Delivery:
    """Send only to the role's own agent while it is idle, done or working; never at a dialog (blocked)."""
    refused = delivery.guard(loop_dir, role, term)
    if refused:
        return Delivery(Status.FAILED, reason=refused)
    kv = load_loop(loop_dir)
    answer = _answer(term)
    if not _runs(answer, kv.value(template_sec(role) + ".harness")):
        return Delivery(Status.FAILED, reason="terminal %s no longer runs the %s's agent (Herdr app tab %s); nothing was sent"
                        % (term, role, kv.value(session_sec(role) + ".happ_tab")))
    st = raw_field(answer, "status", "state")
    # An agent that reports no status cannot be checked.
    if st == "blocked":
        return Delivery(Status.FAILED, reason=_dialog(role, term, answer))
    if st not in _SENDABLE:
        return Delivery(Status.FAILED, reason="the %s's agent in terminal %s is %s, not idle, done or working; nothing was sent"
                        % (role, term, st or "not reporting its status"))
    r = _hc("send", "--json", "--", term, text)
    if r.returncode == 0:
        if raw(r.stdout, "started") == "true":
            return Delivery(Status.CONFIRMED)
        code = "started: " + raw(r.stdout, "started")
    else:
        kind = raw_field(r.stdout, "error", "kind")
        if kind == "blocked":
            return Delivery(Status.FAILED, reason=_dialog(role, term, _hc("get", "--json", term).stdout))
        if kind in ("not_found", "finished", "unavailable", "status_mismatch", "invalid_params", "machine_unknown"):
            return Delivery(Status.FAILED, reason="hc send to terminal %s failed: %s; nothing was sent" % (term, kind))
        code = kind or "no answer"
    return Delivery(Status.UNCONFIRMED, reason=delivery.keep(loop_dir, role, term, text, code))


def report(term: str, harness: str, text: str, hs: str = "") -> Delivery:
    """One message to a loop's starter (not a role), on message's rules: its own agent, idle, done or working, never
    at a dialog. Nothing is kept for a retry."""
    answer = _answer(term)
    if not _runs(answer, harness):
        return Delivery(Status.FAILED, reason="runs " + (agent_of(term) or "nothing"))
    st = raw_field(answer, "status", "state")
    if st not in _SENDABLE:
        return Delivery(Status.FAILED, reason=st or "no status")
    r = _hc("send", "--json", "--", term, text)
    if r.returncode == 0 and raw(r.stdout, "started") == "true":
        return Delivery(Status.CONFIRMED)
    return Delivery(Status.FAILED, reason="send " + (raw_field(r.stdout, "error", "kind") or "started: " + raw(r.stdout, "started")))


def close_role(loop_dir: str, role: str, session: str, harness: str) -> Optional[str]:
    """End one role's session for handoff-set: close only the role's own tab (never its space, which another role may
    share) and remove its terminal. A tab the app no longer shows and a terminal herdr-core no longer knows count as
    closed, so running the command again finishes an interrupted close. None once closed, else why not."""
    kv = load_loop(loop_dir)
    tab = kv.value(session_sec(role) + ".happ_tab")
    if not tab:
        return "the loop did not open terminal %s, so it is not closed" % session
    ls = layout()
    if ls is None:
        return "the Herdr app is not open"
    # A terminal herdr-core no longer knows, a finished one or a plain shell passes; an unknown answer stops.
    r = _hc("get", "--json", session)
    v = _last(r.stdout)
    if r.returncode != 0:
        kind = raw_field(r.stdout, "error", "kind")
        if kind != "not_found":
            return "herdr-core could not say what terminal %s runs (%s)" % (session, kind or "no answer")
    elif _field(v, "state") not in ("live", "finished"):
        return "herdr-core could not say what terminal %s runs (no terminal state in its answer)" % session
    elif _field(v, "state") == "live" and not isinstance(_field(_field(v, "foreground"), "name"), str):
        return "herdr-core could not say what terminal %s runs (no readable foreground program)" % session
    else:
        have = next((h for h in HARNESSES if _runs(r.stdout, h)), None)
        if have and have != harness:
            return "terminal %s now runs %s, not the %s's %s" % (session, have, role, harness)
    if not _close_tab(kv, role, tab, ls):
        return "tab %s was not closed" % tab
    if not _rm(session):
        return ("tab %s was closed, but terminal %s is still in herdr-core; run the same command again to remove it"
                % (tab, session))
    return None


def _report(term: str) -> Optional[Dict[str, Any]]:
    """hc get's answer about the terminal, or None when hc cannot say."""
    r = _hc("get", "--json", term)
    v = _last(r.stdout) if r.returncode == 0 else None
    return v if isinstance(v, dict) else None


def agent_of(term: str, hs: str = "") -> Optional[str]:
    """The agent the live terminal runs: a harness name when its foreground program is one (as _runs reads it), else
    the foreground program's own name; None when hc cannot say or reports no foreground program."""
    v = _report(term)
    if v is None or v.get("state") != "live" or not isinstance(v.get("foreground"), dict):
        return None
    answer = json.dumps(v)
    found = next((h for h in HARNESSES if _runs(answer, h)), None)
    name = v["foreground"].get("name")
    return found or (name if isinstance(name, str) and name else None)


def cwd_of(term: str, hs: str = "") -> Optional[str]:
    """The terminal's working directory as hc get reports it (cwd), or None."""
    v = _report(term)
    c = v.get("cwd") if v is not None else None
    return c if isinstance(c, str) and c else None
