"""How the hook takes its settings: keys only the config sets, environment-first keys, state dir.

Runs the deployed hook; the expectations were first confirmed against the Bash hook it replaced.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import unittest

import hookimpl

APPROVAL = {"tool_confirmation_pending": True, "conversationId": "agy-config", "workspacePaths": ["/tmp/p"]}
WAITING = "Waiting for Your Approval"


class HookConfigTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.root = self.home / ".config/ai-notify"
        self.hook = hookimpl.deploy(self.root)
        bin_dir = self.home / "bin"
        bin_dir.mkdir()
        curl = bin_dir / "curl"
        curl.write_text("#!" + sys.executable + "\n" + textwrap.dedent("""
            import sys
            sys.stdin.read()
            print('{"ok":true,"result":{"message_id":9}}')
        """))
        curl.chmod(0o755)
        self.env = {k: v for k, v in os.environ.items()
                    if not k.startswith(("NOTIFY_", "TELEGRAM_", "CLAUDE_", "GITHUB_COPILOT_"))}
        self.env.update(HOME=str(self.home), PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}")

    def config(self, *lines):
        (self.root / "config").write_text("".join(line + "\n" for line in lines))

    def hook_run(self, event, tool, payload, **env):
        result = subprocess.run([*hookimpl.command(self.hook), event, tool], input=json.dumps(payload),
                                text=True, capture_output=True, env={**self.env, **env}, timeout=10)
        self.assertEqual(0, result.returncode, result.stderr)
        return result.stdout

    def approvals(self, count=2, **env):
        """Dry-run approval signals with delay 0; returns how many notices were printed."""
        return sum(WAITING in self.hook_run("antigravity-statusline", "Antigravity CLI", APPROVAL,
                                            TELEGRAM_DRY_RUN="true", **env)
                   for _ in range(count))

    def test_rearm_set_only_in_the_config(self):
        self.config("NOTIFY_AUTHORIZATION_DELAY_SECONDS=0")
        self.assertEqual(1, self.approvals())
        for marker in (self.root / "state").glob("*.pending"):
            marker.unlink()
        self.config("NOTIFY_AUTHORIZATION_DELAY_SECONDS=0", "NOTIFY_AUTHORIZATION_REARM_SECONDS=0")
        self.assertEqual(2, self.approvals())

    def test_delivery_log_set_only_in_the_config_uses_the_default_state_dir(self):
        self.config("TELEGRAM_ENABLED=true", 'TELEGRAM_BOT_TOKEN="1:t"', "TELEGRAM_CHAT_ID=5",
                    "NOTIFY_DELIVERY_LOG=true")
        self.hook_run("codex-stop", "Codex", {"cwd": "/tmp/p"}, NOTIFY_STATE_DIR=str(self.home / "elsewhere"))
        log = (self.root / "state/deliveries.log").read_text()
        self.assertRegex(log, r"event=codex-stop template=completion ok=true message_id=9\n$")
        self.assertFalse((self.home / "elsewhere").exists())

    def test_state_dir_from_the_config(self):
        self.config("NOTIFY_AUTHORIZATION_DELAY_SECONDS=0", f"NOTIFY_STATE_DIR={self.home / 'custom'}")
        self.assertEqual(1, self.approvals(1))
        self.assertEqual(["antigravity-agy-config.pending"], [p.name for p in (self.home / "custom").glob("*.pending")])

    def test_non_empty_environment_values_win(self):
        self.config("NOTIFY_LEVEL=attention_required", "NOTIFY_AUTHORIZATION_DELAY_SECONDS=900",
                    "NOTIFY_AUTHORIZATION_REARM_SECONDS=900")
        stop = {"cwd": "/tmp/p"}
        self.assertEqual("", self.hook_run("codex-stop", "Codex", stop, TELEGRAM_DRY_RUN="true"))
        self.assertEqual("", self.hook_run("codex-stop", "Codex", stop, TELEGRAM_DRY_RUN="true", NOTIFY_LEVEL=""))
        self.assertIn("Task Complete", self.hook_run("codex-stop", "Codex", stop, TELEGRAM_DRY_RUN="true",
                                                     NOTIFY_LEVEL="all"))
        self.assertEqual(0, self.approvals(1, NOTIFY_AUTHORIZATION_DELAY_SECONDS=""))
        for marker in (self.root / "state").glob("*.pending"):
            marker.unlink()
        self.assertEqual(2, self.approvals(2, NOTIFY_AUTHORIZATION_DELAY_SECONDS="0",
                                           NOTIFY_AUTHORIZATION_REARM_SECONDS="0"))


if __name__ == "__main__":
    unittest.main()
