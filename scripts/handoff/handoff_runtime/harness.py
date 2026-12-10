"""What differs between the agent CLIs a role runs (design D7). Nothing outside this module and pi.py names a harness.

A new harness is one Harness subclass and its entry in HARNESSES.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Tuple

from agent_runtime.agents import AGENTS, Launch

from . import HandoffError, kvfile
from .jsonvalues import items, json_values
from .kvfile import KV
from .model import HOST_NAMES, RoleTemplate, check_line, role_of, stage_names, template_sec


def hook_registered(path: str) -> bool:
    """handoff-route is a Stop hook in that settings file
    (jq -e '[.hooks.Stop[]?.hooks[]? | select((.command // "") | test("handoff-route"))] | length > 0')."""
    try:
        with open(path, encoding="utf-8", errors="surrogateescape") as f:
            values, ok = json_values(f.read())
    except OSError:
        return False
    found = False
    for v in values:
        stop = v.get("hooks") if isinstance(v, dict) else None
        stop = stop.get("Stop") if isinstance(stop, dict) else None
        found = False
        for h in (h for e in items(stop) if isinstance(e, dict) for h in items(e.get("hooks"))):
            if h is not None and not isinstance(h, dict):
                return False
            c = h.get("command") if h is not None else None
            c = "" if c is None or c is False else c
            if not isinstance(c, str):
                return False
            found = found or "handoff-route" in c
    return ok and bool(values) and found


class Harness:
    name = ""
    tool = ""            # the tool name a role's prompt names as its launch tool
    xirp_effort_key = ""  # the option Xirp's session:create takes the effort as
    fields: Tuple[str, ...] = ()  # template fields it needs besides harness, model, effort, name and prompt
    takes_profile = False  # a Codex configuration profile (~/.codex/<profile>.config.toml)
    waits_until_idle = False
    # Can be a design loop's author: Pi records are checked against a role template, and an author has none.
    can_author = True

    @property
    def herdr_integration(self) -> str:
        return self.name

    def argv(self, t: RoleTemplate, name: str, worktree: str) -> List[str]:
        """The agent's command line, program first."""
        return AGENTS[self.name].argv(Launch(t.model, t.effort, name, worktree, t.provider, t.profile,
                                             t.host == "herdr-app"))

    def check_template(self, t: RoleTemplate, sec: str) -> None:
        """The harness's own template rules, once the shared ones passed."""
        for k in ("provider", "billing"):
            if getattr(t, k):
                raise HandoffError("%s template sets %s, which only Pi supports" % (sec, k))

    def ready(self, t: RoleTemplate, role: str, main: str) -> None:
        """Everything the agent needs before the role opens; raises HandoffError with what is missing."""

    def alone_model(self, t: RoleTemplate, role: str) -> str:
        """The --model agent-start opens the role alone with (handoff-start --role), once the checks agent-start cannot
        make passed; raises HandoffError with the reason."""
        return t.model

    def worktree_error(self, t: RoleTemplate, worktree: str, main: str) -> Optional[str]:
        """Why the agent would wait at a prompt in that worktree instead of starting; None when it starts."""
        return None

    def prepare_worktree(self, t: RoleTemplate, worktree: str) -> Optional[str]:
        """What the agent needs in its worktree before it opens; returns a file it created there, which the loop then
        owns. Raises HandoffError when the worktree cannot be used."""
        return None

    def branch_error(self, repo: str, branch: str) -> Optional[str]:
        """Why an implementer of this harness cannot work on a checkout of branch; None when it can."""
        return None

    def role_worktree_error(self, t: RoleTemplate, path: str, commit: Optional[str], impl: str,
                            replaced: Optional[str]) -> Optional[str]:
        """Why handoff-set cannot give this role the worktree path, used as it is (commit None), first checked out at
        commit, or at a commit not known yet (""); impl is the implementer's worktree and replaced the old role's file
        that goes with its session. None when it can."""
        return None

    def record_check(self, loop: KV, sec: str, rec: KV) -> Optional[str]:
        """How a record differs from the template section sec it answers to; None when it matches."""
        return None

    def record_label(self, rec: KV) -> Optional[str]:
        """The agent label a record of this harness names itself; None when its records name none."""
        return None

    def agent_block(self) -> str:
        """The agent section handoff-write adds to a record written in this harness's session; "" for none."""
        return ""

    def check_trigger(self, roles: str) -> List[str]:
        """handoff-doctor's lines for what hands off when the agent stops."""
        return []

    def owned_file(self, loop: KV, sec: str, worktree: str) -> Optional[str]:
        """A file in worktree that the loop wrote for the role of template section sec and still holds what the loop
        wrote, so cleanup removes it with the loop; None when there is none."""
        return None

    def check_role(self, t: RoleTemplate, role: str, main: str) -> List[str]:
        """handoff-doctor's lines for a role whose template passed parse_template."""
        return [check_line("ok", "role", "%s: %s model %s at %s (model not verified)" % (role, self.name, t.model, t.effort))]


def _stop_hook_lines(roles: str, tool: str, settings: str,
                     registered: Callable[[str], bool] = hook_registered) -> List[str]:
    if registered(os.environ.get("HOME", "") + "/" + settings):
        return [check_line("ok", "harness", "%s: %s Stop hook registered" % (roles, tool))]
    return [check_line("fail", "harness", "%s: handoff-route is not a Stop hook in ~/%s (run scripts/handoff/install.sh)" % (roles, settings))]


class Claude(Harness):
    name, tool, xirp_effort_key = "claude", "Claude Code", "effort"

    def check_trigger(self, roles: str) -> List[str]:
        return _stop_hook_lines(roles, self.tool, ".claude/settings.json")


class Codex(Harness):
    name, tool, xirp_effort_key = "codex", "Codex", "reasoning_effort"
    takes_profile = True

    def check_trigger(self, roles: str) -> List[str]:
        return _stop_hook_lines(roles, self.tool, ".codex/hooks.json") + [check_line(
            "warn", "harness", '%s: codex hook trust cannot be checked from outside Codex; confirm "Agent 交接派送" is trusted '
            "and enabled in /hooks" % roles)]


class Pi(Harness):
    name, tool, xirp_effort_key = "pi", "Pi", "thinking"
    fields = ("provider", "billing")
    can_author = False

    # pi is imported where it is used: it runs git and pi, and prompts imports this module without them.
    def check_template(self, t: RoleTemplate, sec: str) -> None:
        from . import pi
        pi.check_template(t, sec)

    def ready(self, t: RoleTemplate, role: str, main: str) -> None:
        from . import pi
        pi.ready(t, role, main)

    def alone_model(self, t: RoleTemplate, role: str) -> str:
        from . import pi
        pi.verify(role, t.provider, t.model, t.effort, t.billing)
        return t.provider + "/" + t.model

    def worktree_error(self, t: RoleTemplate, worktree: str, main: str) -> Optional[str]:
        from . import pi
        return None if pi.worktree_ready(worktree, main) else "the Pi trigger would not trust %s (its loop.yaml does not list it)" % worktree

    def prepare_worktree(self, t: RoleTemplate, worktree: str) -> Optional[str]:
        from . import pi
        return pi.prepare(t, worktree)

    def branch_error(self, repo: str, branch: str) -> Optional[str]:
        from . import pi
        return pi.branch_error(repo, branch)

    def role_worktree_error(self, t: RoleTemplate, path: str, commit: Optional[str], impl: str,
                            replaced: Optional[str]) -> Optional[str]:
        from . import pi
        return pi.role_worktree_error(t, path, commit, impl, replaced)

    def record_check(self, loop: KV, sec: str, rec: KV) -> Optional[str]:
        from . import pi
        return pi.record_check(loop, sec, rec)

    def agent_block(self) -> str:
        from . import pi
        return pi.agent_block()

    def record_label(self, rec: KV) -> Optional[str]:
        """"Pi / <provider>/<model> / <effort> / 訂閱|API|unknown", from the agent block handoff-write writes."""
        def known(k: str) -> str:
            v = rec.get("agent." + k)
            return "unknown" if v is None else v
        b = rec.value("agent.billing")
        b = {"subscription": "訂閱", "api": "API"}.get(b, b or "unknown")
        return "Pi / %s/%s / %s / %s" % (known("provider"), known("model"), known("effort"), b)

    def check_trigger(self, roles: str) -> List[str]:
        from . import pi
        if os.path.isfile(pi.extension()):
            return [check_line("ok", "harness", "%s: Pi trigger %s installed" % (roles, pi.extension()))]
        return [check_line("fail", "harness", "%s: the Pi handoff trigger %s is not installed; run scripts/handoff/install.sh" % (roles, pi.extension()))]

    def check_role(self, t: RoleTemplate, role: str, main: str) -> List[str]:
        """The model, credential, billing and trust."""
        from . import pi
        if not pi.repo_trusted(main):
            return [check_line("fail", "role", "%s: Pi does not trust %s yet; open Pi in that directory and run /trust" % (role, main))]
        try:
            warning = pi.verify(role, t.provider, t.model, t.effort, t.billing, warn=True)
        except HandoffError as e:
            return [check_line("fail", "role", str(e))]
        return [check_line("ok", "role", "%s: pi %s/%s at %s verified" % (role, t.provider, t.model, t.effort))] + (
            [check_line("warn", "role", warning)] if warning else [])

    def owned_file(self, loop: KV, sec: str, worktree: str) -> Optional[str]:
        """The .pi/settings.json the loop wrote for the role."""
        from . import pi
        return pi.settings_owned(loop, sec, worktree)


def _agy_hook_registered(path: str) -> bool:
    try:
        with open(path, encoding="utf-8", errors="surrogateescape") as f:
            values, ok = json_values(f.read())
    except OSError:
        return False
    if not ok or len(values) != 1 or not isinstance(values[0], dict):
        return False
    return any(
        isinstance(h, dict) and isinstance(h.get("command"), str) and "handoff-route" in h["command"]
        for group in values[0].values() if isinstance(group, dict) and isinstance(group.get("Stop"), list)
        for h in group["Stop"]
    )


class Agy(Harness):
    name, tool = "agy", "Antigravity"
    waits_until_idle = True

    @property
    def herdr_integration(self) -> str:
        return "antigravity-cli"

    def check_template(self, t: RoleTemplate, sec: str) -> None:
        super().check_template(t, sec)
        if t.host == "xirp":
            raise HandoffError("%s template cannot run agy on xirp; use herdr or herdr-app" % sec)

    def check_trigger(self, roles: str) -> List[str]:
        return _stop_hook_lines(roles, self.tool, ".gemini/config/hooks.json", _agy_hook_registered)


HARNESSES: Dict[str, Harness] = {h.name: h for h in (Claude(), Codex(), Pi(), Agy())}

# How a notice names the agent Xirp reports as currentAgent; any other agent keeps its name.
_XIRP_LABELS = {"claude": "Claude", "codex": "Codex"}


def xirp_label(agent: str) -> str:
    return _XIRP_LABELS.get(agent, agent)


def argv(t: RoleTemplate, name: str, worktree: str) -> List[str]:
    h = HARNESSES.get(t.harness)
    if h is None:
        raise HandoffError("unsupported harness: %s" % t.harness)
    return h.argv(t, name, worktree)


@dataclass(frozen=True)
class Override:
    """A role override with model and effort, and provider and billing for Pi."""

    harness: str
    model: str
    effort: str
    provider: str = ""
    billing: str = ""


OVERRIDE_FORMAT = "claude|codex|agy:<model>:<effort> or pi:<provider>/<model>:<effort>:<billing>"
_OVERRIDE = re.compile(r"(claude|codex|agy):[^:]+:[^:]+|pi:[^:/]+/[^:/]+:[^:]+:[^:]+")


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
    t = RoleTemplate.from_kv(kv, sec)
    h = HARNESSES.get(t.harness)
    missing = [k for k in ("harness", "model", "effort", "name", "prompt") + (h.fields if h else ())
               if not getattr(t, k)]
    if missing:
        raise HandoffError("%s template is missing: %s" % (sec, " ".join(missing)))
    if h is None:
        raise HandoffError("%s template harness must be one of %s, got '%s'" % (sec, ", ".join(HARNESSES), t.harness))
    if t.host not in HOST_NAMES:
        raise HandoffError("%s host must be one of %s, got '%s'" % (sec, ", ".join(HOST_NAMES), t.host))
    check_template(t, sec)
    if t.worktree not in ("", "shared", "new"):
        raise HandoffError("%s worktree must be shared or new, got '%s'" % (sec, t.worktree))
    return t


def shared_worktree_error(kv: KV, secs: List[str]) -> Optional[str]:
    """A worktree holds one Pi role (design decisions 1, 2, 8): the start stage's (secs[0]), plus every other stage's
    (secs[1:]) not in a worktree of its own. secs are the stages' sections in kv (roles scratch or loop.yaml)."""
    shared = [role_of(sec) for i, sec in enumerate(secs) if kv.value(sec + ".harness") == "pi"
              and (i == 0 or kv.value(sec + ".worktree") != "new")]
    if len(shared) < 2:
        return None
    return ("Pi roles %s would share the start worktree; a worktree holds one Pi role, so set worktree: new for the "
            "later Pi stage (in .agent-handoff/workflows.yaml, or with handoff-set --worktree new)" % " and ".join(shared))


def design_pi_error(kv: KV, secs: List[str]) -> Optional[str]:
    """Every stage of a design loop works in the author's checkout, which holds one Pi role: secs are the opened stages'
    sections in kv."""
    pis = [role_of(sec) for sec in secs if kv.value(sec + ".harness") == "pi"]
    if len(pis) < 2:
        return None
    return ("Pi roles %s would share the author's checkout; every stage of a design loop works there and a worktree holds "
            "one Pi role, so use another harness for all but one of them" % " and ".join(pis))


def loop_secs(kv: KV) -> List[str]:
    """The template sections of loop.yaml's stages, start stage first (shared_worktree_error's order)."""
    start = kv.value("start")
    return [template_sec(s) for s in [start] + [n for n in stage_names(kv) if n != start] if s]


def record_section(loop_path: str, rec_path: str) -> str:
    """The template section a record answers to. handoff-set keeps the template it replaces as
    template_<stage>_until_<NN> for the records numbered below NN; later records use the current one."""
    sec, n = template_sec(kvfile.load(rec_path).value("role")), int(os.path.basename(rec_path)[:2])
    try:
        with open(loop_path, encoding="utf-8", errors="surrogateescape") as f:
            lines = f.read().split("\n")
    except OSError:
        lines = []
    until = re.compile(re.escape(sec) + r"_until_([0-9]{2}):[ \t\n\v\f\r]*")
    for k in sorted(m.group(1) for m in map(until.fullmatch, lines) if m):
        if int(k) > n:
            return "%s_until_%s" % (sec, k)
    return sec


def record_check(loop_path: str, rec_path: str) -> Optional[str]:
    """How a record differs from the template it answers to (Harness.record_check); None when it matches."""
    sec, loop = record_section(loop_path, rec_path), kvfile.load(loop_path)
    h = HARNESSES.get(loop.value(sec + ".harness"))
    return h.record_check(loop, sec, kvfile.load(rec_path)) if h else None


def record_label(rec_path: str) -> Optional[str]:
    """The agent label of a record whose harness names its agent in the record (Harness.record_label), else None."""
    rec = kvfile.load(rec_path)
    h = HARNESSES.get(rec.value("agent.harness"))
    return h.record_label(rec) if h else None


def agent_block() -> str:
    """The agent section of a record written in the current session (Harness.agent_block), or ""."""
    return "".join(h.agent_block() for h in HARNESSES.values())


def owned_files(loop_path: str, worktree: str) -> Optional[str]:
    """The first file in worktree a role's harness owns (Harness.owned_file), across the roles of loop.yaml."""
    loop = kvfile.load(loop_path)
    for sec in map(template_sec, stage_names(loop)):
        h = HARNESSES.get(loop.value(sec + ".harness"))
        f = h.owned_file(loop, sec, worktree) if h else None
        if f:
            return f
    return None


def cleanup_files(loop_path: str, worktree: str) -> None:
    """Remove the file owned_files names, and its directory once empty."""
    f = owned_files(loop_path, worktree)
    if f is None:
        return
    try:
        os.remove(f)
    except OSError:
        pass
    try:
        os.rmdir(os.path.dirname(f))
    except OSError:
        pass
    print("Removed " + f)
