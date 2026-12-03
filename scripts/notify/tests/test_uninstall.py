from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SETUP = Path(__file__).resolve().parents[1] / "telegram/setup.py"


class UninstallTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.home = self.root / "home"
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.env = {key: value for key, value in os.environ.items()
                    if not key.startswith(("GIT_", "NOTIFY_", "TELEGRAM_")) and key != "PI_CODING_AGENT_DIR"}
        self.env["HOME"] = str(self.home)
        self.notify = self.home / ".config/ai-notify"
        self.hook = self.notify / "hooks/telegram-notify.sh"
        self.write(self.hook, "# deployed hook\n")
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
            ["bash", str(self.hook), "sessionEnd", "Copilot CLI"], input="{}", env=env,
            capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return marker.read_text().splitlines() if marker.exists() else []

    def test_invalid_claude_settings_does_not_block_codex_cleanup(self):
        bad = '{"hooks": {"Stop": [{"command": ' + json.dumps(f'bash "{self.hook}" stop') + '},]}}'
        self.write(self.claude, bad)
        self.write(self.codex, json.dumps({
            "hooks": {"Stop": [{"hooks": [{"type": "command", "command": f'bash "{self.hook}" codex-stop "Codex"'}]}]},
            "keep": True,
        }))
        result = self.uninstall()
        with self.subTest(behavior="continues removing Codex entries"):
            self.assertEqual(json.loads(self.codex.read_text()), {"hooks": {}, "keep": True})
        with self.subTest(behavior="asks user to rerun"):
            self.assertIn("重跑", result.stdout)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.claude.read_text(), bad)
        self.assertTrue(self.hook.exists())
        self.assertEqual((self.notify / "config").read_text(), "NOTIFY_LEVEL=all\nTELEGRAM_ENABLED=false\n")

        self.write(self.claude, bad.replace(",]", "]"))
        result = self.uninstall()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(str(self.hook), self.claude.read_text())
        self.assertFalse(self.hook.exists())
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
        self.assertTrue(self.hook.exists())
