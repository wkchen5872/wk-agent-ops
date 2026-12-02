"""The herdr-app host (the Herdr desktop app and its herdr-core, hc)."""
from __future__ import annotations

import shutil
from typing import Dict, List

from .. import proc
from ..jsonvalues import alt_empty, json_values
from ..kvfile import KV
from ..model import RoleTemplate, check_line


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
