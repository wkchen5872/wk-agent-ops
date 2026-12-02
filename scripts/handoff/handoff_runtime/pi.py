"""What only Pi roles need. A Pi role declares provider and billing; every check fails closed."""
from __future__ import annotations

import glob
import os
import re
import shutil
from typing import TYPE_CHECKING, Optional, Tuple

from . import HandoffError, git, kvfile, proc
from .jsonvalues import alt_empty, jq_text, json_values
from .model import loop_key_of

if TYPE_CHECKING:
    from .model import RoleTemplate

EFFORTS = ("off", "minimal", "low", "medium", "high", "xhigh", "max")


def extension() -> str:
    """The Pi trigger the installer puts in Pi's extensions."""
    return os.environ.get("HOME", "") + "/.pi/agent/extensions/wk-handoff.ts"


def auth_fields(answer: str) -> Optional[Tuple[str, str]]:
    """(status, authType) from a credential check answer that is exactly one JSON object, else None."""
    values, ok = json_values(answer)
    if not ok or len(values) != 1 or not isinstance(values[0], dict):
        return None
    status, auth = (alt_empty(values[0].get(k)) for k in ("status", "authType"))
    # bash split "<status> <authType>" at its first space.
    fields = (status + " " + auth).rstrip("\n")
    status, _, auth = fields.partition(" ")
    return status, auth


def billing_of(auth: str) -> str:
    """The billing a credential type stands for, or ""."""
    return {"oauth": "subscription", "api_key": "api"}.get(auth, "")


def verify(role: str, provider: str, model: str, effort: str, billing: str, warn: bool = False) -> str:
    """The model must be listed under exactly this provider, support thinking unless effort is off, and the
    provider's credential must be ready with the declared billing. Raises HandoffError with the reason; returns
    the Anthropic extra usage warning (without its ⚠️ prefix) when warn is set and it applies, else "".
    Never reports credential values."""
    if shutil.which("pi") is None:
        raise HandoffError("%s: the pi command was not found, so %s/%s cannot be verified" % (role, provider, model))
    r = proc.run(["pi", "--list-models", model])
    if r.returncode != 0:
        raise HandoffError("%s: pi --list-models %s failed" % (role, model))
    thinking = None
    for line in r.stdout.rstrip("\n").split("\n")[1:]:
        f = re.split(r"[ \t\n]+", line.strip(" \t\n"))
        if len(f) >= 2 and f[0] == provider and f[1] == model:
            thinking = f[4] if len(f) > 4 else ""
            break
    if thinking is None:
        raise HandoffError("%s: model '%s' is not listed under provider '%s' (pi --list-models %s)" % (role, model, provider, model))
    if effort != "off" and thinking != "yes":
        raise HandoffError("%s: %s/%s does not support thinking, but effort is '%s'" % (role, provider, model, effort))
    r = proc.run(["pi", "auth", "check", "--provider", provider, "--json"])
    if r.returncode != 0:
        raise HandoffError("%s: the credential check for %s failed (pi auth check --provider %s --json)" % (role, provider, provider))
    fields = auth_fields(r.stdout)
    if fields is None:
        raise HandoffError("%s: the credential check for %s returned an unreadable answer" % (role, provider))
    status, auth = fields
    if status != "ready":
        raise HandoffError("%s: the credential for %s is not ready (status: %s)" % (role, provider, status or "unknown"))
    actual = billing_of(auth)
    if actual != billing:
        raise HandoffError("%s: billing is declared '%s', but %s uses a %s credential (billing: %s)"
                           % (role, billing, provider, auth or "unknown", actual or "unknown"))
    if warn and provider == "anthropic" and billing == "subscription":
        return "%s: Anthropic subscription use through Pi may consume paid extra usage" % role
    return ""


def _physical(d: str) -> Optional[str]:
    """cd <d> && pwd -P: the directory with every symlink resolved, or None when it cannot be entered."""
    return os.path.realpath(d) if os.path.isdir(d) and os.access(d, os.X_OK) else None


def repo_trusted(d: str) -> bool:
    """The nearest saved Pi trust decision for d or a parent is trust."""
    cur = _physical(d)
    path = os.environ.get("HOME", "") + "/.pi/agent/trust.json"
    if cur is None or not os.path.isfile(path):
        return False
    try:
        with open(path, encoding="utf-8", errors="surrogateescape") as f:
            values, _ = json_values(f.read())
    except OSError:
        values = []
    while True:
        found = []
        for v in values:
            if not isinstance(v, dict):
                break
            if cur in v:
                found.append(jq_text(v[cur]))
        if found:
            return "\n".join(found) == "true"
        if cur == "/":
            return False
        cur = os.path.dirname(cur)


def trusts_worktree(d: str) -> bool:
    """The rule the Pi trigger applies (design decision 8): d is in a linked worktree that an untracked
    .agent-handoff/<change>/loop.yaml there lists as a role worktree, of a repository whose main worktree the
    user trusts in Pi."""
    top = git.toplevel(d)
    top = _physical(top) if top else None
    main = git.main_worktree(top) if top else None
    main = _physical(main) if main else None
    if top is None or main is None or top == main:
        return False
    listed = False
    for loop in glob.glob(glob.escape(top) + "/.agent-handoff/*/loop.yaml"):
        if not os.path.isfile(loop) or git.tracked(top, loop[len(top) + 1:]):
            continue
        kv = kvfile.load(loop)
        for k in ("implementer.worktree", "reviewer.worktree", "finish.worktree"):
            wt = kv.get(k)
            if wt and os.path.isdir(wt) and _physical(wt) == top:
                listed = True
    return listed and repo_trusted(main)


def check_template(t: RoleTemplate, sec: str) -> None:
    """Pi's template rules (the pi branch of ho_harness_template_check)."""
    if t.billing not in ("subscription", "api"):
        raise HandoffError("%s template billing must be subscription or api, got '%s'" % (sec, t.billing))
    # A substring test on the space-joined list, as bash checked it (so "low medium" passes).
    if " %s " % t.effort not in " %s " % " ".join(EFFORTS):
        raise HandoffError("%s template effort must be one of %s for Pi, got '%s'" % (sec, ", ".join(EFFORTS), t.effort))
    if "/" in t.model:
        raise HandoffError("%s template model must be the model ID without a provider/ prefix, got '%s'" % (sec, t.model))


def settings(provider: str, model: str, effort: str) -> dict:
    """What .pi/settings.json holds for a Pi role."""
    return {"defaultProvider": provider, "defaultModel": model, "defaultThinkingLevel": effort}


def settings_owned(loop: kvfile.KV, sec: str, worktree: str) -> Optional[str]:
    """worktree's .pi/settings.json when loop.yaml records it as written for the role of template section sec and it
    still holds what the loop wrote; a file that existed before the loop is never recorded."""
    f = worktree + "/.pi/settings.json"
    if loop.value(sec + ".harness") != "pi" or loop.value(loop_key_of(sec) + ".pi_settings") != f:
        return None
    if not os.path.isfile(f) or git.tracked(worktree, ".pi/settings.json"):
        return None
    try:
        with open(f, encoding="utf-8", errors="surrogateescape") as fh:
            values, ok = json_values(fh.read())
    except OSError:
        return None
    want = settings(loop.value(sec + ".provider"), loop.value(sec + ".model"), loop.value(sec + ".effort"))
    return f if ok and values == [want] else None
