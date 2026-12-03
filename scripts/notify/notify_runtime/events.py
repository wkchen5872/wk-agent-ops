"""Resolve an event key through the events.tsv data table."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re


@dataclass(frozen=True)
class Event:
    category: str = "unknown"
    template: str = "generic"
    reason: str = ""


def _rows(table: Path) -> list[list[str]]:
    try:
        data = table.read_bytes().decode("utf-8", "replace")
    except OSError:
        return []
    # `read` drops a last line without a newline; tabs are IFS whitespace, so runs collapse.
    return [re.split(r"\t+", line.strip("\t"), maxsplit=3) for line in data.split("\n")[:-1]]


def _find(rows: list[list[str]], key: str) -> Event | None:
    for row in rows:
        if row[0] == key:
            row = row + [""] * (4 - len(row))
            return Event(row[1], row[2] or "generic", row[3])
    return None


def lookup(table: Path, key: str) -> Event:
    """The first row for key, else the "<prefix>:*" row, else the generic default."""
    rows = _rows(table)
    event = _find(rows, key)
    if event is None and ":" in key:
        event = _find(rows, key.split(":", 1)[0] + ":*")
    event = event or Event()
    # The handoff loop is stopped until the user acts, so attention survives a missing row.
    if key == "handoff:attention":
        template = "handoff-attention" if event.template in ("-", "generic") else event.template
        event = Event("attention", template, event.reason)
    return event
