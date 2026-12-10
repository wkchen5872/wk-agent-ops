"""The handoff data: roles, role templates, a loop (loop.yaml) and a handoff record, parsed once from kvfile."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from . import HandoffError
from .kvfile import KV

# Session hosts a template may name; hosts/ holds one implementation for each.
HOST_NAMES = ("xirp", "herdr", "herdr-app")


def role_of(sec: str) -> str:
    """The stage or role a template section names: the section without its template_ prefix."""
    return sec[len("template_"):] if sec.startswith("template_") else sec


def session_sec(stage: str) -> str:
    """The loop.yaml section of a stage's session (agent-handoff-records)."""
    return "session_" + stage


def template_sec(stage: str) -> str:
    """The loop.yaml section of a stage's role template."""
    return "template_" + stage


def stage_names(kv: KV) -> List[str]:
    """The stages loop.yaml records (its stage_<stage> sections), in file order."""
    return [k[len("stage_"):] for k in kv.keys() if k.startswith("stage_") and not kv.value(k)]


def check_line(status: str, area: str, message: str) -> str:
    """One environment check line: "<ok|warn|fail> <base|host|harness|role|notify> <message>"."""
    return "%s %s %s" % (status, area, message)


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
    prompt: str = ""  # what the stage does in a round, the same text every round (required)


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
    """A loop's loop.yaml (design D10): its stages by name, each with its settings, role template and session. A loop
    started before stages were named records no start and no stages."""

    change: str
    start: str
    stages: Dict[str, Stage]
    sessions: Dict[str, RoleState]
    templates: Dict[str, RoleTemplate]
    workflow: str = ""
    phase: str = ""  # design: a design review loop; task: a task loop; "" a loop for a change
    end: str = ""  # workflow_end: starter or user; "" is user
    starter: Optional[Starter] = None

    @property
    def start_worktree(self) -> str:
        """The worktree handoff-start chose, where every stage without worktree: new works."""
        s = self.sessions.get(self.start)
        return s.worktree if s else ""

    @classmethod
    def from_kv(cls, kv: KV) -> Loop:
        start = kv.value("start")
        names = stage_names(kv) if start else []
        stages = {s: Stage(**{k: kv.value("stage_%s.%s" % (s, k)) for k in ("next", "failure", "max_round", "blocked")},
                           prompt=kv.value(template_sec(s) + ".prompt"), worktree=kv.value(template_sec(s) + ".worktree"))
                  for s in names}
        return cls(change=kv.value("change"), start=start, stages=stages,
                   sessions={s: RoleState.from_kv(kv, session_sec(s)) for s in names},
                   templates={s: RoleTemplate.from_kv(kv, template_sec(s)) for s in names},
                   workflow=kv.value("workflow"), phase=kv.value("phase"),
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


def role_prompt_check(kv: KV, sec: str) -> None:
    """Reject a roles.yaml role that sets prompt (add-handoff-role-start D6): its task moved to the workflow stage."""
    if kv.get(sec + ".prompt") is None:
        return
    raise HandoffError("roles.yaml sets %s.prompt, which is no longer read. Delete it: move the role's standing duties to "
                       "%s.instructions, and the task for one round to the stage's prompt in .agent-handoff/workflows.yaml "
                       "(see roles.example.yaml and workflows.example.yaml)." % (sec, sec))


def no_host_error(role: str) -> str:
    """Why a role has no host: no --host, workflow host, role host or host session (handoff-host-from-session D1)."""
    return ("no host for the %s role: run handoff-start in a Xirp session, a herdr pane or a Herdr app terminal, or "
            "choose one with --host %s, the workflow's host in workflows.yaml, or the role's host in roles.yaml"
            % (role, "|".join(HOST_NAMES)))


# The roles.yaml settings the runtime no longer uses and ignores (handoff-config-examples-and-notices D3): the top-level
# key, the release that started ignoring it, and why it can be deleted. A row stays for one release; the next release
# takes it out and refuses the key instead (docs/conventions.md).
UNUSED_SETTINGS = (
    ("host", "0.24.0",
     "roles.yaml sets a top-level host, which is no longer used; delete it. A loop opens its roles on the host of the "
     "session running handoff-start; to choose another, use handoff-start --host <host>, the workflow's host in "
     ".agent-handoff/workflows.yaml, or a role's own host in roles.yaml"),
)


def unused_settings(kv: KV) -> List[str]:
    """The messages for the settings of roles.yaml in UNUSED_SETTINGS, in table order."""
    return [message for key, _since, message in UNUSED_SETTINGS if kv.get(key) is not None]


def moved_settings_check(kv: KV) -> None:
    """Reject the roles.yaml settings that moved to workflows.yaml (design D8): a top-level max_rounds, and a role's
    trigger or worktree (design_review keeps its worktree rule)."""
    if kv.get("max_rounds") is not None:
        raise HandoffError("roles.yaml sets max_rounds, which moved to max_round of a stage in workflows.yaml; "
                           "delete it from roles.yaml (to change the limit, copy workflows.example.yaml to "
                           ".agent-handoff/workflows.yaml and set max_round there)")
    for sec in kv.keys():
        if kv.value(sec):
            continue
        if kv.get(sec + ".trigger") is not None:
            raise HandoffError("roles.yaml sets %s.trigger, which moved to the workflow; delete it from roles.yaml (for an "
                               "automatic finish use --workflow coding-auto-flow, or set default: coding-auto-flow in "
                               ".agent-handoff/workflows.yaml)" % sec)
        if sec != "design_review" and kv.get(sec + ".worktree") is not None:
            raise HandoffError("roles.yaml sets %s.worktree, which moved to the stages of workflows.yaml; delete it from "
                               "roles.yaml (for a separate worktree, copy workflows.example.yaml to "
                               ".agent-handoff/workflows.yaml and set worktree: new on that stage)" % sec)
