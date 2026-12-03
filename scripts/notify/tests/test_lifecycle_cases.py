"""Setup lifecycle: status, uninstall, update fix-hooks, deployed templates and host detection, moved from
the former Bash suite. Each scenario runs its steps in order once per class; the tests check what each step left."""

from __future__ import annotations

import hashlib
import os
import subprocess
import unittest

from shellcases import (AGY_ERROR_PAYLOAD, CODEX_STOP_PAYLOAD, ENV, SCRIPT_DIR, ShellCase, flag, grep, jq_c, jq_join,
                        jq_r, load, objects, sized)

CODEX_NAMES = "Telegram 完成通知|Telegram 操作確認與等待檢查|Telegram 同步問題等待檢查|Telegram 非同步問題通知"


def fake_hook(home):
    hook = home / ".config/ai-notify/hooks/telegram-notify.py"
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.touch()
    return hook


class LifecycleCase(ShellCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.repo = cls.tmp / "fix-hooks-repo"
        cls.repo.mkdir()
        subprocess.run(["git", "-C", str(cls.repo), "init", "-q"], env=ENV, check=True)

    @classmethod
    def setup(cls, home, *args, stdin=""):
        return cls.notify_setup(cls.repo, home, *args, stdin=stdin)


class StatusAndUninstallTests(LifecycleCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        home = cls.tmp / "status-home"
        hook = fake_hook(home)
        for directory in (".codex", ".gemini/antigravity-cli"):
            (home / directory).mkdir(parents=True)
        (home / ".config/ai-notify/config").write_text(
            'TELEGRAM_ENABLED=true\nTELEGRAM_BOT_TOKEN="never-print-this-token"\nTELEGRAM_CHAT_ID="12345"\n')
        cls.notify_registry(home, hook, "register_hook_codex", "register_hook_antigravity",
                            "register_hook_antigravity_statusline")
        cls.status = cls.notify_registry(home, hook, "show_hook_status")
        state = home / ".config/ai-notify/state"
        state.mkdir()
        cls.owned, cls.unrelated = state / "antigravity-owned.pending", state / "unrelated.pending"
        cls.owned.touch()
        cls.unrelated.touch()
        cls.notify_registry(home, "", "clear_antigravity_notify_state")

    def test_life_status_01(self):
        """LIFE-STATUS-01: provider coverage is reported"""
        for text in ("Codex: registered", "Antigravity completion: registered", "Antigravity approval: registered"):
            self.assertGrep(self.status, text)

    def test_life_status_02(self):
        """LIFE-STATUS-01: status does not expose credentials"""
        self.assertNotGrep(self.status, "never-print-this-token")

    def test_life_uninstall_01(self):
        """LIFE-UNINSTALL-01: owned Antigravity state removed"""
        self.assertEqual("false", flag(self.owned.is_file()))

    def test_life_uninstall_02(self):
        """LIFE-UNINSTALL-01: unrelated state preserved"""
        self.assertEqual("true", flag(self.unrelated.is_file()))


class FixHooksTests(LifecycleCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        home = cls.tmp / "fix-hooks-home"
        cls.hook = fake_hook(home)
        settings = home / ".gemini/antigravity-cli/settings.json"
        settings.parent.mkdir(parents=True)
        settings.write_text('{"statusLine":{"type":"command","command":"/existing/status.sh"}}\n')
        cls.setup(home, "update", "fix-hooks")
        cls.conflict = jq_r(load(settings).get("statusLine", {}).get("command"))
        settings.write_text("{}\n")
        cls.setup(home, "update", "fix-hooks")
        retried = (load(settings).get("statusLine") or {}).get("command")
        cls.retried = "" if retried in (None, False) else jq_r(retried)

        # fix-hooks rebuilds owned Codex handlers with default names.
        home = cls.tmp / "fix-names-home"
        cls.names_hook = fake_hook(home)
        shell = cls.names_hook.with_suffix(".sh")  # the previous bash-form hook beside it
        cls.codex = home / ".codex/hooks.json"
        cls.codex.parent.mkdir(parents=True)
        cls.trust = home / ".codex/config.toml"
        cls.trust.write_text('[hooks.state]\ntrusted = "keep"\n')
        cls.codex.write_text(jq_c({"keep": 1, "hooks": {"Stop": [{"hooks": [
            {"type": "command", "command": "other-stop", "statusMessage": "第三方"},
            {"type": "command", "command": f'bash "{shell}" codex-stop "Codex"', "timeout": 5,
             "statusMessage": "我的完成提醒"}]}]}}) + "\n")
        cls.setup(home, "update", "fix-hooks")

    def test_life_update_01(self):
        """LIFE-UPDATE-02: fix-hooks preserves a conflicting status line"""
        self.assertEqual("/existing/status.sh", self.conflict)

    def test_life_update_02(self):
        """LIFE-UPDATE-02: fix-hooks retries automatic approval observation"""
        self.assertEqual(f'python3 "{self.hook}" antigravity-statusline "Antigravity CLI"', self.retried)

    def test_life_update_03(self):
        """LIFE-UPDATE-03: fix-hooks restores the four default Codex names"""
        prefix = f'python3 "{self.names_hook}" codex-'
        hooks = load(self.codex).get("hooks", {})
        names = "|".join(",".join(jq_join(handler.get("statusMessage"))
                                  for group in hooks.get(event) or [] for handler in group.get("hooks") or []
                                  if handler["command"].startswith(prefix))
                         for event in ("Stop", "PermissionRequest", "PreToolUse", "PostToolUse"))
        self.assertEqual(CODEX_NAMES, names)

    def test_life_update_04(self):
        """LIFE-UPDATE-03: fix-hooks keeps third-party Codex hooks"""
        data = load(self.codex)
        names = ",".join(jq_join(item.get("statusMessage")) for item in objects(data)
                         if item.get("command") == "other-stop")
        self.assertEqual("第三方 1", f"{names} {jq_r(data.get('keep'))}")

    def test_life_update_05(self):
        """LIFE-UPDATE-03: fix-hooks leaves Codex trust state alone"""
        self.assertEqual('[hooks.state]\ntrusted = "keep"', self.trust.read_text().rstrip("\n"))


class DeployedTemplateTests(LifecycleCase):
    """Built-in templates deploy with the hook; user templates are never touched."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        home = cls.tmp / "template-deploy-home"
        root = home / ".config/ai-notify"
        cls.root, user = root, root / "templates"
        cls.user = user
        user.mkdir(parents=True)
        (root / "hooks").mkdir()
        (root / "hooks/telegram-notify.sh").touch()
        (root / "config").write_text('TELEGRAM_ENABLED=true\nTELEGRAM_BOT_TOKEN="t"\nTELEGRAM_CHAT_ID="1"\n')
        (user / "completion.md").write_text("🧪 mine {project}{title_suffix}\n")
        (user / "stopped.md").write_text("")
        (user / "question.md").write_text("unreadable {project}\n")
        (user / "notes.txt").write_text("extra file\n")
        cls.before = cls.digest()
        cls.setup(home, "update", "fix-hooks")
        cls.setup(home, "update", "fix-hooks")
        hooks = root / "hooks"
        cls.deployed = f'{sized(hooks / "templates/completion.md")} {sized(hooks / "events.tsv")} ' \
                       f'{sized(hooks / "notify_runtime/render.py")}'
        cls.after_update = cls.digest()
        cls.authwait = sized(hooks / "notify_runtime/authwait.py")
        cls.template_set = (sorted(os.listdir(SCRIPT_DIR / "templates")), sorted(os.listdir(hooks / "templates")))
        with open(root / "config", "a") as config:
            config.write("NOTIFY_AUTHORIZATION_DELAY_SECONDS=45\n")
        cls.status = cls.setup(home, "update", "status")
        hook = hooks / "telegram-notify.py"
        cls.override = cls.hook("codex-stop", "Codex", hook=hook, stdin=CODEX_STOP_PAYLOAD, home=home)
        cls.empty = cls.hook("antigravity-stop", "Antigravity CLI", hook=hook, stdin=AGY_ERROR_PAYLOAD, home=home)
        mode = (user / "question.md").stat().st_mode & 0o7777
        (user / "question.md").chmod(0)
        try:
            cls.unreadable = cls.hook("codex-user-input", "Codex", hook=hook, stdin='{"cwd":"/tmp/p"}', home=home,
                                      env={"NOTIFY_CODEX_USER_INPUT": "true"})
        finally:
            (user / "question.md").chmod(mode)
        cls.setup(home, "uninstall", stdin="y\nn\n")
        cls.after_uninstall = cls.digest()
        cls.removed = f'{flag((hooks / "templates").exists())} {flag((hooks / "events.tsv").exists())}'

    @classmethod
    def digest(cls):
        """the Bash suite's `ls -lT` and the three readable files, hashed."""
        digest = hashlib.sha1()
        for name in sorted(os.listdir(cls.user)):
            info = (cls.user / name).lstat()
            digest.update(repr((name, info.st_mode, info.st_nlink, info.st_uid, info.st_gid, info.st_size,
                                info.st_mtime)).encode())
        for name in ("completion.md", "stopped.md", "notes.txt"):
            digest.update((cls.user / name).read_bytes())
        return digest.hexdigest()

    def test_life_tpl_01(self):
        """LIFE-TPL-01: update deploys built-in templates, table, and renderer"""
        self.assertEqual("true true true", self.deployed)

    def test_life_tpl_02(self):
        """LIFE-TPL-01: update leaves user templates byte-identical"""
        self.assertEqual(self.before, self.after_update)

    def test_life_tpl_03(self):
        """LIFE-TPL-01: update deploys the delayed-authorization library"""
        self.assertEqual("true", self.authwait)

    def test_life_tpl_04(self):
        """LIFE-TPL-01: rerunning the update leaves exactly the built-in template set"""
        self.assertEqual(*self.template_set)

    def test_life_status_03(self):
        """LIFE-STATUS-02: status shows the authorization delay"""
        self.assertEqual("true", flag(grep(self.status, "授權延遲：45 秒")))

    def test_life_status_04(self):
        """LIFE-STATUS-02: status lists only the user templates in use"""
        self.assertEqual("使用者範本：completion, question", "\n".join(grep(self.status, "使用者範本：")))

    def test_life_status_05(self):
        """LIFE-STATUS-02: status does not print credentials"""
        self.assertEqual("false", flag(grep(self.status, 'TELEGRAM_BOT_TOKEN\\|="t"')))

    def test_life_tpl_05(self):
        """LIFE-TPL-02: a user template overrides the built-in one"""
        self.assertGrep(self.override, "🧪 mine codex-project (#a1b2c3d4)")

    def test_life_tpl_06(self):
        """LIFE-TPL-03: an empty user template falls back to the built-in one"""
        self.assertGrep(self.empty, "Task Stopped")

    def test_life_tpl_07(self):
        """LIFE-TPL-03: an unreadable user template falls back to the built-in one"""
        self.assertGrep(self.unreadable, "Waiting for Your Response")

    def test_life_tpl_08(self):
        """LIFE-TPL-04: uninstall leaves user templates byte-identical"""
        self.assertEqual(self.before, self.after_uninstall)

    def test_life_tpl_09(self):
        """LIFE-TPL-04: uninstall removes the built-in templates and table"""
        self.assertEqual("false false", self.removed)


class DetectTests(LifecycleCase):
    """Antigravity's ~/.gemini directory is not Gemini CLI evidence."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.home = cls.tmp / "detect-home"
        hook = fake_hook(cls.home)
        (cls.home / ".gemini/antigravity-cli").mkdir(parents=True)
        cls.notify_registry(cls.home, hook, "register_hook", path=str(cls.no_hosts_bin))

    def test_life_detect_01(self):
        """LIFE-DETECT-01: Antigravity completion is registered"""
        self.assertEqual("true", flag((self.home / ".gemini/config/hooks.json").is_file()))

    def test_life_detect_02(self):
        """LIFE-DETECT-01: Antigravity-only HOME does not create Gemini settings"""
        self.assertEqual("false", flag((self.home / ".gemini/settings.json").is_file()))


if __name__ == "__main__":
    unittest.main()
