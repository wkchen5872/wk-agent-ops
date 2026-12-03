"""Delayed authorization confirmation for Claude Code and Antigravity.

A wait is a marker file `<provider>-<session>.pending` in the state directory:
  id=<wait identity>  ided=<1 if the tool gave the identity>  started=<epoch>
  notified=<epoch of the notice, 0 before it>  tool=<generic label of the requesting tool>
Every read-compare-act on a marker happens under the session lock `<marker>.lock`.
"""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Callable

from . import transcript

# deliver(template, request_tool, time_text or None for the hook's own time)
Deliver = Callable[[str, str, "str | None"], None]


def seconds(value: str, default: int) -> int:
    """Non-negative integers only; anything else is the default."""
    return int(value) if re.fullmatch(r"[0-9]+", value or "") else default


def marker(state_dir: str, provider: str, session_key: str) -> Path:
    return Path(f"{state_dir}/{provider}-{session_key}.pending")


def _lock_dir(path: Path) -> Path:
    return Path(f"{path}.lock")


def _alive(owner: str) -> bool:
    try:
        os.kill(int(owner), 0)
    except (ValueError, OSError, OverflowError):
        return False
    return True


def lock(path: Path, tries: int) -> bool:
    """Wait up to tries tenths of a second; a lock whose owner is gone is broken."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
    except OSError:
        return False
    try:
        path.parent.chmod(0o700)
    except OSError:
        pass
    directory = _lock_dir(path)
    while True:
        try:
            directory.mkdir()
            break
        except FileExistsError:
            pass
        except OSError:
            return False
        try:
            owner = (directory / "pid").read_text().strip()
        except OSError:
            owner = ""
        if owner and not _alive(owner):
            shutil.rmtree(directory, ignore_errors=True)
            continue
        tries -= 1
        if tries <= 0:
            return False
        time.sleep(.1)
    try:
        (directory / "pid").write_text(f"{os.getpid()}\n")
    except OSError:
        pass
    return True


def unlock(path: Path) -> None:
    shutil.rmtree(_lock_dir(path), ignore_errors=True)


@dataclass
class Wait:
    id: str = ""
    ided: str = "0"
    started: int = 0
    notified: int = 0
    tool: str = ""


def read(path: Path) -> Wait | None:
    """The wait on record, or None when the marker is absent or has no id."""
    try:
        if not path.is_file():
            return None
        lines = path.read_bytes().decode("utf-8", "replace").split("\n")
    except OSError:
        return None
    wait = Wait()
    for line in lines:
        key, separator, value = line.partition("=")
        if not separator:
            continue
        if key == "id":
            wait.id = value
        elif key == "ided":
            wait.ided = value
        elif key == "started":
            wait.started = seconds(value, 0)
        elif key == "notified":
            wait.notified = seconds(value, 0)
        elif key == "tool":
            wait.tool = value
    return wait if wait.id else None


def write(path: Path, wait: Wait) -> bool:
    """Atomic replace, mode 600."""
    try:
        descriptor, temporary = tempfile.mkstemp(prefix=path.name + ".", dir=path.parent)
    except OSError:
        return False
    try:
        with os.fdopen(descriptor, "w") as stream:
            stream.write(f"id={wait.id}\nided={wait.ided}\nstarted={wait.started}\n"
                         f"notified={wait.notified}\ntool={wait.tool}\n")
        os.chmod(temporary, 0o600)
        os.replace(temporary, path)
        return True
    except OSError:
        Path(temporary).unlink(missing_ok=True)
        return False


def _remove(path: Path) -> None:
    try:
        path.unlink(missing_ok=True)
    except OSError:
        pass


def _clear_if(path: Path, target: str) -> None:
    wait = read(path)
    if wait and wait.id == target:
        _remove(path)


def clear(path: Path, entry: str) -> None:
    """Resolution evidence or the end of a turn.

    The target wait is fixed when resolution arrives, so a wait swapped in while waiting for
    the lock is never mistaken for it. When another process holds the lock, a detached
    `--auth-clear` waits for it.
    """
    wait = read(path)
    if wait is None:
        return
    if lock(path, 30):
        _clear_if(path, wait.id)
        unlock(path)
        return
    try:
        subprocess.Popen([sys.executable, entry, "--auth-clear", str(path), wait.id],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
    except OSError:
        pass


def clear_later(path: Path, target: str) -> None:
    if not lock(path, 600):
        return
    _clear_if(path, target)
    unlock(path)


def decide(path: Path, identity: str, rearm: int, now: int) -> str:
    """"new" when a new wait begins, otherwise "same". The caller holds the lock.

    With an identity: same identity → same wait; a different one → new wait.
    Without one: any wait on record absorbs the signal, except a notified wait whose notice is
    at least rearm seconds old. Clocks have whole-second resolution, so a wait may re-arm up to
    one second early.
    """
    wait = read(path)
    if wait is None:
        return "new"
    if identity:
        return "same" if wait.ided == "1" and wait.id == identity else "new"
    return "new" if wait.notified > 0 and now - wait.notified >= rearm else "same"


def new_id() -> str:
    return f"w{int(time.time())}-{os.getpid()}-{random.randint(0, 32767)}"


def verdict(provider: str, record: str, wait_id: str, ided: str) -> str:
    """pending, resolved, or unknown for one wait."""
    if provider != "claude":
        return "pending"  # Antigravity: the marker survives only while no false status arrived.
    if not transcript.readable(record):
        return "unknown"
    if ided == "1":
        return "resolved" if transcript.has_result(record, wait_id) else "pending"
    call = transcript.pending_call(record)
    if call is None:
        return "unknown"
    return "pending" if call else "resolved"


def _notice(result: str) -> str:
    return "authorization" if result == "pending" else "authorization-unconfirmed"


@dataclass
class Check:
    """What the background check needs from the hook that started the wait."""
    provider: str
    marker: str
    id: str
    delay: int
    transcript: str = ""


def start(check: Check, identity_given: bool, label: str, rearm: int, *, dry_run: bool,
          deliver: Deliver, spawn: Callable[[], None]) -> None:
    """Begin a wait for check.id, or absorb the signal into the wait on record."""
    path = Path(check.marker)
    if not lock(path, 30):
        return
    now = int(time.time())
    if decide(path, check.id if identity_given else "", rearm, now) != "new":
        unlock(path)
        return
    ided = "1" if identity_given else "0"
    if not identity_given:
        check.id = new_id()
    if check.delay == 0:
        # Delay 0 changes the timing only; the evidence and wording rules still apply.
        result = verdict(check.provider, check.transcript, check.id, ided)
        if result == "resolved":
            _remove(path)
            unlock(path)
            return
        write(path, Wait(check.id, ided, now, now, label))
        unlock(path)
        deliver(_notice(result), label, None)
        return
    write(path, Wait(check.id, ided, now, 0, label))
    unlock(path)
    if not dry_run:
        spawn()


def run_check(check: Check, deliver: Deliver) -> None:
    """The background check acts only on the wait it was started for."""
    time.sleep(check.delay)
    path = Path(check.marker)
    if not lock(path, 100):
        return
    wait = read(path)
    if wait is None or wait.id != check.id or wait.notified > 0:
        unlock(path)
        return
    result = verdict(check.provider, check.transcript, wait.id, wait.ided)
    now = int(time.time())
    if result == "resolved":
        _remove(path)
        unlock(path)
        return
    write(path, Wait(wait.id, wait.ided, wait.started, now, wait.tool))
    unlock(path)
    # The network call happens outside the lock.
    deliver(_notice(result), wait.tool or "a tool", time.strftime("%Y-%m-%d %H:%M:%S"))
