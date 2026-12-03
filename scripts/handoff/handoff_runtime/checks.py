"""The environment checks of handoff-doctor, which start, role and finish also run before they open a session.

Each check gives lines "<ok|warn|fail> <base|host|harness|role|notify> <message>". The file is roles.yaml (sections
implement, review, finish) or loop.yaml (sections *_template).
"""
from __future__ import annotations

import os
import platform
import shutil
import sys
from typing import Dict, List, Optional, Tuple

from . import HandoffError, git, harness, kvfile, proc
from .notify import capable, notifier
from .hosts import HOSTS, herdr
from .model import RoleTemplate, check_line, role_of


def check_base(path: str) -> List[str]:
    out = [check_line("ok", "base", t + " found") if shutil.which(t) else check_line("fail", "base", t + " command not found")
           for t in ("git", "jq")]
    out.append(check_line("ok", "base", "python3 " + platform.python_version()))
    main = git.main_worktree()
    out.append(check_line("ok", "base", "main worktree " + main) if main is not None
               else check_line("fail", "base", "not inside a Git repository"))
    if os.path.isfile(path) and os.access(path, os.R_OK):
        out.append(check_line("ok", "base", "templates " + path))
    else:
        out.append(check_line("fail", "base", "role templates not found: %s (run the wk-agent-ops installer, or copy "
                                              "roles.example.yaml there)" % path))
    return out


def _roles_where(templates: Dict[str, RoleTemplate], field: str, value: str) -> str:
    """The roles (comma-separated) whose template field is value."""
    return ", ".join(role_of(s) for s, t in templates.items() if getattr(t, field) == value)


def check_hosts(kv: kvfile.KV, templates: Dict[str, RoleTemplate], main: str) -> List[str]:
    out: List[str] = []
    for name, host in HOSTS.items():
        roles = _roles_where(templates, "host", name)
        if not roles:
            continue
        if shutil.which(name) is None:
            out.append(check_line("fail", "host", "%s: the %s command was not found" % (roles, name)))
        else:
            out += host.check(kv, templates, roles, main)
    return out


def check_harnesses(templates: Dict[str, RoleTemplate]) -> List[str]:
    out: List[str] = []
    for name, h in harness.HARNESSES.items():
        roles = _roles_where(templates, "harness", name)
        if not roles:
            continue
        if shutil.which(name) is None:
            out.append(check_line("fail", "harness", "%s: the %s command was not found" % (roles, name)))
            continue
        ver = proc.run([name, "--version"]).stdout.split("\n", 1)[0]
        out.append(check_line("ok", "harness", "%s: %s %s" % (roles, name, ver or "(version unknown)")))
        out += h.check_trigger(roles) + herdr.integration_lines(templates, h)
    return out


def check_notify() -> List[str]:
    n = notifier()
    if os.path.isfile(n):
        if n.endswith(".py") or capable(n):
            return [check_line("ok", "notify", "notifier " + n)]
        return [check_line("warn", "notify", "notifier %s does not support handoff events; progress notices are skipped "
                                             "(re-run the notify installer, see /notify-setup)" % n)]
    return [check_line("warn", "notify", "no notifier at %s; loop notices will not be delivered (see /notify-setup)" % n)]


def _checks(path: str, secs: List[str]) -> Tuple[List[str], Optional[List[str]]]:
    """The base lines, then the other lines (None when a base check failed, which stops the rest)."""
    base = check_base(path)
    if any(l.startswith("fail ") for l in base):
        return base, None
    kv = kvfile.load(path)
    templates: Dict[str, RoleTemplate] = {}
    tfail: List[str] = []
    for sec in secs:
        try:
            templates[sec] = harness.parse_template(kv, sec)
        except HandoffError as e:
            tfail.append(check_line("fail", "role", "%s: %s" % (role_of(sec), e)))
    main = git.main_worktree() or ""
    out = (check_hosts(kv, templates, main) + check_harnesses(templates) if templates else []) + tfail
    for sec, t in templates.items():
        out += harness.HARNESSES[t.harness].check_role(t, role_of(sec), main)
    return base, out + check_notify()


def preflight(path: str, secs: List[str]) -> int:
    """Print every check for the roles in these sections; 1 when any line is fail, else 0.

    A failed base check stops the rest; a role whose template fails is not checked further."""
    base, rest = _checks(path, secs)
    print("\n".join(base))
    if rest is None:
        return 1
    print("\n".join(rest))
    return 1 if any(l.startswith("fail ") for l in rest) else 0


def preflight_or_refuse(cmd: str, path: str, secs: List[str]) -> bool:
    """The checks start, role and finish run before they change anything: their warn and fail lines go to stderr as
    "<cmd>: <line>"; False when any check failed."""
    base, rest = _checks(path, secs)
    for line in "\n".join(base + (rest or [])).split("\n"):
        if line.startswith(("warn ", "fail ")):
            print("%s: %s" % (cmd, line), file=sys.stderr)
    return rest is not None and not any(l.startswith("fail ") for l in rest)
