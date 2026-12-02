"""The environment checks of handoff-doctor, which start, role and finish also run before they open a session.

Each check gives lines "<ok|warn|fail> <base|host|harness|role|notify> <message>". The file is roles.yaml (sections
implement, review, finish) or loop.yaml (sections *_template).
"""
from __future__ import annotations

import os
import platform
import shutil
from typing import Dict, List

from . import HandoffError, git, harness, kvfile, proc
from .hosts import HOSTS, herdr
from .model import RoleTemplate, check_line, role_of


def notifier() -> str:
    return os.environ.get("HANDOFF_NOTIFY") or os.environ.get("HOME", "") + "/.config/ai-notify/hooks/telegram-notify.sh"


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
        out += h.check_trigger(roles) + herdr.integration_lines(templates, name)
    return out


def check_notify() -> List[str]:
    n = notifier()
    if os.path.isfile(n):
        return [check_line("ok", "notify", "notifier " + n)]
    return [check_line("warn", "notify", "no notifier at %s; loop notices will not be delivered (see /notify-setup)" % n)]


def preflight(path: str, secs: List[str]) -> int:
    """Print every check for the roles in these sections; 1 when any line is fail, else 0.

    A failed base check stops the rest; a role whose template fails is not checked further."""
    base = check_base(path)
    print("\n".join(base))
    if any(l.startswith("fail ") for l in base):
        return 1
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
    out += check_notify()
    print("\n".join(out))
    return 1 if any(l.startswith("fail ") for l in out) else 0
