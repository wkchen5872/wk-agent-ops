"""notify-test-harness scenarios moved from the former Bash suite, with the same fixtures and assertions.

Hook replays run the deployed telegram-notify.py with this Python in dry-run, against a temporary HOME.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

import hookimpl

ROOT = Path(__file__).resolve().parents[2] / "scripts" / "notify"
SETUP = ROOT / "telegram/setup.py"
ENV = {key: value for key, value in os.environ.items()
       if not key.startswith(("TELEGRAM_", "NOTIFY_", "CLAUDE_", "GITHUB_COPILOT_", "GEMINI_", "CODEX_", "PI_"))
       and key not in ("BASH_ENV", "ENV")}

CODEX_STOP = '{"hook_event_name":"Stop","session_id":"a1b2c3d4-e5f6-7890-abcd-ef1234567890","cwd":"/tmp/codex-project"}'
CODEX_PERMISSION = ('{"hook_event_name":"PermissionRequest","session_id":"codex-session","cwd":"/tmp/codex-project",'
                    '"tool_name":"Bash","tool_input":{"command":"rm -rf /private/secret","description":"delete private '
                    'secret"},"transcript_path":"/private/transcript.jsonl"}')
AGY_STOP = ('{"executionNum":1,"terminationReason":"model_stop","error":"","fullyIdle":true,'
            '"conversationId":"b1c2d3e4-f5a6-7890-abcd-ef1234567890","workspacePaths":["/tmp/agy-project"]}')
AGY_NOT_IDLE = ('{"terminationReason":"model_stop","fullyIdle":false,"conversationId":"agy-not-idle",'
                '"workspacePaths":["/tmp/agy-project"]}')
AGY_ERROR = ('{"terminationReason":"error","error":"token leaked at /private/secret","fullyIdle":true,'
             '"conversationId":"agy-error","workspacePaths":["/tmp/agy-project"]}')
AGY_MAX_STEPS = ('{"terminationReason":"max_steps_exceeded","fullyIdle":true,"conversationId":"agy-max",'
                 '"workspacePaths":["/tmp/agy-project"]}')
AGY_STATUS_TRUE = ('{"cwd":"/tmp/agy-project","conversation_id":"status-conversation","agent_state":"tool_use",'
                   '"tool_confirmation_pending":true,"email":"private@example.com"}')
AGY_STATUS_FALSE = ('{"cwd":"/tmp/agy-project","conversation_id":"status-conversation","agent_state":"idle",'
                    '"tool_confirmation_pending":false,"email":"private@example.com"}')
ATTENTION = {"NOTIFY_LEVEL": "attention_required"}
LEGACY = {"NOTIFY_LEVEL": "notify_only"}

# (case, event, tool, stdin, environment, expected): expected holds "has" and "lacks" substrings,
# "empty" for no output, or "exact" for a native response (run without dry-run, which must also exit 0).
HOOK_CASES = [
    ("BUG-01: sessionEnd is Task Complete, not AI CLI Event", "sessionEnd", "Copilot CLI", "", {},
     {"has": ["Task Complete"], "lacks": ["AI CLI Event"]}),
    ("BUG-02: the explicit tool name wins over CLAUDE_PROJECT_DIR", "sessionEnd", "Copilot CLI", "",
     {"CLAUDE_PROJECT_DIR": "/some/path"}, {"has": ["Copilot CLI"], "lacks": ["Claude Code"]}),
    ("BUG-04: Claude stop is Task Complete for Claude Code", "stop", "Claude Code", '{"hook_event_name":"Stop"}', {},
     {"has": ["Task Complete", "Claude Code"]}),
    ("BUG-05: Claude notification is Action Required with its message", "notification", "Claude Code",
     '{"hook_event_name":"Notification","message":"Test msg"}', {}, {"has": ["Action Required", "Test msg"]}),
    ("SESSION-01: a UUID session is #<first8> in the title", "stop", "Claude Code",
     '{"session_id":"a1b2c3d4-e5f6-7890-abcd-ef1234567890"}', {}, {"has": ["(#a1b2c3d4)"]}),
    ("SESSION-02: no session info leaves no brackets in the title", "stop", "Claude Code", "", {},
     {"lacks": ["Task Complete ("], "lacks_re": [r"Task Complete.*\("]}),
    ("LEVEL-01: notify_only suppresses stop", "stop", "Claude Code", "", LEGACY, {"empty": True}),
    ("LEVEL-02: notify_only allows notification", "notification", "Claude Code", "", LEGACY,
     {"has": ["Action Required"]}),
    ("CODEX-01: Codex Stop is Task Complete with project and session", "codex-stop", "Codex", CODEX_STOP, {},
     {"has": ["Task Complete", "codex-project", "(#a1b2c3d4)"]}),
    ("CODEX-02: PermissionRequest sends nothing when it is raised", "codex-permission", "Codex", CODEX_PERMISSION, {},
     {"empty": True, "lacks": ["rm -rf", "transcript.jsonl"]}),
    ("CODEX-02: PermissionRequest sends nothing with delay 0", "codex-permission", "Codex", CODEX_PERMISSION,
     {"NOTIFY_AUTHORIZATION_DELAY_SECONDS": "0"}, {"empty": True}),
    ("CODEX-03: Codex Stop native response is neutral JSON", "codex-stop", "Codex", CODEX_STOP, {}, {"exact": "{}"}),
    ("CODEX-03: Codex PermissionRequest native response is neutral JSON", "codex-permission", "Codex",
     CODEX_PERMISSION, {}, {"exact": "{}"}),
    ("AGY-STOP-01: a fully idle model stop is Task Complete with project and session", "antigravity-stop",
     "Antigravity CLI", AGY_STOP, {}, {"has": ["Task Complete", "agy-project", "(#b1c2d3e4)"]}),
    ("AGY-STOP-02: fullyIdle=false sends nothing", "antigravity-stop", "Antigravity CLI", AGY_NOT_IDLE, {},
     {"empty": True}),
    ("AGY-STOP-03: an error is Task Stopped and keeps the raw error private", "antigravity-stop", "Antigravity CLI",
     AGY_ERROR, {}, {"has": ["Task Stopped"], "lacks": ["Task Complete", "token leaked"]}),
    ("AGY-STOP-03: max steps has the normalized reason", "antigravity-stop", "Antigravity CLI", AGY_MAX_STEPS, {},
     {"has": ["max steps exceeded"]}),
    ("AGY-STOP-04: the native response allows the stop", "antigravity-stop", "Antigravity CLI", AGY_STOP, {},
     {"exact": '{"decision":"stop"}'}),
    ("LEVEL-03: attention_required suppresses Claude completion", "stop", "Claude Code", "", ATTENTION,
     {"empty": True}),
    ("LEVEL-03: attention_required suppresses Codex completion", "codex-stop", "Codex", CODEX_STOP, ATTENTION,
     {"empty": True}),
    ("LEVEL-03: attention_required suppresses Copilot completion", "sessionEnd", "Copilot CLI", "", ATTENTION,
     {"empty": True}),
    ("LEVEL-03: attention_required suppresses Antigravity completion", "antigravity-stop", "Antigravity CLI",
     AGY_STOP, ATTENTION, {"empty": True}),
    ("LEVEL-04: attention_required allows Claude action required", "notification", "Claude Code", "", ATTENTION,
     {"has": ["Action Required"]}),
    ("LEVEL-04: attention_required allows a confirmed Codex authorization wait", "codex-human-approval", "Codex",
     '{"hook_event_name":"HumanApprovalWaiting","cwd":"/tmp/p"}', ATTENTION, {"has": ["Waiting for Your Approval"]}),
    ("LEVEL-04: attention_required allows Copilot action required", "userPromptSubmitted", "Copilot CLI", "",
     ATTENTION, {"has": ["Action Required"]}),
    ("LEVEL-05: attention_required allows Antigravity error", "antigravity-stop", "Antigravity CLI", AGY_ERROR,
     ATTENTION, {"has": ["Task Stopped"]}),
    ("LEVEL-05: attention_required allows Antigravity max steps", "antigravity-stop", "Antigravity CLI",
     AGY_MAX_STEPS, ATTENTION, {"has": ["Task Stopped"]}),
    ("LEVEL-06: legacy notify_only allows Antigravity failure", "antigravity-stop", "Antigravity CLI", AGY_ERROR,
     LEGACY, {"has": ["Task Stopped"]}),
    ("LEVEL-07: attention_required suppresses an unknown event", "unknown-event", "AI CLI", "", ATTENTION,
     {"empty": True}),
]

GOLDEN_SESSION = '"session_id":"a1b2c3d4-e5f6-7890-abcd-ef1234567890","cwd":"/tmp/golden-project"'
USER_INPUT = {"NOTIFY_CODEX_USER_INPUT": "true"}
# (case, title, tool, last line, event, payload, environment): the clock line is normalized.
GOLDEN_CASES = [
    ("GOLDEN-01: Claude stop", "🟢 **Task Complete** (#a1b2c3d4)", "Claude Code",
     "Process finished successfully #Stop", "stop", f'{{"hook_event_name":"Stop",{GOLDEN_SESSION}}}', {}),
    ("GOLDEN-02: Codex stop", "🟢 **Task Complete** (#a1b2c3d4)", "Codex", "Process finished successfully #Stop",
     "codex-stop", f'{{"hook_event_name":"Stop",{GOLDEN_SESSION}}}', {}),
    ("GOLDEN-03: Copilot sessionEnd", "🟢 **Task Complete**", "Copilot CLI", "Process finished successfully #sessionend",
     "sessionEnd", '{"cwd":"/tmp/golden-project"}', {}),
    ("GOLDEN-04: Codex question wait", "🟡 **Waiting for Your Response** (#a1b2c3d4)", "Codex",
     "Codex has a question awaiting your response. #UserInputWaiting", "codex-user-input",
     f'{{"hook_event_name":"UserInputWaiting",{GOLDEN_SESSION}}}', USER_INPUT),
    ("GOLDEN-05: Codex async question", "🟡 **Waiting for Your Response** (#a1b2c3d4)", "Codex",
     "Codex has a question awaiting your response. #AsyncUserInputRequested", "codex-async-question",
     '{"hook_event_name":"PostToolUse","tool_name":"request_user_input_async","tool_response":{"accepted":true},'
     f'{GOLDEN_SESSION}}}', USER_INPUT),
    ("GOLDEN-06: Claude notification with message", "🟡 **Action Required** (#a1b2c3d4)", "Claude Code",
     "Claude is waiting for your input #Notification", "notification",
     f'{{"hook_event_name":"Notification","message":"Claude is waiting for your input",{GOLDEN_SESSION}}}', {}),
    ("GOLDEN-07: Claude notification without message", "🟡 **Action Required** (#a1b2c3d4)", "Claude Code",
     "Waiting for user interaction... #Notification", "notification",
     f'{{"hook_event_name":"Notification",{GOLDEN_SESSION}}}', {}),
    ("GOLDEN-08: Copilot prompt submitted", "🟡 **Action Required**", "Copilot CLI",
     "Waiting for user interaction... #userpromptsubmitted", "userPromptSubmitted", '{"cwd":"/tmp/golden-project"}', {}),
    ("GOLDEN-09: Antigravity completion", "🟢 **Task Complete** (#b1c2d3e4)", "Antigravity CLI",
     "Process finished successfully #antigravity-stop", "antigravity-stop",
     '{"terminationReason":"model_stop","fullyIdle":true,"conversationId":"b1c2d3e4-f5a6-7890-abcd-ef1234567890",'
     '"workspacePaths":["/tmp/golden-project"]}', {}),
    ("GOLDEN-10: Antigravity stopped", "🔴 **Task Stopped** (agy-golden)", "Antigravity CLI",
     "Execution ended: error #antigravity-stop", "antigravity-stop",
     '{"terminationReason":"error","error":"secret","fullyIdle":true,"conversationId":"agy-golden",'
     '"workspacePaths":["/tmp/golden-project"]}', {}),
    ("GOLDEN-11: unknown event", "🤖 **AI CLI Event**", "AI CLI", "#unknown-event", "unknown-event",
     '{"cwd":"/tmp/golden-project"}', {}),
]

# (case, key, config lines, environment, expected value); key None means both authorization and user input.
CATEGORY_CASES = [
    ("CAT-01: legacy ACTION_REQUIRED=true only", None, ["NOTIFY_ACTION_REQUIRED=true"], {}, "true true"),
    ("CAT-02: one legacy key on, Codex approval off", None, ["NOTIFY_ACTION_REQUIRED=true",
     "NOTIFY_CODEX_HUMAN_APPROVAL=false", "NOTIFY_CODEX_USER_INPUT=true"], {}, "true true"),
    ("CAT-03: ACTION_REQUIRED=false and Codex approval on", None, ["NOTIFY_ACTION_REQUIRED=false",
     "NOTIFY_CODEX_HUMAN_APPROVAL=true"], {}, "true false"),
    ("CAT-03: ACTION_REQUIRED=false follows CODEX_USER_INPUT", None, ["NOTIFY_ACTION_REQUIRED=false",
     "NOTIFY_CODEX_HUMAN_APPROVAL=true", "NOTIFY_CODEX_USER_INPUT=true"], {}, "true true"),
    ("CAT-04: every legacy key false", None, ["NOTIFY_ACTION_REQUIRED=false", "NOTIFY_CODEX_HUMAN_APPROVAL=false",
     "NOTIFY_CODEX_USER_INPUT=false"], {}, "false false"),
    ("CAT-04: ACTION_REQUIRED=false and Codex keys absent", None, ["NOTIFY_ACTION_REQUIRED=false"], {}, "false false"),
    ("CAT-05: nothing defined", None, ["TELEGRAM_ENABLED=true"], {}, "true true"),
    ("CAT-06: new key wins over legacy keys in the file", "NOTIFY_AUTHORIZATION",
     ["NOTIFY_AUTHORIZATION=false", "NOTIFY_ACTION_REQUIRED=true"], {}, "false"),
    ("CAT-06: quoted file value is read", "NOTIFY_AUTHORIZATION",
     ['NOTIFY_AUTHORIZATION="false"', "NOTIFY_ACTION_REQUIRED=true"], {}, "false"),
    ("CAT-07: environment new key beats environment legacy key", "NOTIFY_USER_INPUT", ["TELEGRAM_ENABLED=true"],
     {"NOTIFY_USER_INPUT": "false", "NOTIFY_ACTION_REQUIRED": "true"}, "false"),
    ("CAT-08: environment legacy key beats the file's new key", "NOTIFY_USER_INPUT", ["NOTIFY_USER_INPUT=false"],
     {"NOTIFY_ACTION_REQUIRED": "true"}, "true"),
    ("CAT-09: one true and one false in the environment merge to true", "NOTIFY_AUTHORIZATION",
     ["NOTIFY_AUTHORIZATION=false"], {"NOTIFY_ACTION_REQUIRED": "false", "NOTIFY_CODEX_HUMAN_APPROVAL": "true"}, "true"),
    ("CAT-10: invalid value is undefined", "NOTIFY_AUTHORIZATION",
     ["NOTIFY_AUTHORIZATION=yes", "NOTIFY_ACTION_REQUIRED=false"], {}, "false"),
    ("CAT-10: empty value is undefined", "NOTIFY_AUTHORIZATION",
     ["NOTIFY_AUTHORIZATION=", "NOTIFY_ACTION_REQUIRED=true"], {}, "true"),
    ("CAT-10: empty environment value is undefined", "NOTIFY_AUTHORIZATION", ["NOTIFY_AUTHORIZATION=false"],
     {"NOTIFY_AUTHORIZATION": ""}, "false"),
    ("CAT-11: failure defaults on", "NOTIFY_FAILURE", ["TELEGRAM_ENABLED=true"], {}, "true"),
    ("CAT-11: completion follows attention_required", "NOTIFY_COMPLETION", ["NOTIFY_LEVEL=attention_required"], {},
     "false"),
    ("CAT-11: environment completion overrides the file", "NOTIFY_COMPLETION", ["NOTIFY_COMPLETION=false"],
     {"NOTIFY_COMPLETION": "true"}, "true"),
]


class Sandbox(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.hook = hookimpl.deploy(self.root / "deploy/.config/ai-notify")

    def home(self, name):
        home = self.root / name
        home.mkdir(parents=True, exist_ok=True)
        return home

    def run_hook(self, event, tool, stdin="", env=None, *, home="default-home", dry_run=True):
        environment = {**ENV, "HOME": str(self.home(home)), **(env or {})}
        if dry_run:
            environment["TELEGRAM_DRY_RUN"] = "true"
        result = subprocess.run([sys.executable, str(self.hook), event, tool], input=stdin, text=True,
                                capture_output=True, env=environment, timeout=15)
        self.returncode = result.returncode
        return result.stdout.rstrip("\n")


class HookCaseTests(Sandbox):
    def test_hook_cases(self):
        for case, event, tool, stdin, env, expected in HOOK_CASES:
            with self.subTest(case=case):
                output = self.run_hook(event, tool, stdin, env, home="native-home" if "exact" in expected
                                       else "default-home", dry_run="exact" not in expected)
                if "exact" in expected:
                    self.assertEqual((expected["exact"], 0), (output, self.returncode))
                if expected.get("empty"):
                    self.assertEqual("", output)
                for text in expected.get("has", []):
                    self.assertIn(text, output)
                for text in expected.get("lacks", []):
                    self.assertNotIn(text, output)
                for pattern in expected.get("lacks_re", []):
                    self.assertIsNone(re.search(pattern, output), output)

    def test_golden_messages(self):
        for case, title, tool, last, event, payload, env in GOLDEN_CASES:
            with self.subTest(case=case):
                output = self.run_hook(event, tool, payload, env)
                output = re.sub(r"(?m)^⏰ .*", "⏰ <time>", output)
                self.assertEqual(f"{title}\n\n🤖 {tool}\n📂 golden-project\n⏰ <time>\n\n{last}", output)


class AntigravityApprovalTests(Sandbox):
    def sequence(self, home, env):
        env = {"NOTIFY_AUTHORIZATION_DELAY_SECONDS": "0", **env}
        return [self.run_hook("antigravity-statusline", "Antigravity CLI", state, env, home=home)
                for state in (AGY_STATUS_TRUE, AGY_STATUS_TRUE, AGY_STATUS_FALSE, AGY_STATUS_TRUE)]

    def test_transitions_under_both_levels(self):
        for level in ("all", "attention_required"):
            with self.subTest(level=level):
                outputs = self.sequence(f"agy-{level}", {"NOTIFY_LEVEL": level})
                text = "\n".join(outputs)
                self.assertEqual(2, text.count("Waiting for Your Approval**"), text)
                self.assertEqual(("tool_use", "idle"), (outputs[1], outputs[2]))
                self.assertNotIn("private@example.com", text)

    def test_disabled_telegram_still_returns_compact_status(self):
        self.assertEqual("tool_use", self.run_hook("antigravity-statusline", "Antigravity CLI", AGY_STATUS_TRUE,
                                                   home="native-home", dry_run=False))

    def test_disabled_delivery_still_clears_a_false_transition(self):
        self.run_hook("antigravity-statusline", "Antigravity CLI", AGY_STATUS_TRUE, home="agy-disabled")
        self.run_hook("antigravity-statusline", "Antigravity CLI", AGY_STATUS_FALSE, {"TELEGRAM_ENABLED": "false"},
                      home="agy-disabled", dry_run=False)
        state = self.root / "agy-disabled/.config/ai-notify/state/antigravity-status-conversation.pending"
        self.assertFalse(state.exists())


class RegistryTests(Sandbox):
    def registry(self, home, *operations, cwd=None):
        code = ("import sys\nsys.path.insert(0, sys.argv[1])\nfrom notify_runtime import hosts\n"
                "for operation in sys.argv[3:]:\n    getattr(hosts, operation)(sys.argv[2])\n")
        result = subprocess.run([sys.executable, "-I", "-B", "-c", code, str(ROOT), str(self.fake_hook(home)),
                                 *operations], cwd=cwd or home, env={**ENV, "HOME": str(home)},
                                capture_output=True, text=True, timeout=30)
        return result.stdout + result.stderr

    @staticmethod
    def fake_hook(home):
        return home / ".config/ai-notify/hooks/telegram-notify.py"

    @staticmethod
    def commands(path, prefix):
        def walk(value):
            if isinstance(value, dict):
                yield value
                for item in value.values():
                    yield from walk(item)
            elif isinstance(value, list):
                for item in value:
                    yield from walk(item)
        data = json.loads(path.read_text())
        return [item for item in walk(data) for field in ("command", "bash")
                if isinstance(item.get(field), str) and item[field].startswith(prefix)]

    def registry_home(self):
        home = self.home("registry-home")
        for directory in (".codex", ".gemini/config", ".gemini/antigravity-cli", ".config/ai-notify/hooks"):
            (home / directory).mkdir(parents=True, exist_ok=True)
        self.fake_hook(home).touch()
        return home

    def test_supported_hosts_register_twice_and_gemini_is_cleanup_only(self):
        home = self.registry_home()
        hook, shell = self.fake_hook(home), self.fake_hook(home).with_name("telegram-notify.sh")
        gemini = home / ".gemini/settings.json"
        gemini.write_text(json.dumps({"theme": "dark", "hooks": {
            "AfterAgent": [{"hooks": [{"type": "command", "command": f'bash "{shell}" AfterAgent "Gemini CLI"'},
                                      {"type": "command", "command": "other-after"}]}],
            "Notification": [{"hooks": [{"type": "command", "command": f'bash "{shell}" notification "Gemini CLI"'},
                                        {"type": "command", "command": "other-notification"}]}]}}))
        self.registry(home, "register_hook", "register_hook")
        claude, agy = home / ".claude/settings.json", home / ".gemini/config/hooks.json"
        self.assertEqual([], self.commands(gemini, f'bash "{shell}"'))
        self.assertEqual(1, len(self.commands(gemini, "other-after")))
        self.assertEqual(1, len(self.commands(gemini, "other-notification")))
        self.assertEqual(1, len(self.commands(claude, f'python3 "{hook}" stop')))
        approval = home / ".gemini/antigravity-cli/settings.json"
        self.assertEqual(f'python3 "{hook}" antigravity-statusline "Antigravity CLI"',
                         json.loads(approval.read_text())["statusLine"]["command"])
        for path in (claude, agy):
            self.assertNotIn("statusMessage", path.read_text())
        self.assertNotIn("Gemini CLI", self.registry(home, "show_hook_status"))

        self.registry(home, "unregister_hook")
        for path in (claude, home / ".codex/hooks.json", agy):
            self.assertEqual([], self.commands(path, f'python3 "{hook}"'), path)
        self.assertNotIn("statusLine", json.loads(approval.read_text()))
        self.assertEqual("dark", json.loads(gemini.read_text())["theme"])

    def test_existing_status_line_is_kept_and_reported(self):
        home = self.home("conflict-home")
        (home / ".gemini/antigravity-cli").mkdir(parents=True)
        self.fake_hook(home).parent.mkdir(parents=True)
        self.fake_hook(home).touch()
        settings = home / ".gemini/antigravity-cli/settings.json"
        settings.write_text('{"statusLine":{"type":"command","command":"/existing/status.sh"}}')
        output = self.registry(home, "register_hook_antigravity_statusline")
        self.assertIn("existing statusLine.command", output)
        self.registry(home, "register_hook")
        self.assertEqual("/existing/status.sh", json.loads(settings.read_text())["statusLine"]["command"])
        self.assertIn("Antigravity approval: unavailable", self.registry(home, "show_hook_status"))

    def test_copilot_registers_both_events_once_and_unregisters_them(self):
        home = self.registry_home()
        hook = self.fake_hook(home)
        repo = self.home("copilot-repo")
        subprocess.run(["git", "init", "-q"], cwd=repo, env=ENV, check=True)
        copilot = repo / ".github/hooks/hooks.json"
        copilot.parent.mkdir(parents=True)
        copilot.write_text('{"version":1,"hooks":{"otherEvent":[{"type":"command","bash":"other-command"}]}}')
        self.registry(home, "register_hook_copilot", "register_hook_copilot", cwd=repo)
        data = json.loads(copilot.read_text())["hooks"]
        for event in ("sessionEnd", "userPromptSubmitted"):
            self.assertEqual(1, len([item for item in data[event] if item.get("type") == "command"
                                     and item["bash"].startswith(f'python3 "{hook}" {event}')]), event)
        self.assertNotIn("statusMessage", copilot.read_text())
        self.registry(home, "unregister_hook_copilot", cwd=repo)
        data = json.loads(copilot.read_text())["hooks"]
        self.assertEqual(([], []), (data.get("sessionEnd", []), data.get("userPromptSubmitted", [])))
        self.assertEqual("other-command", data["otherEvent"][0]["bash"])


class LevelMigrationTests(Sandbox):
    def setup(self, home, *args, stdin):
        fake_bin = self.home("fake-bin")
        (fake_bin / "curl").write_text('#!/usr/bin/env bash\n'
                                       'echo "{\\"ok\\":true,\\"result\\":[{\\"message\\":{\\"chat\\":{\\"id\\":12345}}}]}"\n')
        (fake_bin / "python3").write_text(f'#!/bin/sh\n[ "$1 $2" = "-m venv" ] && exit 1\nexec {sys.executable} "$@"\n')
        for name in ("curl", "python3"):
            (fake_bin / name).chmod(0o755)
        env = {**ENV, "HOME": str(home), "PATH": f"{fake_bin}{os.pathsep}{ENV['PATH']}"}
        result = subprocess.run([sys.executable, str(SETUP), *args], input=stdin, text=True, capture_output=True,
                                cwd=home, env=env, timeout=60)
        return result.stdout + result.stderr

    @staticmethod
    def sourced(home, name):
        return subprocess.run(["bash", "-c", f'source "$1"; printf "%s" "${{{name}:-}}"', "_",
                               str(home / ".config/ai-notify/config")], capture_output=True, text=True).stdout

    def configured(self, name, level):
        home = self.home(name)
        (home / ".config/ai-notify").mkdir(parents=True)
        (home / ".config/ai-notify/config").write_text(
            f'TELEGRAM_ENABLED=true\nTELEGRAM_BOT_TOKEN="test-token"\nTELEGRAM_CHAT_ID="12345"\nNOTIFY_LEVEL={level}\n')
        return home

    def test_fresh_install_persists_attention_required(self):
        home = self.home("install-home")
        (home / ".gemini/antigravity-cli").mkdir(parents=True)
        self.setup(home, "install", stdin="test-token\n\nattention_required\nall\nn\nn\n")
        self.assertEqual("attention_required", self.sourced(home, "NOTIFY_LEVEL"))

    def test_legacy_level_update_persists_the_canonical_value(self):
        home = self.configured("update-home", "notify_only")
        self.setup(home, "update", "notify_level", stdin="\nattention_required\nall\n")
        self.assertEqual("attention_required", self.sourced(home, "NOTIFY_LEVEL"))
        self.assertEqual("test-token", self.sourced(home, "TELEGRAM_BOT_TOKEN"))

    def test_invalid_level_is_rejected_without_a_change(self):
        home = self.configured("invalid-home", "all")
        output = self.setup(home, "update", "notify_level", stdin="invalid\nall\n")
        self.assertIn("Invalid", output)
        self.assertEqual("all", self.sourced(home, "NOTIFY_LEVEL"))


class LegacyCategoryTests(Sandbox):
    def category(self, key, lines, env):
        home = self.home("category-home")
        (home / ".config/ai-notify").mkdir(parents=True, exist_ok=True)
        (home / ".config/ai-notify/config").write_text("".join(line + "\n" for line in lines))
        code = ("import sys; sys.path.insert(0, sys.argv[1])\nfrom notify_runtime.hook import Hook\n"
                "hook = Hook([], ''); hook.load_settings(); print(hook.config.category_value(sys.argv[2], hook.level))")
        result = subprocess.run([sys.executable, "-I", "-B", "-c", code, str(ROOT), key], capture_output=True,
                                text=True, env={"PATH": ENV["PATH"], "HOME": str(home), **env}, timeout=15)
        return result.stdout.strip()

    def test_legacy_config_fixtures(self):
        for case, key, lines, env, expected in CATEGORY_CASES:
            with self.subTest(case=case):
                keys = (key,) if key else ("NOTIFY_AUTHORIZATION", "NOTIFY_USER_INPUT")
                self.assertEqual(expected, " ".join(self.category(k, lines, env) for k in keys))


if __name__ == "__main__":
    unittest.main()
