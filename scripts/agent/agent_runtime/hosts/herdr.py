"""herdr: a new tab in the directory, the agent started in its pane, then the prompt sent."""
from __future__ import annotations

import dataclasses
import json
import os
import re
import time

from .. import AgentError, proc
from ..agents import AGENTS, Launch


def _call(*args: str):
    session = os.environ.get("HERDR_SESSION", "") if os.environ.get("HERDR_ENV") == "1" else ""
    return proc.run(["herdr"] + (["--session", session] if session else []) + list(args), merge_stderr=True)


def _fail(what: str, r) -> AgentError:
    return AgentError("herdr could not %s: %s" % (what, r.stdout.strip() or "no answer"))


def open(agent: str, launch: Launch, cwd: str, name: str, prompt: str) -> None:
    r = _call("tab", "create", "--cwd", cwd, "--label", name)
    if r.returncode != 0:
        raise _fail("open a tab in " + cwd, r)
    try:
        pane = json.loads(r.stdout)["result"]["root_pane"]["pane_id"]
    except (ValueError, KeyError, TypeError):
        raise AgentError("herdr did not say which pane it opened: " + r.stdout.strip())
    # herdr starts the program itself (--kind), so only the arguments after it. Agent names must match
    # [a-z][a-z0-9_-]{0,31}; they are labels only.
    label = re.sub(r"[^a-z0-9_-]+", "-", name.lower()).strip("-")[:32] or agent
    args = AGENTS[agent].argv(dataclasses.replace(launch, prompt=""))[1:]
    waited = 0
    while True:
        r = _call("agent", "start", label, "--kind", agent, "--pane", pane, "--", *args)
        # The new tab's shell may still be starting.
        if r.returncode == 0 or "agent_pane_busy" not in r.stdout or waited >= 10:
            break
        time.sleep(1)
        waited += 1
    if r.returncode != 0:
        raise _fail("start %s in pane %s" % (agent, pane), r)
    if prompt:
        r = _call("agent", "prompt", pane, prompt)
        if r.returncode != 0:
            raise _fail("send the prompt to pane " + pane, r)
