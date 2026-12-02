"""The herdr-app host (the Herdr desktop app and its herdr-core, hc)."""
from __future__ import annotations

import shutil
import sys
import time
from typing import Any, Dict, List, Optional, Tuple

from .. import kvfile, proc
from ..jsonvalues import alt_empty, items, jq_text, json_values, raw_field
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
    for r in ("implementer", "reviewer", "finish"):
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
    tab = kv.value(role + ".happ_tab")
    if not tab:
        return None
    sp = kv.value(role + ".happ_space")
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
    kv = kvfile.load(loop_dir + "/loop.yaml")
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
    for tab in kv.value(role + ".happ_stale_tabs").split():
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
    return all(_rm(x) for x in kv.value(role + ".session").split() + kv.value(role + ".happ_stale_terms").split())
