"""The herdr host (the herdr terminal UI). A role is identified by its pane ID (<role>.session) and, once herdr reports
it, the agent's native session ID (<role>.native_session). Every call names the role's herdr session explicitly."""
from __future__ import annotations

import hashlib
import os
import random
import shutil
import sys
import time
from typing import Dict, List, Optional, Tuple

from agent_runtime import git, proc

from .. import HandoffError
from ..harness import Harness, argv
from ..jsonvalues import alt_empty, items, json_values, raw, raw_field
from ..kvfile import KV
from ..model import RoleTemplate, check_line, role_of, session_sec, template_sec
from ..worktree import load_loop, loop_set
from . import delivery
from .delivery import Delivery, Failed, Status


def session_choice(kv: KV) -> str:
    """The herdr session a loop started now would use: inside a herdr pane its session, else herdr_session, else default."""
    s = os.environ.get("HERDR_SESSION", "") if os.environ.get("HERDR_ENV") == "1" else ""
    return s or kv.value("herdr_session") or "default"


def session_of(kv: KV, sec: str) -> str:
    """The herdr session loop.yaml records for the section's role, or session_choice."""
    return kv.value(session_sec(role_of(sec)) + ".herdr_session") or session_choice(kv)


def _running(answer: str) -> bool:
    """jq -e '.running == true'."""
    values, ok = json_values(answer)
    if not ok or not values or any(v is not None and not isinstance(v, dict) for v in values):
        return False
    return values[-1] is not None and values[-1].get("running") is True


def check(kv: KV, templates: Dict[str, RoleTemplate], roles: str, main: str) -> List[str]:
    """herdr's version and the server of every herdr session in use."""
    ver = proc.run(["herdr", "--version"]).stdout.split("\n", 1)[0]
    out, seen = [check_line("ok", "host", "herdr: " + (ver or "version unknown"))], set()
    for sec, t in templates.items():
        if t.host != "herdr":
            continue
        hs = session_of(kv, sec)
        if hs in seen:
            continue
        seen.add(hs)
        rs = ", ".join(role_of(s) for s in templates if session_of(kv, s) == hs)
        if _running(proc.run(["herdr", "--session", hs, "status", "server", "--json"]).stdout):
            out.append(check_line("ok", "host", "%s: herdr session '%s' server is running" % (rs, hs)))
        else:
            out.append(check_line("fail", "host", "%s: the herdr server for session '%s' is not running (start it with: herdr --session %s)" % (rs, hs, hs)))
    return out


def integration_lines(templates: Dict[str, RoleTemplate], harness: Harness) -> List[str]:
    """herdr reports a herdr role's native session ID only through its integration for that harness's tool."""
    rs = ", ".join(role_of(s) for s, t in templates.items() if t.harness == harness.name and t.host == "herdr")
    if not rs or shutil.which("herdr") is None:
        return []
    status = proc.run(["herdr", "integration", "status"]).stdout.split("\n")
    integration = harness.herdr_integration
    if any(l.startswith(integration + ": ") and "not installed" not in l for l in status):
        return [check_line("ok", "harness", "%s: herdr %s integration installed" % (rs, integration))]
    return [check_line("warn", "harness", "%s: herdr's %s integration is not installed (herdr integration install %s); herdr cannot report the native session ID" % (rs, integration, integration))]


def _call(session: str, *args: str):
    """herdr --session <session> <args>: its JSON answer (stdout on success, stderr on error) and exit code."""
    return proc.run(["herdr", "--session", session] + list(args), merge_stderr=True)


def close_target(loop_dir: str, role: str) -> Optional[str]:
    """What cleanup closes for a herdr role: "workspace <id>" when this loop opened the workspace, otherwise only
    "tab <id>"; None when the loop opened no tab for the role."""
    kv = load_loop(loop_dir)
    tab = kv.value(session_sec(role) + ".herdr_tab")
    if not tab:
        return None
    ws = tab.split(":", 1)[0]
    return ("workspace " + ws) if (" %s " % ws) in (" %s " % kv.value("herdr.workspaces")) else ("tab " + tab)


def close(loop_dir: str, role: str, session: str) -> bool:
    """Close close_target; closing it ends the agents in it. True only when herdr confirms the close or reports the
    target gone (closed earlier), so cleanup can stop otherwise."""
    t = close_target(loop_dir, role)
    if t is None:
        return True
    kind, ident = t.split(" ", 1)
    r = _call(load_loop(loop_dir).value(session_sec(role) + ".herdr_session") or "default", kind, "close", ident)
    if r.returncode == 0:
        return True
    code = raw_field(r.stdout, "error", "code")
    if code == kind + "_not_found":
        return True
    print("herdr could not close %s: %s" % (t, code or "no answer"), file=sys.stderr)
    return False


def close_role(loop_dir: str, role: str, pane: str, harness: str) -> Optional[str]:
    """End one role's session for handoff-set: close only the role's own tab, the one the loop opened, and only while
    its pane still runs the role's agent (same harness and, when recorded, native session) or no agent. Another
    workspace's roles are left alone. None once closed, or when herdr reports the pane gone; else why not."""
    kv = load_loop(loop_dir)
    hs = _session(kv, role)
    r = _call(hs, "pane", "get", pane)
    if r.returncode != 0:
        code = _code(r.stdout)
        if code == "pane_not_found":
            return None
        return "herdr could not say where pane %s is (%s); nothing was closed" % (pane, code or "no answer")
    tab = kv.value(session_sec(role) + ".herdr_tab")
    if not tab or raw_field(r.stdout, "result", "pane", "tab_id") != tab:
        return ("pane %s is not in a tab the loop opened for the %s (recorded tab: %s); nothing was closed. Stop or close "
                "it yourself, then run this again" % (pane, role, tab or "none"))
    r = _call(hs, "agent", "get", pane)
    if r.returncode == 0:
        have = raw_field(r.stdout, "result", "agent", "agent")
        if have != harness:
            return "pane %s now runs %s, not the %s's %s; nothing was closed" % (pane, have or "an unknown agent", role, harness)
        want, have = kv.value(session_sec(role) + ".native_session"), raw_field(r.stdout, "result", "agent", "agent_session", "value")
        if want and have != want:
            return "pane %s runs native session %s, not the %s's %s; nothing was closed" % (pane, have or "unknown", role, want)
    elif _code(r.stdout) != "agent_not_found":
        return "herdr could not say what pane %s runs (%s); nothing was closed" % (pane, _code(r.stdout))
    r = _call(hs, "tab", "close", tab)
    if r.returncode == 0 or _code(r.stdout) == "tab_not_found":
        return None
    return "herdr could not close tab %s: %s" % (tab, _code(r.stdout) or "no answer")


def _session(kv: KV, role: str) -> str:
    """The herdr session of a role of an open loop."""
    return kv.value(session_sec(role) + ".herdr_session") or "default"


def _code(out: str) -> str:
    return raw_field(out, "error", "code")


def _main_workspace(hs: str, main: str) -> str:
    """The repository's workspace, opened when herdr has none."""
    paths = (main, os.path.realpath(main))
    r = _call(hs, "workspace", "list")
    if r.returncode != 0:
        raise Failed("herdr workspace list failed: " + _code(r.stdout))
    found = ""
    for v in json_values(r.stdout)[0]:
        ws = v.get("result") if isinstance(v, dict) else None
        ws = ws.get("workspaces") if isinstance(ws, dict) else None
        if not isinstance(ws, (list, dict)):
            break
        match = [w for w in items(ws) if isinstance(w, dict) and isinstance(w.get("worktree"), dict)
                 and w["worktree"].get("checkout_path") in paths]
        if match and alt_empty(match[0].get("workspace_id")):
            found = alt_empty(match[0].get("workspace_id"))
    if found:
        return found
    r = _call(hs, "workspace", "create", "--cwd", main, "--label", os.path.basename(main), "--no-focus")
    if r.returncode != 0:
        raise Failed("herdr could not open a workspace for %s: %s" % (main, _code(r.stdout)))
    return raw(r.stdout, "result", "workspace", "workspace_id")


def _place(loop_dir: str, role: str, hs: str, wt: str, name: str) -> str:
    """A pane for the role, in its own tab named name, under the repository workspace. Records the pane, the tab and
    any workspace it opened; returns the pane."""
    main = git.main_worktree(wt) or ""
    mws = _main_workspace(hs, main)
    if os.path.realpath(wt) == os.path.realpath(main):
        r = _call(hs, "tab", "create", "--workspace", mws, "--cwd", wt, "--label", name, "--no-focus")
        if r.returncode != 0:
            raise Failed("herdr could not open a tab in %s: %s" % (mws, _code(r.stdout)))
    else:
        # --label also renames an open workspace, so a role sharing the implementer's worktree keeps its label.
        kv = load_loop(loop_dir)
        label = kv.value("change") + ("" if wt == kv.value(session_sec(kv.value("start")) + ".worktree") else " " + role)
        r = _call(hs, "worktree", "open", "--workspace", mws, "--path", wt, "--label", label, "--no-focus")
        if r.returncode != 0:
            raise Failed("herdr could not open a workspace for %s: %s" % (wt, _code(r.stdout)))
        ws = raw(r.stdout, "result", "workspace", "workspace_id")
        if raw(r.stdout, "result", "already_open") == "false":
            # A workspace this loop opened: its root pane holds the first role, and cleanup closes it.
            cur = load_loop(loop_dir).value("herdr.workspaces")
            if not loop_set(loop_dir, "herdr.workspaces", (cur + " " if cur else "") + ws):
                raise Failed("")
            _call(hs, "tab", "rename", raw(r.stdout, "result", "tab", "tab_id"), name)
        else:
            r = _call(hs, "tab", "create", "--workspace", ws, "--cwd", wt, "--label", name, "--no-focus")
            if r.returncode != 0:
                raise Failed("herdr could not open a tab in %s: %s" % (ws, _code(r.stdout)))
    tab, pane = raw(r.stdout, "result", "tab", "tab_id"), raw(r.stdout, "result", "root_pane", "pane_id")
    if not (loop_set(loop_dir, session_sec(role) + ".herdr_tab", tab) and loop_set(loop_dir, session_sec(role) + ".session", pane)):
        raise Failed("")
    return pane


def _agent_get(hs: str, pane: str, harness: str) -> Optional[str]:
    """herdr's answer about the pane's agent when the pane runs that harness."""
    r = _call(hs, "agent", "get", pane)
    if r.returncode != 0 or raw_field(r.stdout, "result", "agent", "agent") != harness:
        return None
    return r.stdout.rstrip("\n")


def _dialog(loop_dir: str, role: str, pane: str) -> str:
    """Where the user finds a role that waits on a dialog. Asks herdr where the pane is now, so a reused pane the loop
    did not open is named correctly too."""
    kv = load_loop(loop_dir)
    hs = _session(kv, role)
    tab = raw_field(_call(hs, "pane", "get", pane).stdout, "result", "pane", "tab_id") or kv.value(session_sec(role) + ".herdr_tab")
    ws = tab.split(":", 1)[0]
    tl = raw_field(_call(hs, "tab", "get", tab).stdout, "result", "tab", "label")
    wl = raw_field(_call(hs, "workspace", "get", ws).stdout, "result", "workspace", "label")
    return "%s waits on a dialog in herdr workspace %s%s, tab %s%s, pane %s; answer it there" % (
        role, ws or "unknown", ' ("%s")' % wl if wl else "", tab or "unknown", ' ("%s")' % tl if tl else "", pane)


def _prompt(hs: str, pane: str, text: str) -> Tuple[int, str]:
    """Submit and wait only until the agent starts working (or stops at a dialog), not for the whole turn. An agent
    that was still starting can swallow the Enter and leave the text in its composer (agent_prompt_stalled): Enter is
    sent once more, never the text. (0, "") when the agent took it; (1, why) when herdr says nothing was sent; (2, why)
    when the result is unknown (a timeout, or still no activity after the extra Enter)."""
    until = ["--until", "working", "--until", "blocked", "--timeout", os.environ.get("HANDOFF_SUBMIT_TIMEOUT_MS") or "15000"]
    r = _call(hs, "agent", "prompt", pane, text, "--wait", *until)
    if r.returncode == 0:
        return 0, ""
    code = _code(r.stdout)
    if code in ("agent_blocked", "agent_not_found", "pane_not_found", "server_not_running"):
        return 1, code
    if r.returncode == 2:  # a command-line error sends nothing
        return 1, "usage error"
    if code == "agent_prompt_stalled":
        if _call(hs, "agent", "send-keys", pane, "enter").returncode == 0 and _call(hs, "agent", "wait", pane, *until).returncode == 0:
            return 0, ""
        code = "agent_prompt_stalled, still idle after one more Enter"
    return 2, code


def _native_wait() -> int:
    try:
        return int(os.environ.get("HANDOFF_NATIVE_WAIT") or 5)
    except ValueError:
        return 0


def open(loop_dir: str, role: str, wt: str, name: str, prompt: str, t: RoleTemplate) -> Delivery:
    """Start the template's agent in the role's pane, then send the prompt. A pane left by an attempt that stopped at a
    dialog (<role>.pending_prompt) is reused: only what is missing is done again."""
    kv = load_loop(loop_dir)
    hs, pane = _session(kv, role), kv.value(session_sec(role) + ".session")
    try:
        refused = delivery.guard(loop_dir, role, pane)
        if refused:
            raise Failed(refused)
        fresh = False
        if not pane or kv.value(session_sec(role) + ".pending_prompt") != "true":
            pane = _place(loop_dir, role, hs, wt, name)
            loop_set(loop_dir, session_sec(role) + ".pending_prompt", "true")
            fresh = True
        if fresh or _agent_get(hs, pane, t.harness) is None:
            # herdr starts the program itself (--kind), so only the arguments after it.
            try:
                args = argv(t, name, wt)[1:]
            except HandoffError as e:
                raise Failed(str(e))
            # herdr agent names must match [a-z][a-z0-9_-]{0,31}; they are labels only, the pane identifies the role.
            aname = (role if role[:1].isalpha() else "s" + role)[:24] + "-" + hashlib.sha1(
                ("%s%d%d" % (pane, os.getpid(), random.randint(0, 32767))).encode()).hexdigest()[:6]
            waited = 0
            while True:
                r = _call(hs, "agent", "start", aname, "--kind", t.harness, "--pane", pane, "--", *args)
                if r.returncode == 0:
                    break
                code = _code(r.stdout)
                if code == "agent_pane_busy" and waited < delivery.create_wait():
                    time.sleep(1)
                    waited += 1
                    continue
                raise Failed(_dialog(loop_dir, role, pane) if code == "agent_not_ready"
                             else "herdr agent start failed in pane %s: %s" % (pane, code or "no answer"))
        rc, code = _prompt(hs, pane, prompt)
        if rc == 1:
            raise Failed(_dialog(loop_dir, role, pane) if code == "agent_blocked"
                         else "herdr agent prompt failed in pane %s: %s" % (pane, code))
    except Failed as e:
        return Delivery(Status.FAILED, reason=str(e))
    loop_set(loop_dir, session_sec(role) + ".pending_prompt", "")
    if rc == 2:
        return Delivery(Status.UNCONFIRMED, pane, delivery.keep(loop_dir, role, pane, prompt, code))
    # The native session ID arrives through herdr's integration hook, a little later.
    for waited in range(_native_wait() + 1):
        native = raw_field(_call(hs, "agent", "get", pane).stdout, "result", "agent", "agent_session", "value")
        if native:
            loop_set(loop_dir, session_sec(role) + ".native_session", native)
            break
        if waited < _native_wait():
            time.sleep(1)
    return Delivery(Status.CONFIRMED, pane)


def exists(loop_dir: str, role: str, pane: str) -> bool:
    """The pane still runs the role's agent: the same harness and, when recorded, the same native session. A native ID
    first seen here is recorded."""
    kv = load_loop(loop_dir)
    answer = _agent_get(_session(kv, role), pane, kv.value(template_sec(role) + ".harness"))
    if answer is None:
        return False
    have, want = raw_field(answer, "result", "agent", "agent_session", "value"), kv.value(session_sec(role) + ".native_session")
    if want:
        return have == want
    if have:
        loop_set(loop_dir, session_sec(role) + ".native_session", have)
    return True


def message(loop_dir: str, role: str, pane: str, text: str) -> Delivery:
    """Submit only to the role's own agent."""
    refused = delivery.guard(loop_dir, role, pane)
    if refused:
        return Delivery(Status.FAILED, reason=refused)
    if not exists(loop_dir, role, pane):
        return Delivery(Status.FAILED, reason="herdr pane %s no longer runs the %s's agent (tab %s); nothing was sent" % (
            pane, role, load_loop(loop_dir).value(session_sec(role) + ".herdr_tab")))
    rc, code = _prompt(_session(load_loop(loop_dir), role), pane, text)
    if rc == 0:
        return Delivery(Status.CONFIRMED)
    if rc == 1:
        return Delivery(Status.FAILED, reason=_dialog(loop_dir, role, pane) if code == "agent_blocked"
                        else "herdr agent prompt failed in pane %s: %s" % (pane, code))
    return Delivery(Status.UNCONFIRMED, reason=delivery.keep(loop_dir, role, pane, text, code))


def report(pane: str, harness: str, text: str, hs: str = "") -> Delivery:
    """One message to a loop's starter (not a role): only while the pane runs harness. herdr refuses a blocked agent
    and takes the text for a working one, so a working starter gets the attempt; no wait, no second Enter."""
    hs = hs or "default"
    agent = agent_of(pane, hs)
    if agent != harness:
        return Delivery(Status.FAILED, reason="runs " + (agent or "nothing"))
    r = _call(hs, "agent", "prompt", pane, text)
    return Delivery(Status.CONFIRMED) if r.returncode == 0 else Delivery(Status.FAILED, reason=_code(r.stdout) or "no answer")


def agent_of(pane: str, hs: str = "") -> Optional[str]:
    """The agent herdr reports for the pane (agent get), or None."""
    r = _call(hs or "default", "agent", "get", pane)
    return (raw_field(r.stdout, "result", "agent", "agent") or None) if r.returncode == 0 else None


def native_of(pane: str, hs: str = "") -> str:
    """The native session ID herdr reports for the pane's agent, or ""."""
    r = _call(hs or "default", "agent", "get", pane)
    return raw_field(r.stdout, "result", "agent", "agent_session", "value") if r.returncode == 0 else ""


def cwd_of(pane: str, hs: str = "") -> Optional[str]:
    """The pane's working directory (pane get: foreground_cwd, else cwd, as herdr 0.9.5's PaneInfo has them), or None."""
    r = _call(hs or "default", "pane", "get", pane)
    if r.returncode != 0:
        return None
    return raw_field(r.stdout, "result", "pane", "foreground_cwd") or raw_field(r.stdout, "result", "pane", "cwd") or None
