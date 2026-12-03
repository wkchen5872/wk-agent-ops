"""Model names on the notification's tool line."""

from __future__ import annotations

import re

_CLAUDE_FAMILY_FIRST = re.compile(r"claude-([a-z]+)-([0-9]+)(-([0-9]{1,2}))?(-[0-9]{8})?")
_CLAUDE_VERSION_FIRST = re.compile(r"claude-([0-9]+)(-([0-9]{1,2}))?-([a-z]+)(-[0-9]{8})?")
_ALIASES = ("opus", "sonnet", "haiku", "fable")


def clean(model: str) -> str:
    """Drop a trailing "[...]" option suffix, keep only safe characters, cut to 64."""
    match = re.fullmatch(r"(.*)\[[^\]]*\]", model, re.S)
    if match:
        model = match.group(1)
    return re.sub(r"[^A-Za-z0-9._:/-]", "", model)[:64]


def suffixes(model: str) -> tuple[str, str]:
    """(model_suffix, model_family_suffix) for a cleaned model ID; both empty when unknown.

    Claude IDs read as "<Family> <major>[.<minor>]"; anything else is shown unchanged.
    """
    family = version = ""
    match = _CLAUDE_FAMILY_FIRST.fullmatch(model)
    if match:
        family, version = match.group(1), match.group(2) + (f".{match.group(4)}" if match.group(4) else "")
    else:
        match = _CLAUDE_VERSION_FIRST.fullmatch(model)
        if match:
            family, version = match.group(4), match.group(1) + (f".{match.group(3)}" if match.group(3) else "")
        elif model in _ALIASES:
            family = model
    if family:
        family = family[:1].upper() + family[1:]
        return f" ({family}{' ' + version if version else ''})", f" ({family})"
    if model:
        return f" ({model})", f" ({model})"
    return "", ""
