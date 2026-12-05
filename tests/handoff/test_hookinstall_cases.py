import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import unittest

from handoffcases import RUNTIME, Sandbox, grep, read

INSTALL_HOME = Path(".config/wk-workflow/handoff")
RUNTIME_DIR = "handoff_runtime"
CLAUDE = Path(".claude/settings.json")
CODEX = Path(".codex/hooks.json")
CONFIG = Path(".codex/config.toml")
PROFILE = Path(".codex/handoff-net.config.toml")
AGY = Path(".gemini/config/hooks.json")
COMMANDS = tuple(Path(".local/bin") / f"handoff-{name}" for name in ("start", "finish", "cleanup", "set", "doctor"))
HOOK_ENTRIES = (*COMMANDS, INSTALL_HOME / "handoff-route", INSTALL_HOME / "handoff-pi-trust")
HOOK_NAME = "Agent 交接派送"
AGY_INSTALLED = "已登記 Antigravity Stop hook（群組 agent-handoff）"
AGY_REGISTERED = "Antigravity Stop hook 已登記，未變更"


class HookinstallCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.addClassCleanup(cls.box.close)
        cls.home = cls.box.tmp / "home"
        (cls.home / CONFIG).parent.mkdir(parents=True)
        (cls.home / CONFIG).write_text("keep = true\n", encoding="utf-8")
        cls.fresh = cls.install(cls.home)
        cls.install(cls.home)
        cls.upgrade = cls.box.tmp / "up-home"
        cls.named = cls.box.tmp / "name-home"
        cls.agy_home = cls.box.tmp / "agy-home"
        cls.agy_file = cls.agy_home / AGY

    @classmethod
    def install(cls, home):
        return cls.box.run(["bash", RUNTIME / "install.sh"], env={"HOME": home}, stderr=subprocess.STDOUT)

    def installed(self, home):
        result = self.install(home)
        self.assertEqual(result.returncode, 0, result.stdout)
        return result.stdout

    def load(self, path):
        return json.loads(path.read_text(encoding="utf-8"))

    def write(self, path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def command(self, home, interpreter="python3"):
        return f'{interpreter} "{home / INSTALL_HOME / "handoff-route"}"'

    def entry(self, home, **fields):
        return {"type": "command", "command": self.command(home), "timeout": 10, **fields}

    def stop_hooks(self, path):
        return [hook for event in self.load(path).get("hooks", {}).get("Stop", [])
                for hook in event.get("hooks", [])]

    def handoff_count(self, path):
        return sum(bool(grep(hook["command"], "handoff-route", extended=True)) for hook in self.stop_hooks(path))

    def name_of(self, path, command):
        names = (hook.get("statusMessage") for hook in self.stop_hooks(path) if hook.get("command") == command)
        return "|".join("" if value is None else value for value in names)

    def names(self, value):
        if isinstance(value, dict):
            if "statusMessage" in value:
                yield value["statusMessage"]
            for child in value.values():
                yield from self.names(child)
        elif isinstance(value, list):
            for child in value:
                yield from self.names(child)

    def without_names(self, value):
        if isinstance(value, dict):
            return {key: self.without_names(child) for key, child in value.items() if key != "statusMessage"}
        if isinstance(value, list):
            return [self.without_names(child) for child in value]
        return value

    def tree(self, directory):
        self.assertTrue(directory.is_dir(), directory)
        return {str(path.relative_to(directory)): None if path.is_dir() else path.read_bytes()
                for path in directory.rglob("*")}

    def as_fresh(self, home):
        shim = (RUNTIME / "handoff-shim").read_bytes()
        for entry in HOOK_ENTRIES:
            path = home / entry
            self.assertTrue(os.access(path, os.X_OK), str(entry))
            self.assertEqual(path.read_bytes(), shim, str(entry))
        self.assertEqual(self.tree(home / INSTALL_HOME / RUNTIME_DIR), self.tree(RUNTIME / RUNTIME_DIR))
        self.assertFalse((home / INSTALL_HOME / "lib").exists())
        self.assertEqual([self.handoff_count(home / name) for name in (CLAUDE, CODEX)], [1, 1])

    def old_layout(self, home):
        if home.exists():
            shutil.rmtree(home)
        for entry in HOOK_ENTRIES:
            self.box._executable(home / entry, '#!/usr/bin/env bash\nsource "$here/lib/handoff.sh"\n')
        lib = home / INSTALL_HOME / "lib"
        lib.mkdir()
        (lib / "handoff.sh").write_text("kv_set() { :; }\n", encoding="utf-8")
        (lib / "kv.sh").write_text("kv_get() { :; }\n", encoding="utf-8")
        legacy = self.command(home, "bash")
        self.write(home / CLAUDE, {"hooks": {"Stop": [{"matcher": "", "hooks": [self.entry(home, command=legacy)]}]}})
        self.write(home / CODEX, {"hooks": {"Stop": [{"matcher": "", "hooks": [
            self.entry(home, command=legacy, statusMessage=HOOK_NAME)]}]}})

    def agy_count(self):
        commands = [hook["command"] for group in self.load(self.agy_file).values()
                    for hook in group.get("Stop", [])]
        for command in commands:
            self.assertIsInstance(command, str)
        return sum("handoff-route" in command for command in commands)

    def custom_agy(self, count):
        original = {f"my-handoff-{index}": {"Stop": [{"command": "bash handoff-route"}]}
                    for index in range(count)}
        self.write(self.agy_file, original)
        before = self.agy_file.read_bytes()
        for _ in range(2):
            output = self.installed(self.agy_home)
            self.assertIn(AGY_REGISTERED, output)
            self.assertEqual(self.agy_file.read_bytes(), before, output)
        self.assertEqual(self.agy_count(), count)

    def invalid_agy(self, text):
        self.agy_file.write_text(text + "\n", encoding="utf-8")
        before = self.agy_file.read_bytes()
        result = self.install(self.agy_home)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.agy_file.read_bytes(), before, result.stdout)
        self.assertTrue(grep(result.stdout, "agent-handoff"), result.stdout)

    def test_installer_requires_usable_python_before_writing_home(self):
        for condition, expected in (
            ("missing", "the python3 command was not found"),
            ("3.8", "found python3 3.8.18"),
        ):
            with self.subTest(condition=condition):
                home = self.box.tmp / ("python-check-" + condition)
                self.write(home / CODEX, {"hooks": {"Stop": []}})
                before = self.tree(home)
                path = self.box.nopy_path()
                if condition == "3.8":
                    old = self.box.tmp / "old-python"
                    self.box._executable(old / "python3", "#!/bin/sh\nprintf '3.8.18\\n'\n")
                    path = f"{old}{os.pathsep}{path}"
                result = self.box.run(["bash", RUNTIME / "install.sh"],
                                      env={"HOME": home, "PATH": path}, stderr=subprocess.STDOUT)
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn("Python 3.9 or later is required as python3", result.stdout)
                self.assertIn(expected, result.stdout)
                self.assertEqual(self.tree(home), before)

    def test_installer_registers_python3_stop_hooks(self):
        expected = self.command(self.home, "python3")
        for config in (CLAUDE, CODEX, AGY):
            with self.subTest(config=config):
                if config == AGY:
                    hooks = self.load(self.home / config)["agent-handoff"]["Stop"]
                else:
                    hooks = self.stop_hooks(self.home / config)
                self.assertEqual([hook["command"] for hook in hooks], [expected])

    def test_installer_migrates_bash_stop_hooks_in_place(self):
        home = self.box.tmp / "switch-home"
        legacy = self.command(home, "bash")
        current = self.command(home, "python3")
        other = {"type": "command", "command": "other-stop", "timeout": 42}
        before, after = {}, {}
        for config in (CLAUDE, CODEX, AGY):
            hook = {"type": "command", "command": legacy, "timeout": 27, "extra": True}
            if config == CODEX:
                hook["statusMessage"] = "我的交接"
            duplicate = {"type": "command", "command": current}
            if config == AGY:
                before[config] = {"custom": {"Stop": [other, hook], "other": "keep"}}
                after[config] = copy.deepcopy(before[config])
                after[config]["custom"]["Stop"][1]["command"] = current
            else:
                before[config] = {"hooks": {"Stop": [{"matcher": "keep", "hooks": [other, hook]}]}}
                after[config] = copy.deepcopy(before[config])
                after[config]["hooks"]["Stop"][0]["hooks"][1]["command"] = current
                if config == CODEX:
                    before[config]["hooks"]["Stop"][0]["hooks"].append(duplicate)
            self.write(home / config, before[config])

        for run in (1, 2):
            self.installed(home)
            for config, expected in after.items():
                with self.subTest(config=config, run=run):
                    self.assertEqual(self.load(home / config), expected)

    def test_hookinstall_01(self):
        """installs the commands and the hook, without the bash libraries"""
        self.assertEqual(self.fresh.returncode, 0, self.fresh.stdout)
        for entry in HOOK_ENTRIES[:-1]:
            self.assertTrue(os.access(self.home / entry, os.X_OK), self.fresh.stdout)
        for library in ("handoff.sh", "kv.sh"):
            self.assertFalse((self.home / INSTALL_HOME / "lib" / library).exists(), self.fresh.stdout)

    def test_installer_removes_handoff_role(self):
        """an upgrade installs handoff-set and leaves no handoff-role behind"""
        home = self.box.tmp / "role-home"
        old = home / ".local/bin/handoff-role"
        old.parent.mkdir(parents=True)
        old.write_text("#!/bin/sh\n", encoding="utf-8")
        self.installed(home)
        self.assertTrue(os.access(home / ".local/bin/handoff-set", os.X_OK))
        self.assertFalse(old.exists())

    def test_hookinstall_02(self):
        """installs the Python runtime package handoff_runtime/ beside the hook"""
        self.assertEqual(self.tree(self.home / INSTALL_HOME / RUNTIME_DIR), self.tree(RUNTIME / RUNTIME_DIR))

    def test_hookinstall_03(self):
        """upgrading from the bash runtime (lib/ and bash entries only) ends as a fresh install"""
        self.old_layout(self.upgrade)
        self.install(self.upgrade)
        self.as_fresh(self.upgrade)

    def test_hookinstall_04(self):
        """a half-installed runtime (handoff_runtime/ in place, old entries and lib/ still there) ends as a fresh install"""
        self.old_layout(self.upgrade)
        shutil.copytree(RUNTIME / RUNTIME_DIR, self.upgrade / INSTALL_HOME / RUNTIME_DIR)
        self.install(self.upgrade)
        self.as_fresh(self.upgrade)

    def test_hookinstall_05(self):
        """an installed entry truncated by an interrupted install is replaced by a rerun"""
        shutil.rmtree(self.upgrade)
        self.install(self.upgrade)
        (self.upgrade / INSTALL_HOME / "handoff-route").write_bytes((RUNTIME / "handoff-shim").read_bytes()[:40])
        self.install(self.upgrade)
        self.as_fresh(self.upgrade)

    def test_hookinstall_06(self):
        """a truncated file in handoff_runtime/ is replaced by a rerun"""
        cli = self.upgrade / INSTALL_HOME / RUNTIME_DIR / "cli.py"
        cli.write_bytes((RUNTIME / RUNTIME_DIR / "cli.py").read_bytes()[:40])
        self.install(self.upgrade)
        self.as_fresh(self.upgrade)

    def test_hookinstall_07(self):
        """files in the installed handoff_runtime/ that the source no longer has are removed by a rerun"""
        package = self.upgrade / INSTALL_HOME / RUNTIME_DIR
        (package / "gone").mkdir()
        for path in (package / "gone/old.py", package / "old.py"):
            path.write_text("x = 1\n", encoding="utf-8")
        self.install(self.upgrade)
        self.as_fresh(self.upgrade)

    def test_hookinstall_08(self):
        """registers exactly one Stop hook for Claude Code and Codex after two runs"""
        counts = [self.handoff_count(self.home / path) for path in (CLAUDE, CODEX)]
        self.assertEqual(counts, [1, 1], f"Claude Code/Codex hook counts: {counts}")

    def test_hookinstall_09(self):
        """creates the handoff-net Codex profile with network access"""
        profile = self.home / PROFILE
        self.assertTrue(profile.is_file(), str(profile))
        content = read(profile)
        self.assertTrue(grep(content, 'sandbox_mode = "workspace-write"', line=True), content)
        self.assertTrue(grep(content, "network_access = true", line=True), content)

    def test_hookinstall_10(self):
        """never overwrites an existing handoff-net profile"""
        profile = self.home / PROFILE
        profile.write_text('model = "mine"\n', encoding="utf-8")
        self.install(self.home)
        self.assertEqual(read(profile).rstrip("\n"), 'model = "mine"')

    def test_hookinstall_11(self):
        """tells the user to trust the Codex hook and leaves Codex trust state alone"""
        self.assertEqual(read(self.home / CONFIG).rstrip("\n"), "keep = true")
        self.assertTrue(grep(self.fresh.stdout, "trust", ignore_case=True), self.fresh.stdout)

    def test_hookinstall_12(self):
        """installed handoff-start runs with the installed library"""
        result = self.box.run([self.home / COMMANDS[0], "--help"], cwd=self.box.tmp,
                              env={"HOME": self.home}, stderr=subprocess.STDOUT)
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_hookinstall_13(self):
        """names the new Codex Stop hook and leaves the Claude Code hook format alone"""
        self.assertEqual(self.name_of(self.home / CODEX, self.command(self.home)), HOOK_NAME)
        self.assertEqual(list(self.names(self.load(self.home / CLAUDE))), [])

    def test_hookinstall_14(self):
        """fills absent, null, empty and whitespace handoff names in place"""
        failures = []
        for label, fields in (("absent", {}), ("null", {"statusMessage": None}), ('""', {"statusMessage": ""}),
                              ('"   "', {"statusMessage": "   "})):
            if self.named.exists():
                shutil.rmtree(self.named)
            self.write(self.named / CODEX,
                       {"hooks": {"Stop": [{"matcher": "", "hooks": [self.entry(self.named, **fields)]}]}})
            self.install(self.named)
            name = self.name_of(self.named / CODEX, self.command(self.named))
            count = len(self.stop_hooks(self.named / CODEX))
            if name != HOOK_NAME or count != 1:
                failures.append(label)
        self.assertEqual(failures, [])

    def test_hookinstall_15(self):
        """keeps a custom handoff name and a third-party Stop hook unchanged across two runs without touching trust"""
        shutil.rmtree(self.named)
        (self.named / CONFIG).parent.mkdir(parents=True)
        (self.named / CONFIG).write_text("keep = true\n", encoding="utf-8")
        before = {"top": "keep", "hooks": {"Stop": [{"matcher": "", "note": "keep", "hooks": [
            {"type": "command", "command": "other-stop", "statusMessage": "第三方"},
            self.entry(self.named, statusMessage="我的交接"),
        ]}]}}
        self.write(self.named / CODEX, before)
        self.install(self.named)
        first = self.load(self.named / CODEX)
        self.install(self.named)
        self.assertEqual(first, before)
        self.assertEqual(self.load(self.named / CODEX), first)
        self.assertEqual(read(self.named / CONFIG).rstrip("\n"), "keep = true")

    def test_hookinstall_16(self):
        """naming an existing handoff hook changes only its statusMessage"""
        shutil.rmtree(self.named)
        before = {"hooks": {"Stop": [{"matcher": "", "note": "keep", "hooks": [
            {"type": "command", "command": "other-stop"},
            self.entry(self.named, extra="keep"),
        ]}]}}
        self.write(self.named / CODEX, before)
        self.install(self.named)
        self.assertEqual(self.name_of(self.named / CODEX, self.command(self.named)), HOOK_NAME)
        self.assertEqual(self.name_of(self.named / CODEX, "other-stop"), "")
        self.assertEqual(self.without_names(self.load(self.named / CODEX)), before)

    def test_hookinstall_17(self):
        """installer creates Antigravity hooks.json with the expanded route command"""
        output = self.installed(self.agy_home)
        self.assertTrue(self.agy_file.is_file(), output)
        self.assertEqual(self.agy_count(), 1, output)
        self.assertIn(AGY_INSTALLED, output)
        self.assertIn("之前開的 agy session 不會派送，請開新 session", output)
        self.assertEqual(self.load(self.agy_file)["agent-handoff"]["Stop"], [self.entry(self.agy_home)], output)

    def test_hookinstall_18(self):
        """installer appends the Antigravity handler and preserves all existing groups, events and handlers"""
        before = {
            "herdr": {"Stop": [{"command": "herdr-report"}]},
            "telegram-notify": {"Stop": [{"command": "notify"}]},
            "agent-handoff": {"Stop": [{"command": "my-check.sh"}], "PreInvocation": [{"command": "my-pre.sh"}]},
        }
        type(self).agy_before = before
        self.write(self.agy_file, before)
        output = self.installed(self.agy_home)
        self.assertEqual(self.agy_count(), 1, output)
        self.assertIn(AGY_INSTALLED, output)
        after = self.load(self.agy_file)
        for group in ("herdr", "telegram-notify"):
            self.assertEqual(after[group], before[group], output)
        self.assertEqual(after["agent-handoff"]["PreInvocation"], before["agent-handoff"]["PreInvocation"], output)
        self.assertEqual(after["agent-handoff"]["Stop"], before["agent-handoff"]["Stop"] + [self.entry(self.agy_home)], output)

    def test_hookinstall_19(self):
        """reinstall leaves the registered Antigravity file byte-for-byte unchanged"""
        before = self.agy_file.read_bytes()
        output = self.installed(self.agy_home)
        self.assertEqual(self.agy_count(), 1, output)
        self.assertEqual(self.agy_file.read_bytes(), before, output)
        self.assertIn(AGY_REGISTERED, output)

    def test_hookinstall_20(self):
        """the documented rollback preserves the preexisting Antigravity hooks"""
        contents = self.load(self.agy_file)
        group = contents["agent-handoff"]
        group["Stop"] = [hook for hook in group["Stop"] if hook.get("command") != self.command(self.agy_home)]
        if not group["Stop"]:
            del group["Stop"]
        if not group:
            del contents["agent-handoff"]
        self.write(self.agy_file, contents)
        self.assertEqual(self.load(self.agy_file), self.agy_before)

    def test_hookinstall_21(self):
        """installer preserves 1 Antigravity registration(s) in custom groups across two runs"""
        self.custom_agy(1)

    def test_hookinstall_22(self):
        """installer preserves 2 Antigravity registration(s) in custom groups across two runs"""
        self.custom_agy(2)

    def test_hookinstall_23(self):
        """installer rejects malformed Antigravity group or Stop list without modifying it"""
        self.invalid_agy('{"agent-handoff":null}')

    def test_hookinstall_24(self):
        """installer rejects malformed Antigravity group or Stop list without modifying it"""
        self.invalid_agy('{"agent-handoff":{"Stop":{}}}')

    def test_hookinstall_25(self):
        """installer keeps a relative Antigravity hooks symlink and appends only to the target"""
        cls = type(self)
        cls.agy_link = "../../dotfiles/hooks.json"
        cls.agy_target = self.agy_home / "dotfiles/hooks.json"
        self.write(self.agy_target, self.agy_before)
        self.agy_file.unlink()
        self.agy_file.symlink_to(self.agy_link)
        expected = copy.deepcopy(self.agy_before)
        expected["agent-handoff"]["Stop"].append(self.entry(self.agy_home))
        output = self.installed(self.agy_home)
        self.assertTrue(self.agy_file.is_symlink(), output)
        self.assertEqual(os.readlink(self.agy_file), self.agy_link, output)
        self.assertEqual(self.load(self.agy_target), expected, output)
        self.assertEqual(self.agy_count(), 1, output)
        self.assertIn(AGY_INSTALLED, output)

    def test_hookinstall_26(self):
        """reinstall leaves the Antigravity symlink and its registered target unchanged"""
        before = self.agy_target.read_bytes()
        output = self.installed(self.agy_home)
        self.assertTrue(self.agy_file.is_symlink(), output)
        self.assertEqual(os.readlink(self.agy_file), self.agy_link, output)
        self.assertEqual(self.agy_count(), 1, output)
        self.assertEqual(self.agy_target.read_bytes(), before, output)
        self.assertIn(AGY_REGISTERED, output)

    def test_hookinstall_27(self):
        """installer reports an unresolved Antigravity hook symlink and leaves it in place"""
        self.agy_file.unlink()
        missing = "../../dotfiles/missing.json"
        self.agy_file.symlink_to(missing)
        result = self.install(self.agy_home)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertTrue(self.agy_file.is_symlink(), result.stdout)
        self.assertEqual(os.readlink(self.agy_file), missing, result.stdout)
        self.assertFalse((self.agy_home / "dotfiles/missing.json").exists(), result.stdout)
        self.assertIn("Cannot resolve Antigravity hook symlink", result.stdout)

    def test_hookinstall_28(self):
        """installs handoff-write beside handoff-route, names it, and it prints its usage"""
        writer = self.home / INSTALL_HOME / "handoff-write"
        self.assertTrue(os.access(writer, os.X_OK), self.fresh.stdout)
        self.assertIn("handoff-write", self.fresh.stdout)
        result = self.box.run([writer, "--help"], env={"HOME": self.home}, stderr=subprocess.STDOUT)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("Usage: handoff-write", result.stdout)
