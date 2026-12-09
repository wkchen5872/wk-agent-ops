"""Deploying the Python hook: self-check, transition-file removal, Copilot registration, and full uninstall."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_no_jq import INSTALL_INPUT, path_environments

ROOT = Path(__file__).resolve().parents[2] / "scripts" / "notify"
# Stands in for the previous Bash hook: it runs only while the lib/ it sources is beside it.
PREVIOUS_HOOK = '#!/usr/bin/env bash\nsource "$(dirname "$0")/../lib/config.sh"\ncat >/dev/null\necho "previous hook: $*"\n'
SETUP = ROOT / "telegram/setup.py"
DEPLOYED = ("hooks/telegram-notify.py", "hooks/telegram-notify.sh", "hooks/notify_runtime", "hooks/codex-wait.py",
            "hooks/codex-wait-requirements.txt", "hooks/events.tsv", "hooks/templates", "lib")
# Printed once the shell hook is removed, about Copilot hooks in other repositories.
REMINDER = "其他 repo"
CODEX_STOP = {"hook_event_name": "Stop", "session_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
              "cwd": "/tmp/codex-project", "model": "gpt-6.1-terra"}


class RetiredHandoffWarningTest(unittest.TestCase):
    """Install, update and fix-hooks warn about retired handoff switches and user templates, changing neither
    (generalize-handoff-stages D8)."""

    def warnings(self, config, templates):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "templates").mkdir()
            if config is not None:
                (root / "config").write_text(config)
            for name in templates:
                (root / "templates" / name).write_text("mine\n")
            out = subprocess.run([sys.executable, "-I", "-B", "-c", "import sys; sys.path.insert(0, sys.argv[1]); "
                                  "from notify_runtime import deploy; from pathlib import Path; "
                                  "deploy.warn_retired_handoff(Path(sys.argv[2]))", str(ROOT), str(root)],
                                 capture_output=True, text=True, check=True).stdout
            kept = ((root / "config").read_text() if config is not None else None,
                    [(root / "templates" / n).read_text() for n in templates])
        self.assertEqual(kept, (config, ["mine\n"] * len(templates)))
        return out

    def test_old_switch_and_template(self):
        out = self.warnings("NOTIFY_HANDOFF_REVIEW=false\nNOTIFY_COMPLETION=true\n", ["handoff-implement.md"])
        self.assertIn("NOTIFY_HANDOFF_REVIEW", out)
        self.assertIn("NOTIFY_HANDOFF_FAILURE", out)
        self.assertIn("handoff-implement.md", out)
        self.assertIn("handoff-next.md", out)
        self.assertEqual(out.count("⚠"), 2)

    def test_nothing_retired(self):
        self.assertEqual(self.warnings("NOTIFY_HANDOFF_NEXT=false\n", ["handoff-next.md"]), "")
        self.assertEqual(self.warnings(None, []), "")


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

    def transition_files(self):
        """The previous Bash hook with its lib/."""
        hooks = self.notify / "hooks"
        hooks.mkdir(parents=True, exist_ok=True)
        (hooks / "telegram-notify.sh").write_text(PREVIOUS_HOOK)
        (self.notify / "lib").mkdir(exist_ok=True)
        (self.notify / "lib/config.sh").write_text("# the previous hook's library\n")
        return hooks / "telegram-notify.sh"

    def bash_deployment(self):
        """The deployment the previous installer left: the Bash hook with its lib/."""
        hooks = self.transition_files().parent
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
        self.assertTrue((self.notify / "lib").is_dir(), "lib/ was removed")
        self.assertEqual(settings, claude.read_bytes(), "host commands were rewritten")


class InstallTests(DeployFixture):
    def test_empty_home_install_keeps_the_codex_runtime_setup(self):
        result = self.setup("install", input_text=INSTALL_INPUT)
        self.assertIn("Installation Complete!", result.stdout)
        self.assertTrue((self.notify / "hooks/codex-wait-requirements.txt").is_file())
        self.assertIn("無法建立專用 Python 環境", result.stderr, "the venv setup did not run")
        for name in ("telegram-notify.py", "notify_runtime/hook.py", "codex-wait.py"):
            self.assertTrue((self.notify / "hooks" / name).exists(), name)
        self.assertFalse((self.notify / "hooks/telegram-notify.sh").exists(), "the shell hook is no longer deployed")
        self.assertFalse((self.notify / "lib").exists(), "the Bash library is no longer deployed")
        self.assertNotIn(REMINDER, result.stdout)


class TransitionTests(DeployFixture):
    """After registration, telegram-notify.sh and lib/ go only when no local setting still runs the shell hook."""

    def setUp(self):
        super().setUp()
        self.shell_hook = self.bash_deployment()
        self.copilot = self.repo / ".github/hooks/hooks.json"

    def write_json(self, path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data))

    def old(self, event, tool):
        return f'bash "{self.shell_hook}" {event} "{tool}"'

    def old_claude(self):
        self.write_json(self.home / ".claude/settings.json", {"hooks": {"Stop": [{"hooks": [
            {"type": "command", "command": self.old("stop", "Claude Code")}]}]}})

    def old_copilot(self):
        self.write_json(self.copilot, {"version": 1, "hooks": {"sessionEnd": [
            {"type": "command", "bash": self.old("sessionEnd", "Copilot CLI")}]}})

    def kept(self):
        return [name for name in ("hooks/telegram-notify.sh", "lib") if (self.notify / name).exists()]

    def assert_removed(self, result):
        self.assertEqual([], self.kept(), result.stdout)
        self.assertIn(REMINDER, result.stdout)

    def assert_kept(self, result, path, action):
        self.assertEqual(["hooks/telegram-notify.sh", "lib"], self.kept())
        self.assertNotIn(REMINDER, result.stdout)
        self.assertIn(str(path), result.stdout)
        self.assertIn(action, result.stdout)

    def run_stop(self, command):
        return subprocess.run(["sh", "-c", command], input=json.dumps(CODEX_STOP), text=True, capture_output=True,
                              env={**self.env, "TELEGRAM_DRY_RUN": "true"}, timeout=10)

    def test_upgrade_removes_both_and_reminds(self):
        self.old_claude()
        result = self.setup("install", input_text="\n\nall\nn\n")
        self.assert_removed(result)
        command = json.loads((self.home / ".claude/settings.json").read_text())["hooks"]["Stop"][0]["hooks"][0]
        self.assertTrue(command["command"].startswith("python3 "), command)
        self.assertIn("Task Complete", self.run_stop(command["command"]).stdout)

    def test_reminder_command_rewrites_copilot_in_another_repository(self):
        """The printed command works from a repository that has no copy of the installer (review r02/F-01)."""
        result = self.setup("install", input_text="\n\nall\nn\n")
        self.assert_removed(result)
        match = re.search(r"^\s*(python3 .+ update copilot-hooks)$", result.stdout, re.M)
        self.assertIsNotNone(match, result.stdout)
        other = self.root / "other-repo"
        other.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=other, env=self.env, check=True)
        copilot = other / ".github/hooks/hooks.json"
        self.write_json(copilot, {"version": 1, "hooks": {"sessionEnd": [
            {"type": "command", "bash": self.old("sessionEnd", "Copilot CLI")}]}})
        run = subprocess.run(["sh", "-c", match.group(1)], cwd=other, env=self.env, text=True, capture_output=True,
                             timeout=30)
        self.assertEqual(0, run.returncode, run.stdout + run.stderr)
        command = json.loads(copilot.read_text())["hooks"]["sessionEnd"][0]["bash"]
        self.assertEqual(f'python3 "{self.notify / "hooks/telegram-notify.py"}" sessionEnd "Copilot CLI"', command)

    def test_install_declining_copilot_keeps_both(self):
        self.old_claude()
        self.old_copilot()
        self.assert_kept(self.setup("install", input_text="\n\nall\nn\n"), self.copilot, "update copilot-hooks")

    def test_update_types_keeps_both_for_the_current_repository_copilot(self):
        self.old_copilot()
        self.assert_kept(self.setup("update", "types", input_text="all\n"), self.copilot, "update copilot-hooks")

    def test_copilot_registration_on_a_bash_only_deployment_keeps_global_commands_working(self):
        others = {
            self.home / ".claude/settings.json": {"hooks": {"Stop": [{"hooks": [
                {"type": "command", "command": self.old("stop", "Claude Code")}]}]}},
            self.home / ".codex/hooks.json": {"hooks": {"Stop": [{"hooks": [
                {"type": "command", "command": self.old("codex-stop", "Codex")}]}]}},
            self.home / ".gemini/antigravity-cli/settings.json": {"statusLine": {
                "type": "command", "command": self.old("antigravity-statusline", "Antigravity CLI")}},
        }
        for path, data in others.items():
            self.write_json(path, data)
        before = {path: path.read_bytes() for path in others}
        (self.home / ".pi/agent").mkdir(parents=True)
        self.old_copilot()

        result = self.setup("update", "copilot-hooks")
        self.assertTrue((self.notify / "hooks/telegram-notify.py").is_file(), "the Python hook was not deployed")
        self.assertEqual(before, {path: path.read_bytes() for path in others})
        self.assertFalse((self.home / ".pi/agent/extensions").exists())
        self.assert_kept(result, self.home / ".claude/settings.json", "fix-hooks")
        self.assertIn('previous hook: stop Claude Code', self.run_stop(self.old("stop", "Claude Code")).stdout)
        command = json.loads(self.copilot.read_text())["hooks"]["sessionEnd"][0]["bash"]
        self.assertTrue(command.startswith("python3 "), command)
        copilot = subprocess.run(["sh", "-c", command], input="{}", text=True, capture_output=True,
                                 env={**self.env, "TELEGRAM_DRY_RUN": "true"}, timeout=10)
        self.assertEqual(0, copilot.returncode, copilot.stderr)
        self.assertIn("Task Complete", copilot.stdout)

        self.assert_removed(self.setup("install", input_text="\n\nall\ny\n"))

    def test_copilot_registration_removes_the_last_use(self):
        self.old_copilot()
        result = self.setup("update", "copilot-hooks")
        self.assertTrue(json.loads(self.copilot.read_text())["hooks"]["sessionEnd"][0]["bash"].startswith("python3 "))
        self.assert_removed(result)

    def test_unreadable_setting_keeps_both_until_fixed(self):
        claude = self.home / ".claude/settings.json"
        claude.parent.mkdir(parents=True)
        claude.write_text("{not json")
        self.assert_kept(self.setup("install", input_text="\n\nall\nn\n"), claude, "install")
        claude.unlink()
        self.assert_removed(self.setup("install", input_text="\n\nall\nn\n"))


class UninstallTests(DeployFixture):
    def deploy(self):
        """A deployment that kept its transition files, as a machine with an old shell-hook command would."""
        self.bash_deployment()
        self.setup("update", "fix-hooks")
        self.transition_files()

    def test_uninstall_removes_every_deployed_file_before_clearing_the_flag(self):
        self.deploy()
        self.setup("uninstall", input_text="y\n")
        self.assertEqual([], [name for name in DEPLOYED if (self.notify / name).exists()])
        self.assertNotIn("TELEGRAM_", (self.notify / "config").read_text())

    def test_declined_copilot_removal_keeps_the_whole_deployment_disabled(self):
        self.deploy()
        self.setup("update", "copilot-hooks")
        deployed = [name for name in DEPLOYED if (self.notify / name).exists()]
        self.assertIn("hooks/telegram-notify.py", deployed)
        self.setup("uninstall", input_text="y\nn\n")
        self.assertEqual(deployed, [name for name in DEPLOYED if (self.notify / name).exists()])
        self.assertIn("TELEGRAM_ENABLED=false", (self.notify / "config").read_text())
        curl = self.root / "fake-bin/curl"
        curl.write_text('#!/bin/sh\necho called >> "$HOME/curl-called"\n')
        env = {**self.env, "TELEGRAM_ENABLED": "true", "TELEGRAM_BOT_TOKEN": "1:t", "TELEGRAM_CHAT_ID": "5"}
        command = json.loads((self.repo / ".github/hooks/hooks.json").read_text())["hooks"]["sessionEnd"][0]["bash"]
        subprocess.run(["sh", "-c", command], input="{}", text=True, env=env, capture_output=True, timeout=10)
        self.assertFalse((self.home / "curl-called").exists())


if __name__ == "__main__":
    unittest.main()
