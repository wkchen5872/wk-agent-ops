"""The notification hook: classify a host event, apply the switches, and send or delay a notice.

Called as `<entry> <provider event> [tool name]` with the host payload as JSON on stdin.
It always exits 0 and prints the control response the host needs, so it never blocks a host.
A first argument starting with `--` is an internal command of this hook.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

from . import authwait, events, model, payload, render, telegram, transcript
from .config import Config

CODEX_CONTROL = ("codex-stop", "codex-permission", "codex-question", "codex-async-question",
                 "codex-human-approval", "codex-user-input")
CATEGORY_KEYS = {
    "completion": "NOTIFY_COMPLETION", "authorization": "NOTIFY_AUTHORIZATION",
    "user_input": "NOTIFY_USER_INPUT", "failure": "NOTIFY_FAILURE",
    "handoff_next": "NOTIFY_HANDOFF_NEXT", "handoff_failure": "NOTIFY_HANDOFF_FAILURE",
    "handoff_end": "NOTIFY_HANDOFF_END",
}
# Environment values that win over the config file when set and non-empty.
ENV_FIRST = ("NOTIFY_LEVEL", "NOTIFY_AUTHORIZATION_DELAY_SECONDS", "NOTIFY_AUTHORIZATION_REARM_SECONDS")
# Built-in attention text for a deployment without the handoff-attention template.
HANDOFF_ATTENTION_TEXT = """🔴 **需要你處理** · {agent}{title_suffix}

📋 {change} · 第 {round} 輪 · commit {commit}
📂 {project}

{detail}
➡️ {next}"""
# background_tasks types whose end wakes Claude Code for another turn, and so another Stop. A shell or
# monitor may run for the whole session, so it does not hold the completion notice back.
WAKING_TASKS = ("subagent", "workflow")
UUID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")
_LOWER = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")


class Finish(Exception):
    """Stop processing; the control response is still printed."""


def lower(value: str) -> str:
    return value.translate(_LOWER)


def keep(value: str, allowed: str, limit: int | None = None) -> str:
    """`tr -cd` with an ASCII character class, then `cut -c1-<limit>`."""
    value = re.sub(f"[^{allowed}]", "", value)
    return value[:limit] if limit else value


def now_text() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S")


def basename(path: str) -> str:
    stripped = path.rstrip("/")
    return stripped.rsplit("/", 1)[-1] if stripped else "/"


def working_directory() -> str:
    """Bash's $PWD: the inherited PWD when it names the current directory, else getcwd."""
    pwd = os.environ.get("PWD", "")
    try:
        if pwd.startswith("/") and os.path.samefile(pwd, "."):
            return pwd
        return os.getcwd()
    except OSError:
        return ""


@dataclass
class Notice:
    """Everything needed to render and send one notice; also the background check's context."""
    values: dict = field(default_factory=dict)
    data_dir: str = ""
    dry_run: bool = False
    token: str = ""
    chat_id: str = ""
    delivery_log: bool = False
    state_dir: str = ""
    event_key: str = ""

    def text(self, template: str, values: dict) -> str | None:
        builtin = Path(self.data_dir) / "templates"
        user = Path.home() / ".config/ai-notify/templates"
        text = render.render(template, builtin, user, values)
        if text is None:
            if template == "handoff-attention":
                return render.render_text(HANDOFF_ATTENTION_TEXT, values)
            return render.render("generic", builtin, user, values)
        return text

    def deliver(self, template: str, request_tool: str | None = None, at: str | None = None) -> None:
        values = dict(self.values)
        if request_tool is not None:
            values["request_tool"] = request_tool
        if at is not None:
            values["time"] = at
        # Authorization notices carry metadata only, whatever a user template asks for.
        if template.startswith("authorization"):
            values["message"] = values["reason"] = ""
        text = self.text(template, values)
        if text is None:
            return
        if self.dry_run:
            print(text, flush=True)
            return
        result = telegram.send_message(self.token, self.chat_id, text)
        if result is not None and self.delivery_log:
            self.log(template, *result)

    def log(self, template: str, code: int, reply: bytes) -> None:
        """One line per call with Telegram's answer, never the message text or credentials."""
        ok, message_id = "false", "-"
        answer = reply.decode("utf-8", "replace")
        if code == 0 and re.search(r'"ok"[ \t\n\v\f\r]*:[ \t\n\v\f\r]*true', answer):
            ok = "true"
            match = re.search(r'"message_id"[ \t\n\v\f\r]*:[ \t\n\v\f\r]*([0-9]+)', answer)
            if match:
                message_id = match.group(1)
        directory = Path(self.state_dir or Path.home() / ".config/ai-notify/state")
        mask = os.umask(0o077)
        try:
            directory.mkdir(parents=True, exist_ok=True)
            directory.chmod(0o700)
            log = directory / "deliveries.log"
            with log.open("a") as stream:
                stream.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S%z')} event={keep(self.event_key, 'A-Za-z0-9:_-')}"
                             f" template={keep(template, 'a-z0-9-')} ok={ok} message_id={message_id}\n")
            # ponytail: counts lines on every write; switch to periodic rotation if the log ever grows hot.
            lines = log.read_bytes().split(b"\n")[:-1]
            if len(lines) > 500:
                temporary = Path(f"{log}.tmp")
                temporary.write_bytes(b"\n".join(lines[-500:]) + b"\n")
                os.replace(temporary, log)
        except OSError:
            pass
        finally:
            os.umask(mask)


@dataclass(frozen=True)
class AuthWait:
    """Where a session's authorization wait is recorded, and its timings in seconds."""
    state_dir: str
    session_key: str
    delay: int
    rearm: int

    def marker(self, provider: str) -> Path:
        return authwait.marker(self.state_dir, provider, self.session_key)


@dataclass(frozen=True)
class PendingCall:
    """The tool call a permission prompt waits on, read from the session record; all "" when there is none."""
    record: str = ""
    identity: str = ""
    tool: str = ""


class Hook:
    def __init__(self, args: list[str], entry: str):
        self.entry = entry
        self.data_dir = os.path.dirname(entry)
        self.event_arg = args[0] if args else ""
        self.tool = args[1] if len(args) > 1 and args[1] else "AI CLI"
        self.stdin = ""
        self.payload: object = None
        self.hook_event_name = ""
        self.event_type = ""
        self.agent_state = ""
        self.settings: dict[str, str] = {}

    # ── settings ──────────────────────────────────────────────────────────────

    def setting(self, key: str) -> str:
        return self.settings.get(key, "")

    @property
    def dry_run(self) -> bool:
        return self.setting("TELEGRAM_DRY_RUN") == "true"

    def load_settings(self) -> None:
        self.config = Config(Path.home() / ".config/ai-notify/config")
        self.settings = self.config.read()
        for key in ENV_FIRST:
            if os.environ.get(key):
                self.settings[key] = os.environ[key]
        level = self.setting("NOTIFY_LEVEL") or "all"
        if level == "notify_only":
            level = "attention_required"
        self.level = level if level in ("all", "attention_required") else "all"

    def enabled(self, key: str) -> bool:
        return self.config.category_value(key, self.level) == "true"

    # ── control output ────────────────────────────────────────────────────────

    def control(self) -> None:
        """The response a native host needs; dry-run reserves stdout for the message."""
        if self.event_type == "antigravity-statusline":
            print(self.agent_state, flush=True)
        elif not self.dry_run:
            if self.event_type in CODEX_CONTROL:
                print("{}", flush=True)
            elif self.event_type == "antigravity-stop":
                print('{"decision":"stop"}', flush=True)

    # ── flow ──────────────────────────────────────────────────────────────────

    def field(self, *names: str) -> str:
        return payload.field(self.payload, *names)

    def read_input(self) -> None:
        stdin = sys.stdin
        if stdin is not None and not stdin.isatty():
            self.stdin = stdin.buffer.read().decode("utf-8", "replace")
        self.payload = payload.load(self.stdin) if self.stdin else None
        self.hook_event_name = self.field("hook_event_name") if self.stdin else ""
        self.event_type = lower(self.event_arg or self.hook_event_name)
        if self.event_type == "antigravity-statusline":
            self.agent_state = self.field("agent_state") or "antigravity"

    def start_codex_inspection(self, category: str, kind: str) -> None:
        """Permission hooks serve authorization; question hooks serve user input."""
        if self.setting("TELEGRAM_ENABLED") != "true" or self.dry_run or not self.enabled(category):
            return
        python = Path.home() / ".config/ai-notify/runtime/codex-wait/bin/python3"
        checker = Path(self.data_dir) / "codex-wait.py"
        if not (os.access(python, os.X_OK) and checker.is_file()):
            return
        if isinstance(self.payload, dict):
            names = ("session_id", "turn_id", "cwd", "tool_name", "transcript_path", "model")
            trigger = json.dumps({**{name: self.payload.get(name) for name in names}, "kind": kind},
                                 separators=(",", ":"), ensure_ascii=False)
        elif not self.stdin.strip():
            trigger = ""
        else:
            return
        try:
            subprocess.run([str(python), str(checker), "start"], input=trigger.encode(),
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            pass

    def run(self) -> None:
        self.read_input()
        self.load_settings()
        session_id = self.field("session_id", "sessionId", "conversation_id", "conversationId") if self.stdin else ""
        notice = self.notice = Notice(data_dir=self.data_dir, dry_run=self.dry_run,
                                      token=self.setting("TELEGRAM_BOT_TOKEN"),
                                      chat_id=self.setting("TELEGRAM_CHAT_ID"),
                                      delivery_log=self.setting("NOTIFY_DELIVERY_LOG") == "true",
                                      state_dir=self.setting("NOTIFY_STATE_DIR"))
        self.dispatch_codex()
        wait = AuthWait(state_dir=self.setting("NOTIFY_STATE_DIR"),
                        session_key=keep(session_id or "default", "A-Za-z0-9_.-") or "default",
                        delay=authwait.seconds(self.setting("NOTIFY_AUTHORIZATION_DELAY_SECONDS"), 30),
                        rearm=authwait.seconds(self.setting("NOTIFY_AUTHORIZATION_REARM_SECONDS"), 600))
        self.clear_authorization_waits(wait)
        event_key, call = self.classify()
        notice.event_key = event_key

        event = events.lookup(Path(self.data_dir) / "events.tsv", event_key)
        if not self.wanted(event):
            raise Finish
        # Guard: skip if disabled or credentials missing. State transitions and native event
        # classification happen before this guard.
        if not self.dry_run and (self.setting("TELEGRAM_ENABLED") != "true"
                                 or not notice.token or not notice.chat_id):
            raise Finish

        notice.values = self.values(session_id, event.reason, wait.delay, call.record)
        if event_key == "notification:permission_prompt":
            self.authorization("claude", wait, call)
        elif event_key == "antigravity-statusline":
            self.authorization("antigravity", wait, PendingCall())
        else:
            notice.deliver(event.template)

    def dispatch_codex(self) -> None:
        """Codex's own events: start the wait checker and finish, or go on as an async user-input notice."""
        if self.event_type == "codex-permission":
            self.start_codex_inspection("NOTIFY_AUTHORIZATION", "permission")
            raise Finish
        if self.event_type == "codex-question":
            if self.field("tool_name") != "request_user_input_async":
                self.start_codex_inspection("NOTIFY_USER_INPUT", "question")
            raise Finish
        if self.event_type == "codex-async-question":
            if self.hook_event_name != "PostToolUse" or self.field("tool_name") != "request_user_input_async":
                raise Finish
            # Async questions are posted as messages and never raise a daemon wait flag.
            if not self.async_accepted():
                raise Finish
            self.event_type = "codex-user-input"
            self.hook_event_name = "AsyncUserInputRequested"

    def clear_authorization_waits(self, wait: AuthWait) -> None:
        """Authorization waits: resolution evidence and turn ends clear the marker. This runs
        before any switch or delivery guard, so a disabled Telegram still clears."""
        if self.event_type in ("stop", "claude-stop-failure"):
            authwait.clear(wait.marker("claude"), self.entry)
        elif self.event_type == "antigravity-stop":
            authwait.clear(wait.marker("antigravity"), self.entry)
        elif self.event_type == "antigravity-statusline":
            if not (isinstance(self.payload, dict) and self.payload.get("tool_confirmation_pending") is True):
                authwait.clear(wait.marker("antigravity"), self.entry)
                raise Finish

    def classify(self) -> tuple[str, PendingCall]:
        """The events.tsv row this event selects, and the tool call a Claude Code permission prompt waits on."""
        event_key = self.event_type
        if self.event_type == "stop" and self.background_agent_running():
            raise Finish
        # Claude Code StopFailure: only the error type selects the row, never its text.
        if self.event_type == "claude-stop-failure":
            event_key = "claude-stop-failure:" + keep(self.field("error"), "a-z_")
        # Handoff loop events: the kind selects the table row.
        if self.event_type == "handoff":
            event_key = "handoff:" + keep(self.field("kind"), "a-z")
        # Pi extension: the stop_reason it computed selects the table row.
        if self.event_type == "pi-stop":
            event_key = "pi-stop:" + keep(self.field("stop_reason"), "a-z")
        # Antigravity Stop is meaningful only after all background work is idle.
        if self.event_type == "antigravity-stop":
            if not (isinstance(self.payload, dict) and self.payload.get("fullyIdle") is True):
                raise Finish
            event_key = "antigravity-stop:" + lower(self.field("terminationReason"))

        record = call_id = call_tool = ""
        # Claude Code tells notification kinds apart by notification_type. A permission prompt
        # for AskUserQuestion is a question, not an authorization wait.
        if self.event_type == "notification":
            notification_type = lower(self.field("notification_type"))
            if notification_type:
                event_key = f"notification:{notification_type}"
            if notification_type == "permission_prompt":
                record = self.field("transcript_path")
                call = transcript.pending_call(record) or ""
                identity, _, name = call.partition("\t") if "\t" in call else (call, "", call)
                call_id = keep(identity, "A-Za-z0-9_-", 128)
                call_tool = keep(name, "A-Za-z0-9_.:-", 64) if call else ""
                if call_tool == "AskUserQuestion":
                    event_key = "notification:question"
        return event_key, PendingCall(record, call_id, call_tool)

    def wanted(self, event) -> bool:
        """The event's category is switched on, or its level lets it through."""
        if event.category == "none":
            return False
        if event.category in CATEGORY_KEYS:
            return self.enabled(CATEGORY_KEYS[event.category])
        return event.category == "attention" or self.level != "attention_required"

    def background_agent_running(self) -> bool:
        tasks = self.payload.get("background_tasks") if isinstance(self.payload, dict) else None
        return isinstance(tasks, list) and any(
            isinstance(task, dict) and task.get("type") in WAKING_TASKS for task in tasks)

    def async_accepted(self) -> bool:
        response = self.payload.get("tool_response") if isinstance(self.payload, dict) else None
        if isinstance(response, str):
            try:
                response = json.loads(response)
            except ValueError:
                return False
        return isinstance(response, dict) and response.get("accepted") is True

    def values(self, session_id: str, reason: str, delay: int, record: str) -> dict[str, str]:
        label = ""
        if session_id:
            label = f"#{session_id[:8]}" if UUID.fullmatch(session_id) else session_id
        elif os.environ.get("GITHUB_COPILOT_SESSION_ID"):
            label = f"#{os.environ['GITHUB_COPILOT_SESSION_ID'][:8]}"

        workspace = ""
        if self.stdin:
            workspace = payload.first(self.payload, ("workspacePaths", 0), ("workspace", "project_dir"),
                                      ("workspace", "current_dir"))
        cwd = self.field("cwd") if self.stdin else ""
        project = cwd or workspace or os.environ.get("CLAUDE_PROJECT_DIR") or working_directory()

        # Model on the tool line: the payload's model string, else (Claude Code only) the
        # newest real assistant model in the session record.
        model_id = self.payload.get("model") if isinstance(self.payload, dict) else None
        model_id = model_id.rstrip("\n") if isinstance(model_id, str) else ""
        if not model_id and self.tool == "Claude Code":
            model_id = transcript.last_model(self.field("transcript_path"))
        model_suffix, family_suffix = model.suffixes(model.clean(model_id))

        values = {
            "title_suffix": f" ({label})" if label else "",
            "tool": self.tool,
            "model_suffix": model_suffix,
            "model_family_suffix": family_suffix,
            "project": basename(project) if project else "",
            "time": now_text(),
            "tag": "#" + (self.hook_event_name or self.event_type or "unknown"),
            "reason": reason,
            "delay": str(delay),
            "message": (self.field("message") if self.stdin else "") or "Waiting for user interaction...",
            # Only a generic tool label ever reaches a message, never its input.
            "request_tool": (keep(self.field("tool_name"), "A-Za-z0-9_.:-", 64) if self.stdin else "")
            or "a tool",
        }
        if self.event_type == "handoff":
            agent = self.field("agent")
            values.update({
                "agent": "Agent Handoff" + (f" ({agent})" if agent else ""),
                "change": self.field("change"), "round": self.field("round"),
                "commit": self.field("commit"), "next": self.field("next"), "detail": self.field("detail"),
                "stage": self.field("stage"), "target": self.field("target"),
            })
        return values

    def authorization(self, provider: str, wait: AuthWait, call: PendingCall) -> None:
        check = authwait.Check(provider, str(wait.marker(provider)), call.identity, wait.delay, call.record)
        authwait.start(check, bool(call.identity), call.tool or "a tool", wait.rearm, dry_run=self.dry_run,
                       deliver=self.notice.deliver, spawn=lambda: self.spawn_check(check))

    def spawn_check(self, check: authwait.Check) -> None:
        """The worker gets its context, credentials included, through a pipe only."""
        context = json.dumps({"check": asdict(check), "notice": asdict(self.notice)})
        try:
            worker = subprocess.Popen([sys.executable, self.entry, "--auth-check"], stdin=subprocess.PIPE,
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                      start_new_session=True)
            worker.stdin.write(context.encode())
            worker.stdin.close()
        except OSError:
            pass


def _auth_check() -> None:
    context = json.loads(sys.stdin.buffer.read())
    notice = Notice(**context["notice"])
    authwait.run_check(authwait.Check(**context["check"]), notice.deliver)


def _self_check(entry: str) -> int:
    table = Path(entry).with_name("events.tsv")
    if not os.access(table, os.R_OK) or not table.is_file():
        print(f"ai-notify hook: cannot read {table}", file=sys.stderr)
        return 1
    print("ok")
    return 0


def main(args: list[str], entry: str) -> int:
    if args and args[0].startswith("--"):
        if args[0] == "--self-check":
            return _self_check(entry)
        if args[0] == "--auth-check":
            _auth_check()
        elif args[0] == "--auth-clear" and len(args) == 3:
            authwait.clear_later(Path(args[1]), args[2])
        return 0
    hook = Hook(args, entry)
    try:
        hook.run()
    except Finish:
        pass
    except Exception as error:  # never block the host
        print(f"ai-notify hook: {error}", file=sys.stderr)
    hook.control()
    return 0
