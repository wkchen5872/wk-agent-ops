from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import shutil
import stat
import sys
from typing import Iterator

from . import NotifyError, jsonfile, proc


@dataclass(frozen=True)
class Event:
    key: str
    argument: str
    name: str = ""
    matcher: str = ""
    legacy_argument: str = ""


@dataclass(frozen=True)
class Host:
    label: str
    relative_path: str
    tool: str = ""
    collection: str = "hooks"
    events: tuple[Event, ...] = ()
    nested: bool = False
    detect_dir: str = ""
    detect_command: str = ""

    @property
    def path(self) -> Path:
        return Path.home() / self.relative_path if self.relative_path else copilot_path()

    def detected(self) -> bool:
        return (not self.detect_dir or (Path.home() / self.detect_dir).is_dir()
                or shutil.which(self.detect_command) is not None)


_OLD_STOP = Event("AfterAgent", "AfterAgent", legacy_argument="stop")
_CLAUDE = Host(
    "Claude Code", ".claude/settings.json", "Claude Code", events=(
        Event("Stop", "stop"), Event("StopFailure", "claude-stop-failure"),
        Event("Notification", "notification"), _OLD_STOP,
    ), nested=True,
)
_GEMINI = Host(
    "Gemini (legacy cleanup)", ".gemini/settings.json", events=_CLAUDE.events, nested=True
)
_CODEX = Host(
    "Codex", ".codex/hooks.json", "Codex", events=(
        Event("Stop", "codex-stop", "Telegram 完成通知"),
        Event("PreToolUse", "codex-question", "Telegram 同步問題等待檢查",
              "^(request_user_input|request_user_input_async)$"),
        Event("PostToolUse", "codex-async-question", "Telegram 非同步問題通知",
              "^request_user_input_async$"),
        Event("PermissionRequest", "codex-permission", "Telegram 操作確認與等待檢查"),
    ), nested=True, detect_dir=".codex", detect_command="codex",
)
_AGY_COMPLETION = Host(
    "Antigravity completion", ".gemini/config/hooks.json", "Antigravity CLI",
    "telegram-notify", (Event("Stop", "antigravity-stop"),),
    detect_dir=".gemini/antigravity-cli", detect_command="agy",
)
_AGY_APPROVAL = Host(
    "Antigravity approval", ".gemini/antigravity-cli/settings.json", "Antigravity CLI",
    "statusLine", detect_dir=".gemini/antigravity-cli", detect_command="agy",
)
_COPILOT = Host(
    "Copilot CLI", "", "Copilot CLI", events=(
        Event("sessionEnd", "sessionEnd"), Event("userPromptSubmitted", "userPromptSubmitted"),
    ),
)
_GLOBAL_HOSTS = (_CLAUDE, _GEMINI, _CODEX, _AGY_COMPLETION, _AGY_APPROVAL)


@dataclass(frozen=True)
class HostResult:
    path: Path
    label: str
    status: str
    reason: str = ""


_backup_run: jsonfile.BackupRun | None = None


def _backups() -> jsonfile.BackupRun:
    global _backup_run
    root = Path.home() / ".config/ai-notify/backups"
    if _backup_run is None or _backup_run.root != root:
        _backup_run = jsonfile.BackupRun(root)
    return _backup_run


def _command(hook: Path | str, argument: str, tool: str = "") -> str:
    """The command registration writes: python3 "<deployed telegram-notify.py>" <event> "<tool>"."""
    base = f'python3 "{hook}" {argument}'
    return f'{base} "{tool}"' if tool else base


def _previous(hook: Path | str, argument: str, tool: str = "") -> str:
    """The form the Bash hook was registered with, beside the Python hook."""
    base = f'bash "{Path(hook).with_name("telegram-notify.sh")}" {argument}'
    return f'{base} "{tool}"' if tool else base


def _both(hook: Path | str, argument: str, tool: str = "") -> tuple[str, str]:
    return _command(hook, argument, tool), _previous(hook, argument, tool)


def _matches_prefix(value: object, *prefixes: str) -> bool:
    return isinstance(value, str) and value.startswith(prefixes)


def _check_list(entries: object) -> list:
    if not isinstance(entries, list) or any(not isinstance(entry, dict) for entry in entries):
        raise ValueError("expected an array of objects")
    return entries


def _validate(host: Host, data: dict) -> None:
    group = data.get(host.collection, {})
    if not isinstance(group, dict):
        raise ValueError("expected an object")
    for event in host.events:
        for entry in _check_list(group.get(event.key, [])):
            if host.nested:
                _check_list(entry.get("hooks", []))


def _entries(items: list, nested: bool) -> Iterator[dict]:
    for item in items:
        yield item
        if nested:
            yield from item.get("hooks", ())


def _field(host: Host) -> str:
    return "bash" if host is _COPILOT else "command"


def _owns(host: Host, entry: dict, prefixes: tuple[str, ...]) -> bool:
    if host is _COPILOT and entry.get("type") != "command":
        return False
    return _matches_prefix(entry.get(_field(host)), *prefixes)


def _prefixes(event: Event, hook: Path | str) -> tuple[str, ...]:
    """Prefixes of owned entries in either form, for the event and its legacy argument."""
    args = (event.argument, event.legacy_argument) if event.legacy_argument else (event.argument,)
    return tuple(form for argument in args for form in _both(hook, argument))


def _register_events(host: Host, data: dict, hook: Path | str) -> None:
    group = data.setdefault(host.collection, {})
    for event in host.events:
        if event is _OLD_STOP:
            continue
        items = group.get(event.key, [])
        command = _command(hook, event.argument, host.tool)
        previous = _previous(hook, event.argument, host.tool)
        if host is _CLAUDE or host is _CODEX:
            owned = {command, previous}
            if host is _CLAUDE:
                owned.update(_both(hook, event.argument))
            found = [entry for entry in _entries(items, True) if entry.get("command") in owned]
        else:
            found = [entry for entry in items if _owns(host, entry, _both(hook, event.argument))]
        if found:
            for entry in found:
                # An entry in the previous form is upgraded in place; its other fields stay.
                if _matches_prefix(entry.get(_field(host)), _previous(hook, event.argument)):
                    entry[_field(host)] = command
                name = entry.get("statusMessage")
                if event.name and (name is None or (isinstance(name, str) and not name.strip())):
                    entry["statusMessage"] = event.name
            continue

        if host is _COPILOT:
            item = {"type": "command", "bash": command}
        else:
            item = {"type": "command", "command": command}
            if host is _CLAUDE:
                item.update({"async": True, "timeout": 15})
            else:
                item["timeout"] = 5
            if event.name:
                item["statusMessage"] = event.name
            if host.nested:
                item = {"hooks": [item]}
                if event.matcher:
                    item = {"matcher": event.matcher, **item}
        group.setdefault(event.key, []).append(item)


def _unregister_events(host: Host, data: dict, hook: Path | str) -> None:
    group = data.get(host.collection, {})
    for event in host.events:
        if event.key not in group:
            continue
        prefixes = _prefixes(event, hook)
        remaining = []
        for entry in group[event.key]:
            if _owns(host, entry, prefixes):
                continue
            if host.nested and "hooks" in entry:
                entry["hooks"] = [
                    item for item in entry["hooks"] if not _owns(host, item, prefixes)
                ]
                if not entry["hooks"]:
                    continue
            remaining.append(entry)
        if remaining:
            group[event.key] = remaining
        else:
            del group[event.key]
    if host is _AGY_COMPLETION and not group:
        data.pop(host.collection, None)


def _statusline(data: dict, hook: Path | str, remove: bool, repair: bool) -> None:
    expected, previous = _both(hook, "antigravity-statusline", _AGY_APPROVAL.tool)
    statusline = data.get("statusLine", {})
    existing = statusline.get("command")
    if not (remove or repair) and existing == previous:
        statusline["command"] = expected
        return
    if (remove or repair) and existing in (expected, previous):
        statusline.pop("command", None)
        statusline.pop("type", None)
        if not statusline:
            data.pop("statusLine", None)
        existing = None
    if remove or existing == expected:
        return
    if existing is not None and existing != "":
        raise NotifyError(f"existing statusLine.command is preserved: {existing}")
    data["statusLine"] = {**statusline, "type": "command", "command": expected}


def _success(host: Host, path: Path, *, remove: bool = False, migrate: bool = False) -> None:
    if migrate:
        print(f"  ✓ Removed legacy notification hooks from {path}")
        return
    subjects = {
        _CODEX: "Codex hooks", _AGY_COMPLETION: "Antigravity hooks",
        _AGY_APPROVAL: "Antigravity approval observer", _COPILOT: "Copilot hooks",
    }
    subject = subjects.get(host, "hooks")
    action, preposition = ("Unregistered", "from") if remove else ("Registered", "in")
    print(f"  ✓ {action} {subject} {preposition} {path}")


def _edit(
    host: Host, hook: Path | str, *, remove: bool = False, repair: bool = False, migrate: bool = False,
) -> HostResult:
    path = host.path
    try:
        settings = jsonfile.Settings.read(path)
        _validate(host, settings.data)
    except OSError as error:
        reason = f"could not read settings: {error.strerror or error}"
        print(f"ERROR: {path}: {reason}", file=sys.stderr)
        return HostResult(path, host.label, "skipped", reason)
    except (ValueError, RecursionError):
        reason = "must contain a valid JSON object with the expected structure; left unchanged."
        print(f"ERROR: {path} {reason}", file=sys.stderr)
        return HostResult(path, host.label, "skipped", reason)

    if settings.original is None and remove:
        if host is _CLAUDE:
            _success(host, path, remove=True)
        return HostResult(path, host.label, "completed")

    if host is _COPILOT and repair:
        group = settings.data.get(host.collection, {})
        if not any(
            _owns(host, entry, _prefixes(event, hook))
            for event in host.events
            for entry in group.get(event.key, [])
        ):
            return HostResult(path, host.label, "not_detected")

    try:
        if host is _AGY_APPROVAL:
            _statusline(settings.data, hook, remove, repair)
        else:
            if remove or repair:
                _unregister_events(host, settings.data, hook)
            if not remove:
                if host is _COPILOT and settings.original is None:
                    settings.data["version"] = 1
                _register_events(host, settings.data, hook)
        settings.save(_backups())
    except NotifyError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return HostResult(path, host.label, "skipped", str(error))
    except (OSError, ValueError, RecursionError) as error:
        reason = str(error) if isinstance(error, jsonfile.BackupError) else f"write failed: {error}"
        print(f"ERROR: {path}: {reason}", file=sys.stderr)
        return HostResult(path, host.label, "skipped", reason)

    if repair and settings.original is not None:
        _success(host, path, remove=True)
    _success(host, path, remove=remove, migrate=migrate)
    return HostResult(path, host.label, "completed")


def register_hook_codex(hook: Path | str) -> HostResult:
    return _edit(_CODEX, hook)


def unregister_hook_codex(hook: Path | str) -> HostResult:
    return _edit(_CODEX, hook, remove=True)


def register_hook_antigravity(hook: Path | str) -> HostResult:
    return _edit(_AGY_COMPLETION, hook)


def unregister_hook_antigravity(hook: Path | str) -> HostResult:
    return _edit(_AGY_COMPLETION, hook, remove=True)


def register_hook_antigravity_statusline(hook: Path | str) -> HostResult:
    return _edit(_AGY_APPROVAL, hook)


def unregister_hook_antigravity_statusline(hook: Path | str) -> HostResult:
    return _edit(_AGY_APPROVAL, hook, remove=True)


def copilot_path() -> Path:
    try:
        result = proc.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
        root = Path(result.stdout.rstrip("\n")) if result.returncode == 0 else Path.cwd()
    except NotifyError:
        root = Path.cwd()
    return root / ".github/hooks/hooks.json"


def register_hook_copilot(hook: Path | str, *, repair: bool = False) -> HostResult:
    return _edit(_COPILOT, hook, repair=repair)


def skipped_copilot(reason: str = "removal declined") -> HostResult:
    return HostResult(copilot_path(), _COPILOT.label, "skipped", reason)


def unregister_hook_copilot(hook: Path | str) -> HostResult:
    return _edit(_COPILOT, hook, remove=True)


def clear_antigravity_notify_state() -> None:
    for path in (Path.home() / ".config/ai-notify/state").glob("antigravity-*.pending"):
        if path.is_file():
            path.unlink(missing_ok=True)


_PI_MARKER = b"// managed by wk-agent-ops ai-notify"
_PI_CONFLICT = "is a link or lacks the wk-agent-ops ownership marker"


def _pi_directory() -> Path:
    return Path(os.environ.get("PI_CODING_AGENT_DIR") or Path.home() / ".pi/agent")


def _pi_detected() -> bool:
    return _pi_directory().is_dir() or shutil.which("pi") is not None


def _pi_owned(target: Path, *, require_readable: bool = False) -> bool:
    try:
        if not stat.S_ISREG(target.lstat().st_mode):
            return False
    except (FileNotFoundError, NotADirectoryError):
        return False
    try:
        with target.open("rb") as source:
            return source.readline().rstrip(b"\n") == _PI_MARKER
    except FileNotFoundError:
        return False
    except OSError:
        if require_readable:
            raise
        return False


def register_pi_extension() -> HostResult:
    target = _pi_directory() / "extensions/ai-notify.ts"
    if (target.exists() or target.is_symlink()) and not _pi_owned(target):
        print(f"  ⚠ Pi notifications not installed: {target} {_PI_CONFLICT}; left unchanged.",
              file=sys.stderr)
        return HostResult(target, "Pi", "skipped", _PI_CONFLICT)
    source_root = Path(os.environ.get("NOTIFY_SOURCE_ROOT") or Path(__file__).resolve().parents[1])
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source_root / "pi/ai-notify.ts", target)
    except OSError as error:
        print(f"ERROR: {target}: {error}", file=sys.stderr)
        return HostResult(target, "Pi", "skipped", f"write failed: {error}")
    print(f"  ✓ Installed Pi extension at {target} (run /reload in open Pi sessions)")
    return HostResult(target, "Pi", "completed")


def unregister_pi_extension() -> HostResult:
    target = _pi_directory() / "extensions/ai-notify.ts"
    try:
        if _pi_owned(target, require_readable=True):
            target.unlink(missing_ok=True)
            print(f"  ✓ Removed Pi extension {target}")
    except OSError as error:
        reason = f"could not check or remove Pi extension: {error.strerror or error}"
        print(f"ERROR: {target}: {reason}", file=sys.stderr)
        return HostResult(target, "Pi", "failed", reason)
    return HostResult(target, "Pi", "completed")


def register_hook(hook: Path | str, *, repair: bool = False) -> list[HostResult]:
    results = []
    for host in _GLOBAL_HOSTS:
        if host is _GEMINI:
            result = _edit(host, hook, remove=True, migrate=True) if host.path.is_file() else (
                HostResult(host.path, host.label, "not_detected")
            )
        elif host.detected():
            result = _edit(host, hook, repair=repair)
            if host is _AGY_APPROVAL and result.status == "skipped":
                print("  ⚠ Antigravity approval observation unavailable; existing statusLine was preserved.",
                      file=sys.stderr)
        elif repair:
            result = _edit(host, hook, remove=True)
        else:
            result = HostResult(host.path, host.label, "not_detected")
        results.append(result)
    if _pi_detected():
        results.append(register_pi_extension())
    else:
        results.append(HostResult(_pi_directory() / "extensions/ai-notify.ts", "Pi", "not_detected"))
    return results


def unregister_hook(hook: Path | str) -> list[HostResult]:
    results = []
    for host in _GLOBAL_HOSTS:
        try:
            results.append(_edit(host, hook, remove=True))
        except Exception as error:
            results.append(HostResult(Path(host.relative_path), host.label, "failed", str(error)))
    try:
        results.append(unregister_pi_extension())
    except Exception as error:
        results.append(HostResult(Path("ai-notify.ts"), "Pi", "failed", str(error)))
    return results


def print_summary(results: list[HostResult]) -> None:
    for label, statuses in (("已完成", ("completed",)), ("已跳過", ("skipped", "failed"))):
        print(f"{label}：")
        for result in results:
            if result.status in statuses:
                note = f" — {result.reason}" if result.reason else ""
                print(f"  • {result.label} ({result.path}){note}")
    if _backup_run is not None and _backup_run.saved:
        print(f"備份：{_backup_run.path}")


def _read_status(path: Path) -> object:
    try:
        mode = path.stat().st_mode
    except FileNotFoundError:
        if path.is_symlink():
            raise
        return None
    if not stat.S_ISREG(mode):
        raise ValueError("expected a regular settings file")
    return jsonfile.decode(path.read_bytes())


def _objects(data: object) -> Iterator[dict]:
    if isinstance(data, dict):
        yield data
        for value in data.values():
            yield from _objects(value)
    elif isinstance(data, list):
        for value in data:
            yield from _objects(value)


def _commands(data: object) -> Iterator[str]:
    for item in _objects(data):
        command = item.get("command")
        if command is None or command is False:
            command = item.get("bash")
        if isinstance(command, str):
            yield command


def _statusline_command(data: object) -> object:
    if isinstance(data, dict) and isinstance(data.get("statusLine"), dict):
        return data["statusLine"].get("command")
    return None


def remaining_hosts(hook: Path | str) -> list[tuple[Path, str]]:
    remaining = []
    for host in (*_GLOBAL_HOSTS, _COPILOT):
        path = host.path
        try:
            data = _read_status(path)
            if host is _AGY_APPROVAL:
                owned = _statusline_command(data) in _both(hook, "antigravity-statusline", host.tool)
            else:
                prefixes = tuple(
                    prefix for event in host.events for prefix in _prefixes(event, hook)
                )
                owned = any(_owns(host, item, prefixes) for item in _objects(data))
        except (OSError, ValueError, RecursionError):
            remaining.append((path, "無法確認是否仍有通知項目"))
        else:
            if owned:
                remaining.append((path, "仍有通知項目"))
    return remaining


def previous_uses(hook: Path | str) -> list[tuple[Path, str]]:
    """Local settings that still run telegram-notify.sh, or that cannot be read, each with what to do.

    Covers the global hosts, the installed Pi extension, and the current repository's Copilot hooks.
    """
    uses = []
    for host in (_CLAUDE, _CODEX, _AGY_COMPLETION, _AGY_APPROVAL, _COPILOT):
        path = host.path
        fix = "執行 update copilot-hooks" if host is _COPILOT else "執行 install 或 update fix-hooks"
        try:
            data = _read_status(path)
            if host is _AGY_APPROVAL:
                found = _statusline_command(data) == _previous(hook, "antigravity-statusline", host.tool)
            else:
                prefixes = tuple(_previous(hook, argument) for event in host.events
                                 for argument in (event.argument, event.legacy_argument) if argument)
                found = any(_owns(host, item, prefixes) for item in _objects(data))
        except (OSError, ValueError, RecursionError) as error:
            uses.append((path, f"無法讀取或解析（{error}）；修正後重新執行 install"))
        else:
            if found:
                uses.append((path, f"仍使用 telegram-notify.sh；{fix}"))
    pi = _pi_directory() / "extensions/ai-notify.ts"
    try:
        if pi.is_file() and b"telegram-notify.sh" in pi.read_bytes():
            uses.append((pi, "仍使用 telegram-notify.sh；執行 install 或 update fix-hooks"))
    except OSError as error:
        uses.append((pi, f"無法讀取（{error.strerror or error}）；修正後重新執行 install"))
    return uses


def _status_data(host: Host) -> object:
    try:
        return _read_status(host.path)
    except (OSError, ValueError, RecursionError):
        return None


def _coverage(registered: bool) -> str:
    return "registered" if registered else "not registered"


def show_hook_status(hook: Path | str) -> None:
    claude = tuple(_commands(_status_data(_CLAUDE)))
    codex = tuple(_commands(_status_data(_CODEX)))
    agy = tuple(_commands(_status_data(_AGY_COMPLETION)))
    copilot = tuple(_commands(_status_data(_COPILOT)))

    def contains(commands: tuple[str, ...], event: str) -> bool:
        return any(command.startswith(_both(hook, event)) for command in commands)

    print(f"Claude Code: {_coverage(contains(claude, 'stop'))}")

    stop = contains(codex, "codex-stop")
    permission = contains(codex, "codex-permission")
    codex_status = "partial" if stop != permission else _coverage(stop)
    print(f"Codex: {codex_status}")
    print(f"Codex structured questions: {_coverage(contains(codex, 'codex-question'))}")
    print(f"Codex async questions: {_coverage(contains(codex, 'codex-async-question'))}")
    print(f"Antigravity completion: {_coverage(contains(agy, 'antigravity-stop'))}")

    existing = _statusline_command(_status_data(_AGY_APPROVAL))
    if existing in _both(hook, "antigravity-statusline", _AGY_APPROVAL.tool):
        approval = "registered"
    elif existing is not None and existing != "":
        approval = "unavailable (statusLine conflict)"
    else:
        approval = "not registered"
    print(f"Antigravity approval: {approval}")

    copilot_registered = contains(copilot, "sessionEnd") and contains(copilot, "userPromptSubmitted")
    print(f"Copilot CLI: {_coverage(copilot_registered)}")

    pi = _pi_directory() / "extensions/ai-notify.ts"
    if _pi_owned(pi):
        pi_status = "registered"
    elif pi.exists() or pi.is_symlink():
        pi_status = "unavailable (existing ai-notify.ts is a link or lacks the ownership marker)"
    elif _pi_detected():
        pi_status = "not registered"
    else:
        pi_status = "not detected"
    print(f"Pi: {pi_status}")
