"""Reaching a role through its host: opening its session from the template stored in loop.yaml, messaging it, and
asking whether it still exists. What a host has to tell the user goes to stderr."""
from __future__ import annotations

import sys

from agent_runtime import git

from . import HandoffError
from .harness import HARNESSES, Harness
from .hosts import HOSTS
from .hosts.delivery import Delivery, Status
from .model import Role, RoleTemplate, loop_key_of, role_of
from .prompts import message as stage_message, render
from .worktree import load_loop, loop_set


def _told(d: Delivery) -> Delivery:
    if d.reason:
        print(d.reason, file=sys.stderr)
    return d


def _template(loop_dir: str, role: str) -> RoleTemplate:
    return RoleTemplate.from_kv(load_loop(loop_dir), Role.of_key(role).template_section)


def stage_text(loop_dir: str, sec: str, head: str, round: str, report: str, record: str) -> str:
    """The message of the stage whose template section is sec, for one round (design D1): the prompt loop.yaml
    records, filled, then the record line."""
    kv = load_loop(loop_dir)
    t = RoleTemplate.from_kv(kv, sec)
    return stage_message(t.prompt, role_of(sec), kv.value("change"), head, round, report, record, t.harness, t.model)


def open_role(loop_dir: str, sec: str, wt: str, head: str, round: str, report: str, record: str = "") -> Delivery:
    """Open the role of template section sec in wt with the stage's message for the round; the delivery's session is
    its session."""
    kv = load_loop(loop_dir)
    role, t, main = loop_key_of(sec), RoleTemplate.from_kv(kv, sec), git.main_worktree(wt) or ""
    h = HARNESSES.get(t.harness) or Harness()
    # What the harness needs, in the same order as handoff-start; a file it creates in the worktree is the role's.
    try:
        h.ready(t, role_of(sec), main)
        why = h.worktree_error(t, wt, main)
        if why:
            raise HandoffError("%s: %s; not opened" % (role_of(sec), why))
        owned = h.prepare_worktree(t, wt)
    except HandoffError as e:
        return _told(Delivery(Status.FAILED, reason=str(e)))
    if owned:
        loop_set(loop_dir, role + ".pi_settings", owned)
    name = render(t.name, kv.value("change"), head, round, report)
    return open_host(loop_dir, role, wt, name, stage_text(loop_dir, sec, head, round, report, record), t)


def open_host(loop_dir: str, role: str, wt: str, name: str, prompt: str, t: RoleTemplate) -> Delivery:
    """Open the role (its loop.yaml key) on the template's host, with this name and first prompt."""
    host = HOSTS.get(t.host)
    if host is None:
        return _told(Delivery(Status.FAILED, reason="unknown host: " + t.host))
    return _told(host.open(loop_dir, role, wt, name, prompt, t))


def message(loop_dir: str, role: str, session: str, text: str) -> Delivery:
    host = HOSTS.get(_template(loop_dir, role).host)
    return _told(host.message(loop_dir, role, session, text)) if host else Delivery(Status.FAILED)


def exists(loop_dir: str, role: str, session: str) -> bool:
    host = HOSTS.get(_template(loop_dir, role).host)
    return host is not None and host.exists(loop_dir, role, session)
