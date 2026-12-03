from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from notify_runtime import hosts, jsonfile


class HostsTest(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.home = Path(scratch.name)
        self.hook = self.home / "hooks/telegram-notify.sh"
        self.use_patch(patch.dict(os.environ, {
            "HOME": str(self.home),
            "PI_CODING_AGENT_DIR": str(self.home / ".pi/agent"),
            "NOTIFY_SOURCE_ROOT": str(Path(__file__).resolve().parents[1]),
        }))
        self.use_patch(patch("notify_runtime.hosts._backup_run", None))
        self.stdout, self.stderr = StringIO(), StringIO()
        self.use_patch(redirect_stdout(self.stdout))
        self.use_patch(redirect_stderr(self.stderr))
        self.copilot = self.home / "repo/.github/hooks/hooks.json"
        self.use_patch(patch("notify_runtime.hosts.copilot_path", return_value=self.copilot))
        self.backups = self.home / ".config/ai-notify/backups"

    def use_patch(self, context):
        context.__enter__()
        self.addCleanup(context.__exit__, None, None, None)

    def write(self, name, data):
        path = self.home / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def test_invalid_claude_skipped_and_codex_registers(self):
        original = b'{"incomplete":'
        claude = self.write(".claude/settings.json", original)
        codex = self.write(".codex/hooks.json", b"{}")
        results = hosts.register_hook(self.hook)
        hosts.print_summary(results)
        self.assertEqual(claude.read_bytes(), original)
        self.assertIn("Stop", json.loads(codex.read_bytes())["hooks"])
        self.assertIn(f"ERROR: {claude} must contain a valid JSON object with the expected structure; left unchanged.",
                      self.stderr.getvalue())
        completed, skipped = self.stdout.getvalue().split("已跳過")
        self.assertIn("已完成", completed)
        self.assertIn("Codex", completed.split("已完成")[1])
        self.assertNotIn("Claude Code", completed.split("已完成")[1])
        self.assertIn("Claude Code", skipped)

    def test_invalid_codex_input_is_skipped_without_modification(self):
        examples = [
            b"{broken", b"[]", b'{"n":NaN}', b'{"n":Infinity}', b'{"n":-Infinity}',
            b'{"n":1e400}', b'{"n":1e-400}', b'{"n":1.00000000000000001}',
            b'{"hooks":1}', b'{"hooks":{"Stop":[{"hooks":"wrong"}]}}',
        ]
        for original in examples:
            with self.subTest(original=original):
                path = self.write(".codex/hooks.json", original)
                result = hosts.register_hook_codex(self.hook)
                self.assertEqual(result.status, "skipped")
                self.assertEqual(path.read_bytes(), original)
                self.assertFalse(self.backups.exists())

    def test_invalid_copilot_input_is_skipped_and_reported(self):
        for original in (b"{broken", b"[]"):
            with self.subTest(original=original):
                self.write(self.copilot, original)
                result = hosts.register_hook_copilot(self.hook)
                hosts.print_summary([result])
                self.assertEqual(result.status, "skipped")
                self.assertEqual(self.copilot.read_bytes(), original)
                self.assertIn("Copilot CLI", self.stdout.getvalue().rsplit("已跳過", 1)[1])

    def test_repair_backup_keeps_custom_codex_name(self):
        path = self.write(".codex/hooks.json", b"{}")
        original = json.dumps({"hooks": {"Stop": [{"hooks": [{
            "type": "command", "command": f'bash "{self.hook}" codex-stop "Codex"',
            "statusMessage": "custom",
        }]}]}}).encode()
        path.write_bytes(original)
        result = next(result for result in hosts.register_hook(self.hook, repair=True)
                      if result.label == "Codex")
        backup, = self.backups.glob(f"*/{str(path).replace('/', '_')}")
        self.assertEqual(backup.read_bytes(), original)
        self.assertEqual(result.status, "completed")
        self.assertEqual(
            json.loads(path.read_bytes())["hooks"]["Stop"][0]["hooks"][0]["statusMessage"],
            "Telegram 完成通知",
        )

    def test_antigravity_results_cover_completion_and_approval_separately(self):
        completion = self.write(".gemini/config/hooks.json", b'{"unrelated": true}')
        approval = self.write(".gemini/antigravity-cli/settings.json", b'{"statusLine":42}')
        hosts.print_summary(hosts.register_hook(self.hook))
        self.assertIn("telegram-notify", json.loads(completion.read_bytes()))
        self.assertEqual(approval.read_bytes(), b'{"statusLine":42}')
        completed, skipped = self.stdout.getvalue().split("已跳過")
        self.assertIn("Antigravity completion", completed)
        self.assertIn("Antigravity approval", skipped)
        self.assertNotIn("Antigravity approval", completed.split("已完成")[1])

    def test_codex_write_and_backup_failures_do_not_prevent_claude(self):
        real_write = jsonfile.atomic_write
        codex = self.write(".codex/hooks.json", b'{"unrelated":true}')
        for fail_backup in (True, False):
            with self.subTest(fail_backup=fail_backup):
                def injected_failure(path, content, mode):
                    if ((fail_backup and path.name == str(codex).replace("/", "_"))
                            or (not fail_backup and path == codex)):
                        raise PermissionError("fixture denies write")
                    real_write(path, content, mode)

                with patch("notify_runtime.jsonfile.atomic_write", side_effect=injected_failure):
                    results = hosts.register_hook(self.hook)
                hosts.print_summary(results)
                self.assertEqual(codex.read_bytes(), b'{"unrelated":true}')
                self.assertEqual(results[0].status, "completed")
                failed = next(result for result in results if result.label == "Codex")
                self.assertEqual(failed.status, "skipped")
                self.assertIn("backup failed" if fail_backup else "write failed", failed.reason)

    def test_legacy_gemini_cleanup_is_completed_and_backed_up(self):
        original = json.dumps({"theme": "dark", "hooks": {"AfterAgent": [{"hooks": [
            {"command": f'bash "{self.hook}" AfterAgent "Gemini CLI"'},
            {"command": "other-after"},
        ]}]}}).encode()
        gemini = self.write(".gemini/settings.json", original)
        hosts.print_summary(hosts.register_hook(self.hook))
        backup, = self.backups.glob(f"*/{str(gemini).replace('/', '_')}")
        self.assertEqual(backup.read_bytes(), original)
        self.assertEqual(
            json.loads(gemini.read_bytes()),
            {"theme": "dark", "hooks": {"AfterAgent": [{"hooks": [{"command": "other-after"}]}]}},
        )
        self.assertIn("Gemini (legacy cleanup)", self.stdout.getvalue().split("已完成")[1])

    def test_repeated_registration_is_completed_without_backup(self):
        hosts.register_hook(self.hook)
        claude = self.home / ".claude/settings.json"
        before = claude.read_bytes()
        hosts.print_summary(hosts.register_hook(self.hook))
        self.assertEqual(claude.read_bytes(), before)
        self.assertFalse(self.backups.exists())
        self.assertIn("Claude Code", self.stdout.getvalue().rsplit("已完成", 1)[1])
