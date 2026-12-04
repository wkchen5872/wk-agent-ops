"""The agents a session can run: each one's command line and built-in default model."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Callable, Dict, List


@dataclass(frozen=True)
class Launch:
    model: str
    effort: str
    name: str = ""
    worktree: str = ""
    provider: str = ""      # pi
    profile: str = ""       # codex
    task_follows: bool = False  # the host appends the prompt as the last argument (herdr-app with a task)
    prompt: str = ""        # the first message, carried by the command line itself (started in place)


@dataclass(frozen=True)
class Agent:
    argv: Callable[[Launch], List[str]]          # the command line, program first
    default_model: Callable[[str], str]          # by effort; "" when there is none


def _claude(x: Launch) -> List[str]:
    return ["claude", "--model", x.model, "--effort", x.effort, "--name", x.name] + ([x.prompt] if x.prompt else [])


def _codex(x: Launch) -> List[str]:
    return (["codex", "-m", x.model, "-c", "model_reasoning_effort=" + x.effort] + (["-p", x.profile] if x.profile else [])
            + ([x.prompt] if x.prompt else []))


def _pi(x: Launch) -> List[str]:
    return ["pi", "--provider", x.provider, "--model", x.model, "--thinking", x.effort] + ([x.prompt] if x.prompt else [])


def _agy(x: Launch) -> List[str]:
    settings = json.dumps({"trustedWorkspaces": [os.path.realpath(x.worktree)]}, separators=(",", ":"))
    args = ["agy", "--model", x.model, "--effort", x.effort, "--settings", settings]
    if x.task_follows:
        # Herdr app appends its task as the last argument, which agy accepts only after -i.
        args.append("-i")
    elif x.prompt:
        args += ["-i", x.prompt]
    return args


AGENTS: Dict[str, Agent] = {
    "claude": Agent(_claude, lambda effort: "opus"),
    "codex": Agent(_codex, lambda effort: "gpt-6.2-sol"),
    "pi": Agent(_pi, lambda effort: ""),
    # agy's model IDs carry the effort (gemini-4-hydrogen-low|medium|high|xhigh).
    "agy": Agent(_agy, lambda effort: "gemini-4-hydrogen-" + effort),
}
