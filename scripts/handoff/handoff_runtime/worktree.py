"""Where a loop's directories and worktrees are, and removing a loop worktree."""
from __future__ import annotations

import os
import re
import sys
from typing import Dict, List, Optional

from agent_runtime import proc

from . import HandoffError, kvfile
from .model import Loop, session_sec, stage_names

# A record of any stage a workflow may define (agent-handoff-records): NN-<stage>.yaml.
RECORD = re.compile(r"([0-9]{2})-([a-z0-9-]+)\.yaml")


def change_dir(wt: str, change: str) -> str:
    """<wt>/.agent-handoff/<change>: the change directory of a loop in the worktree wt."""
    return "%s/.agent-handoff/%s" % (wt, change)


def loop_yaml(d: str) -> str:
    """The loop.yaml of the change directory d."""
    return d + "/loop.yaml"


def load_loop(d: str) -> kvfile.KV:
    """The loop.yaml of the change directory d, read."""
    return kvfile.load(loop_yaml(d))


# The sections a loop.yaml written before stages were named keeps its sessions in (design D10). Read only to clean such
# a loop up: routing never continues it.
LEGACY_SESSIONS = {"implementer": "implement", "reviewer": "review", "finish": "finish"}


def stage_worktrees(kv: kvfile.KV) -> List[str]:
    """The worktree every stage of loop.yaml records, start stage first; "" for a stage with none yet. A loop.yaml
    without start lists the worktrees of its earlier fixed sections."""
    start, names = kv.value("start"), stage_names(kv)
    if not start:
        return [kv.value(k + ".worktree") for k in LEGACY_SESSIONS]
    return [kv.value(session_sec(s) + ".worktree") for s in [start] + [n for n in names if n != start] if s]


def legacy_text(text: str) -> str:
    """A loop.yaml written before stages were named, read as stage sections (implementer -> session_implement,
    review_template -> template_review, ...) so that cleanup can close what it opened; text with a start is returned
    as it is."""
    if kvfile.KV(text).value("start"):
        return text
    lines = []
    for line in text.split("\n"):
        head = line.split(":", 1)[0] if line[:1] not in (" ", "\t", "") and line.rstrip().endswith(":") else None
        if head in LEGACY_SESSIONS:
            line = session_sec(LEGACY_SESSIONS[head]) + ":"
        elif head and head.endswith("_template") and head[:-len("_template")] in LEGACY_SESSIONS.values():
            line = "template_%s:" % head[:-len("_template")]
        lines.append(line)
    return "\n".join(lines) + "".join("\nstage_%s:\n  next: end" % s for s in LEGACY_SESSIONS.values()) + "\nstart: implement\n"


def loop_dirs(d: str) -> List[str]:
    """Every change directory of a loop, starting with d (the start stage's): one per stage worktree that has one."""
    change, kv, out = os.path.basename(d), load_loop(d), [d]
    for wt in stage_worktrees(kv):
        if wt and os.path.isdir(change_dir(wt, change)) and change_dir(wt, change) not in out:
            out.append(change_dir(wt, change))
    return out


def loop_set(d: str, key: str, value: str) -> bool:
    """Write a key to every copy of loop.yaml this loop has; False when any could not be written (the others still are).
    The list is read in full first: writing while loop_dirs still reads loop.yaml would race."""
    ok = True
    for x in loop_dirs(d):
        try:
            kvfile.write_key(loop_yaml(x), key, value)
        except OSError:
            ok = False
    return ok


def find_loop_dir(change: str, d: Optional[str] = None) -> Optional[str]:
    """The start worktree's change directory of <change>'s loop, found from any worktree of the repository. When the
    start worktree is gone (a cleanup that removed it and then stopped), the first copy found stands in for it, so the
    same cleanup can be run again."""
    out = proc.run(["git", "-C", d or os.getcwd(), "worktree", "list", "--porcelain"]).stdout
    first = None
    for line in out.split("\n"):
        if not line.startswith("worktree "):
            continue
        if not os.path.isfile(loop_yaml(change_dir(line[9:], change))):
            continue
        first = first or change_dir(line[9:], change)
        kv = load_loop(change_dir(line[9:], change))
        start = kv.value("start")
        impl = kv.value(session_sec(start) + ".worktree") if start else kv.value("implementer.worktree")
        if impl and os.path.isfile(loop_yaml(change_dir(impl, change))):
            return change_dir(impl, change)
    return first


def find_any_loop(change: str, d: Optional[str] = None) -> Optional[str]:
    """The first change directory of <change> holding a loop.yaml, in any worktree of the repository."""
    out = proc.run(["git", "-C", d or os.getcwd(), "worktree", "list", "--porcelain"]).stdout
    for line in out.split("\n"):
        if line.startswith("worktree ") and os.path.isfile(loop_yaml(change_dir(line[9:], change))):
            return change_dir(line[9:], change)
    return None


def newest_in(d: str) -> Optional[str]:
    """The record with the highest number in one directory."""
    try:
        names = sorted(os.listdir(d))
    except OSError:
        return None
    best, bn = None, -1
    for name in names:
        m = RECORD.fullmatch(name)
        if m and int(m.group(1)) > bn and os.path.exists(d + "/" + name):
            best, bn = d + "/" + name, int(m.group(1))
    return best


def newest_in_loop(d: str) -> Optional[str]:
    """The newest record across the whole loop."""
    best, bn = None, -1
    for x in loop_dirs(d):
        f = newest_in(x)
        if f is not None and int(os.path.basename(f)[:2]) > bn:
            best, bn = f, int(os.path.basename(f)[:2])
    return best


def stage_counts(d: str) -> Dict[str, int]:
    """How many records each stage has written in the loop, across its worktrees, each real directory once (design
    D3): a stage's rounds and its round limit count these."""
    seen, counts = set(), {}  # type: set, Dict[str, int]
    for x in loop_dirs(d):
        real = os.path.realpath(x)
        if real in seen:
            continue
        seen.add(real)
        try:
            names = os.listdir(x)
        except OSError:
            continue
        for name in names:
            m = RECORD.fullmatch(name)
            if m and os.path.exists(x + "/" + name):
                counts[m.group(2)] = counts.get(m.group(2), 0) + 1
    return counts


def stage_worktree(loop: Loop, stage: str, mode: Optional[str] = None) -> str:
    """The worktree a stage works in (design D6): <start worktree>-<stage> when its worktree mode is new (mode, else the
    one loop.yaml records), else the start worktree. It never depends on the stage's name."""
    mode = loop.stages[stage].worktree if mode is None else mode
    start = loop.start_worktree
    return start + "-" + stage if mode == "new" and stage != loop.start else start


def branch_holder(any_wt: str, branch: str) -> Optional[str]:
    """The worktree git reports branch checked out in (design D6: it is never recorded); None when none has it.
    Raises HandoffError when git cannot list the worktrees, so an unknown holder is never taken for none."""
    r = proc.run(["git", "-C", any_wt, "worktree", "list", "--porcelain"])
    if r.returncode != 0:
        raise HandoffError("git could not list the worktrees of %s, so the worktree that has %s is unknown"
                           % (any_wt, branch))
    wt = None
    for line in r.stdout.split("\n"):
        if line.startswith("worktree "):
            wt = line[9:]
        elif line == "branch refs/heads/" + branch:
            return wt
    return None


def remove(main: str, wt: str) -> bool:
    """git worktree remove, passing git's output on."""
    r = proc.run(["git", "-C", main, "worktree", "remove", wt])
    print(r.stdout, end="", flush=True)
    print(r.stderr, end="", file=sys.stderr, flush=True)
    return r.returncode == 0
