"""Host registry for Codex and Antigravity in an isolated HOME, moved from the former Bash suite. Each scenario runs
its steps in order once per class; the tests check what each step left."""

from __future__ import annotations

import json
import unittest

from shellcases import ShellCase, jq_c, jq_empty, jq_join, jq_r, load, objects

STOP_NAME, PERMISSION_NAME = "Telegram 完成通知", "Telegram 操作確認與等待檢查"
QUESTION_NAME, ASYNC_NAME = "Telegram 同步問題等待檢查", "Telegram 非同步問題通知"


def count_commands(data, test) -> str:
    """[.. | objects | .command? // empty | select(test)] | length; a non-string command fails the test as in jq."""
    return str(sum(1 for item in objects(data) if not jq_empty(item.get("command")) and test(item["command"])))


def sorted_json(value) -> str:
    """jq -S ."""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2)


def without_names(value):
    """walk(if type == "object" then del(.statusMessage) else . end)"""
    if isinstance(value, dict):
        return {key: without_names(item) for key, item in value.items() if key != "statusMessage"}
    if isinstance(value, list):
        return [without_names(item) for item in value]
    return value


class RegistryCase(ShellCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.home = cls.tmp / "registry-home"
        cls.fake_hook = cls.home / ".config/ai-notify/hooks/telegram-notify.py"
        cls.fake_hook.parent.mkdir(parents=True)
        for directory in (".codex", ".gemini/config", ".gemini/antigravity-cli"):
            (cls.home / directory).mkdir(parents=True)
        cls.fake_hook.touch()

    @classmethod
    def registry(cls, *operations, home=None, hook=None):
        cls.notify_registry(home or cls.home, hook or cls.fake_hook, *operations)


class CodexRegistryTests(RegistryCase):
    """Register twice and preserve unrelated JSON."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        path = cls.home / ".codex/hooks.json"
        path.write_text('{"unrelated":{"keep":true},"hooks":{"Stop":[{"hooks":[{"type":"command",'
                        '"command":"other-stop"}]}]}}\n')
        cls.registry("register_hook_codex", "register_hook_codex")
        cls.registered = load(path)
        cls.registry("unregister_hook_codex")
        cls.unregistered = load(path)

    def test_reg_codex_01(self):
        """REG-CODEX-01: Stop registered once"""
        prefix = f'python3 "{self.fake_hook}" codex-stop'
        self.assertEqual("1", count_commands(self.registered, lambda command: command.startswith(prefix)))

    def test_reg_codex_02(self):
        """REG-CODEX-01: PermissionRequest registered once"""
        prefix = f'python3 "{self.fake_hook}" codex-permission'
        self.assertEqual("1", count_commands(self.registered, lambda command: command.startswith(prefix)))

    def test_reg_codex_03(self):
        """REG-CODEX-01: unrelated JSON preserved"""
        self.assertEqual("true", jq_r(self.registered["unrelated"]["keep"]))

    def test_reg_codex_04(self):
        """REG-CODEX-01: owned hooks removed"""
        self.assertEqual("0", count_commands(self.unregistered, lambda command: str(self.fake_hook) in command))

    def test_reg_codex_05(self):
        """REG-CODEX-01: unrelated hook survives unregister"""
        self.assertEqual("other-stop", jq_r(self.unregistered["hooks"]["Stop"][0]["hooks"][0]["command"]))


class CodexNameTests(RegistryCase):
    """Owned Codex handlers carry display names; existing ones are filled in place."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        home = cls.tmp / "codex-name-home"
        cls.hook = home / ".config/ai-notify/hooks/telegram-notify.py"
        cls.hook.parent.mkdir(parents=True)
        (home / ".codex").mkdir()
        cls.hook.touch()
        path = home / ".codex/hooks.json"
        cls.commands = {event: f'python3 "{cls.hook}" {name} "Codex"' for event, name in (
            ("Stop", "codex-stop"), ("PermissionRequest", "codex-permission"), ("PreToolUse", "codex-question"),
            ("PostToolUse", "codex-async-question"))}

        def register():
            cls.registry("register_hook_codex", home=home, hook=cls.hook)

        path.write_text("{}\n")
        register()
        cls.new = load(path)
        # absent (Stop, shared group with a third-party handler), null, empty and whitespace-only names.
        stop, perm, question, async_question = cls.commands.values()
        before = {"unrelated": {"keep": True}, "hooks": {
            "Stop": [{"hooks": [{"type": "command", "command": "other-stop", "statusMessage": "第三方"},
                                {"type": "command", "command": stop, "timeout": 5, "extra": "keep"}],
                      "extra_group": "keep"}],
            "PermissionRequest": [{"hooks": [{"type": "command", "command": perm, "timeout": 5,
                                              "statusMessage": None}]}],
            "PreToolUse": [{"matcher": "^(request_user_input|request_user_input_async)$", "hooks": [
                {"type": "command", "command": question, "timeout": 5, "statusMessage": ""}]}],
            "PostToolUse": [{"matcher": "^request_user_input_async$", "hooks": [
                {"type": "command", "command": async_question, "timeout": 5, "statusMessage": "   "}]}]}}
        path.write_text(jq_c(before) + "\n")
        cls.before = before
        register()
        cls.filled = load(path)
        register()
        cls.rerun = load(path)
        path.write_text(jq_c({"hooks": {"Stop": [{"hooks": [{"type": "command", "command": stop, "timeout": 5,
                                                              "statusMessage": "我的完成提醒"}]}]}}) + "\n")
        register()
        register()
        cls.custom = load(path)

    def handlers(self, data, event, command):
        return [handler for group in (data.get("hooks") or {}).get(event) or [] for handler in group.get("hooks") or []
                if handler.get("command") == command]

    def name_of(self, data, event, command=None):
        """[.hooks.<event>[]?.hooks[]? | select(.command == $cmd) | .statusMessage] | join("|")"""
        return "|".join(jq_join(handler.get("statusMessage"))
                        for handler in self.handlers(data, event, command or self.commands[event]))

    def count_of(self, data, event):
        return str(len(self.handlers(data, event, self.commands[event])))

    def test_reg_codex_name_01(self):
        """REG-CODEX-NAME: new Stop is named"""
        self.assertEqual(STOP_NAME, self.name_of(self.new, "Stop"))

    def test_reg_codex_name_02(self):
        """REG-CODEX-NAME: new PermissionRequest is named"""
        self.assertEqual(PERMISSION_NAME, self.name_of(self.new, "PermissionRequest"))

    def test_reg_codex_name_03(self):
        """REG-CODEX-NAME: new question PreToolUse is named"""
        self.assertEqual(QUESTION_NAME, self.name_of(self.new, "PreToolUse"))

    def test_reg_codex_name_04(self):
        """REG-CODEX-NAME: new async PostToolUse is named"""
        self.assertEqual(ASYNC_NAME, self.name_of(self.new, "PostToolUse"))

    def test_reg_codex_name_05(self):
        """REG-CODEX-NAME: absent Stop name is filled"""
        self.assertEqual(STOP_NAME, self.name_of(self.filled, "Stop"))

    def test_reg_codex_name_06(self):
        """REG-CODEX-NAME: null PermissionRequest name is filled"""
        self.assertEqual(PERMISSION_NAME, self.name_of(self.filled, "PermissionRequest"))

    def test_reg_codex_name_07(self):
        """REG-CODEX-NAME: empty PreToolUse name is filled"""
        self.assertEqual(QUESTION_NAME, self.name_of(self.filled, "PreToolUse"))

    def test_reg_codex_name_08(self):
        """REG-CODEX-NAME: whitespace PostToolUse name is filled"""
        self.assertEqual(ASYNC_NAME, self.name_of(self.filled, "PostToolUse"))

    def test_reg_codex_name_09(self):
        """REG-CODEX-NAME: each owned handler stays single"""
        self.assertEqual("1 1 1 1", " ".join(self.count_of(self.filled, event) for event in self.commands))

    def test_reg_codex_name_10(self):
        """REG-CODEX-NAME: third-party name in the same group is kept"""
        self.assertEqual("第三方", self.name_of(self.filled, "Stop", "other-stop"))

    def test_reg_codex_name_11(self):
        """REG-CODEX-NAME: only statusMessage changed"""
        self.assertEqual(sorted_json(without_names(self.before)), sorted_json(without_names(self.filled)))

    def test_reg_codex_name_12(self):
        """REG-CODEX-NAME: rerun leaves JSON unchanged"""
        self.assertEqual(sorted_json(self.filled), sorted_json(self.rerun))

    def test_reg_codex_name_13(self):
        """REG-CODEX-NAME: custom name survives repeated registration"""
        self.assertEqual("我的完成提醒", self.name_of(self.custom, "Stop"))

    def test_reg_codex_name_14(self):
        """REG-CODEX-NAME: custom-named handler is not duplicated"""
        self.assertEqual("1", self.count_of(self.custom, "Stop"))


class AntigravityRegistryTests(RegistryCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Named Stop hook is idempotent and ownership-scoped.
        hooks = cls.home / ".gemini/config/hooks.json"
        hooks.write_text('{"other-hook":{"Stop":[{"type":"command","command":"other-stop"}]}}\n')
        cls.registry("register_hook_antigravity", "register_hook_antigravity")
        cls.registered = load(hooks)
        cls.registry("unregister_hook_antigravity")
        cls.unregistered = load(hooks)
        # Status line registration refuses an existing different command.
        settings = cls.home / ".gemini/antigravity-cli/settings.json"
        settings.write_text('{"theme":"dark","statusLine":{"type":"command","command":"/existing/status.sh"}}\n')
        cls.registry("register_hook_antigravity_statusline")
        cls.conflict = load(settings)
        settings.write_text('{"theme":"dark"}\n')
        cls.registry("register_hook_antigravity_statusline", "register_hook_antigravity_statusline")
        cls.status_line = load(settings)
        cls.registry("unregister_hook_antigravity_statusline")
        cls.status_removed = load(settings)

    def test_reg_agy_01(self):
        """REG-AGY-01: named Stop registered once"""
        self.assertEqual("1", str(len(self.registered["telegram-notify"]["Stop"])))

    def test_reg_agy_02(self):
        """REG-AGY-01: unrelated named hook preserved"""
        self.assertEqual("other-stop", jq_r(self.registered["other-hook"]["Stop"][0]["command"]))

    def test_reg_agy_03(self):
        """REG-AGY-01: owned named hook removed"""
        self.assertEqual("false", jq_r("telegram-notify" in self.unregistered))

    def test_reg_agy_04(self):
        """REG-AGY-01: unrelated named hook survives unregister"""
        self.assertEqual("true", jq_r("other-hook" in self.unregistered))

    def test_reg_agy_05(self):
        """REG-AGY-02: existing status line remains unchanged"""
        self.assertEqual("/existing/status.sh", jq_r(self.conflict["statusLine"]["command"]))

    def test_reg_agy_06(self):
        """REG-AGY-02: owned status line registered"""
        self.assertEqual(f'python3 "{self.fake_hook}" antigravity-statusline "Antigravity CLI"',
                         jq_r(self.status_line["statusLine"]["command"]))

    def test_reg_agy_07(self):
        """REG-AGY-02: owned status line removed"""
        self.assertEqual("false", jq_r("statusLine" in self.status_removed))

    def test_reg_agy_08(self):
        """REG-AGY-02: unrelated settings preserved"""
        self.assertEqual("dark", jq_r(self.status_removed["theme"]))


if __name__ == "__main__":
    unittest.main()
