"""The Herdr desktop app: a new space in the directory, its tab running the agent."""
from __future__ import annotations

import dataclasses
import json

from .. import AgentError, proc
from ..agents import AGENTS, Launch


def open(agent: str, launch: Launch, cwd: str, name: str, prompt: str) -> None:
    # With a task the app appends the prompt to the command line itself (task_follows).
    argv = AGENTS[agent].argv(dataclasses.replace(launch, task_follows=bool(prompt), prompt=""))
    args = ["herdr-app", "do", "space.new", "--name", name, "--folder", cwd, "--tab", name,
            "--argv", json.dumps(argv, separators=(",", ":"), ensure_ascii=False)]
    r = proc.run(args + (["--task", prompt] if prompt else []), merge_stderr=True)
    if r.returncode != 0:
        raise AgentError("the Herdr app could not open %s: %s" % (cwd, r.stdout.strip() or "no answer"))
