"""Hook fallbacks, Claude Code notification types and Antigravity termination reasons, moved from
the former Bash suite."""

from __future__ import annotations

import json
import os
import unittest

from shellcases import ShellCase, add_case, flag, grep

LEGACY_GEMINI = {"GEMINI_PROJECT_DIR": "/tmp/legacy-gemini-project"}


class HookFallbackTests(ShellCase):
    """Legacy Gemini environment must not affect generic host or project fallback."""

    def test_bug_01(self):
        """BUG-03: GEMINI_PROJECT_DIR is ignored"""
        self.assertNotGrep(self.hook("stop", env=LEGACY_GEMINI), "legacy-gemini-project")

    def test_bug_02(self):
        """BUG-03: missing payload and Claude path falls back to PWD"""
        self.assertGrep(self.hook("stop", env=LEGACY_GEMINI), os.path.basename(os.environ.get("PWD", os.getcwd())))

    def test_bug_03(self):
        """BUG-03: missing explicit tool name stays generic"""
        self.assertGrep(self.hook("stop", env=LEGACY_GEMINI), "AI CLI")


def claude_notification(kind: str) -> str:
    if kind:
        return (f'{{"hook_event_name":"Notification","notification_type":"{kind}","message":"Claude says {kind}",'
                '"cwd":"/tmp/p"}')
    return '{"hook_event_name":"Notification","message":"Claude says untyped","cwd":"/tmp/p"}'


class ClaudeNotificationTypeTests(ShellCase):
    def notify(self, kind, env=None, **kwargs):
        return self.hook("notification", "Claude Code", stdin=claude_notification(kind), env=env, **kwargs)

    def test_claude_type_09(self):
        """CLAUDE-TYPE-02: a notification without a type is waiting for response"""
        self.assertGrep(self.notify(""), "Claude says untyped")

    def test_claude_type_10(self):
        """CLAUDE-TYPE-02: untyped notification with NOTIFY_ACTION_REQUIRED=true in the environment is still sent"""
        home = self.tmp / "claude-type-home"
        (home / ".config/ai-notify").mkdir(parents=True)
        (home / ".config/ai-notify/config").write_text("NOTIFY_USER_INPUT=false\n")
        output = self.notify("", {"NOTIFY_ACTION_REQUIRED": "true"}, home=home)
        self.assertEqual("true", flag(grep(output, "Claude says untyped")))

    def test_claude_type_15(self):
        """CLAUDE-TYPE-04: permission_prompt follows the authorization switch"""
        self.assertEqual("", self.notify("permission_prompt", {"NOTIFY_AUTHORIZATION": "false",
                                                               "NOTIFY_AUTHORIZATION_DELAY_SECONDS": "0"}))

    def test_claude_type_16(self):
        """CLAUDE-TYPE-04: permission_prompt is an authorization notice"""
        # This payload has no transcript_path, so the wait cannot be confirmed (review codex-01a1ee38-r02/F-02).
        self.assertGrep(self.notify("permission_prompt", {"NOTIFY_AUTHORIZATION_DELAY_SECONDS": "0"}),
                        "Approval Status Unknown")


for index, kind in enumerate(("idle_prompt", "agent_needs_input", "elicitation_dialog", "elicitation_url_dialog")):
    @add_case(ClaudeNotificationTypeTests, f"test_claude_type_{2 * index + 1:02d}",
              f"CLAUDE-TYPE-01: {kind} is sent at once as waiting for response")
    def _(self, kind=kind):
        # the Bash suite's "${CLAUDE_TYPE//_/\\\\_}" under Bash 3.2: each _ becomes \\_, a backslash then _ in BRE.
        self.assertGrep(self.notify(kind), f"Claude says {kind}".replace("_", "\\\\_"))

    @add_case(ClaudeNotificationTypeTests, f"test_claude_type_{2 * index + 2:02d}",
              f"CLAUDE-TYPE-01: {kind} follows the user-input switch")
    def _(self, kind=kind):
        self.assertEqual("", self.notify(kind, {"NOTIFY_USER_INPUT": "false"}))

for number, kind in enumerate(("auth_success", "agent_completed", "quota_auto_resume_scheduled",
                               "plugin_notification"), 11):
    @add_case(ClaudeNotificationTypeTests, f"test_claude_type_{number:02d}",
              f"CLAUDE-TYPE-03: informational {kind} is not sent")
    def _(self, kind=kind):
        self.assertEqual("", self.notify(kind))


def claude_stop(*types: str) -> str:
    tasks = [{"id": f"t{number}", "type": kind, "status": "running", "description": "d"}
             for number, kind in enumerate(types)]
    return json.dumps({"hook_event_name": "Stop", "session_id": "s", "cwd": "/tmp/p", "background_tasks": tasks})


class ClaudeStopTests(ShellCase):
    """Payload shapes as Claude Code 2.1.351 sends them."""

    def stop(self, *types):
        return self.hook("stop", "Claude Code", stdin=claude_stop(*types))

    def test_no_completion_while_a_background_agent_runs(self):
        for types in (("subagent",), ("workflow",), ("shell", "subagent")):
            with self.subTest(types=types):
                self.assertEqual("", self.stop(*types))

    def test_completion_when_no_background_agent_runs(self):
        # A shell may be a dev server that never ends, so it does not hold the notice back.
        for types in ((), ("shell",), ("monitor",)):
            with self.subTest(types=types):
                self.assertGrep(self.stop(*types), "Task Complete")

    def test_malformed_background_tasks_still_send_completion(self):
        for tasks in (None, "subagent", ["subagent"], {"type": "subagent"}):
            with self.subTest(tasks=tasks):
                payload = json.dumps({"hook_event_name": "Stop", "background_tasks": tasks})
                self.assertGrep(self.hook("stop", "Claude Code", stdin=payload), "Task Complete")

    def failure(self, error, env=None):
        return self.hook("claude-stop-failure", "Claude Code", env=env, stdin=json.dumps({
            "hook_event_name": "StopFailure", "session_id": "s", "cwd": "/tmp/p", "error": error,
            "error_details": "PRIVATE-ERROR-TEXT", "last_assistant_message": "PRIVATE-ERROR-TEXT"}))

    def test_api_error_is_task_stopped_with_a_fixed_label(self):
        for error, label in (("rate_limit", "rate limit reached"), ("model_not_found", "model not found"),
                             ("something_new", "API error"), (None, "API error")):
            with self.subTest(error=error):
                output = self.failure(error)
                self.assertGrep(output, "Task Stopped")
                self.assertGrep(output, f"Execution ended: {label} #StopFailure")
                self.assertNotGrep(output, "PRIVATE-ERROR-TEXT")

    def test_api_error_follows_the_failure_switch(self):
        self.assertEqual("", self.failure("rate_limit", {"NOTIFY_FAILURE": "false"}))
        self.assertGrep(self.failure("rate_limit", {"NOTIFY_LEVEL": "attention_required"}), "Task Stopped")


def agy_stop(reason: str, idle: str = "true") -> str:
    """A payload with a private error text."""
    return (f'{{"terminationReason":"{reason}","error":"PRIVATE-ERROR-TEXT","fullyIdle":{idle},'
            '"conversationId":"agy-reason","workspacePaths":["/tmp/agy-project"]}')


class AntigravityReasonTests(ShellCase):
    def stop(self, reason, idle="true", **kwargs):
        return self.hook("antigravity-stop", "Antigravity CLI", stdin=agy_stop(reason, idle), **kwargs)

    def test_agy_reason_05(self):
        """AGY-REASON-02: NO_TOOL_CALL while background work runs sends nothing"""
        self.assertEqual("", self.stop("NO_TOOL_CALL", "false"))

    def test_agy_reason_08(self):
        """AGY-REASON-03: a cancelled stop still lets Antigravity stop"""
        home = self.tmp / "native-home"  # a HOME without Telegram settings, for native responses
        home.mkdir(exist_ok=True)
        self.assertEqual('{"decision":"stop"}', self.stop("USER_CANCELED", home=home, dry_run=False))


for number, reason in enumerate(("NO_TOOL_CALL", "no_tool_call", "model_stop", "MODEL_STOP"), 1):
    @add_case(AntigravityReasonTests, f"test_agy_reason_{number:02d}",
              f"AGY-REASON-01: {reason} with fullyIdle is Task Complete")
    def _(self, reason=reason):
        self.assertGrep(self.stop(reason), "Task Complete")

for number, reason in enumerate(("USER_CANCELED", "user_canceled"), 6):
    @add_case(AntigravityReasonTests, f"test_agy_reason_{number:02d}", f"AGY-REASON-03: {reason} sends nothing")
    def _(self, reason=reason):
        self.assertEqual("", self.stop(reason))

for number, (reason, label) in enumerate((
        ("ERROR", "Execution ended: error"), ("MAX_INVOCATIONS", "Execution ended: max invocations reached"),
        ("MAX_TOKEN_BUDGET_EXCEEDED", "Execution ended: token budget exceeded"),
        ("MAX_FORCED_INVOCATIONS", "Execution ended: max forced invocations reached"),
        ("TERMINAL_STEP_TYPE", "Execution ended: terminal step"),
        ("SOMETHING_NEW", "Execution ended: execution stopped")), 9):
    @add_case(AntigravityReasonTests, f"test_agy_reason_{number:02d}",
              f"AGY-REASON-04: {reason} is Task Stopped with its fixed label")
    def _(self, reason=reason, label=label):
        output = self.stop(reason)
        self.assertEqual("true true false false", " ".join(flag(found) for found in (
            grep(output, "Task Stopped"), grep(output, f"{label} #", fixed=True), grep(output, "Task Complete"),
            grep(output, "PRIVATE-ERROR-TEXT"))))


if __name__ == "__main__":
    unittest.main()
