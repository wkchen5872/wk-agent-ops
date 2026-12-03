from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import tempfile


def _invalid_constant(value: str) -> None:
    raise ValueError(f"invalid JSON number: {value}")


def _exact_float(value: str) -> float:
    number = float(value)
    try:
        if Decimal(value) == Decimal(repr(number)):
            return number
    except InvalidOperation:
        pass
    raise ValueError(f"JSON number would change on write: {value}")


def decode(content: bytes, *, for_write: bool = False) -> object:
    options = {"parse_float": _exact_float} if for_write else {}
    return json.loads(content.decode("utf-8"), parse_constant=_invalid_constant, **options)


def atomic_write(path: Path, content: bytes, mode: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    temp = Path(name)
    try:
        with os.fdopen(fd, "wb") as writer:
            writer.write(content)
            writer.flush()
            os.fchmod(writer.fileno(), mode)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


class BackupError(OSError):
    pass


class BackupRun:
    def __init__(self, root: Path):
        self.root = root
        self.path = root / f"{datetime.now():%Y%m%d-%H%M%S}-{os.getpid()}"
        self.saved: set[Path] = set()

    def copy(self, path: Path, content: bytes) -> None:
        if path in self.saved:
            return
        created = False
        try:
            if not self.saved:
                self.root.mkdir(parents=True, exist_ok=True)
                self.path.mkdir(mode=0o700)
                created = True
                self.path.chmod(0o700)
            destination = self.path / str(path.absolute()).replace("/", "_")
            atomic_write(destination, content, 0o600)
        except OSError as error:
            if created:
                try:
                    self.path.rmdir()
                except OSError:
                    pass
            raise BackupError(f"backup failed: {error}") from error
        if not self.saved:
            self._prune()
        self.saved.add(path)

    def _prune(self) -> None:
        try:
            runs = sorted(
                path for path in self.root.iterdir()
                if re.fullmatch(r"\d{8}-\d{6}-\d+", path.name)
                and not path.is_symlink() and path.is_dir()
            )
            for path in runs[:-10]:
                shutil.rmtree(path)
        except OSError as error:
            print(f"WARNING: could not prune old notification backups: {error}", file=sys.stderr)


def _encoded(data: dict) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n"


@dataclass
class Settings:
    path: Path
    original: bytes | None
    mode: int | None
    data: dict
    before: str

    @classmethod
    def read(cls, path: Path) -> Settings:
        try:
            if not stat.S_ISREG(path.stat().st_mode):
                raise ValueError("expected a regular file")
            with path.open("rb") as source:
                mode = stat.S_IMODE(os.fstat(source.fileno()).st_mode)
                original = source.read()
        except FileNotFoundError:
            if path.is_symlink():
                raise
            return cls(path, None, None, {}, _encoded({}))
        data = decode(original, for_write=True)
        if not isinstance(data, dict):
            raise ValueError("expected a JSON object")
        return cls(path, original, mode, data, _encoded(data))

    def save(self, backups: BackupRun) -> None:
        updated = _encoded(self.data)
        if updated == self.before:
            return
        if self.original is not None:
            backups.copy(self.path, self.original)
        mode = self.mode
        if mode is None:
            umask = os.umask(0)
            os.umask(umask)
            mode = 0o644 & ~umask
        atomic_write(self.path, updated.encode("utf-8"), mode)
