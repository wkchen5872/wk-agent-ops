import json
import subprocess
import unittest

from handoffcases import ROOT, Sandbox, entry, grep, read


class MixedCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.addClassCleanup(cls.box.close)

    def install_handoff(self, home):
        self.box.run(["bash", entry("route").with_name("install.sh")],
                     env={"HOME": home}, stderr=subprocess.STDOUT, check=True)

    def install_notify(self, home):
        code = ("import sys; sys.path.insert(0, sys.argv[1]); "
                "from notify_runtime.deploy import deploy_notify_files; deploy_notify_files()")
        self.box.run(["python3", "-I", "-B", "-c", code, ROOT / "scripts/notify"],
                     env={"HOME": home}, stderr=subprocess.STDOUT, check=True)

    def route_real(self, repo, home, *, dry_run=True, path=None):
        route = home / ".config/wk-workflow/handoff" / entry("route").name
        env = {"HANDOFF_NOTIFY": None, "HOME": home, "TELEGRAM_DRY_RUN": "true" if dry_run else None,
               "PATH": path or self.box.fake_path, "HANDOFF_CREATE_WAIT": "2", "CHIRP_SESSION_ID": "chirp-1"}
        return self.box.run([route, "--foreground"], cwd=repo, env=env, stderr=subprocess.DEVNULL).stdout

    def three_cases(self, home, tag):
        cases = (("ask", "review", "done", ("--verdict", "pass", "--report", "r.md")),
                 ("blk", "implement", "blocked", ("--note", f"needs-decision-{tag}")),
                 ("impl", "implement", "done", ()))
        outputs = []
        for suffix, role, status, extra in cases:
            name = f"m-{tag}-{suffix}"
            repo = self.box.tmp / name
            self.box.one_record(repo, name, "--role", role, "--status", status, "--head", "HEAD", *extra)
            outputs.append(self.route_real(repo, home))
            self.assertTrue(self.box.routed(repo, f"01-{role}.yaml"), outputs)
        self.assertEqual(self.box.created(), "1", outputs)
        return tuple(outputs)

    def titles(self, home, tag):
        ask, blocked, impl = outputs = self.three_cases(home, tag)
        self.assertTrue(grep(ask, "需要你處理") and grep(ask, "handoff-finish add-export")
                        and grep(blocked, "需要你處理") and grep(blocked, f"needs-decision-{tag}")
                        and grep(impl, "實作完成"), outputs)

    def leftover(self, marker):
        home = self.box.tmp / f"m-home-sh-{marker}"
        self.install_notify(home)
        self.install_handoff(home)
        hooks = home / ".config/ai-notify/hooks"
        (hooks / "telegram-notify.py").unlink(missing_ok=True)
        capabilities = "# ai-notify-capability: handoff-events\n" if marker == "marked" else ""
        self.box._executable(hooks / "telegram-notify.sh", '#!/usr/bin/env bash\n' + capabilities
                             + f'echo "$*" >> "{home}/shell-calls"; echo "Action Required shell"\n')
        self.assertEqual(self.three_cases(home, f"sh-{marker}"), ("", "", ""))
        self.assertFalse((home / "shell-calls").exists(), read(home / "shell-calls"))

    def test_mixed_01(self):
        """both updated, notifier first: handoff events with their own titles"""
        home = self.box.tmp / "m-home-nh"
        self.install_notify(home)
        self.install_handoff(home)
        self.titles(home, "nh")

    def test_mixed_02(self):
        """both updated, handoff side first: handoff events with their own titles"""
        home = self.box.tmp / "m-home-hn"
        self.install_handoff(home)
        self.install_notify(home)
        self.titles(home, "hn")

    def test_mixed_03(self):
        """only telegram-notify.py installed: handoff events with their own titles"""
        home = self.box.tmp / "m-home-py"
        self.install_notify(home)
        self.install_handoff(home)
        self.titles(home, "py")

    def test_mixed_04(self):
        """with dry-run off, a routed implement record reaches Telegram through telegram-notify.py"""
        home = self.box.tmp / "m-home-send"
        self.install_notify(home)
        self.install_handoff(home)
        (home / ".config/ai-notify/config").write_text(
            "TELEGRAM_ENABLED=true\nTELEGRAM_BOT_TOKEN=123:fake-token\nTELEGRAM_CHAT_ID=42\n", encoding="utf-8")
        curl = self.box.tmp / "m-curl"
        self.box._executable(curl / "curl", r"""#!/usr/bin/env bash
        { printf 'argv %s\n' "$*"; cat; } >> "$(dirname "$0")/calls"
        printf '%s' '{"ok":true,"result":{"message_id":1}}'
        """)
        repo = self.box.tmp / "m-send"
        self.box.one_record(repo, "m-send", "--role", "implement", "--status", "done", "--head", "HEAD")
        self.route_real(repo, home, dry_run=False, path=f"{curl}:{self.box.fake_path}")
        calls = read(curl / "calls")
        self.assertTrue(self.box.routed(repo, "01-implement.yaml") and self.box.created() == "1"
                        and len(grep(calls, "^argv ")) == 1 and grep(calls, "bot123:fake-token/sendMessage")
                        and grep(calls, "實作完成"), calls)

    def test_mixed_05(self):
        """never installed notifier: nothing is sent and routing is unchanged"""
        home = self.box.tmp / "m-home-none"
        self.install_handoff(home)
        self.assertEqual(self.three_cases(home, "none"), ("", "", ""))

    def test_mixed_06(self):
        """only a leftover unmarked telegram-notify.sh: the shell hook is not run, nothing is sent and routing is unchanged"""
        self.leftover("unmarked")

    def test_mixed_07(self):
        """only a leftover marked telegram-notify.sh: the shell hook is not run, nothing is sent and routing is unchanged"""
        self.leftover("marked")

    def test_mixed_08(self):
        """Claude Code and Codex still register the Python Stop hook with the notifier installed"""
        home = self.box.tmp / "m-home-nh"
        providers = []
        for path in (home / ".claude/settings.json", home / ".codex/hooks.json"):
            hooks = json.loads(read(path))
            stops = (hooks.get("hooks") or {}).get("Stop") or []
            commands = [hook["command"] for stop in stops for hook in stop.get("hooks") or []]
            providers.append("|".join(command for command in commands if grep(command, "handoff-route", extended=True)))
        expected = f'python3 "{home}/.config/wk-workflow/handoff/handoff-route"'
        self.assertEqual("|".join(providers), f"{expected}|{expected}")
