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
    host: str = "xirp"
    worktree: str = ""
    trigger: str = ""
    profile: str = ""
    provider: str = ""
    billing: str = ""

    @classmethod
    def from_kv(cls, kv: KV, sec: str) -> RoleTemplate:
        """The section's fields; host is the section's, else the file's top-level host, else xirp."""
        v = {k: kv.value(sec + "." + k) for k in
             ("harness", "model", "effort", "name", "prompt", "worktree", "trigger", "profile", "provider", "billing")}
        return cls(host=kv.value(sec + ".host") or kv.value("host") or "xirp", **v)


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
class Loop:
    change: str
    max_rounds: str
    finish_trigger: str
    roles: Dict[Role, RoleState]
    templates: Dict[Role, RoleTemplate]
    phase: str = "implement"  # design: a design review loop (agent-handoff-design-loop)

    @classmethod
    def from_kv(cls, kv: KV) -> Loop:
        # A missing max_rounds is 3 and a missing finish trigger is ask; a key written empty stays empty.
        max_rounds, trigger = kv.get("max_rounds"), kv.get("finish.trigger")
        return cls(change=kv.value("change"), max_rounds="3" if max_rounds is None else max_rounds,
                   finish_trigger="ask" if trigger is None else trigger,
                   roles={r: RoleState.from_kv(kv, r.loop_key) for r in Role},
                   templates={r: RoleTemplate.from_kv(kv, r.template_section) for r in Role},
                   phase=kv.value("phase") or "implement")


@dataclass(frozen=True)
class Record:
    """A handoff record (NN-<role>.yaml) written by handoff-write."""

    role: str
    status: str
    verdict: str
    head: str
    round: str
    report: str
    note: str
    agent: Dict[str, str]

    @classmethod
    def from_kv(cls, kv: KV) -> Record:
        return cls(role=kv.value("role"), status=kv.value("status"), verdict=kv.value("verdict"), head=kv.value("head"),
                   round=kv.value("round"), report=kv.value("report"), note=kv.value("note"), agent=kv.section("agent"))


def legacy_delivery_check(kv: KV, sec: str = "finish_template") -> None:
    """ho_legacy_delivery_check: reject the removed finish.delivery setting and {delivery} placeholder.

    sec is "finish" for a roles.yaml template, finish_template (the default) for loop.yaml.
    """
    source, sections = ("roles.yaml", "finish") if sec == "finish" else (None, "finish or finish_template")
    if (kv.get("finish.delivery") is not None
            or (sec != "finish" and kv.get(sec + ".delivery") is not None)
            or "{delivery}" in kv.value(sec + ".name") or "{delivery}" in kv.value(sec + ".prompt")):
        raise HandoffError(
            "finish.delivery was removed. In %s, delete the delivery key under %s, remove {delivery} from %s.name and "
            "%s.prompt, and delete any 交付方式 sentence that used it. See roles.example.yaml."
            % (source or kv.path, sections, sec, sec))
