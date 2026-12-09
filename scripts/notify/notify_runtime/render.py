"""Message templates: {name} substitution only, no evaluation, conditions, or loops."""

from __future__ import annotations

import os
from pathlib import Path
import re

PARAMS = frozenset((
    "title_suffix tool model_suffix model_family_suffix project time tag message reason request_tool"
    " delay agent change round stage target commit next detail"
).split())
_PLACEHOLDER = re.compile(r"\{([a-z_]+)\}")
_PLACEHOLDERS_ONLY = re.compile(r"[ \t\n\v\f\r]*(\{[a-z_]+\}[ \t\n\v\f\r]*)+")


def escape(value: str) -> str:
    """Telegram legacy Markdown treats these characters as markup inside values."""
    for character in "_*`[":
        value = value.replace(character, "\\" + character)
    return value


def render_line(line: str, values: dict[str, str]) -> str:
    """One left-to-right pass, so a substituted value is never scanned again."""
    def substitute(match: re.Match) -> str:
        name = match.group(1)
        return escape(values.get(name, "")) if name in PARAMS else match.group(0)
    return _PLACEHOLDER.sub(substitute, line)


def render_text(text: str, values: dict[str, str]) -> str:
    lines = []
    for line in text.split("\n"):
        rendered = render_line(line, values)
        # A line made only of placeholders that rendered empty is dropped.
        if _PLACEHOLDERS_ONLY.fullmatch(line) and not re.sub(r"[ \t\n\v\f\r]", "", rendered):
            continue
        lines.append(rendered)
    return "\n".join(lines).rstrip("\n")


def _read(path: Path) -> str:
    try:
        return path.read_bytes().decode("utf-8", "replace").rstrip("\n")
    except OSError:
        return ""


def template_file(name: str, builtin_dir: Path, user_dir: Path) -> Path | None:
    """The user template when it is a non-empty readable file; otherwise the built-in one."""
    if not re.fullmatch(r"[a-z0-9-]+", name):
        return None
    user = user_dir / f"{name}.md"
    try:
        if user.stat().st_size > 0 and os.access(user, os.R_OK):
            return user
    except OSError:
        pass
    builtin = builtin_dir / f"{name}.md"
    return builtin if os.access(builtin, os.R_OK) else None


def render(name: str, builtin_dir: Path, user_dir: Path, values: dict[str, str]) -> str | None:
    """The rendered template, or None when neither a user nor a built-in template is usable."""
    path = template_file(name, builtin_dir, user_dir)
    if path is None:
        return None
    text = _read(path)
    builtin = builtin_dir / f"{name}.md"
    if not text and path != builtin:
        if not os.access(builtin, os.R_OK):
            return None
        text = _read(builtin)
    return render_text(text, values)
