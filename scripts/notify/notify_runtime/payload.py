"""Read hook payload fields with the meaning of `jq -r '.a // .b // empty'`."""

from __future__ import annotations

import json


class JqError(Exception):
    """A path that jq rejects, such as indexing a string; the whole query is then empty."""


def load(text: str) -> object:
    """The payload, or None when stdin is empty or not one JSON document (jq prints nothing)."""
    try:
        return json.loads(text)
    except ValueError:
        return None


def truthy(value: object) -> bool:
    return value is not None and value is not False


def index(value: object, key: str | int) -> object:
    """jq `.key` or `.[n]`: null stays null, a missing key is null, a wrong type is an error."""
    if value is None:
        return None
    if isinstance(key, str) and isinstance(value, dict):
        return value.get(key)
    if isinstance(key, int) and isinstance(value, list):
        return value[key] if -len(value) <= key < len(value) else None
    raise JqError(key)


def text(value: object) -> str:
    """jq -r output as a shell command substitution keeps it (trailing newlines removed)."""
    if isinstance(value, str):
        result = value
    elif isinstance(value, (dict, list)):
        result = json.dumps(value, indent=2, ensure_ascii=False)
    else:
        result = json.dumps(value)
    return result.rstrip("\n")


def first(payload: object, *paths: tuple[str | int, ...]) -> str:
    """The first path whose value is neither null nor false, as jq -r text; '' when none."""
    try:
        for path in paths:
            value = payload
            for key in path:
                value = index(value, key)
            if truthy(value):
                return text(value)
    except JqError:
        pass
    return ""


def field(payload: object, *names: str) -> str:
    """`_json_str`: the first top-level field among names that is neither null nor false."""
    return first(payload, *((name,) for name in names))
