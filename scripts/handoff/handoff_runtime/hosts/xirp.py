"""The Xirp host. A role is a Xirp session, identified by its ID (<role>.session)."""
from __future__ import annotations

import json
import os
import time
from typing import Dict, List, Optional

from agent_runtime import git, proc

from ..harness import HARNESSES
from ..jsonvalues import alt_empty, items, json_values
from ..kvfile import KV
from ..model import RoleTemplate, check_line
from .delivery import Delivery, Failed, Status, create_wait


def project_id(path: str) -> str:
    """The ID of the Xirp project at path, or "" (jq: [.[] | select(.path == $p)][0].id // empty)."""
    out = []
    for v in json_values(proc.run(["xirp", "project", "list", "--json"]).stdout)[0]:
        items = v if isinstance(v, list) else list(v.values()) if isinstance(v, dict) else None
        if items is None or any(x is not None and not isinstance(x, dict) for x in items):
            break
        match = [x for x in items if x is not None and x.get("path") == path]
        if match and alt_empty(match[0].get("id")):
            out.append(alt_empty(match[0].get("id")))
    return "\n".join(out)


def check(kv: KV, templates: Dict[str, RoleTemplate], roles: str, main: str) -> List[str]:
    project = project_id(main)
    if project:
        return [check_line("ok", "host", "%s: xirp project %s for %s" % (roles, project, main))]
    return [check_line("fail", "host", "%s: no Xirp project is registered for %s (xirp project add %s)" % (roles, main, main))]


def close(loop_dir: str, role: str, session: str) -> bool:
    """Delete the role's session."""
    return proc.run(["xirp", "session", "delete", session, "--yes"]).returncode == 0


def listed(session: str) -> int:
    """0 when Xirp lists the session, 1 when it answers with a readable list without it, 2 when it cannot answer or the
    answer is not exactly one list of sessions with string IDs (then absence is not proven)."""
    r = proc.run(["xirp", "session", "list", "--json"])
    if r.returncode != 0:
        return 2
    # Read whole, so trailing or truncated output fails instead of yielding an answer first.
    values, ok = json_values(r.stdout)
    if not ok or len(values) != 1:
        return 2
    xs = values[0]
    if isinstance(xs, dict):
        xs = xs.get("sessions")
    if not isinstance(xs, list) or not all(isinstance(x, dict) and isinstance(x.get("id"), str) for x in xs):
        return 2
    return 0 if any(x["id"] == session for x in xs) else 1


def close_role(loop_dir: str, role: str, session: str, harness: str) -> Optional[str]:
    """End one role's session for handoff-set: None once Xirp deleted it or no longer lists it, else why not."""
    if close(loop_dir, role, session):
        return None
    found = listed(session)
    if found == 1:
        return None
    if found == 0:
        return "Xirp did not delete session %s and still lists it" % session
    return "Xirp did not delete session %s and could not say whether it still exists" % session


def _ids_named(name: str) -> List[str]:
    """The IDs of the sessions named exactly name."""
    out: List[str] = []
    for v in json_values(proc.run(["xirp", "session", "list", "--search", name, "--json"]).stdout)[0]:
        xs = v if isinstance(v, list) else v.get("sessions") if isinstance(v, dict) else 0
        xs = [] if xs is None or xs is False else xs
        if not isinstance(xs, (list, dict)):
            break
        for x in items(xs):
            if x is not None and not isinstance(x, dict):
                return out
            n = x.get("name") if x is not None else None
            if ("" if n is None or n is False else n) == name:
                i = x.get("id") if x is not None else None
                out.append(i if isinstance(i, str) else json.dumps(i))
    return out


def _create(project: str, wt: str, t: RoleTemplate, name: str, prompt: str) -> str:
    """Ask Xirp for a background session in wt that runs the template's agent with the prompt as its goal; its ID."""
    h = HARNESSES.get(t.harness)
    if h is None:
        raise Failed("unsupported harness: " + t.harness)
    before = _ids_named(name)
    options = {"model": t.model, h.xirp_effort_key: t.effort}
    options.update({k: v for k, v in (("profile", t.profile), ("provider", t.provider)) if v})
    # session:create takes the directory as a placement; it refuses the earlier worktreePath as an unknown parameter.
    body = {"projectId": project, "placement": {"kind": "directory", "path": wt}, "customName": name, "goal": prompt,
            "background": True, "agent": {"agentName": t.harness, "options": options}}
    if proc.run(["xirp", "api", "send", "session:create", "--json", json.dumps(body, indent=2, ensure_ascii=False)]).returncode:
        raise Failed("xirp session:create failed")
    waited = 0
    while True:
        new = next((x for x in _ids_named(name) if x not in (before or [""])), "")
        if new:
            return new
        if waited >= create_wait():
            raise Failed("session '%s' did not appear" % name)
        time.sleep(1)
        waited += 1


def open(loop_dir: str, role: str, wt: str, name: str, prompt: str, t: RoleTemplate) -> Delivery:
    """Open the role's session in wt with the prompt as its goal; Xirp takes the goal with the session."""
    main = git.main_worktree(wt) or ""
    project = project_id(main)
    try:
        if not project:
            raise Failed("no Xirp project registered for " + main)
        return Delivery(Status.CONFIRMED, _create(project, wt, t, name, prompt))
    except Failed as e:
        return Delivery(Status.FAILED, reason=str(e))


def _send(session: str, text: str) -> int:
    """Type text into a session, then Enter as a send of its own; the exit status of the first step that failed.
    Codex reads an Enter that arrives with the text as part of a paste and leaves the message unsent, so Enter
    follows after HANDOFF_ENTER_WAIT seconds (default 1)."""
    code = proc.run(["xirp", "session", "message", session, text, "--no-enter"]).returncode
    if code:
        return code
    try:
        time.sleep(float(os.environ.get("HANDOFF_ENTER_WAIT") or 1))
    except ValueError:
        pass
    return proc.run(["xirp", "session", "message", session, "\r", "--no-enter"]).returncode


def message(loop_dir: str, role: str, session: str, text: str) -> Delivery:
    return Delivery(Status.CONFIRMED if _send(session, text) == 0 else Status.FAILED)


def report(session: str, harness: str, text: str, hs: str = "") -> Delivery:
    """One message to a loop's starter (not a role): only while the session runs harness. Xirp reports no status this
    can check, so a working session gets the attempt too and the exit status stands."""
    agent = agent_of(session)
    if agent != harness:
        return Delivery(Status.FAILED, reason="runs " + (agent or "nothing"))
    code = _send(session, text)
    return Delivery(Status.CONFIRMED) if code == 0 else Delivery(Status.FAILED, reason="message exit %d" % code)


def exists(loop_dir: str, role: str, session: str) -> bool:
    return proc.run(["xirp", "session", "get", session, "--json"]).returncode == 0


def session_json(session: str) -> str:
    """What Xirp reports about a session as JSON, or "" when there is no session ID or Xirp cannot say."""
    if not session:
        return ""
    r = proc.run(["xirp", "session", "get", session, "--json"])
    return r.stdout.rstrip("\n") if r.returncode == 0 else ""



def _reported(session: str, key: str) -> Optional[str]:
    """One string field of what Xirp reports about the session, or None."""
    values, ok = json_values(session_json(session))
    v = values[-1] if ok and values and isinstance(values[-1], dict) else {}
    x = v.get(key)
    return x if isinstance(x, str) and x else None


def agent_of(session: str, hs: str = "") -> Optional[str]:
    """The session's current agent (currentAgent), or None when Xirp cannot say."""
    return _reported(session, "currentAgent")


def cwd_of(session: str, hs: str = "") -> Optional[str]:
    """The session's worktree (worktreePath), or None."""
    return _reported(session, "worktreePath")
