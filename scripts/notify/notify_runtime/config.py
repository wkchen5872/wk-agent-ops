"""Read and update the shell config shared with the deployed hook."""

from __future__ import annotations

import os
from pathlib import Path
import re
import shlex
import stat
import tempfile

from . import NotifyError, proc

CATEGORY_KEYS = ("NOTIFY_COMPLETION", "NOTIFY_AUTHORIZATION", "NOTIFY_USER_INPUT", "NOTIFY_FAILURE")
LEGACY_CATEGORY_KEYS = ("NOTIFY_ACTION_REQUIRED", "NOTIFY_CODEX_HUMAN_APPROVAL", "NOTIFY_CODEX_USER_INPUT")
HANDOFF_KEYS = ("NOTIFY_HANDOFF_NEXT", "NOTIFY_HANDOFF_FAILURE", "NOTIFY_HANDOFF_END")
# Handoff switches and user templates retired by generalize-handoff-stages D8, with what replaces each.
RETIRED_HANDOFF_KEYS = {"NOTIFY_HANDOFF_IMPLEMENT": "NOTIFY_HANDOFF_NEXT", "NOTIFY_HANDOFF_REVIEW": "NOTIFY_HANDOFF_FAILURE",
                        "NOTIFY_HANDOFF_FINISH": "NOTIFY_HANDOFF_END"}
RETIRED_HANDOFF_TEMPLATES = {"handoff-implement.md": "handoff-next.md", "handoff-review.md": "handoff-failure.md",
                             "handoff-finish.md": "handoff-end.md"}
VALUE_KEYS = (
    "TELEGRAM_ENABLED", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "TELEGRAM_DRY_RUN",
    "NOTIFY_LEVEL", "NOTIFY_AUTHORIZATION_DELAY_SECONDS",
    "NOTIFY_AUTHORIZATION_REARM_SECONDS", "NOTIFY_DELIVERY_LOG", "NOTIFY_STATE_DIR",
)
# The state directory is a default the config may override, never the caller's environment.
BASH_READ = ('NOTIFY_STATE_DIR="$HOME/.config/ai-notify/state"\n'
             'if [[ -f "$1" ]]; then source "$1" >/dev/null 2>&1; fi\n') + "\n".join(
    'if [[ ${%s+set} ]]; then printf "%%s\\0%%s\\0" "%s" "$%s"; fi' % (key, key, key)
    for key in VALUE_KEYS
)


def normalize_level(value: str) -> str:
    if value in ("attention_required", "notify_only"):
        return "attention_required"
    return "all"


def _append_values(data: bytes, values: dict[str, str]) -> bytes:
    for key, value in values.items():
        if not re.fullmatch(r"[A-Z][A-Z0-9_]*", key):
            raise NotifyError(f"Invalid config key: {key}")
        if "\n" in value or "\0" in value:
            raise NotifyError(f"{key} contains a newline or NUL")
    if values and data and not data.endswith(b"\n"):
        data += b"\n"
    return data + os.fsencode("".join(f"{key}={shlex.quote(value)}\n" for key, value in values.items()))


class Config:
    def __init__(self, path: Path):
        self.path = path

    def read(self) -> dict[str, str]:
        result = proc.run(["bash", "-c", BASH_READ, "_", str(self.path)], capture_output=True)
        fields = os.fsdecode(result.stdout).split("\0")
        return dict(zip(fields[::2], fields[1::2]))

    def _read_bytes(self) -> bytes:
        try:
            return self.path.read_bytes()
        except FileNotFoundError:
            return b""

    def category_value(self, key: str, level: str) -> str:
        legacy = {
            "NOTIFY_AUTHORIZATION": LEGACY_CATEGORY_KEYS[:2],
            "NOTIFY_USER_INPUT": (LEGACY_CATEGORY_KEYS[0], LEGACY_CATEGORY_KEYS[2]),
        }.get(key, ())
        file_values = {}
        for line in os.fsdecode(self._read_bytes()).split("\n"):
            name, separator, value = line.partition("=")
            if separator:
                file_values[name] = value.removeprefix('"').removesuffix('"').removeprefix("'").removesuffix("'")
        for source in (os.environ, file_values):
            value = source.get(key)
            if value in ("true", "false"):
                return value
            inherited = [source.get(name) for name in legacy]
            if "true" in inherited:
                return "true"
            if "false" in inherited:
                return "false"
        return "false" if key == "NOTIFY_COMPLETION" and normalize_level(level) == "attention_required" else "true"

    def _replace(self, data: bytes, mode: int) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = None
        try:
            with tempfile.NamedTemporaryFile(dir=self.path.parent, delete=False) as stream:
                tmp = Path(stream.name)
                stream.write(data)
            tmp.chmod(mode)
            os.replace(tmp, self.path)
        finally:
            if tmp is not None:
                tmp.unlink(missing_ok=True)

    def update_keys(self, values: dict[str, str], drop: tuple[str, ...] = ()) -> None:
        remove = {os.fsencode(key) for key in (*values, *drop)}
        lines = self._read_bytes().split(b"\n")
        kept = b"\n".join(
            line for line in lines if b"=" not in line or line.split(b"=", 1)[0] not in remove
        )
        self._replace(_append_values(kept, values), 0o600)

    def remove_prefix(self, prefix: str, *, replacement: dict[str, str] | None = None) -> None:
        try:
            original_mode = self.path.stat().st_mode
            if not stat.S_ISREG(original_mode):
                if replacement:
                    raise NotifyError(f"Expected a regular config file: {self.path}")
                return
            mode = stat.S_IMODE(original_mode)
            original = self.path.read_bytes()
        except FileNotFoundError:
            original, mode = b"", 0o600
        if not original and not replacement:
            return
        prefix_bytes = os.fsencode(prefix)
        data = b"\n".join(line for line in original.split(b"\n") if not line.startswith(prefix_bytes))
        if replacement:
            data = _append_values(data, replacement)
        if data != original:
            self._replace(data, mode)
