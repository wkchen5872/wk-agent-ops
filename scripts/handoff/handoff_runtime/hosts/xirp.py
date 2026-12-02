"""The Xirp host. A role is a Xirp session, identified by its ID (<role>.session)."""
from __future__ import annotations

import json
import time
from typing import Dict, List

from .. import git, proc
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
    body = {"projectId": project, "worktreePath": wt, "customName": name, "goal": prompt, "background": True,
            "agent": {"agentName": t.harness, "options": options}}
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


def message(loop_dir: str, role: str, session: str, text: str) -> Delivery:
    ok = proc.run(["xirp", "session", "message", session, text]).returncode == 0
    return Delivery(Status.CONFIRMED if ok else Status.FAILED)


def exists(loop_dir: str, role: str, session: str) -> bool:
    return proc.run(["xirp", "session", "get", session, "--json"]).returncode == 0
