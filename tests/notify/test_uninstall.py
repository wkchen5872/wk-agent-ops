from __future__ import annotations

from contextlib import ExitStack
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SETUP = Path(__file__).resolve().parents[2] / "scripts" / "notify" / "telegram/setup.py"
HOST_STEPS = ("Claude Code", "Gemini (legacy cleanup)", "Codex",
              "Antigravity completion", "Antigravity approval", "Pi", "Copilot CLI")
INDEPENDENT_STEPS = (*HOST_STEPS, "remaining hosts", "Antigravity state", "Codex runtime")


def _uninstall_with_fault(fault, trace):
    sys.path.insert(0, str(SETUP.parents[1]))
    from notify_runtime import cli, config, deploy, hosts

    settings = Path.home() / ".config/ai-notify/config"

    def perform(stage, action, *args, **kwargs):
        keys = [line for line in settings.read_text().splitlines() if line.startswith("TELEGRAM_")]
        with Path(trace).open("a") as stream:
            stream.write(json.dumps([stage, keys == ["TELEGRAM_ENABLED=false"]]) + "\n")
        if stage == fault:
            raise RuntimeError(f"injected failure at {stage}")
        return action(*args, **kwargs)

    original_edit = hosts._edit

    def edit(host, *args, **kwargs):
        if kwargs.get("remove") and host.label in HOST_STEPS[:-2]:
            return perform(host.label, original_edit, host, *args, **kwargs)
        return original_edit(host, *args, **kwargs)

    original_remove_prefix = config.Config.remove_prefix

    def remove_prefix(instance, *args, **kwargs):
        stage = "disable preflight" if kwargs.get("replacement") else "final config"
        return perform(stage, original_remove_prefix, instance, *args, **kwargs)

    def observe(stage, action):
        def observed(*args, **kwargs):
            return perform(stage, action, *args, **kwargs)
        return observed

    with ExitStack() as stack:
        for owner, method, stage in (
            (hosts, "unregister_pi_extension", "Pi"),
            (hosts, "unregister_hook_copilot", "Copilot CLI"),
            (hosts, "remaining_hosts", "remaining hosts"),
            (hosts, "clear_antigravity_notify_state", "Antigravity state"),
            (deploy, "remove_codex_notify_runtime", "Codex runtime"),
            (cli.Setup, "_remove_deployed_hook", "deployed hook"),
        ):
            stack.enter_context(patch.object(owner, method, observe(stage, getattr(owner, method))))
        stack.enter_context(patch.object(hosts, "_edit", edit))
        stack.enter_context(patch.object(config.Config, "remove_prefix", remove_prefix))
        sys.argv = [str(SETUP), "uninstall"]
        runpy.run_path(str(SETUP), run_name="__main__")


class UninstallTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.configure_fixture(Path(work.name))

    def configure_fixture(self, root):
        self.root = root
        self.home = self.root / "home"
        self.repo = self.root / "repo"
        self.repo.mkdir(parents=True)
        self.env = {key: value for key, value in os.environ.items()
                    if not key.startswith(("GIT_", "NOTIFY_", "TELEGRAM_")) and key != "PI_CODING_AGENT_DIR"}
        self.env["HOME"] = str(self.home)
        self.notify = self.home / ".config/ai-notify"
        # A previous Bash deployment; setup that deploys adds the Python hook beside it.
        self.shell = self.notify / "hooks/telegram-notify.sh"
        self.hook = self.notify / "hooks/telegram-notify.py"
        self.write(self.shell, "# deployed hook\n")
        self.write(self.notify / "lib/config.sh", "# deployed lib\n")
        self.write(self.notify / "config", "TELEGRAM_ENABLED=true\nNOTIFY_LEVEL=all\n")
        self.claude = self.home / ".claude/settings.json"
        self.codex = self.home / ".codex/hooks.json"
        self.copilot = self.repo / ".github/hooks/hooks.json"

    def write(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def setup(self, *args, answers=""):
        return subprocess.run(
            [sys.executable, str(SETUP), *args],
            cwd=self.repo, env=self.env, input=answers, capture_output=True, text=True, timeout=15,
        )

    def uninstall(self, answers="y\n"):
        return self.setup("uninstall", answers=answers)

    def deploy(self):
        config = self.notify / "config"
        with config.open("a") as stream:
            stream.write("NOTIFY_AUTHORIZATION=false\nNOTIFY_USER_INPUT=false\n")
        result = self.setup("update", "fix-hooks")
        self.assertEqual(result.returncode, 0, result.stderr)

    def copilot_curl_calls(self):
        marker = self.home / "curl-invocations"
        marker.unlink(missing_ok=True)
        curl = self.home / "bin/curl"
        self.write(curl, '#!/bin/sh\nprintf "called\\n" >> "$HOME/curl-invocations"\n')
        curl.chmod(0o755)
        env = {**self.env, "PATH": str(curl.parent) + os.pathsep + self.env["PATH"],
               "TELEGRAM_ENABLED": "true", "TELEGRAM_BOT_TOKEN": "fixture-token", "TELEGRAM_CHAT_ID": "123"}
        result = subprocess.run(
            [sys.executable, str(self.hook), "sessionEnd", "Copilot CLI"], input="{}", env=env,
            capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return marker.read_text().splitlines() if marker.exists() else []

    def test_invalid_claude_settings_does_not_block_codex_cleanup(self):
        bad = '{"hooks": {"Stop": [{"command": ' + json.dumps(f'bash "{self.shell}" stop') + '},]}}'
        self.write(self.claude, bad)
        self.write(self.codex, json.dumps({
            "hooks": {"Stop": [{"hooks": [{"type": "command", "command": f'bash "{self.shell}" codex-stop "Codex"'}]}]},
            "keep": True,
        }))
        result = self.uninstall()
        with self.subTest(behavior="continues removing Codex entries"):
            self.assertEqual(json.loads(self.codex.read_text()), {"hooks": {}, "keep": True})
        with self.subTest(behavior="asks user to rerun"):
            self.assertIn("重跑", result.stdout)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.claude.read_text(), bad)
        self.assertTrue(self.shell.exists())
        self.assertEqual((self.notify / "config").read_text(), "NOTIFY_LEVEL=all\nTELEGRAM_ENABLED=false\n")

        self.write(self.claude, bad.replace(",]", "]"))
        result = self.uninstall()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(str(self.shell), self.claude.read_text())
        self.assertFalse(self.shell.exists())
        self.assertFalse((self.notify / "lib").exists())

    def test_declining_copilot_removal_disables_retained_hook(self):
        original = {"version": 1, "hooks": {"sessionStart": [{"type": "command", "bash": "other"}]}}
        self.write(self.copilot, json.dumps(original))
        self.deploy()
        result = self.setup("update", "copilot-hooks")
        self.assertEqual(result.returncode, 0, result.stderr)
        registered = self.copilot.read_bytes()
        config = self.notify / "config"
        with config.open("a") as stream:
            stream.write("TELEGRAM_BOT_TOKEN=stored-token\nTELEGRAM_CHAT_ID=456\n")

        self.assertEqual(self.copilot_curl_calls(), ["called"])
        result = self.uninstall("y\nn\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.copilot.read_bytes(), registered)
        self.assertTrue(self.hook.exists())
        self.assertIn(str(self.copilot), result.stdout)
        self.assertEqual(
            [line for line in config.read_text().splitlines() if line.startswith("TELEGRAM_")],
            ["TELEGRAM_ENABLED=false"],
        )
        self.assertEqual(self.copilot_curl_calls(), [], "the retained hook called curl with inherited credentials")

        templates = self.hook.parent / "templates"
        mode = templates.stat().st_mode & 0o777
        try:
            templates.chmod(0)
            if not os.access(templates, os.X_OK):
                result = self.uninstall("y\ny\n")
                self.assertNotEqual(result.returncode, 0)
                self.assertTrue(self.hook.exists())
                self.assertIn("TELEGRAM_ENABLED=false", config.read_text())
        finally:
            templates.chmod(mode)

        result = self.uninstall("y\ny\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(self.copilot.read_text()), original)
        self.assertFalse(self.hook.exists())
        self.assertNotIn("TELEGRAM_", (self.notify / "config").read_text())

    def assert_cleanup_failure_leaves_hook_disabled(self, blocked, accessible):
        original = {"version": 1, "hooks": {"sessionStart": [{"type": "command", "bash": "other"}]}}
        self.write(self.copilot, json.dumps(original))
        self.deploy()
        result = self.setup("update", "copilot-hooks")
        self.assertEqual(result.returncode, 0, result.stderr)
        registered = self.copilot.read_bytes()
        deployed = self.hook.read_bytes()
        config = self.notify / "config"
        with config.open("a") as stream:
            stream.write("TELEGRAM_BOT_TOKEN=stored-token\nTELEGRAM_CHAT_ID=456\n")

        # No Codex worker ran. Isolate runtime deletion from the stop command's state writes.
        (self.hook.parent / "codex-wait.py").unlink()
        self.write(blocked, "pending")
        self.write(accessible, "pending")
        self.assertEqual(self.copilot_curl_calls(), ["called"])
        directory = blocked.parent
        mode = directory.stat().st_mode & 0o777
        try:
            directory.chmod(0o500)
            if os.access(directory, os.W_OK):
                self.skipTest("user can write to a mode 0500 directory")
            result = self.uninstall("y\nn\n")
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual(self.copilot.read_bytes(), registered)
            self.assertEqual(self.hook.read_bytes(), deployed)
            self.assertTrue(blocked.exists())
            with self.subTest(check="retained hook does not call curl"):
                self.assertEqual(self.copilot_curl_calls(), [])
            with self.subTest(check="only the disable value remains"):
                self.assertEqual(
                    [line for line in config.read_text().splitlines() if line.startswith("TELEGRAM_")],
                    ["TELEGRAM_ENABLED=false"],
                )
            with self.subTest(check="accessible cleanup continues"):
                self.assertFalse(accessible.exists())
            with self.subTest(check="failure and retry are reported"):
                self.assertIn(blocked.name, result.stderr)
                self.assertIn("Permission denied", result.stderr)
                self.assertIn(str(self.copilot), result.stdout)
                self.assertIn("重跑", result.stdout)
        finally:
            directory.chmod(mode)

        result = self.uninstall("y\ny\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(self.copilot.read_text()), original)
        self.assertFalse(self.hook.exists())
        self.assertFalse(blocked.exists())
        self.assertFalse(accessible.exists())
        self.assertNotIn("TELEGRAM_", config.read_text())

    def test_antigravity_cleanup_failure_leaves_hook_disabled(self):
        self.assert_cleanup_failure_leaves_hook_disabled(
            self.notify / "state/antigravity-fixture.pending",
            self.notify / "runtime/codex-wait/fixture",
        )

    def test_codex_cleanup_failure_leaves_hook_disabled(self):
        self.assert_cleanup_failure_leaves_hook_disabled(
            self.notify / "runtime/codex-wait/fixture",
            self.notify / "state/antigravity-fixture.pending",
        )

    def assert_pi_permission_failure_leaves_hook_disabled(self, copilot_answer, *, block_parent=True):
        subprocess.run(["git", "init", "-q"], cwd=self.repo, env=self.env, check=True)
        original = {"version": 1, "hooks": {"sessionStart": [{"type": "command", "bash": "other"}]}}
        self.write(self.copilot, json.dumps(original))
        self.deploy()
        result = self.setup("update", "copilot-hooks")
        self.assertEqual(result.returncode, 0, result.stderr)
        registered = self.copilot.read_bytes()
        deployed = self.hook.read_bytes()

        pi_extension = self.home / ".pi/agent/extensions/ai-notify.ts"
        owned = (SETUP.parents[1] / "pi/ai-notify.ts").read_bytes()
        pi_extension.parent.mkdir(parents=True, exist_ok=True)
        pi_extension.write_bytes(owned)
        pending = self.notify / "state/antigravity-fixture.pending"
        self.write(pending, "pending")
        runtime = self.notify / "runtime/codex-wait/fixture"
        self.write(runtime, "runtime")
        config = self.notify / "config"
        with config.open("a") as stream:
            stream.write("TELEGRAM_BOT_TOKEN=stored-token\nTELEGRAM_CHAT_ID=456\n")

        self.assertEqual(self.copilot_curl_calls(), ["called"])
        blocked = pi_extension.parent if block_parent else pi_extension
        mode = blocked.stat().st_mode & 0o777
        try:
            blocked.chmod(0)
            if os.access(blocked, os.X_OK if block_parent else os.R_OK):
                self.skipTest("user can access the Pi fixture despite mode 000")
            answers = "y\n" if copilot_answer is None else f"y\n{copilot_answer}\n"
            result = self.uninstall(answers)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual(self.hook.read_bytes(), deployed)
            with self.subTest(check="retained hook does not call curl"):
                self.assertEqual(self.copilot_curl_calls(), [])
            with self.subTest(check="only the disable value remains"):
                self.assertEqual(
                    [line for line in config.read_text().splitlines() if line.startswith("TELEGRAM_")],
                    ["TELEGRAM_ENABLED=false"],
                )
            with self.subTest(check="accessible cleanup continues"):
                self.assertFalse(pending.exists())
                self.assertFalse(runtime.parent.exists())
            with self.subTest(check="Copilot choice processed"):
                if copilot_answer == "y":
                    self.assertEqual(json.loads(self.copilot.read_text()), original)
                else:
                    self.assertEqual(self.copilot.read_bytes(), registered)
                    self.assertIn(str(self.copilot), result.stdout.partition("已跳過")[2])
                    if copilot_answer == "n":
                        self.assertIn("removal declined", result.stdout)
            with self.subTest(check="failure and retry are reported"):
                self.assertIn(str(pi_extension), result.stderr)
                self.assertIn("Permission denied", result.stderr)
                self.assertIn(str(pi_extension), result.stdout.partition("已跳過")[2])
                self.assertIn("重跑", result.stdout)
        finally:
            blocked.chmod(mode)

        self.assertEqual(pi_extension.read_bytes(), owned)
        result = self.uninstall("y\ny\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(self.copilot.read_text()), original)
        self.assertFalse(pi_extension.exists())
        self.assertFalse(self.hook.exists())
        self.assertNotIn("TELEGRAM_", config.read_text())

    def test_inaccessible_pi_extension_leaves_copilot_hook_disabled(self):
        self.assert_pi_permission_failure_leaves_hook_disabled("n")

    def test_inaccessible_pi_extension_alone_keeps_hook_disabled(self):
        self.assert_pi_permission_failure_leaves_hook_disabled("y")

    def test_unreadable_pi_extension_file_keeps_hook_disabled(self):
        self.assert_pi_permission_failure_leaves_hook_disabled("y", block_parent=False)

    def test_inaccessible_pi_extension_and_missing_copilot_answer_retain_hooks(self):
        self.assert_pi_permission_failure_leaves_hook_disabled(None)

    def uninstall_with_fault(self, fault):
        original_copilot = {"version": 1, "hooks": {"sessionStart": [{"type": "command", "bash": "other"}]}}
        self.write(self.copilot, json.dumps(original_copilot))
        self.codex.parent.mkdir()
        (self.home / ".gemini/antigravity-cli").mkdir(parents=True)
        self.deploy()
        result = self.setup("update", "copilot-hooks")
        self.assertEqual(result.returncode, 0, result.stderr)
        pi_extension = self.home / ".pi/agent/extensions/ai-notify.ts"
        self.write(pi_extension, (SETUP.parents[1] / "pi/ai-notify.ts").read_text())
        pending = self.notify / "state/antigravity-fixture.pending"
        self.write(pending, "pending")
        runtime = self.notify / "runtime/codex-wait/fixture"
        self.write(runtime, "runtime")
        settings = self.notify / "config"
        with settings.open("a") as stream:
            stream.write("TELEGRAM_BOT_TOKEN=stored-token\nTELEGRAM_CHAT_ID=456\n")
        self.assertEqual(self.copilot_curl_calls(), ["called"])
        before = {path: path.read_bytes() for path in (
            self.hook, self.claude, self.codex, self.home / ".gemini/config/hooks.json",
            self.home / ".gemini/antigravity-cli/settings.json", self.copilot, pi_extension,
            pending, runtime, settings,
        )}
        trace = self.root / "cleanup.jsonl"
        invocation = 'import runpy, sys; runpy.run_path(sys.argv[1])["_uninstall_with_fault"](*sys.argv[2:])'
        result = subprocess.run(
            [sys.executable, "-I", "-B", "-c", invocation, __file__, fault, str(trace)],
            cwd=self.repo, env=self.env, input="y\ny\n", capture_output=True, text=True, timeout=15,
        )
        steps = [json.loads(line) for line in trace.read_text().splitlines()]
        return result, steps, before, original_copilot

    def test_unexpected_uninstall_failure_keeps_notifications_disabled_and_allows_retry(self):
        root = self.root
        for index, fault in enumerate((*INDEPENDENT_STEPS, "deployed hook", "final config")):
            with self.subTest(fault=fault):
                self.configure_fixture(root / f"case-{index}")
                result, steps, before, original_copilot = self.uninstall_with_fault(fault)
                expected = list(INDEPENDENT_STEPS)
                if fault in ("deployed hook", "final config"):
                    expected.append("deployed hook")
                if fault == "final config":
                    expected.append("final config")
                with self.subTest(check="preflight and independent steps"):
                    self.assertEqual(steps[0], ["disable preflight", False])
                    self.assertCountEqual(steps[1:], [[stage, True] for stage in expected])
                with self.subTest(check="failure and retry are reported"):
                    self.assertEqual(result.returncode, 1, result.stderr)
                    report = result.stdout + result.stderr
                    self.assertIn("未完成", report)
                    self.assertIn(f"injected failure at {fault}", report)
                    self.assertIn("重跑", result.stdout)

                config = self.notify / "config"
                with self.subTest(check="disable setting remains"):
                    self.assertEqual(
                        [line for line in config.read_text().splitlines() if line.startswith("TELEGRAM_")],
                        ["TELEGRAM_ENABLED=false"],
                    )
                with self.subTest(check="retained hook does not call curl"):
                    if fault == "final config":
                        self.assertFalse(self.hook.exists())
                    else:
                        self.assertEqual(self.hook.read_bytes(), before[self.hook])
                        self.assertEqual(self.copilot_curl_calls(), [])

                result = self.uninstall("y\ny\n")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(self.copilot.read_text()), original_copilot)
                self.assertFalse(self.hook.exists())
                self.assertFalse((self.home / ".pi/agent/extensions/ai-notify.ts").exists())
                self.assertFalse((self.notify / "state/antigravity-fixture.pending").exists())
                self.assertFalse((self.notify / "runtime/codex-wait").exists())
                self.assertNotIn("TELEGRAM_", config.read_text())

    def test_disable_preflight_failure_leaves_uninstallation_unstarted(self):
        result, steps, before, _ = self.uninstall_with_fault("disable preflight")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(steps, [["disable preflight", False]])
        self.assertIn(str(self.notify / "config"), result.stderr)
        self.assertIn("injected failure at disable preflight", result.stderr)
        self.assertEqual({path: path.read_bytes() for path in before}, before)

    def test_inaccessible_copilot_settings_are_skipped_until_permissions_restored(self):
        self.deploy()
        original = {"version": 1, "hooks": {"sessionStart": [{"type": "command", "bash": "other"}]}}
        self.write(self.copilot, json.dumps(original))
        result = self.setup("update", "copilot-hooks")
        self.assertEqual(result.returncode, 0, result.stderr)
        registered = self.copilot.read_bytes()
        pending = self.notify / "state/antigravity-fixture.pending"
        self.write(pending, "pending")
        directory = self.copilot.parent
        mode = directory.stat().st_mode & 0o777
        try:
            directory.chmod(0)
            if os.access(directory, os.X_OK):
                self.skipTest("user can traverse a mode 000 directory")
            with self.subTest(action="repair"):
                result = self.setup("update", "fix-hooks")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(str(self.copilot), result.stdout.split("已跳過", 1)[1])
                self.assertIn("Permission denied", result.stdout)
            with self.subTest(action="uninstall"):
                result = self.uninstall()
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(str(self.copilot), result.stdout.split("已跳過", 1)[1])
                self.assertIn("Permission denied", result.stdout)
                self.assertIn("無法確認", result.stdout)
                self.assertIn("重跑", result.stdout)
                self.assertFalse(pending.exists())
                self.assertTrue(self.hook.exists())
                self.assertNotIn("TELEGRAM_ENABLED=true", (self.notify / "config").read_text())
        finally:
            directory.chmod(mode)

        self.assertEqual(self.copilot.read_bytes(), registered)
        result = self.uninstall("y\ny\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(self.copilot.read_text()), original)
        self.assertFalse(self.hook.exists())

    def test_unverifiable_claude_settings_keeps_deployed_hook(self):
        self.write(self.claude, '{"unrelated": true,}')
        result = self.uninstall()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(str(self.claude), result.stdout)
        self.assertIn("無法確認", result.stdout)
        self.assertTrue(self.shell.exists())
