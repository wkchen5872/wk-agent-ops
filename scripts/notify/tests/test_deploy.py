"""Deploying the Python hook: self-check, forwarder, Copilot registration, and full uninstall."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_no_jq import INSTALL_INPUT, path_environments

ROOT = Path(__file__).resolve().parents[1]
# A previous Bash deployment: the old hook with the library it sources.
FIXTURES = ROOT.parents[1] / "tests/fixtures/notify"
SETUP = ROOT / "telegram/setup.py"
DEPLOYED = ("hooks/telegram-notify.py", "hooks/telegram-notify.sh", "hooks/notify_runtime", "hooks/codex-wait.py",
            "hooks/codex-wait-requirements.txt", "hooks/events.tsv", "hooks/templates", "lib")
CODEX_STOP = {"hook_event_name": "Stop", "session_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
              "cwd": "/tmp/codex-project", "model": "gpt-6.1-terra"}


class DeployFixture(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.home = self.root / "home"
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.notify = self.home / ".config/ai-notify"
        self.environments = path_environments(self, self.root, self.home)
        self.env = self.environments[True]
        subprocess.run(["git", "init", "-q"], cwd=self.repo, env=self.env, check=True)

    def setup(self, *args, input_text="", source=SETUP, check=True):
        result = subprocess.run([sys.executable, str(source), *args], input=input_text, cwd=self.repo,
                                env=self.env, text=True, capture_output=True, timeout=30)
        if check:
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        return result

    def bash_deployment(self):
        """The deployment the previous installer left: the Bash hook with its lib/."""
        hooks = self.notify / "hooks"
        hooks.mkdir(parents=True)
        shutil.copy(FIXTURES / "telegram-notify-pre-handoff.sh", hooks / "telegram-notify.sh")
        shutil.copytree(FIXTURES / "lib", self.notify / "lib")
        shutil.copy(ROOT / "telegram/events.tsv", hooks / "events.tsv")
        shutil.copytree(ROOT / "telegram/templates", hooks / "templates")
        (self.notify / "config").write_text('TELEGRAM_ENABLED=true\nTELEGRAM_BOT_TOKEN="1:t"\nTELEGRAM_CHAT_ID=5\n'
                                            "NOTIFY_AUTHORIZATION=false\nNOTIFY_USER_INPUT=false\n")
        return hooks / "telegram-notify.sh"


class SelfCheckTests(DeployFixture):
    def test_failed_self_check_changes_neither_the_shell_hook_nor_the_hosts(self):
        shell_hook = self.bash_deployment()
        before = shell_hook.read_bytes()
        claude = self.home / ".claude/settings.json"
        claude.parent.mkdir(parents=True)
        claude.write_text(json.dumps({"hooks": {"Stop": [{"hooks": [
            {"type": "command", "command": f'bash "{shell_hook}" stop "Claude Code"'}]}]}}))
        settings = claude.read_bytes()
        source = self.root / "source"
        shutil.copytree(ROOT, source, ignore=shutil.ignore_patterns("__pycache__"))
        (source / "notify_runtime/hook.py").write_text("this is not python\n")

        result = self.setup("update", "fix-hooks", source=source / "telegram/setup.py", check=False)
        self.assertNotEqual(0, result.returncode)
        self.assertIn("self-check", result.stderr)
        self.assertEqual(before, shell_hook.read_bytes(), "telegram-notify.sh was replaced")
        self.assertEqual(settings, claude.read_bytes(), "host commands were rewritten")


class InstallTests(DeployFixture):
    def test_empty_home_install_keeps_the_codex_runtime_setup(self):
        result = self.setup("install", input_text=INSTALL_INPUT)
        self.assertIn("Installation Complete!", result.stdout)
        self.assertTrue((self.notify / "hooks/codex-wait-requirements.txt").is_file())
        self.assertIn("無法建立專用 Python 環境", result.stderr, "the venv setup did not run")
        for name in ("telegram-notify.py", "telegram-notify.sh", "notify_runtime/hook.py", "codex-wait.py"):
            self.assertTrue((self.notify / "hooks" / name).exists(), name)
        self.assertFalse((self.notify / "lib").exists(), "the Bash library is no longer deployed")


class CopilotTests(DeployFixture):
    def test_copilot_registration_on_a_bash_only_deployment_deploys_first(self):
        shell_hook = self.bash_deployment()
        others = {
            self.home / ".claude/settings.json": {"hooks": {"Stop": [{"hooks": [
                {"type": "command", "command": f'bash "{shell_hook}" stop "Claude Code"'}]}]}},
            self.home / ".codex/hooks.json": {"hooks": {"Stop": [{"hooks": [
                {"type": "command", "command": f'bash "{shell_hook}" codex-stop "Codex"'}]}]}},
            self.home / ".gemini/antigravity-cli/settings.json": {"statusLine": {
                "type": "command", "command": f'bash "{shell_hook}" antigravity-statusline "Antigravity CLI"'}},
        }
        for path, data in others.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(data))
        before = {path: path.read_bytes() for path in others}
        (self.home / ".pi/agent").mkdir(parents=True)

        self.setup("update", "copilot-hooks")
        self.assertTrue((self.notify / "hooks/telegram-notify.py").is_file(), "the Python hook was not deployed")
        self.assertEqual(before, {path: path.read_bytes() for path in others})
        self.assertFalse((self.home / ".pi/agent/extensions").exists())
        copilot = json.loads((self.repo / ".github/hooks/hooks.json").read_text())
        command = copilot["hooks"]["sessionEnd"][0]["bash"]
        result = subprocess.run(["sh", "-c", command], input="{}", text=True, capture_output=True,
                                env={**self.env, "TELEGRAM_DRY_RUN": "true"}, timeout=10)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("Task Complete", result.stdout)


class UninstallTests(DeployFixture):
    def deploy(self):
        self.bash_deployment()
        self.setup("update", "fix-hooks")
        self.assertTrue((self.notify / "lib").exists(), "an earlier lib/ is left until uninstall")

    def test_uninstall_removes_every_deployed_file_before_clearing_the_flag(self):
        self.deploy()
        self.setup("uninstall", input_text="y\n")
        self.assertEqual([], [name for name in DEPLOYED if (self.notify / name).exists()])
        self.assertNotIn("TELEGRAM_", (self.notify / "config").read_text())

    def test_declined_copilot_removal_keeps_the_whole_deployment_disabled(self):
        self.deploy()
        self.setup("update", "copilot-hooks")
        self.setup("uninstall", input_text="y\nn\n")
        self.assertEqual([], [name for name in DEPLOYED[:-1] if not (self.notify / name).exists()])
        self.assertIn("TELEGRAM_ENABLED=false", (self.notify / "config").read_text())
        curl = self.root / "fake-bin/curl"
        curl.write_text('#!/bin/sh\necho called >> "$HOME/curl-called"\n')
        env = {**self.env, "TELEGRAM_ENABLED": "true", "TELEGRAM_BOT_TOKEN": "1:t", "TELEGRAM_CHAT_ID": "5"}
        command = json.loads((self.repo / ".github/hooks/hooks.json").read_text())["hooks"]["sessionEnd"][0]["bash"]
        subprocess.run(["sh", "-c", command], input="{}", text=True, env=env, capture_output=True, timeout=10)
        self.assertFalse((self.home / "curl-called").exists())


class ForwarderTests(DeployFixture):
    def test_shell_hook_forwards_arguments_and_stdin(self):
        subprocess.run([sys.executable, "-I", "-B", "-c", "import sys; sys.path.insert(0, sys.argv[1]);"
                        "from notify_runtime.deploy import deploy_notify_files; deploy_notify_files()", str(ROOT)],
                       env=self.env, check=True)
        hooks = self.notify / "hooks"
        self.assertIn("# ai-notify-capability: handoff-events",
                      (hooks / "telegram-notify.sh").read_text().splitlines())
        runs = {}
        for name, argv in (("sh", ["bash", str(hooks / "telegram-notify.sh")]),
                           ("py", [sys.executable, str(hooks / "telegram-notify.py")])):
            for dry_run in ("true", "false"):
                runs[name, dry_run] = subprocess.run(
                    [*argv, "codex-stop", "Codex"], input=json.dumps(CODEX_STOP), text=True, capture_output=True,
                    env={**self.env, "TELEGRAM_DRY_RUN": dry_run}, timeout=10)
        for dry_run in ("true", "false"):
            sh, py = runs["sh", dry_run], runs["py", dry_run]
            self.assertEqual((py.returncode, py.stdout), (sh.returncode, sh.stdout))
        output = runs["sh", "true"].stdout
        self.assertIn("🤖 Codex (gpt-6.1-terra)", output)
        self.assertIn("codex-project", output)
        self.assertEqual("{}\n", runs["sh", "false"].stdout)


if __name__ == "__main__":
    unittest.main()
