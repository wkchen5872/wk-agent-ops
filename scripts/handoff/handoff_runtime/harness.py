"""What differs between the agent CLIs a role runs (design D7). Nothing outside this module and pi.py names a harness.

A new harness is one Harness subclass and its entry in HARNESSES.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from . import HandoffError, pi
from .kvfile import KV
from .model import HOST_NAMES, RoleTemplate, legacy_delivery_check


class Harness:
    name = ""
    tool = ""            # the tool name a role's prompt names as its launch tool
    skill_prefix = ""    # how a prompt calls a skill: prefix + skill name
    xirp_effort_key = ""  # the option Xirp's session:create takes the effort as
    fields: Tuple[str, ...] = ()  # template fields it needs besides harness, model, effort, name and prompt
    takes_profile = False  # a Codex configuration profile (~/.codex/<profile>.config.toml)

    def skill(self, skill: str) -> str:
        return self.skill_prefix + skill

    def argv(self, t: RoleTemplate, name: str) -> List[str]:
        """The agent's command line, program first."""
        raise NotImplementedError

    def check_template(self, t: RoleTemplate, sec: str) -> None:
        """The harness's own template rules, once the shared ones passed."""
        for k in ("provider", "billing"):
            if getattr(t, k):
                raise HandoffError("%s template sets %s, which only Pi supports" % (sec, k))

    def worktree_error(self, t: RoleTemplate, worktree: str, main: str) -> Optional[str]:
        """Why the agent would wait at a prompt in that worktree instead of starting; None when it starts."""
        return None


class Claude(Harness):
    name, tool, skill_prefix, xirp_effort_key = "claude", "Claude Code", "/", "effort"

    def argv(self, t: RoleTemplate, name: str) -> List[str]:
        return ["claude", "--model", t.model, "--effort", t.effort, "--name", name]


class Codex(Harness):
    name, tool, skill_prefix, xirp_effort_key = "codex", "Codex", "$", "reasoning_effort"
    takes_profile = True

    def argv(self, t: RoleTemplate, name: str) -> List[str]:
        return ["codex", "-m", t.model, "-c", "model_reasoning_effort=" + t.effort] + (["-p", t.profile] if t.profile else [])


class Pi(Harness):
    name, tool, skill_prefix, xirp_effort_key = "pi", "Pi", "/skill:", "thinking"
    fields = ("provider", "billing")

    def argv(self, t: RoleTemplate, name: str) -> List[str]:
        return ["pi", "--provider", t.provider, "--model", t.model, "--thinking", t.effort]

    def check_template(self, t: RoleTemplate, sec: str) -> None:
        pi.check_template(t, sec)


HARNESSES: Dict[str, Harness] = {h.name: h for h in (Claude(), Codex(), Pi())}

# How a notice names the agent Xirp reports as currentAgent; any other agent keeps its name.
_XIRP_LABELS = {"claude": "Claude", "codex": "Codex"}


def xirp_label(agent: str) -> str:
    return _XIRP_LABELS.get(agent, agent)


def argv(t: RoleTemplate, name: str) -> List[str]:
    h = HARNESSES.get(t.harness)
    if h is None:
        raise HandoffError("unsupported harness: %s" % t.harness)
    return h.argv(t, name)


@dataclass(frozen=True)
class Override:
    """A role override: claude|codex:<model>:<effort> or pi:<provider>/<model>:<effort>:<billing>."""

    harness: str
    model: str
    effort: str
    provider: str = ""
    billing: str = ""


_OVERRIDE = re.compile(r"(claude|codex):[^:]+:[^:]+|pi:[^:/]+/[^:/]+:[^:]+:[^:]+")


def parse_override(text: str) -> Optional[Override]:
    """The override's fields, or None when it is not one of the two forms."""
    if not _OVERRIDE.fullmatch(text):
        return None
    h, m, e, *b = text.split(":", 3)
    if h == "pi":
        p, m = m.split("/", 1)
        return Override(h, m, e, p, b[0])
    return Override(h, m, e)


def check_template(t: RoleTemplate, sec: str) -> None:
    """ho_harness_template_check: the harness's rules, then profile, which only Codex takes."""
    h = HARNESSES.get(t.harness) or Harness()
    h.check_template(t, sec)
    if t.profile and not h.takes_profile:
        raise HandoffError("%s template sets profile, which only Codex supports" % sec)


def parse_template(kv: KV, sec: str) -> RoleTemplate:
    """ho_template_check: the template in section sec of kv, checked; raises HandoffError with the reason."""
    if sec.startswith("finish"):
        legacy_delivery_check(kv, sec)
    t = RoleTemplate.from_kv(kv, sec)
    h = HARNESSES.get(t.harness)
    missing = [k for k in ("harness", "model", "effort", "name", "prompt") + (h.fields if h else ())
               if not getattr(t, k)]
    if missing:
        raise HandoffError("%s template is missing: %s" % (sec, " ".join(missing)))
    if h is None:
        raise HandoffError("%s template harness must be claude, codex or pi, got '%s'" % (sec, t.harness))
    if t.host not in HOST_NAMES:
        raise HandoffError("%s host must be one of %s, got '%s'" % (sec, ", ".join(HOST_NAMES), t.host))
    check_template(t, sec)
    if (sec.startswith("review") or sec.startswith("finish")) and t.worktree not in ("", "shared", "new"):
        raise HandoffError("%s worktree must be shared or new, got '%s'" % (sec, t.worktree))
    return t
