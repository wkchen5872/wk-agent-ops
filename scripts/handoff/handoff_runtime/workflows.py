"""The named workflows of a loop (agent-handoff-workflows): <main worktree>/.agent-handoff/workflows.yaml, or the
built-in ones when that file is missing (design D1-D3).

The file has three levels (workflow, stage, key). Each top-level block is dedented once and read by KV.
Only the implement, review and finish shapes the routing supports are accepted.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from . import HandoffError
from .kvfile import KV
from .model import Stage

# The same workflows as the agent-handoff skill's workflows.example.yaml (tests compare them).
BUILTIN = """default: coding-review-flow

coding-review-flow:
  start: implement
  implement:
    role: implement
    next: review
    max_round: 3
  review:
    role: review
    failure: implement
    next: end
  finish:
    role: finish
    next: end

coding-auto-flow:
  start: implement
  implement:
    role: implement
    next: review
    max_round: 3
  review:
    role: review
    failure: implement
    next: finish
  finish:
    role: finish
    next: end
"""
BUILTIN_SOURCE = "built-in workflows"
STAGES = ("implement", "review", "finish")
_ROUND = "max_round"
# Per stage: each key it accepts and the values allowed (None: any; _ROUND: an integer of 1 or more).
_KEYS: Dict[str, Dict[str, object]] = {
    "implement": {"role": None, "name": None, "next": ("review",), "max_round": _ROUND},
    "review": {"role": None, "name": None, "worktree": ("shared", "new"), "failure": ("implement",),
               "next": ("finish", "end"), "max_round": _ROUND},
    "finish": {"role": None, "name": None, "worktree": ("shared", "new"), "next": ("end",)},
}
_REQUIRED = {"implement": ("role", "next", "max_round"), "review": ("role", "failure", "next"), "finish": ("role", "next")}
_SPACE = " \t\n\v\f\r"


@dataclass(frozen=True)
class Workflow:
    name: str
    start: str
    stages: Dict[str, Stage]


@dataclass(frozen=True)
class Workflows:
    source: str
    default: str
    flows: Dict[str, Workflow] = field(default_factory=dict)


def path_of(main: str) -> str:
    return main + "/.agent-handoff/workflows.yaml"


def _blocks(text: str, source: str) -> tuple:
    """(the default, {workflow: its lines dedented once})."""
    default: Optional[str] = None
    blocks: Dict[str, List[str]] = {}
    cur: Optional[str] = None
    for raw in text.split("\n"):
        line = raw.lstrip(_SPACE)
        if line == "" or line.startswith("#"):
            continue
        if raw[0] in _SPACE:
            if cur is None:
                raise HandoffError("%s: indented line outside a workflow: %s" % (source, line))
            blocks[cur].append(raw)
            continue
        k, sep, v = line.partition(":")
        v = v.strip(_SPACE)
        if not sep:
            raise HandoffError("%s: not a key: %s" % (source, line))
        if k == "default":
            default, cur = v[1:-1] if len(v) >= 2 and v[0] == v[-1] == '"' else v, None
        elif v:
            raise HandoffError("%s: top-level key '%s' is not supported; only default and workflows" % (source, k))
        else:
            cur = k
            blocks.setdefault(k, [])
    for k, lines in blocks.items():
        indent = lines[0][:len(lines[0]) - len(lines[0].lstrip(_SPACE))] if lines else ""
        blocks[k] = [l[len(indent):] if l.startswith(indent) else l.lstrip(_SPACE) for l in lines]
    if not default:
        raise HandoffError("%s: default is not set" % source)
    return default, blocks


def _stage(source: str, flow: str, name: str, keys: Dict[str, str]) -> Stage:
    where = "%s: workflow '%s' stage '%s'" % (source, flow, name)
    allowed = _KEYS[name]
    for k, v in keys.items():
        if k not in allowed:
            raise HandoffError("%s: key '%s' is not supported (allowed: %s)" % (where, k, ", ".join(allowed)))
        rule = allowed[k]
        if rule == _ROUND:
            if not re.fullmatch(r"[1-9][0-9]*", v):
                raise HandoffError("%s: max_round must be an integer of 1 or more, got '%s'" % (where, v))
        elif rule is not None and v not in rule:
            raise HandoffError("%s: %s must be %s, got '%s'" % (where, k, " or ".join(rule), v))
    missing = [k for k in _REQUIRED[name] if not keys.get(k)]
    if missing:
        raise HandoffError("%s: missing %s" % (where, ", ".join(missing)))
    return Stage(**{k: keys.get(k, "") for k in ("role", "name", "next", "failure", "max_round", "worktree")})


def _workflow(source: str, name: str, lines: List[str]) -> Workflow:
    kv = KV("\n".join(lines) + "\n")
    where = "%s: workflow '%s'" % (source, name)
    start, stages = "", {}
    for k in kv.keys():
        v = kv.value(k)
        if k == "start" and v:
            start = v
        elif v:
            raise HandoffError("%s: key '%s' is not supported (a workflow sets start and its stages)" % (where, k))
        elif k not in STAGES:
            raise HandoffError("%s: stage '%s' is not supported; only implement, review, and finish are supported"
                               % (where, k))
        else:
            stages[k] = kv.section(k)
    if start != "implement":
        raise HandoffError("%s: start must be implement, got '%s'" % (where, start))
    for s in STAGES:
        if s not in stages:
            raise HandoffError("%s: missing stage '%s' (implement, review, and finish are required)" % (where, s))
    return Workflow(name, start, {s: _stage(source, name, s, stages[s]) for s in STAGES})


def parse(text: str, source: str) -> Workflows:
    """The workflows in text, each checked to be a shape the routing supports; HandoffError names what is not."""
    default, blocks = _blocks(text, source)
    flows = {n: _workflow(source, n, lines) for n, lines in blocks.items()}
    if default not in flows:
        raise HandoffError("%s: default '%s' is not a defined workflow (defined: %s)" % (source, default, ", ".join(flows)))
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
    """Every stage's role is a section of roles.yaml."""
    for s, st in wf.stages.items():
        if not roles.section(st.role):
            raise HandoffError("%s: workflow '%s' stage '%s': role '%s' is not defined in roles.yaml"
                               % (source, wf.name, s, st.role))


def select(main: str, name: str, roles: Optional[KV]) -> Workflow:
    """The named workflow, or the default one; its roles are checked against roles.yaml when given."""
    wfs = load(main)
    n = name or wfs.default
    wf = wfs.flows.get(n)
    if wf is None:
        raise HandoffError("unknown workflow '%s'; %s defines: %s" % (n, wfs.source, ", ".join(wfs.flows)))
    if roles is not None:
        check_roles(wf, wfs.source, roles)
    return wf


def stage_roles(roles: KV, wf: Workflow, path: str) -> None:
    """Write path with roles.yaml's top-level settings and one section per stage: the template of the role the stage
    names, with the stage's worktree and name in it. design_review is kept as it is."""
    lines = ['%s: "%s"' % (k, roles.value(k)) for k in roles.keys() if roles.value(k)]
    for name, st in wf.stages.items():
        t = dict(roles.section(st.role))
        if st.worktree:
            t["worktree"] = st.worktree
        if st.name:
            t["name"] = st.name
        lines += [name + ":"] + ['  %s: "%s"' % kv for kv in t.items()]
    if roles.section("design_review"):
        lines += ["design_review:"] + ['  %s: "%s"' % kv for kv in roles.section("design_review").items()]
    with open(path, "w", encoding="utf-8", errors="surrogateescape") as f:
        f.write("\n".join(lines) + "\n")
