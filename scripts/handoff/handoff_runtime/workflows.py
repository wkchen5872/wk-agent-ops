"""The named workflows of a loop (agent-handoff-workflows): <main worktree>/.agent-handoff/workflows.yaml, or the
built-in ones when that file is missing (design D1-D3).

The file has three levels (workflow, stage, key), read by _tree, which refuses any line it cannot place.
Only the implement, review and optional finish shapes the routing supports are accepted. The implement stage may be
held by the starter (role: starter), which makes the loop a design loop (move-design-review-to-workflow D1, D2).
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from . import HandoffError
from .kvfile import KV
from .hosts import current
from .model import HOST_NAMES, RoleTemplate, Stage, legacy_delivery_check, no_host_error, role_prompt_check
from .prompts import compose

# The same workflows as the agent-handoff skill's workflows.example.yaml (tests compare them).
BUILTIN = """default: coding-review-flow

coding-review-flow:
  start: implement
  end: starter
  implement:
    role: engineer
    next: review
    max_round: 3
    blocked: starter
  review:
    role: reviewer
    failure: implement
    blocked: starter
    next: end
  finish:
    role: closer
    blocked: starter
    next: end

coding-auto-flow:
  start: implement
  end: starter
  implement:
    role: engineer
    next: review
    max_round: 3
    blocked: starter
  review:
    role: reviewer
    failure: implement
    blocked: starter
    next: finish
  finish:
    role: closer
    blocked: starter
    next: end

design-review-flow:
  start: implement
  end: starter
  implement:
    role: starter
    next: review
    max_round: 3
  review:
    role: design_review
    failure: implement
    blocked: starter
    next: end
"""
BUILTIN_SOURCE = "built-in workflows"
STAGES = ("implement", "review", "finish")
_ROUND = "max_round"
# A loop holds records 01 to 99 (two digits, agent-handoff-records); 40 rounds of implement and review fill 80 of them.
MAX_ROUND = 40
_TARGETS = ("starter", "user")  # who besides the user is told: a stage's blocked, a workflow's end
# Per stage: each key it accepts and the values allowed (None: any; _ROUND: an integer from 1 to MAX_ROUND).
_KEYS: Dict[str, Dict[str, object]] = {
    "implement": {"role": None, "name": None, "next": ("review",), "max_round": _ROUND, "blocked": _TARGETS,
                  "prompt": None},
    "review": {"role": None, "name": None, "worktree": ("shared", "new"), "failure": ("implement",),
               "next": ("finish", "end"), "max_round": _ROUND, "blocked": _TARGETS, "prompt": None},
    "finish": {"role": None, "name": None, "worktree": ("shared", "new"), "next": ("end",), "blocked": _TARGETS,
               "prompt": None},
}
_REQUIRED = {"implement": ("role", "next", "max_round"), "review": ("role", "failure", "next"), "finish": ("role", "next")}
_SPACE = " \t\n\v\f\r"
# The reserved implement role: the session running handoff-start holds the stage (a design loop), and the keys a
# starter workflow must not set, per stage (design D1, D4).
STARTER = "starter"
_NOT_WITH_STARTER = {"implement": ("name", "prompt", "blocked"), "review": ("prompt", "max_round")}


@dataclass(frozen=True)
class Workflow:
    name: str
    start: str
    stages: Dict[str, Stage]
    end: str = ""  # starter or user; "" is user
    host: str = ""  # the host of every stage, over each role's own; "" sets none (handoff-host-from-session D1)

    @property
    def design(self) -> bool:
        """The starter holds the implement stage: the loop is a design loop (design D1)."""
        return self.stages["implement"].role == STARTER


@dataclass(frozen=True)
class Workflows:
    source: str
    default: str
    flows: Dict[str, Workflow] = field(default_factory=dict)


def max_round_ok(v: str) -> bool:
    """A round limit is an integer from 1 to MAX_ROUND, written plainly."""
    return re.fullmatch(r"[1-9]|[1-3][0-9]|40", v) is not None


def path_of(main: str) -> str:
    return main + "/.agent-handoff/workflows.yaml"


def _unquote(v: str) -> str:
    return v[1:-1] if len(v) >= 2 and v[0] == v[-1] == '"' else v


def _tree(text: str, source: str) -> Tuple[str, Dict[str, Tuple[Dict[str, str], Dict[str, Dict[str, str]]]]]:
    """(the default, {workflow: ({key: value}, {stage: {key: value}})}) from three levels of "key: value" lines.

    A line that is not "key: value", a key given twice, and an indentation that is not its level's are refused, so
    nothing in the file is dropped or merged before the checks."""
    default: Optional[str] = None
    flows: Dict[str, Tuple[Dict[str, str], Dict[str, Dict[str, str]]]] = {}
    flow: Optional[str] = None
    stage: Optional[str] = None
    levels: List[int] = []  # the indentation of the workflow's keys, then of the current stage's keys

    def where() -> str:
        return source + ("" if flow is None else ": workflow '%s'" % flow) + ("" if stage is None else " stage '%s'" % stage)

    for raw in text.split("\n"):
        line = raw.strip(_SPACE)
        if line == "" or line.startswith("#"):
            continue
        width = len(raw) - len(raw.lstrip(_SPACE))
        k, sep, v = line.partition(":")
        k, v = k.strip(_SPACE), _unquote(v.strip(_SPACE))
        if not sep or not k:
            raise HandoffError("%s: not a 'key: value' line: %s" % (where(), line))
        if width == 0:
            flow, stage, levels = None, None, []
            if k == "default":
                if default is not None:
                    raise HandoffError("%s: default is set twice" % source)
                default = v
            elif v:
                raise HandoffError("%s: top-level key '%s' is not supported; only default and workflows" % (source, k))
            elif k in flows:
                raise HandoffError("%s: workflow '%s' is defined twice" % (source, k))
            else:
                flow, flows[k] = k, ({}, {})
            continue
        if flow is None:
            raise HandoffError("%s: indented line outside a workflow: %s" % (source, line))
        scalars, stages = flows[flow]
        if not levels or width == levels[0]:
            levels[:] = [width]
            stage = None
            if k in scalars or k in stages:
                raise HandoffError("%s: '%s' is set twice" % (where(), k))
            if v:
                scalars[k] = v
            else:
                stage, stages[k] = k, {}
        elif stage is not None and width > levels[0] and (len(levels) == 1 or width == levels[1]):
            levels[1:] = [width]
            if k in stages[stage]:
                raise HandoffError("%s: key '%s' is set twice" % (where(), k))
            stages[stage][k] = v
        else:
            raise HandoffError("%s: key '%s' is not indented as its level" % (where(), k))
    if not default:
        raise HandoffError("%s: default is not set" % source)
    return default, flows


def _stage(source: str, flow: str, name: str, keys: Dict[str, str]) -> Stage:
    where = "%s: workflow '%s' stage '%s'" % (source, flow, name)
    allowed = _KEYS[name]
    for k, v in keys.items():
        if k not in allowed:
            raise HandoffError("%s: key '%s' is not supported (allowed: %s)" % (where, k, ", ".join(allowed)))
        rule = allowed[k]
        if rule == _ROUND:
            if not max_round_ok(v):
                raise HandoffError("%s: max_round must be an integer from 1 to %d, got '%s'" % (where, MAX_ROUND, v))
        elif rule is not None and v not in rule:
            raise HandoffError("%s: %s must be %s, got '%s'" % (where, k, " or ".join(rule), v))
    missing = [k for k in _REQUIRED[name] if not keys.get(k)]
    if missing:
        raise HandoffError("%s: missing %s" % (where, ", ".join(missing)))
    return Stage(**{k: keys.get(k, "") for k in ("role", "name", "next", "failure", "max_round", "worktree", "blocked",
                                                  "prompt")})


def _workflow(source: str, name: str, scalars: Dict[str, str], raw: Dict[str, Dict[str, str]]) -> Workflow:
    where = "%s: workflow '%s'" % (source, name)
    for k in scalars:
        if k not in ("start", "end", "host"):
            raise HandoffError("%s: key '%s' is not supported (a workflow sets start, end, host and its stages)"
                               % (where, k))
    host = scalars.get("host", "")
    if "host" in scalars and host not in HOST_NAMES:
        raise HandoffError("%s: host must be %s, got '%s'" % (where, ", ".join(HOST_NAMES), host))
    end = scalars.get("end", "")
    if "end" in scalars and end not in _TARGETS:
        raise HandoffError("%s: end must be %s, got '%s'" % (where, " or ".join(_TARGETS), end))
    for k in raw:
        if k not in STAGES:
            raise HandoffError("%s: stage '%s' is not supported; only implement, review, and finish are supported"
                               % (where, k))
    start = scalars.get("start", "")
    if start != "implement":
        raise HandoffError("%s: start must be implement, got '%s'" % (where, start))
    for s in ("implement", "review"):
        if s not in raw:
            raise HandoffError("%s: missing stage '%s' (implement and review are required)" % (where, s))
    stages = {s: _stage(source, name, s, raw[s]) for s in STAGES if s in raw}
    if "finish" not in stages and stages["review"].next == "finish":
        raise HandoffError("%s stage 'review': next is finish, but the workflow has no stage 'finish'" % where)
    for s in ("review", "finish"):
        if s in stages and stages[s].role == STARTER:
            raise HandoffError("%s stage '%s': role '%s' is reserved for the implement stage" % (where, s, STARTER))
    if stages["implement"].role == STARTER:
        if "finish" in stages:
            raise HandoffError("%s stage 'finish': a workflow whose implement role is starter has no finish stage"
                               % where)
        if stages["review"].worktree == "new":
            raise HandoffError("%s stage 'review': worktree must be shared when the implement role is starter (the "
                               "design reviewer works in the author's checkout)" % where)
        for s, keys in _NOT_WITH_STARTER.items():
            for k in keys:
                if k in raw[s]:
                    raise HandoffError("%s stage '%s': key '%s' is not supported when the implement role is starter"
                                       % (where, s, k))
    return Workflow(name, start, stages, end, host)


def parse(text: str, source: str) -> Workflows:
    """The workflows in text, each checked to be a shape the routing supports; HandoffError names what is not."""
    default, tree = _tree(text, source)
    flows = {n: _workflow(source, n, scalars, stages) for n, (scalars, stages) in tree.items()}
    if default not in flows:
        raise HandoffError("%s: default '%s' is not a defined workflow (defined: %s)" % (source, default, ", ".join(flows)))
    if flows[default].design:
        raise HandoffError("%s: default '%s' is a design review workflow (implement role starter); default must name an "
                           "implementation workflow, and a design loop is started with --workflow %s"
                           % (source, default, default))
    return Workflows(source, default, flows)


def load(main: str) -> Workflows:
    """The project's workflows.yaml when it exists (it replaces the built-in ones), else the built-in workflows."""
    path = path_of(main)
    if not os.path.isfile(path):
        return parse(BUILTIN, BUILTIN_SOURCE)
    try:
        with open(path, encoding="utf-8", errors="surrogateescape") as f:
            return parse(f.read(), path)
    except OSError as e:
        raise HandoffError("cannot read %s: %s" % (path, e.strerror))


def check_roles(wf: Workflow, source: str, roles: KV) -> None:
    """Every stage's role is a section of roles.yaml, except the starter."""
    for s, st in wf.stages.items():
        if st.role == STARTER and s == "implement":
            continue
        if not roles.section(st.role):
            hint = (" (copy design_review from .agents/skills/agent-handoff/roles.example.yaml into "
                    ".agent-handoff/roles.yaml)" if wf.design else "")
            raise HandoffError("%s: workflow '%s' stage '%s': role '%s' is not defined in roles.yaml%s"
                               % (source, wf.name, s, st.role, hint))


def select(main: str, name: str, roles: Optional[KV], task: bool = False) -> Workflow:
    """The named workflow, or the default one; its roles are checked against roles.yaml when given. For a task loop
    (task) the workflow is checked to suit one and its finish stage dropped first, so only the roles it uses count."""
    wfs = load(main)
    n = name or wfs.default
    wf = wfs.flows.get(n)
    if wf is None:
        raise HandoffError("unknown workflow '%s'; %s defines: %s" % (n, wfs.source, ", ".join(wfs.flows)))
    if task:
        why = task_error(wf)
        if why:
            raise HandoffError(why)
        wf = for_task(wf)
    if roles is not None:
        check_roles(wf, wfs.source, roles)
    return wf


class NoHostError(HandoffError):
    """No host decides where a role opens (handoff-host-from-session D1, layer 5)."""


def _composed(roles: KV, sec: str, stage: str, stage_prompt: str = "", forced: str = "",
              need_host: bool = True) -> Dict[str, str]:
    """The role's template with prompt set to the stage's composed prompt and instructions dropped, and its host
    decided: forced (--host, else the workflow's), else the role's own, else the session's (design D1, D3). Without
    need_host (a section no stage of the loop uses) an undecided host is left empty instead of refused."""
    t = {k: v for k, v in roles.section(sec).items() if k != "instructions"}
    r = RoleTemplate.from_kv(roles, sec)
    t["prompt"] = compose(stage, stage_prompt, r.harness, r.instructions)
    here = current()
    t["host"] = forced or r.host or (here[0] if here else "")
    if not t["host"] and need_host:
        raise NoHostError(no_host_error(sec))
    return t


def task_error(wf: Workflow) -> Optional[str]:
    """Why a task loop cannot use the workflow (add-handoff-task-loop D4); None when it can."""
    if wf.design:
        return "a task loop cannot use the workflow %s, whose implement role is starter" % wf.name
    if wf.stages["review"].next == "finish":
        return ("a task loop has no finish stage, and the review of the workflow %s leads to finish; choose a workflow "
                "whose review leads to end (built in: coding-review-flow)" % wf.name)
    if wf.stages["review"].worktree == "new":
        return ("the review stage of the workflow %s sets worktree: new; a task loop's reviewer works in the loop's "
                "checkout" % wf.name)
    return None


def for_task(wf: Workflow) -> Workflow:
    """The workflow as a task loop runs it: its implement and review stages only (add-handoff-task-loop D3)."""
    return Workflow(wf.name, wf.start, {k: v for k, v in wf.stages.items() if k != "finish"}, wf.end, wf.host)


def forced_host(option: str, wf: Workflow) -> str:
    """The host every role of a run gets: --host, else the workflow's; "" when neither sets one (design D1)."""
    return option or wf.host


def stage_roles(roles: KV, wf: Workflow, path: str, task: bool = False, host: str = "") -> None:
    """Write path with roles.yaml's top-level settings and one section per stage: the template of the role the stage
    names, with the stage's worktree and name and its composed prompt in it; then design_review, its prompt the
    built-in design review task. A design loop's workflow (wf.design) writes only its reviewer, under its role's name,
    with the built-in design review task (design D4). The finish role's own template is checked for the removed
    delivery setting first, before a stage name replaces its name, then every role written for a prompt of its own.
    A task loop (task, with wf from for_task) gets the task loop's built-in prompts and no design_review.
    Each section's host is decided here: host (the --host option), else the workflow's, else the role's own, else the
    session's; NoHostError when none gives one."""
    forced = forced_host(host, wf)
    lines = ['%s: "%s"' % (k, roles.value(k)) for k in roles.keys() if roles.value(k)]
    if wf.design:
        st = wf.stages["review"]
        role_prompt_check(roles, st.role)
        t = _composed(roles, st.role, "design_review", forced=forced)
        if st.worktree:
            t["worktree"] = st.worktree
        if st.name:
            t["name"] = st.name
        lines += [st.role + ":"] + ['  %s: "%s"' % kv for kv in t.items()]
        with open(path, "w", encoding="utf-8", errors="surrogateescape") as f:
            f.write("\n".join(lines) + "\n")
        return
    stages = wf.stages
    if "finish" in stages:
        legacy_delivery_check(roles, stages["finish"].role, in_roles=True)
    for st in stages.values():
        role_prompt_check(roles, st.role)
    design = not task and bool(roles.section("design_review"))
    if design:
        role_prompt_check(roles, "design_review")
    for name, st in stages.items():
        t = _composed(roles, st.role, "task_" + name if task else name, st.prompt, forced)
        if st.worktree:
            t["worktree"] = st.worktree
        if st.name:
            t["name"] = st.name
        lines += [name + ":"] + ['  %s: "%s"' % kv for kv in t.items()]
    if design:
        lines += ["design_review:"] + ['  %s: "%s"' % kv for kv in _composed(roles, "design_review", "design_review",
                                                                                  forced=forced, need_host=False).items()]
    with open(path, "w", encoding="utf-8", errors="surrogateescape") as f:
        f.write("\n".join(lines) + "\n")
