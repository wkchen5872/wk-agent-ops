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
                    if not key.startswith("GIT_") and key != "PI_CODING_AGENT_DIR"}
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

    def uninstall(self, answers="y\n"):
        command = [sys.executable, str(SETUP), "uninstall"]
        return subprocess.run(command, cwd=self.repo, env=self.env, input=answers, capture_output=True, text=True)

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
        self.assertEqual((self.notify / "config").read_text(), "NOTIFY_LEVEL=all\n")

        self.write(self.claude, bad.replace(",]", "]"))
        result = self.uninstall()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(str(self.hook), self.claude.read_text())
        self.assertFalse(self.hook.exists())
        self.assertFalse((self.notify / "lib").exists())

    def test_declining_copilot_removal_keeps_deployed_hook(self):
        original = json.dumps({"version": 1, "hooks": {
            "sessionEnd": [{"type": "command", "bash": f'bash "{self.hook}" sessionEnd "Copilot CLI"'}],
        }})
        self.write(self.copilot, original)
        result = self.uninstall("y\nn\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.copilot.read_text(), original)
        self.assertTrue(self.hook.exists())
        self.assertIn(str(self.copilot), result.stdout)

    def test_unverifiable_claude_settings_keeps_deployed_hook(self):
        self.write(self.claude, '{"unrelated": true,}')
        result = self.uninstall()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(str(self.claude), result.stdout)
        self.assertIn("無法確認", result.stdout)
        self.assertTrue(self.hook.exists())
