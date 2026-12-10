"""The named workflows of a loop (agent-handoff-workflows): <main worktree>/.agent-handoff/workflows.yaml, which the
project installer creates from the agent-handoff skill's example; the runtime defines none.

The file has three levels (workflow, stage, key), read by _tree, which refuses any line it cannot place.
A workflow has two or more stages of any name; what a stage does follows only from its keys (generalize-handoff-stages
D1, D2). The start stage may be held by the starter (role: starter), which makes the loop a design loop (D9).
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from . import HandoffError
from .kvfile import KV
from .hosts import current
from .model import HOST_NAMES, UNUSED_SETTINGS, RoleTemplate, Stage, no_host_error, role_prompt_check
from .prompts import compose

EXAMPLE = ".agents/skills/agent-handoff/workflows.example.yaml"
_ROUND = "max_round"
# A loop holds records 01 to 99 (two digits, agent-handoff-records); 40 rounds of implement and review fill 80 of them.
MAX_ROUND = 40
_TARGETS = ("starter", "user")  # who besides the user is told: a stage's blocked, a workflow's end
# Every stage accepts the same keys (design D1): each with the values allowed (None: any; _ROUND: an integer from 1 to
# MAX_ROUND; "stage": a defined stage; "next": a defined stage or end).
_KEYS: Dict[str, object] = {"role": None, "prompt": None, "next": "next", "failure": "stage", "max_round": _ROUND,
                            "worktree": ("shared", "new"), "name": None, "blocked": _TARGETS}
_REQUIRED = ("role", "prompt", "next")
_SPACE = " \t\n\v\f\r"
# The reserved role of a start stage: the session running handoff-start holds the stage, and the keys that start stage
# must not set (design D9).
STARTER = "starter"
_NOT_WITH_STARTER = ("name", "blocked")
# What a stage may not be called: the routing targets and the workflow's own keys (design D1).
RESERVED = ("end", "starter", "user", "start", "host")
STAGE_NAME = re.compile(r"[a-z0-9-]+")


def stage_name_ok(name: str) -> bool:
    """A stage name is lowercase letters, digits and hyphens, and not a reserved name."""
    return STAGE_NAME.fullmatch(name) is not None and name not in RESERVED


@dataclass(frozen=True)
class Workflow:
    name: str
    start: str
    stages: Dict[str, Stage]
    end: str = ""  # starter or user; "" is user
    host: str = ""  # the host of every stage, over each role's own; "" sets none (handoff-host-from-session D1)

    @property
    def design(self) -> bool:
        """The starter holds the start stage: the loop is a design loop (design D9)."""
        return self.stages[self.start].role == STARTER


@dataclass(frozen=True)
class Workflows:
    source: str
    default: str
    flows: Dict[str, Workflow] = field(default_factory=dict)
    task_default: str = ""  # the workflow of task loops; "" when the file sets none (design D8)


def max_round_ok(v: str) -> bool:
    """A round limit is an integer from 1 to MAX_ROUND, written plainly."""
    return re.fullmatch(r"[1-9]|[1-3][0-9]|40", v) is not None


def path_of(main: str) -> str:
    return main + "/.agent-handoff/workflows.yaml"


def _unquote(v: str) -> str:
    return v[1:-1] if len(v) >= 2 and v[0] == v[-1] == '"' else v


def _tree(text: str, source: str) -> Tuple[Dict[str, str], Dict[str, Tuple[Dict[str, str], Dict[str, Dict[str, str]]]]]:
    """({setting: value}, {workflow: ({key: value}, {stage: {key: value}})}) from three levels of "key: value" lines;
    the settings are default and task_default.

    A line that is not "key: value", a key given twice, and an indentation that is not its level's are refused, so
    nothing in the file is dropped or merged before the checks."""
    settings: Dict[str, str] = {}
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
            if k in ("default", "task_default"):
                if k in settings:
                    raise HandoffError("%s: %s is set twice" % (source, k))
                settings[k] = v
            elif v:
                raise HandoffError("%s: top-level key '%s' is not supported; only default, task_default and workflows"
                                   % (source, k))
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
    if not settings.get("default"):
        raise HandoffError("%s: default is not set" % source)
    return settings, flows


def _stage(source: str, flow: str, name: str, keys: Dict[str, str], names: List[str]) -> Stage:
    where = "%s: workflow '%s' stage '%s'" % (source, flow, name)
    if not stage_name_ok(name):
        raise HandoffError("%s: a stage name is lowercase letters, digits and hyphens, and not %s"
                           % (where, ", ".join(RESERVED)))
    for k, v in keys.items():
        if k not in _KEYS:
            raise HandoffError("%s: key '%s' is not supported (allowed: %s)" % (where, k, ", ".join(_KEYS)))
        rule = _KEYS[k]
        if rule == _ROUND:
            if not max_round_ok(v):
                raise HandoffError("%s: max_round must be an integer from 1 to %d, got '%s'" % (where, MAX_ROUND, v))
        elif rule in ("next", "stage"):
            if v not in names and not (rule == "next" and v == "end"):
                raise HandoffError("%s: %s must be %s, got '%s'" % (where, k, "a stage of the workflow or end"
                                                                 if rule == "next" else "a stage of the workflow", v))
        elif rule is not None and v not in rule:
            raise HandoffError("%s: %s must be %s, got '%s'" % (where, k, " or ".join(rule), v))
    missing = [k for k in _REQUIRED if not keys.get(k)]
    if missing:
        raise HandoffError("%s: missing %s%s" % (where, ", ".join(missing), " (every stage sets the prompt of its round; "
                                                 "see %s)" % EXAMPLE if "prompt" in missing else ""))
    return Stage(**{k: keys.get(k, "") for k in ("role", "name", "next", "failure", "max_round", "worktree", "blocked",
                                                  "prompt")})


def _graph_error(stages: Dict[str, Stage], start: str) -> Optional[Tuple[str, str]]:
    """(stage, why) for the first stage that breaks the routing rules (design D1, rules 4 to 6); None when none does."""
    for s in stages:
        seen, cur = [s], stages[s].next
        while cur != "end":
            if cur in seen:
                return cur, ("following next from '%s' passes it twice and never reaches end (only failure may send "
                             "work back)" % s)
            seen.append(cur)
            cur = stages[cur].next
    reached, todo = {start}, [start]
    while todo:
        st = stages[todo.pop()]
        for t in (st.next, st.failure):
            if t in stages and t not in reached:
                reached.add(t)
                todo.append(t)
    for s in stages:
        if s not in reached:
            return s, "it cannot be reached from start '%s' by next or failure" % start
    for s, st in stages.items():
        if st.failure and not stages[st.failure].max_round:
            return st.failure, "it is the failure of '%s' and sets no max_round, so sending work back has no limit" % s
    return None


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
    if len(raw) < 2:
        raise HandoffError("%s: a workflow needs at least two stages" % where)
    start = scalars.get("start", "")
    if start not in raw:
        raise HandoffError("%s: start must be one of its stages (%s), got '%s'" % (where, ", ".join(raw), start))
    names = list(raw)
    stages = {s: _stage(source, name, s, raw[s], names) for s in names}
    for k in ("worktree", "failure"):
        if k in raw[start]:
            raise HandoffError("%s stage '%s': key '%s' is not supported on the start stage" % (where, start, k))
    bad = _graph_error(stages, start)
    if bad:
        raise HandoffError("%s stage '%s': %s" % (where, bad[0], bad[1]))
    for s, st in stages.items():
        if st.role == STARTER and s != start:
            raise HandoffError("%s stage '%s': role '%s' is reserved for the start stage" % (where, s, STARTER))
    if stages[start].role == STARTER:
        for s, st in stages.items():
            if st.worktree == "new":
                raise HandoffError("%s stage '%s': worktree must be shared when the start role is starter (every stage "
                                   "of a design loop works in the author's checkout)" % (where, s))
        for k in _NOT_WITH_STARTER:
            if k in raw[start]:
                raise HandoffError("%s stage '%s': key '%s' is not supported when the start role is starter"
                                   % (where, start, k))
    return Workflow(name, start, stages, end, host)


def parse(text: str, source: str) -> Workflows:
    """The workflows in text, each checked to be a shape the routing supports; HandoffError names what is not."""
    settings, tree = _tree(text, source)
    default, task_default = settings["default"], settings.get("task_default", "")
    flows = {n: _workflow(source, n, scalars, stages) for n, (scalars, stages) in tree.items()}
    if default not in flows:
        raise HandoffError("%s: default '%s' is not a defined workflow (defined: %s)" % (source, default, ", ".join(flows)))
    if flows[default].design:
        raise HandoffError("%s: default '%s' is a design review workflow (start role starter); default must name an "
                           "implementation workflow, and a design loop is started with --workflow %s"
                           % (source, default, default))
    if "task_default" in settings:
        if task_default not in flows:
            raise HandoffError("%s: task_default '%s' is not a defined workflow (defined: %s)"
                               % (source, task_default, ", ".join(flows)))
        why = task_error(flows[task_default])
        if why:
            raise HandoffError("%s: task_default '%s': %s" % (source, task_default, why))
    return Workflows(source, default, flows, task_default)


def load(main: str) -> Workflows:
    """The project's workflows.yaml; the runtime defines no workflow of its own (move-handoff-task-text-to-config D5)."""
    path = path_of(main)
    if not os.path.isfile(path):
        raise HandoffError("workflows not found: %s. Rerun the project installer (scripts/skills/install.sh of "
                           "wk-agent-ops), which creates it from %s, or copy that example file there"
                           % (path, EXAMPLE))
    try:
        with open(path, encoding="utf-8", errors="surrogateescape") as f:
            return parse(f.read(), path)
    except OSError as e:
        raise HandoffError("cannot read %s: %s" % (path, e.strerror))


def check_roles(wf: Workflow, source: str, roles: KV) -> None:
    """Every stage's role is a section of roles.yaml, except the starter."""
    for s, st in wf.stages.items():
        if st.role == STARTER and s == wf.start:
            continue
        if not roles.section(st.role):
            hint = (" (copy design_review from .agents/skills/agent-handoff/roles.example.yaml into "
                    ".agent-handoff/roles.yaml)" if wf.design else "")
            raise HandoffError("%s: workflow '%s' stage '%s': role '%s' is not defined in roles.yaml%s"
                               % (source, wf.name, s, st.role, hint))


def select(main: str, name: str, roles: Optional[KV], task: bool = False) -> Workflow:
    """The named workflow, or the default one; its roles are checked against roles.yaml when given. For a task loop
    (task) the workflow is checked to suit one first."""
    wfs = load(main)
    if task and not name and not wfs.task_default:
        raise HandoffError("%s sets no task_default; set task_default to the workflow of task loops, or choose one "
                           "with --workflow" % wfs.source)
    n = name or (wfs.task_default if task else wfs.default)
    wf = wfs.flows.get(n)
    if wf is None:
        raise HandoffError("unknown workflow '%s'; %s defines: %s" % (n, wfs.source, ", ".join(wfs.flows)))
    if task:
        why = task_error(wf)
        if why:
            raise HandoffError(why)
    if roles is not None:
        check_roles(wf, wfs.source, roles)
    return wf


class NoHostError(HandoffError):
    """No host decides where a role opens (handoff-host-from-session D1, layer 5)."""


def _composed(roles: KV, sec: str, stage_prompt: str, forced: str = "") -> Dict[str, str]:
    """The role's template with prompt set to the stage's prompt followed by the role's instructions, instructions
    dropped, and its host decided: forced (--host, else the workflow's), else the role's own, else the session's
    (design D1, D3)."""
    t = {k: v for k, v in roles.section(sec).items() if k != "instructions"}
    r = RoleTemplate.from_kv(roles, sec)
    t["prompt"] = compose(stage_prompt, r.instructions)
    here = current()
    t["host"] = forced or r.host or (here[0] if here else "")
    if not t["host"]:
        raise NoHostError(no_host_error(sec))
    return t


def task_error(wf: Workflow) -> Optional[str]:
    """Why a task loop cannot use the workflow (design D9); None when it can. A task loop runs every stage."""
    if wf.design:
        return "a task loop cannot use the workflow %s, whose start stage has role starter" % wf.name
    for s, st in wf.stages.items():
        if st.worktree == "new":
            return ("the stage %s of the workflow %s sets worktree: new; a task loop works in one checkout"
                    % (s, wf.name))
    return None


def scratch_sec(wf: Workflow, stage: str) -> str:
    """The section stage_roles writes a stage's role under, unique per stage: the stage's name; in a design loop the
    role's name, which its checks report, when no other stage names that role and no stage is called like it (each
    stage keeps its own prompt and override)."""
    role = wf.stages[stage].role
    if wf.design and [wf.stages[s].role for s in opened_stages(wf)].count(role) == 1 and role not in wf.stages:
        return role
    return stage


def opened_stages(wf: Workflow) -> List[str]:
    """The stages the loop opens a role for: all, except a design loop's start stage, which the starter holds."""
    return [s for s in wf.stages if not (wf.design and s == wf.start)]


def forced_host(option: str, wf: Workflow) -> str:
    """The host every role of a run gets: --host, else the workflow's; "" when neither sets one (design D1)."""
    return option or wf.host


def stage_roles(roles: KV, wf: Workflow, path: str, host: str = "") -> None:
    """Write path with roles.yaml's top-level settings and one section per stage the loop opens (opened_stages), under
    scratch_sec: the template of the role the stage names, with the stage's worktree and name and its prompt followed by
    the role's instructions; every role is checked first for a prompt of its own. Each section's host is decided here:
    host (the --host option), else the workflow's, else the role's own, else the session's; NoHostError when none
    gives one."""
    forced = forced_host(host, wf)
    unused = {key for key, _since, _message in UNUSED_SETTINGS}
    lines = ['%s: "%s"' % (k, roles.value(k)) for k in roles.keys() if roles.value(k) and k not in unused]
    stages = opened_stages(wf)
    for s in stages:
        role_prompt_check(roles, wf.stages[s].role)
    for s in stages:
        st = wf.stages[s]
        t = _composed(roles, st.role, st.prompt, forced)
        if st.worktree:
            t["worktree"] = st.worktree
        if st.name:
            t["name"] = st.name
        lines += [scratch_sec(wf, s) + ":"] + ['  %s: "%s"' % kv for kv in t.items()]
    with open(path, "w", encoding="utf-8", errors="surrogateescape") as f:
        f.write("\n".join(lines) + "\n")
