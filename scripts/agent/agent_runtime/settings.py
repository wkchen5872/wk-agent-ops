"""Model, effort and provider for an agent: command line, then the settings file, then built-in defaults (design D5)."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Dict, Optional

from . import AgentError
from .agents import AGENTS

PATH = os.path.expanduser("~/.config/wk-workflow/agent-start.json")
DEFAULT_EFFORT = "medium"


@dataclass(frozen=True)
class Settings:
    model: str
    effort: str
    provider: str = ""


def _load(path: str) -> Dict[str, object]:
    """The settings file as {"effort": str, "agents": {name: {key: str}}}; {} when it does not exist."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as e:
        raise AgentError("cannot read %s: %s" % (path, e))
    agents = data.get("agents", {}) if isinstance(data, dict) else None
    ok = (isinstance(agents, dict) and isinstance(data.get("effort", ""), str)
          and all(isinstance(a, dict) and all(isinstance(v, str) for v in a.values()) for a in agents.values()))
    if not ok:
        raise AgentError('%s must look like {"effort": "medium", "agents": {"claude": {"model": "opus"}}}' % path)
    return data


def choose(agent: str, model: Optional[str], effort: Optional[str], path: str = PATH) -> Settings:
    """The values agent starts with. Pi's --model is <provider>/<model>. Raises AgentError for an unknown agent,
    an unreadable settings file, or a value nothing provides."""
    if agent not in AGENTS:
        raise AgentError("unknown agent %s; choose one of %s" % (agent, ", ".join(AGENTS)))
    data = _load(path)
    mine = data.get("agents", {}).get(agent, {})
    effort = effort or data.get("effort") or DEFAULT_EFFORT
    provider = mine.get("provider", "")
    if agent == "pi" and model and "/" in model:
        provider, model = model.split("/", 1)
    model = model or mine.get("model") or AGENTS[agent].default_model(effort)
    if agent == "pi" and not (provider and model):
        raise AgentError("pi needs a provider and model: pass --model <provider>/<model>, or set agents.pi.provider "
                         "and agents.pi.model in %s" % path)
    return Settings(model, effort, provider)
