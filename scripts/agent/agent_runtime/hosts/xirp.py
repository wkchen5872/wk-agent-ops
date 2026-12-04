"""Xirp: a session in the directory running the agent, with the prompt as its goal (Xirp requires one)."""
from __future__ import annotations

import json

from .. import AgentError, proc
from ..agents import Launch

# The option session:create takes the effort as. Xirp cannot run agy.
EFFORT_KEYS = {"claude": "effort", "codex": "reasoning_effort", "pi": "thinking"}


def project_id(path: str) -> str:
    """The ID of the Xirp project registered at path, or "". Raises AgentError when Xirp cannot answer."""
    r = proc.run(["xirp", "project", "list", "--json"])
    if r.returncode != 0:
        raise AgentError("xirp project list failed: %s" % ((r.stderr or r.stdout).strip() or "exit %d" % r.returncode))
    try:
        projects = json.loads(r.stdout)
    except ValueError:
        raise AgentError("xirp project list did not answer JSON: " + r.stdout.strip())
    if isinstance(projects, dict):
        projects = list(projects.values())
    for p in projects if isinstance(projects, list) else []:
        if isinstance(p, dict) and p.get("path") == path and isinstance(p.get("id"), str):
            return p["id"]
    return ""


def refusal(agent: str, prompt: str) -> str:
    """Why Xirp cannot open this, checked before any branch or worktree changes; "" when it can."""
    if agent not in EFFORT_KEYS:
        return "Xirp cannot run %s; use --host herdr or herdr-app" % agent
    if not prompt.strip():
        return "Xirp needs --prompt: it cannot open a session without a first message"
    return ""


def open(agent: str, launch: Launch, cwd: str, name: str, prompt: str, project: str = "") -> None:
    options = {"model": launch.model, EFFORT_KEYS[agent]: launch.effort}
    options.update({k: v for k, v in (("profile", launch.profile), ("provider", launch.provider)) if v})
    # session:create takes the directory as a placement; it refuses the earlier worktreePath as an unknown parameter.
    body = {"projectId": project, "placement": {"kind": "directory", "path": cwd}, "customName": name, "goal": prompt,
            "background": False, "agent": {"agentName": agent, "options": options}}
    r = proc.run(["xirp", "api", "send", "session:create", "--json", json.dumps(body, ensure_ascii=False)],
                 merge_stderr=True)
    if r.returncode != 0:
        raise AgentError("Xirp could not open a session in %s: %s" % (cwd, r.stdout.strip() or "no answer"))
