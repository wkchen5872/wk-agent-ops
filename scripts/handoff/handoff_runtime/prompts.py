"""Role names and prompts from their templates: placeholders, the launch line, and switching a template to another tool."""
from __future__ import annotations

import re
from typing import Optional

from . import kvfile
from .harness import HARNESSES, parse_override

HANDOFF_WRITE_REL = ".agents/skills/agent-handoff/scripts/handoff-write"
# Skills the bundled role templates call inside a prompt, after its leading call. Only these are switched there, so
# literal paths and variables such as /tmp or $branch stay as written.
EMBEDDED_SKILLS = ("git-commit-writer",)


def author(harness: str, model: str) -> str:
    """Tells a role the tool and template model it was launched with, and that its GitHub replies and reports end
    with the trailer its skill defines. The template model is launch information only."""
    h = HARNESSES.get(harness)
    return ("這個角色啟動時的工具是 %s、範本 model 是 %s（啟動資訊，以寫入當下所知的 model 為準）。"
            "GitHub 回覆與報告的結尾，依所用 skill 的 trailer 規則寫署名。" % (h.tool if h else harness, model))


def render(text: str, change: str, head: str, round: str, report: str,
           harness: Optional[str] = None, model: Optional[str] = None) -> str:
    """The template with its placeholders filled; {author} only when harness and model are given."""
    if harness is not None and model is not None:
        text = text.replace("{author}", author(harness, model))
    text = text.replace("{change}", change).replace("{head}", head).replace("{round}", round)
    text = text.replace("{handoff_write}", HANDOFF_WRITE_REL)
    # The report path goes in last, so placeholder-like text inside a file name stays as written.
    return text.replace("{report}", report)


def skill_prefix(text: str) -> str:
    """The longest skill prefix the text starts with (/skill: before /), whichever harness it was written for."""
    best = ""
    for h in HARNESSES.values():
        if text.startswith(h.skill_prefix) and len(h.skill_prefix) > len(best):
            best = h.skill_prefix
    return best


def _skill(harness: str, skill: str) -> Optional[str]:
    h = HARNESSES.get(harness)
    return h.skill(skill) if h else None


def retool(old: str, new: str, kind: str, text: str) -> str:
    """A session name that starts with "<old> - ", and the skill calls in a prompt, follow the new harness: the call
    the prompt starts with, and every later space-separated word that is exactly a call to one of EMBEDDED_SKILLS."""
    if kind == "name":
        return new + " - " + text[len(old) + 3:] if text.startswith(old + " - ") else text
    best = skill_prefix(text)
    skill = text[len(best):] if best else ""
    if re.match(r"[a-z0-9]", skill):
        text = _skill(new, skill) or text
    first, *rest = text.split(" ")
    words = [first]
    for word in rest:
        best = skill_prefix(word)
        if best and word[len(best):] in EMBEDDED_SKILLS:
            word = _skill(new, word[len(best):]) or ""
        words.append(word)
    return " ".join(words)


def apply_override(path: str, sec: str, override: str) -> None:
    """Set a role's harness, model, effort, provider and billing from an override the caller checked; when the
    harness changes, the template's name and prompt follow it (retool). Raises OSError when the file cannot be written."""
    o = parse_override(override)
    kv = kvfile.load(path)
    old = kv.value(sec + ".harness")
    for k, v in (("harness", o.harness), ("model", o.model), ("effort", o.effort), ("provider", o.provider),
                 ("billing", o.billing)):
        kvfile.write_key(path, sec + "." + k, '"%s"' % v if v or k not in ("provider", "billing") else "")
    if not old or old == o.harness:
        return
    for k in ("name", "prompt"):
        v = kv.get(sec + "." + k)
        if v is not None:
            kvfile.write_key(path, sec + "." + k, '"%s"' % retool(old, o.harness, k, v))
