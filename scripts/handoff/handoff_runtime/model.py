"""The handoff data: roles, role templates, a loop (loop.yaml) and a handoff record, parsed once from kvfile."""
from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Dict, Optional

from . import HandoffError
from .kvfile import KV

# Session hosts a template may name; hosts/ holds one implementation for each.
HOST_NAMES = ("xirp", "herdr", "herdr-app")


def role_of(sec: str) -> str:
    """The role a template section names: the section without its _template suffix."""
    return sec[:-len("_template")] if sec.endswith("_template") else sec


def loop_key_of(sec: str) -> str:
    """The loop.yaml section of the role a template section (implement, review_template, ...) names, or ""."""
    return next((r.loop_key for r in Role if sec.startswith(r.value)), "")


def check_line(status: str, area: str, message: str) -> str:
    """One environment check line: "<ok|warn|fail> <base|host|harness|role|notify> <message>"."""
    return "%s %s %s" % (status, area, message)


class Role(enum.Enum):
    IMPLEMENT = "implement"
    REVIEW = "review"
    FINISH = "finish"

    @property
    def loop_key(self) -> str:
        """The role's own section in loop.yaml."""
        return {"implement": "implementer", "review": "reviewer", "finish": "finish"}[self.value]

    @classmethod
    def of_key(cls, key: str) -> Role:
        """The role whose loop.yaml section is key (implementer, reviewer, finish)."""
        return next(r for r in cls if r.loop_key == key)

    @property
    def template_section(self) -> str:
        """The section loop.yaml keeps the role's template in (roles.yaml uses the role name itself)."""
        return self.value + "_template"


@dataclass(frozen=True)
class RoleTemplate:
    """One role's template as written; parse_template in harness.py checks it."""

    harness: str = ""
    model: str = ""
    effort: str = ""
    name: str = ""
    prompt: str = ""
    host: str = ""
    worktree: str = ""
    trigger: str = ""
    profile: str = ""
    provider: str = ""
    billing: str = ""
    instructions: str = ""  # roles.yaml: the role's standing duties (a loop's recorded prompt already holds them)

    @classmethod
    def from_kv(cls, kv: KV, sec: str) -> RoleTemplate:
        """The section's fields; host is the section's own, "" when it sets none (decided at start, design D3)."""
        v = {k: kv.value(sec + "." + k) for k in ("harness", "model", "effort", "name", "prompt", "worktree", "trigger",
                                                  "profile", "provider", "billing", "instructions")}
        return cls(host=kv.value(sec + ".host"), **v)


@dataclass(frozen=True)
class RoleState:
    """A role's section of loop.yaml; keys holds every key, including each host's own."""

    session: str = ""
    worktree: str = ""
    native_session: str = ""
    pending_prompt: bool = False
    pi_settings: str = ""
    adopted: bool = False  # a session the loop did not open (a design loop's author or reused reviewer): never closed
    keys: Dict[str, str] = field(default_factory=dict)

    @classmethod
    def from_kv(cls, kv: KV, sec: str) -> RoleState:
        keys = kv.section(sec)
        return cls(session=keys.get("session", ""), worktree=keys.get("worktree", ""),
                   native_session=keys.get("native_session", ""), pending_prompt=keys.get("pending_prompt") == "true",
                   pi_settings=keys.get("pi_settings", ""), adopted=keys.get("adopted") == "true", keys=keys)


@dataclass(frozen=True)
class Stage:
    """One stage of a workflow (agent-handoff-workflows). A key not set is ""."""

    role: str = ""
    name: str = ""
    next: str = ""
    failure: str = ""
    max_round: str = ""
    worktree: str = ""
    blocked: str = ""  # starter or user; "" is user
    prompt: str = ""  # the task for one round; "" is the stage's built-in prompt


@dataclass(frozen=True)
class Starter:
    """The session that ran handoff-start (loop.yaml starter and starter_template): never a role, only reported to."""

    host: str
    session: str
    harness: str
    herdr_session: str = ""

    @classmethod
    def from_kv(cls, kv: KV) -> Optional[Starter]:
        s = cls(kv.value("starter_template.host"), kv.value("starter.session"), kv.value("starter_template.harness"),
                kv.value("starter.herdr_session"))
        return s if s.host and s.session and s.harness else None


@dataclass(frozen=True)
class Loop:
    change: str
    roles: Dict[Role, RoleState]
    templates: Dict[Role, RoleTemplate]
    stages: Dict[str, Stage] = field(default_factory=dict)  # implement, review, finish when the workflow has it
    workflow: str = ""  # "" for a loop started before workflows (design D5)
    phase: str = "implement"  # design: a design review loop (agent-handoff-design-loop)
    end: str = ""  # workflow_end: starter or user; "" is user
    starter: Optional[Starter] = None

    @classmethod
    def from_kv(cls, kv: KV) -> Loop:
        workflow = kv.value("workflow")
        if workflow:
            # A workflow without a finish stage records no stage_finish (move-design-review-to-workflow D2).
            stages = {s: Stage(**{k: kv.value("stage_%s.%s" % (s, k)) for k in ("next", "failure", "max_round", "blocked")})
                      for s in ("implement", "review", "finish") if s != "finish" or kv.get("stage_finish.next") is not None}
        else:
            # Before workflows: a missing max_rounds is 3 and finish.trigger auto finishes; a key written empty stays empty.
            max_rounds = kv.get("max_rounds")
            stages = {"implement": Stage(next="review", max_round="3" if max_rounds is None else max_rounds),
                      "review": Stage(next="finish" if kv.value("finish.trigger") == "auto" else "end",
                                      failure="implement"),
                      "finish": Stage(next="end")}
        return cls(change=kv.value("change"),
                   roles={r: RoleState.from_kv(kv, r.loop_key) for r in Role},
                   templates={r: RoleTemplate.from_kv(kv, r.template_section) for r in Role},
                   stages=stages, workflow=workflow, phase=kv.value("phase") or "implement",
                   end=kv.value("workflow_end"), starter=Starter.from_kv(kv))


@dataclass(frozen=True)
class Record:
    """A handoff record (NN-<role>.yaml) written by handoff-write. status is done, failure or blocked; "" when the
    record cannot be read."""

    role: str
    status: str
    head: str
    round: str
    report: str
    note: str
    agent: Dict[str, str]

    @classmethod
    def from_kv(cls, kv: KV) -> Record:
        return cls(role=kv.value("role"), status=record_status(kv), head=kv.value("head"),
                   round=kv.value("round"), report=kv.value("report"), note=kv.value("note"), agent=kv.section("agent"))


def record_status(kv: KV) -> str:
    """The record's status. A record written with a verdict (before it was removed) is read by a fixed mapping
    (unify-handoff-record-status D2): blocked when status or verdict is blocked, failure for changes-required, done
    for pass; any other verdict is "" (unreadable)."""
    status, verdict = kv.value("status"), kv.get("verdict")
    if verdict is None:
        return status
    if "blocked" in (status, verdict):
        return "blocked"
    return {"changes-required": "failure", "pass": "done"}.get(verdict, "")


def legacy_delivery_check(kv: KV, sec: str = "finish_template", in_roles: bool = False) -> None:
    """ho_legacy_delivery_check: reject the removed finish.delivery setting and {delivery} placeholder.

    in_roles: kv is roles.yaml and sec the finish role (finish, or the role a workflow's finish stage names), and only
    that section is read. Otherwise kv is loop.yaml (sec finish_template by default), or a file whose finish section is
    the finish template.
    """
    in_loop = not in_roles and sec != "finish"
    source, sections = (None, "finish or finish_template") if in_loop else ("roles.yaml", sec)
    if (kv.get(sec + ".delivery") is not None
            or (in_loop and kv.get("finish.delivery") is not None)
            or "{delivery}" in kv.value(sec + ".name") or "{delivery}" in kv.value(sec + ".prompt")):
        raise HandoffError(
            "finish.delivery was removed. In %s, delete the delivery key under %s, remove {delivery} from %s.name and "
            "%s.prompt, and delete any 交付方式 sentence that used it. See roles.example.yaml."
            % (source or kv.path, sections, sec, sec))


def role_prompt_check(kv: KV, sec: str) -> None:
    """Reject a roles.yaml role that sets prompt (add-handoff-role-start D6): its task moved to the workflow stage."""
    if kv.get(sec + ".prompt") is None:
        return
    if sec == "design_review":
        raise HandoffError("roles.yaml sets design_review.prompt, which is no longer read: the design review task is built "
                           "in and cannot be replaced. Delete design_review.prompt; keep any standing text (scope, what "
                           "to pay attention to) as design_review.instructions. See roles.example.yaml.")
    raise HandoffError("roles.yaml sets %s.prompt, which is no longer read. Delete it: move the role's standing duties to "
                       "%s.instructions, and the task for one round to the stage's prompt in .agent-handoff/workflows.yaml "
                       "(see roles.example.yaml and workflows.example.yaml)." % (sec, sec))


def no_host_error(role: str) -> str:
    """Why a role has no host: no --host, workflow host, role host or host session (handoff-host-from-session D1)."""
    return ("no host for the %s role: run handoff-start in a Xirp session, a herdr pane or a Herdr app terminal, or "
            "choose one with --host %s, the workflow's host in workflows.yaml, or the role's host in roles.yaml"
            % (role, "|".join(HOST_NAMES)))


def top_host_check(kv: KV) -> None:
    """Reject a top-level host in roles.yaml (handoff-host-from-session D2)."""
    if kv.get("host") is not None:
        raise HandoffError("roles.yaml sets a top-level host, which was removed; delete it. A loop opens its roles on the "
                           "host of the session running handoff-start; to choose another, use handoff-start --host <host>, "
                           "the workflow's host in .agent-handoff/workflows.yaml, or a role's own host in roles.yaml")


def moved_settings_check(kv: KV) -> None:
    """Reject the roles.yaml settings that moved to workflows.yaml (design D8): a top-level max_rounds, and a role's
    trigger or worktree (design_review keeps its worktree rule); and the removed top-level host."""
    top_host_check(kv)
    if kv.get("max_rounds") is not None:
        raise HandoffError("roles.yaml sets max_rounds, which moved to max_round of the implement stage in workflows.yaml; "
                           "delete it from roles.yaml (to change the limit, copy workflows.example.yaml to "
                           ".agent-handoff/workflows.yaml and set max_round there)")
    for sec in kv.keys():
        if kv.value(sec) or sec == "design_review":
            continue
        if kv.get(sec + ".trigger") is not None:
            raise HandoffError("roles.yaml sets %s.trigger, which moved to the workflow; delete it from roles.yaml (for an "
                               "automatic finish use --workflow coding-auto-flow, or set default: coding-auto-flow in "
                               ".agent-handoff/workflows.yaml)" % sec)
        if kv.get(sec + ".worktree") is not None:
            stage = "the %s stage" % sec if sec in ("review", "finish") else "the review or finish stage"
            raise HandoffError("roles.yaml sets %s.worktree, which moved to %s of workflows.yaml; delete it from roles.yaml "
                               "(for a separate worktree, copy workflows.example.yaml to .agent-handoff/workflows.yaml and "
                               "set worktree: new on that stage)" % (sec, stage))
