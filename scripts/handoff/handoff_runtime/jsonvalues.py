"""JSON read the way the bash runtime's jq filters read it, so ported checks answer the same."""
from __future__ import annotations

import json
import re
from typing import Any, List, Tuple


def json_values(text: str) -> Tuple[List[Any], bool]:
    """The JSON values in text one after another, as jq reads them; False when text does not parse to the end."""
    dec, values, i = json.JSONDecoder(), [], 0
    while True:
        i = re.compile(r"[ \t\r\n]*").match(text, i).end()
        if i == len(text):
            return values, True
        try:
            v, i = dec.raw_decode(text, i)
        except ValueError:
            return values, False
        values.append(v)


def jq_text(v: Any) -> str:
    """A value as jq's string interpolation and tostring write it."""
    return v if isinstance(v, str) else json.dumps(v, separators=(",", ":"), ensure_ascii=False)


def alt_empty(v: Any) -> str:
    """jq's "\\(v // "")": null and false read as ""."""
    return "" if v is None or v is False else jq_text(v)


def items(v: Any) -> List[Any]:
    """jq's .[]? : an array's elements or an object's values; nothing for anything else."""
    return v if isinstance(v, list) else list(v.values()) if isinstance(v, dict) else []


def raw_field(text: str, *keys: str) -> str:
    """"$(jq -r '.<k1>.<k2> // empty' <<<text 2>/dev/null)": each value's field; a value jq fails on prints nothing."""
    return _raw(text, keys, True)


def raw(text: str, *keys: str) -> str:
    """"$(jq -r '.<k1>.<k2>' <<<text 2>/dev/null)": as raw_field, but a missing field prints null (and false false)."""
    return _raw(text, keys, False)


def field(v: Any, *keys: str) -> Tuple[Any, bool]:
    """jq's .<k1>.<k2> on one value: (the value, True), or (None, False) where jq fails (indexing a non-object)."""
    for k in keys:
        if v is not None and not isinstance(v, dict):
            return None, False
        v = v.get(k) if v is not None else None
    return v, True


def raw_text(v: Any) -> str:
    """A value as jq -r prints it."""
    return v if isinstance(v, str) else json.dumps(v, indent=2, ensure_ascii=False)


def _raw(text: str, keys: Tuple[str, ...], alt: bool) -> str:
    values, _ = json_values(text)
    out = []
    for v in values:
        v, ok = field(v, *keys)
        if not ok:
            continue
        if not alt or (v is not None and v is not False):
            out.append(raw_text(v))
    return "\n".join(out).rstrip("\n")
