"""Telegram credentials never reach curl's command line (other users can read it with ps), moved from
the former Bash suite. The fake curl logs its arguments and, only when told to read its config from stdin, that
config."""

from __future__ import annotations

import subprocess
import unittest

from shellcases import ENV, PATH, ShellCase, grep


class ArgvTests(ShellCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.home = cls.tmp / "sec-argv-home"
        fake_bin = cls.tmp / "sec-argv-bin"
        (cls.home / ".config/ai-notify").mkdir(parents=True)
        fake_bin.mkdir()
        (fake_bin / "curl").write_text(
            f'#!/usr/bin/env bash\nprintf \'%s\\n\' "$@" >> "{cls.home}/curl-args"\n'
            f'for a in "$@"; do [[ "$a" == - ]] && cat >> "{cls.home}/curl-stdin"; done\n'
            'echo \'{"ok":true,"result":[{"message":{"chat":{"id":12345}}}]}\'\n')
        (fake_bin / "curl").chmod(0o755)
        cls.path = f"{fake_bin}:{PATH}"

        cls.deliver("123:abcDEF")
        cls.delivery = cls.sec_args()
        cls.delivery_args, cls.delivery_stdin = cls.logged()
        cls.quote_exit = cls.deliver('123:ab"c')
        cls.quote_args = cls.sec_args()

        # The setup wizard's getMe, getUpdates and test message keep the token off the command line.
        install_home = cls.tmp / "sec-install-home"
        (install_home / ".gemini/antigravity-cli").mkdir(parents=True)
        repo = cls.tmp / "fix-hooks-repo"
        repo.mkdir()
        subprocess.run(["git", "-C", str(repo), "init", "-q"], env=ENV, check=True)
        cls.reset()
        cls.notify_setup(repo, install_home, "install", stdin="123:abcDEF\n\nattention_required\nall\nn\nn\n",
                         path=cls.path)
        cls.install_args = cls.sec_args()
        cls.saved = subprocess.run(["bash", "-c", 'source "$1" 2>/dev/null; printf "%s" "${TELEGRAM_BOT_TOKEN:-}"',
                                    "_", str(install_home / ".config/ai-notify/config")],
                                   env=ENV, capture_output=True, text=True).stdout

    @classmethod
    def reset(cls):
        for name in ("curl-args", "curl-stdin"):
            (cls.home / name).unlink(missing_ok=True)

    @classmethod
    def logged(cls):
        return tuple((cls.home / name).read_text().rstrip("\n") if (cls.home / name).exists() else None
                     for name in ("curl-args", "curl-stdin"))

    @classmethod
    def sec_args(cls):
        """not-called, leaked or clean, for token 123:abcDEF and chat 12345."""
        args = cls.home / "curl-args"
        if not (args.exists() and args.stat().st_size):
            return "not-called"
        text = args.read_text().rstrip("\n")
        return "leaked" if grep(text, "123:abcDEF") or grep(text, "12345") else "clean"

    @classmethod
    def deliver(cls, token):
        """The hook's exit code for one Claude Code completion."""
        cls.reset()
        (cls.home / ".config/ai-notify/config").write_text(
            f"TELEGRAM_ENABLED=true\nTELEGRAM_BOT_TOKEN='{token}'\nTELEGRAM_CHAT_ID=\"12345\"\nNOTIFY_LEVEL=all\n")
        cls.hook("stop", "Claude Code", stdin='{"hook_event_name":"Stop","session_id":"abc","cwd":"/tmp/sec"}',
                 home=cls.home, clean=True, dry_run=False, env={"PATH": cls.path})
        return str(cls.returncode)

    def test_sec_argv_01(self):
        """SEC-ARGV-01: delivery keeps the token and chat ID off curl's arguments"""
        self.assertEqual("clean", self.delivery)

    def test_sec_argv_02(self):
        """SEC-ARGV-01: curl reads the sendMessage URL and chat ID from stdin"""
        self.assertEqual('url = "https://api.telegram.org/bot123:abcDEF/sendMessage"|data = "chat_id=12345"',
                         "|".join(grep(self.delivery_stdin or "", "^(url|data) = ", extended=True)))

    def test_sec_argv_03(self):
        """SEC-ARGV-01: the rest of the request is unchanged"""
        args = self.delivery_args or ""
        self.assertEqual("yes", "yes" if self.delivery_args is not None and grep(args, "parse_mode=Markdown", line=True)
                         and grep(args, "^text=.*Task Complete") else "no")

    def test_sec_argv_04(self):
        """SEC-ARGV-02: a token holding a quote is not sent and the hook still succeeds"""
        self.assertEqual("0 not-called", f"{self.quote_exit} {self.quote_args}")

    def test_sec_argv_05(self):
        """SEC-ARGV-03: the setup wizard keeps the token and chat ID off curl's arguments"""
        self.assertEqual("clean", self.install_args)

    def test_sec_argv_06(self):
        """SEC-ARGV-03: the setup wizard still saves the token"""
        self.assertEqual("123:abcDEF", self.saved)


if __name__ == "__main__":
    unittest.main()
