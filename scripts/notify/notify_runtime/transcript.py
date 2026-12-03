"""Claude Code session records: the open tool call, its result, and the latest model."""

from __future__ import annotations

import json
import os

TAIL = 400


def _same(a: object, b: object) -> bool:
    """jq equality: true is not 1."""
    return isinstance(a, bool) == isinstance(b, bool) and a == b


def tail(path: str, count: int = TAIL) -> list[str]:
    """The last count lines, like `tail -n`; empty when the file cannot be read."""
    try:
        with open(path, "rb") as stream:
            stream.seek(0, os.SEEK_END)
            end = position = stream.tell()
            data = b""
            while position > 0 and data.count(b"\n") <= count:
                step = min(65536, position)
                position -= step
                stream.seek(position)
                data = stream.read(step) + data
    except OSError:
        return []
    if end == 0:
        return []
    lines = data.split(b"\n")
    if lines[-1] == b"":
        lines.pop()
    return [line.decode("utf-8", "replace") for line in lines[-count:]]


def _entries(lines: list[str]) -> list[object]:
    entries = []
    for line in lines:
        try:
            entries.append(json.loads(line))
        except ValueError:
            continue
    return entries


def _indexable(entries: list[object]) -> bool:
    """jq stops the whole record with an error at a line that is not an object or null."""
    return all(entry is None or isinstance(entry, dict) for entry in entries)


def _items(entries: list[object]) -> list[dict]:
    """Every object inside a `.message.content` array."""
    items = []
    for entry in entries:
        message = entry.get("message") if isinstance(entry, dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if isinstance(content, list):
            items.extend(item for item in content if isinstance(item, dict))
    return items


def _text(value: object) -> str:
    """jq string interpolation."""
    return value if isinstance(value, str) else json.dumps(value, separators=(",", ":"), ensure_ascii=False)


def readable(path: str) -> bool:
    return bool(path) and os.access(path, os.R_OK)


def pending_call(path: str) -> str | None:
    """"<id>\\t<tool name>" of the last tool call without a result; '' when every call has one.

    None when the record cannot be read.
    """
    if not readable(path):
        return None
    entries = _entries(tail(path))
    if not _indexable(entries):
        return None
    items = _items(entries)
    done = [item.get("tool_use_id") for item in items if item.get("type") == "tool_result"]
    open_calls = [item for item in items if item.get("type") == "tool_use"
                  and not any(_same(item.get("id"), result) for result in done)]
    if not open_calls:
        return ""
    call = open_calls[-1]
    name = call.get("name")
    return _text(call.get("id")) + "\t" + _text(name if name is not None and name is not False else "")


def has_result(path: str, call_id: str) -> bool:
    """A tool_result for call_id anywhere in the record, matched structurally."""
    needle = call_id.encode()
    try:
        with open(path, "rb") as stream:
            lines = [line.decode("utf-8", "replace") for line in stream if needle in line]
    except OSError:
        return False
    entries = _entries(lines)
    return _indexable(entries) and any(
        item.get("type") == "tool_result" and _same(item.get("tool_use_id"), call_id) for item in _items(entries))


def last_model(path: str) -> str:
    """The newest real assistant model in the record; '' when there is none."""
    if not readable(path):
        return ""
    models = []
    for entry in _entries(tail(path)):
        if isinstance(entry, dict) and entry.get("type") == "assistant":
            message = entry.get("message")
            model = message.get("model") if isinstance(message, dict) else None
            if isinstance(model, str) and not model.startswith("<"):
                models.append(model)
    return models[-1] if models else ""
