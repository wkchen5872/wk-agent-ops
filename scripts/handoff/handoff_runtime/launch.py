"""Reaching a role through its host: opening its session from the template stored in loop.yaml, messaging it, and
asking whether it still exists. What a host has to tell the user goes to stderr."""
from __future__ import annotations

import sys

from agent_runtime import git

from . import HandoffError
from .harness import HARNESSES, Harness
from .hosts import HOSTS
from .hosts.delivery import Delivery, Status
from .model import RoleTemplate, session_sec, template_sec
from .prompts import message as stage_message, render
from .worktree import load_loop, loop_set


def _told(d: Delivery) -> Delivery:
    if d.reason:
        print(d.reason, file=sys.stderr)
    return d


def _template(loop_dir: str, stage: str) -> RoleTemplate:
    return RoleTemplate.from_kv(load_loop(loop_dir), template_sec(stage))


def stage_text(loop_dir: str, stage: str, head: str, round: str, report: str, record: str) -> str:
    """The stage's message for one round (design D1): the prompt loop.yaml records, filled, then the record line, whose
    form follows whether the stage sets failure (design D2)."""
    kv = load_loop(loop_dir)
    t = RoleTemplate.from_kv(kv, template_sec(stage))
    gate = bool(kv.value("stage_%s.failure" % stage))
    return stage_message(t.prompt, stage, gate, kv.value("change"), head, round, report, record, t.harness, t.model)


def open_role(loop_dir: str, stage: str, wt: str, head: str, round: str, report: str, record: str = "") -> Delivery:
    """Open the stage's role in wt with the stage's message for the round; the delivery's session is its session."""
    kv = load_loop(loop_dir)
    t, main = RoleTemplate.from_kv(kv, template_sec(stage)), git.main_worktree(wt) or ""
    h = HARNESSES.get(t.harness) or Harness()
    # What the harness needs, in the same order as handoff-start; a file it creates in the worktree is the role's.
    try:
        h.ready(t, stage, main)
        why = h.worktree_error(t, wt, main)
        if why:
            raise HandoffError("%s: %s; not opened" % (stage, why))
        owned = h.prepare_worktree(t, wt)
    except HandoffError as e:
        return _told(Delivery(Status.FAILED, reason=str(e)))
    if owned:
        loop_set(loop_dir, session_sec(stage) + ".pi_settings", owned)
    name = render(t.name, kv.value("change"), head, round, report)
    return open_host(loop_dir, stage, wt, name, stage_text(loop_dir, stage, head, round, report, record), t)


def open_host(loop_dir: str, stage: str, wt: str, name: str, prompt: str, t: RoleTemplate) -> Delivery:
    """Open the stage's role on the template's host, with this name and first prompt."""
    host = HOSTS.get(t.host)
    if host is None:
        return _told(Delivery(Status.FAILED, reason="unknown host: " + t.host))
    return _told(host.open(loop_dir, stage, wt, name, prompt, t))


def message(loop_dir: str, stage: str, session: str, text: str) -> Delivery:
    host = HOSTS.get(_template(loop_dir, stage).host)
    return _told(host.message(loop_dir, stage, session, text)) if host else Delivery(Status.FAILED)


def exists(loop_dir: str, stage: str, session: str) -> bool:
    host = HOSTS.get(_template(loop_dir, stage).host)
    return host is not None and host.exists(loop_dir, stage, session)
