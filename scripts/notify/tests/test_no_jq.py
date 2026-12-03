"""Compare the setup lifecycle with and without jq on PATH."""

from __future__ import annotations

import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SETUP = ROOT / "telegram/setup.py"
INSTALL_INPUT = "fixture-token\n\nall\ny\n"


class NoJqTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.sandbox = self.root / "sandbox"
        self.home = self.sandbox / "home"
        self.repo = self.sandbox / "repo"
        self.hook = self.home / ".config/ai-notify/hooks/telegram-notify.sh"

        tools = {}
        for directory in os.get_exec_path():
            path = Path(directory).absolute()
            if os.access(path, os.R_OK | os.X_OK) and path.is_dir():
                for executable in path.iterdir():
                    if os.access(executable, os.X_OK) and executable.is_file():
                        tools.setdefault(executable.name, executable)

        fake_bin = self.root / "fake-bin"
        fake_bin.mkdir()
        for name, body in {
            "curl": "cat >/dev/null\nprintf '%s\\n' '{\"ok\":true,\"result\":[{\"message\":{\"chat\":{\"id\":12345}}}]}'\n",
            "python3": f'[ "$1 $2" = "-m venv" ] && exit 1\nexec {shlex.quote(sys.executable)} "$@"\n',
        }.items():
            fake = fake_bin / name
            fake.write_text("#!/bin/sh\n" + body)
            fake.chmod(0o755)

        self.environments = {}
        for include_jq in (True, False):
            bin_dir = self.root / ("with-jq" if include_jq else "without-jq")
            bin_dir.mkdir()
            for name, executable in tools.items():
                if include_jq or name != "jq":
                    (bin_dir / name).symlink_to(executable)
            env = {key: value for key, value in os.environ.items()
                   if not key.startswith(("TELEGRAM_", "NOTIFY_", "GIT_"))
                   and key not in ("PI_CODING_AGENT_DIR", "CODEX_HOME", "BASH_ENV", "ENV")}
            env.update(HOME=str(self.home), PATH=os.pathsep.join(map(str, (fake_bin, bin_dir))))
            self.assertEqual(include_jq, shutil.which("jq", path=env["PATH"]) is not None)
            self.environments[include_jq] = env

        foreign = {"type": "command", "command": "third-party"}
        self.fixture = {
            self.home / ".claude/settings.json": {"hooks": {"Stop": [foreign]}},
            self.home / ".codex/hooks.json": {"hooks": {"Stop": [{"hooks": [foreign]}]}},
            self.home / ".gemini/settings.json": {"hooks": {"AfterAgent": [foreign]}},
            self.home / ".gemini/config/hooks.json": {"other": {"Stop": [foreign]}},
            self.home / ".gemini/antigravity-cli/settings.json": {"theme": "dark"},
            self.repo / ".github/hooks/hooks.json": {"version": 1, "hooks": {"otherEvent": [foreign]}},
        }

    def seed(self, env):
        if self.sandbox.exists():
            shutil.rmtree(self.sandbox)
        self.repo.mkdir(parents=True)
        (self.home / ".pi/agent").mkdir(parents=True)
        subprocess.run(["git", "init", "-q"], cwd=self.repo, env=env, check=True)
        for path, data in self.fixture.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            if path == self.home / ".gemini/settings.json":
                legacy = f'bash "{self.hook}" AfterAgent "Gemini CLI"'
                data = {"hooks": {"AfterAgent": [*data["hooks"]["AfterAgent"], {"command": legacy}]}}
            path.write_text(json.dumps(data))

    def setup(self, env, *args, input_text=""):
        result = subprocess.run([sys.executable, str(SETUP), *args], input=input_text,
                                cwd=self.repo, env=env, text=True, capture_output=True, timeout=15)
        self.assertEqual(0, result.returncode, result.stderr)
        return result

    def snapshot(self):
        return {path: json.loads(path.read_text()) for path in self.fixture}

    def assert_registered(self, snapshot):
        expected = (
            ("Claude Code", ("stop", "notification")),
            ("Codex", ("codex-stop", "codex-permission", "codex-question", "codex-async-question")),
            ("Gemini CLI", ()),
            ("Antigravity CLI", ("antigravity-stop",)),
            ("Antigravity CLI", ("antigravity-statusline",)),
            ("Copilot CLI", ("sessionEnd", "userPromptSubmitted")),
        )
        for (path, value), (tool, events) in zip(snapshot.items(), expected):
            with self.subTest(file=path.name, tool=tool):
                text = json.dumps(value)
                for event in events:
                    command = f'bash "{self.hook}" {event} "{tool}"'
                    self.assertIn(json.dumps(command), text)
                self.assertEqual(len(events), text.count("telegram-notify.sh"))
        self.assertTrue(self.hook.is_file())
        self.assertEqual((ROOT / "pi/ai-notify.ts").read_bytes(),
                         (self.home / ".pi/agent/extensions/ai-notify.ts").read_bytes())

    def test_lifecycle_is_equivalent_without_jq(self):
        runs = []
        for include_jq, env in self.environments.items():
            with self.subTest(jq=include_jq):
                self.seed(env)
                installed = self.setup(env, "install", input_text=INSTALL_INPUT)
                self.assertIn("Installation Complete!", installed.stdout)
                self.assertIn("無法建立專用 Python 環境", installed.stderr)
                installed_json = self.snapshot()
                self.assert_registered(installed_json)

                repaired = self.setup(env, "update", "fix-hooks")
                self.assertIn("Hooks re-registered", repaired.stdout)
                repaired_json = self.snapshot()
                self.assertEqual(installed_json, repaired_json)

                status = self.setup(env, "update", "status").stdout
                status_json = self.snapshot()
                self.assertEqual(repaired_json, status_json)
                for tool in ("Claude Code", "Codex", "Antigravity completion", "Antigravity approval", "Copilot CLI", "Pi"):
                    self.assertIn(f"{tool}: registered", status)
                self.assertNotIn("fixture-token", status)

                self.setup(env, "uninstall", input_text="y\ny\n")
                uninstalled_json = self.snapshot()
                self.assertEqual(self.fixture, uninstalled_json)
                self.assertFalse(self.hook.exists())
                self.assertFalse((self.home / ".pi/agent/extensions/ai-notify.ts").exists())
                runs.append((status, installed_json, repaired_json, status_json, uninstalled_json))

        self.assertEqual(2, len(runs))
        self.assertEqual(*runs)

    def test_copilot_repair_requires_an_existing_owned_hook(self):
        env = self.environments[False]
        self.seed(env)
        copilot = self.repo / ".github/hooks/hooks.json"
        foreign = {"type": "command", "bash": "echo third-party"}
        original = json.dumps({"version": 1, "hooks": {"sessionEnd": [foreign]}}).encode()
        copilot.write_bytes(original)

        self.setup(env, "install", input_text="fixture-token\n\nall\nn\n")
        self.assertEqual(original, copilot.read_bytes())
        self.setup(env, "update", "fix-hooks")
        self.assertEqual(original, copilot.read_bytes())

        self.setup(env, "update", "copilot-hooks")
        expected = {"version": 1, "hooks": {
            "sessionEnd": [
                foreign, {"type": "command", "bash": f'bash "{self.hook}" sessionEnd "Copilot CLI"'},
            ],
            "userPromptSubmitted": [
                {"type": "command", "bash": f'bash "{self.hook}" userPromptSubmitted "Copilot CLI"'},
            ],
        }}
        self.assertEqual(expected, json.loads(copilot.read_bytes()))

        legacy = {"type": "command", "bash": f'bash "{self.hook}" sessionEnd'}
        copilot.write_text(json.dumps({"version": 1, "hooks": {"sessionEnd": [foreign, legacy]}}))
        self.setup(env, "update", "fix-hooks")
        self.assertEqual(expected, json.loads(copilot.read_bytes()))
