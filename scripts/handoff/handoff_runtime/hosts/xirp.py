"""The Xirp host."""
from __future__ import annotations

from typing import Dict, List

from .. import proc
from ..jsonvalues import alt_empty, json_values
from ..kvfile import KV
from ..model import RoleTemplate, check_line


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
