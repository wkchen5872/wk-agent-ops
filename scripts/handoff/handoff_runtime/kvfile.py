"""Two-level "key: value" files (roles.yaml, loop.yaml, records), read and written like kv.sh's kv_get and kv_set.

One deliberate difference from kv_set (design D5): values are written as they are; awk -v turned backslash
sequences such as \\t and \\n into control characters.
"""
from __future__ import annotations

import os
import tempfile
from typing import Dict, List, Optional, Tuple

# awk's [[:space:]]
_SPACE = " \t\n\v\f\r"


def _lines(text: str) -> List[str]:
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return lines


class KV:
    """A parsed file. get() answers like kv_get: the value, "" for a key with no value, None when absent."""

    def __init__(self, text: str = "", path: str = ""):
        self.path = path
        self._top: Dict[str, str] = {}
        self._nested: Dict[Tuple[str, str], str] = {}
        cur = ""
        for raw in _lines(text):
            line = raw.lstrip(_SPACE)
            if line == "" or line.startswith("#"):
                continue
            n = line.find(":")
            if n < 0:
                continue
            k, v = line[:n], line[n + 1:]
            if v.startswith(" "):
                v = v[1:]
            if raw[0] in _SPACE:
                if cur:
                    self._nested.setdefault((cur, k), v)
            else:
                cur = k if v == "" else ""
                self._top.setdefault(k, v)

    def get(self, path: str) -> Optional[str]:
        if "." in path:
            # A key holds no dot; a section name may (a custom role such as codex.impl).
            sec, key = path.rsplit(".", 1)
            v = self._nested.get((sec, key)) if sec else self._top.get(key)
        else:
            v = self._top.get(path)
        if v is not None and len(v) >= 2 and v[0] == '"' and v[-1] == '"':
            v = v[1:-1]
        return v

    def value(self, path: str) -> str:
        """The value, with an absent key read as "" (like "$(kv_get ...)")."""
        return self.get(path) or ""

    def keys(self) -> List[str]:
        """The top-level keys in file order, section names included."""
        return list(self._top)

    def section(self, name: str) -> Dict[str, str]:
        """Every key under the section, each read as get("<name>.<key>") reads it."""
        return {k: self.value(name + "." + k) for (s, k) in self._nested if s == name}


def load(path: str) -> KV:
    try:
        with open(path, encoding="utf-8", errors="surrogateescape") as f:
            return KV(f.read(), path)
    except OSError:
        return KV(path=path)


def write_key(path: str, key_path: str, value: str) -> None:
    """kv_set: replace the key's value in place, or add the key (and its section) where kv_set would.

    Writes through a temporary file next to the file and os.replace; raises OSError when that fails.
    """
    sec, key = ("", key_path)
    if "." in key_path:
        sec, key = key_path.rsplit(".", 1)
    emit = (key + ": " + value) if sec == "" else ("  " + key + ": " + value)
    try:
        with open(path, encoding="utf-8", errors="surrogateescape") as f:
            text = f.read()
    except FileNotFoundError:
        text = ""
    out: List[str] = []
    insec = done = False
    for line in _lines(text):
        indented = line[:1] != "" and line[0] in _SPACE
        stripped = line.lstrip(_SPACE)
        n = stripped.find(":")
        k = stripped[:n] if n >= 0 else ""
        if not indented and n >= 0:
            if insec and not done:
                out.append(emit)
                done = True
            insec = sec != "" and k == sec and stripped[n + 1:].strip(_SPACE) == ""
            if sec == "" and k == key and not done:
                out.append(emit)
                done = True
                continue
        elif indented and insec and k == key and not done:
            out.append(emit)
            done = True
            continue
        out.append(line)
    if not done:
        if sec != "" and not insec:
            out.append(sec + ":")
        out.append(emit)
    fd, tmp = tempfile.mkstemp(prefix=os.path.basename(path) + ".", dir=os.path.dirname(path) or ".")
    with os.fdopen(fd, "w", encoding="utf-8", errors="surrogateescape") as f:
        f.write("\n".join(out) + "\n")
    os.replace(tmp, path)
