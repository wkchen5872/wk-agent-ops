"""The herdr host (the herdr terminal UI)."""
from __future__ import annotations

import os
import shutil
import sys
from typing import Dict, List, Optional

from .. import kvfile, proc
from ..jsonvalues import json_values, raw_field
from ..kvfile import KV
from ..model import RoleTemplate, check_line, loop_key_of, role_of


def session_choice(kv: KV) -> str:
    """The herdr session a loop started now would use: inside a herdr pane its session, else herdr_session, else default."""
    s = os.environ.get("HERDR_SESSION", "") if os.environ.get("HERDR_ENV") == "1" else ""
    return s or kv.value("herdr_session") or "default"


def session_of(kv: KV, sec: str) -> str:
    """The herdr session loop.yaml records for the section's role, or session_choice."""
    return kv.value(loop_key_of(sec) + ".herdr_session") or session_choice(kv)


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


def integration_lines(templates: Dict[str, RoleTemplate], harness: str) -> List[str]:
    """herdr reports a herdr role's native session ID only through its integration for that harness's tool."""
    rs = ", ".join(role_of(s) for s, t in templates.items() if t.harness == harness and t.host == "herdr")
    if not rs or shutil.which("herdr") is None:
        return []
    status = proc.run(["herdr", "integration", "status"]).stdout.split("\n")
    if any(l.startswith(harness + ": ") and "not installed" not in l for l in status):
        return [check_line("ok", "harness", "%s: herdr %s integration installed" % (rs, harness))]
    return [check_line("warn", "harness", "%s: herdr's %s integration is not installed (herdr integration install %s); herdr cannot report the native session ID" % (rs, harness, harness))]


def _call(session: str, *args: str):
    """herdr --session <session> <args>: its JSON answer (stdout on success, stderr on error) and exit code."""
    return proc.run(["herdr", "--session", session] + list(args), merge_stderr=True)


def close_target(loop_dir: str, role: str) -> Optional[str]:
    """What cleanup closes for a herdr role: "workspace <id>" when this loop opened the workspace, otherwise only
    "tab <id>"; None when the loop opened no tab for the role."""
    kv = kvfile.load(loop_dir + "/loop.yaml")
    tab = kv.value(role + ".herdr_tab")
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
    r = _call(kvfile.load(loop_dir + "/loop.yaml").value(role + ".herdr_session") or "default", kind, "close", ident)
    if r.returncode == 0:
        return True
    code = raw_field(r.stdout, "error", "code")
    if code == kind + "_not_found":
        return True
    print("herdr could not close %s: %s" % (t, code or "no answer"), file=sys.stderr)
    return False
