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
