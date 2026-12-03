"""The authorization re-arm boundary and the delivery log, moved from the former Bash suite."""

from __future__ import annotations

from pathlib import Path
import re
import sys
import unittest

from shellcases import PATH, ROOT, ShellCase, grep, line

sys.path.insert(0, str(ROOT))
from notify_runtime import authwait  # noqa: E402


class RearmTests(ShellCase):
    """Re-arm boundary (review codex-01a1ee38-r02/F-06): a notice at 100 and an interval of 600."""

    def decide(self, notified, now):
        marker = self.tmp / "rearm.pending"
        marker.write_text(f"id=w-test\nided=0\nstarted=50\nnotified={notified}\ntool=a tool\n")
        return str(authwait.decide(Path(marker), "", 600, now))

    def test_rearm_01(self):
        """REARM-01: a signal exactly at the interval begins a new wait"""
        self.assertEqual("new", self.decide(100, 700))

    def test_rearm_02(self):
        """REARM-01: a signal one second short is merged"""
        self.assertEqual("same", self.decide(100, 699))

    def test_rearm_03(self):
        """REARM-02: a wait not yet notified never re-arms"""
        self.assertEqual("same", self.decide(0, 99999))


def wc_l(path: Path) -> str:
    """wc -l < path, empty when the file is missing."""
    return str(path.read_bytes().count(b"\n")) if path.exists() else ""


def ok_and_id(text: str) -> str:
    """grep -oE 'ok=[a-z]+ message_id=[0-9-]+'."""
    return "\n".join(re.findall(r"ok=[a-z]+ message_id=[0-9-]+", text))


class DeliveryLogTests(ShellCase):
    """With NOTIFY_DELIVERY_LOG=true each Telegram call leaves one line: Telegram's answer, never the message
    text or credentials. The steps run in order once; each test checks what its step left."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.home = cls.tmp / "delivery-log-home"
        fake_bin = cls.tmp / "delivery-log-bin"
        log = cls.home / ".config/ai-notify/state/deliveries.log"
        (cls.home / ".config/ai-notify").mkdir(parents=True)
        fake_bin.mkdir()
        (fake_bin / "curl").write_text(f'#!/usr/bin/env bash\ncat >/dev/null\n'
                                       f'[[ -f "{cls.home}/curl-rc" ]] && exit "$(cat "{cls.home}/curl-rc")"\n'
                                       f'cat "{cls.home}/curl-reply"\n')
        (fake_bin / "curl").chmod(0o755)
        cls.path = f"{fake_bin}:{PATH}"
        reply, rc = cls.home / "curl-reply", cls.home / "curl-rc"

        reply.write_text('{"ok":true,"result":{"message_id":42}}')
        cls.send("true")
        text = log.read_text() if log.exists() else ""
        cls.accepted = f'{wc_l(log)} {"yes" if grep(text, "event=stop template=completion ok=true message_id=42$") else "no"}'
        cls.private = ("missing" if not (log.exists() and log.stat().st_size) else
                       "leaked" if any(grep(text, word, fixed=True) for word in ("123:abcDEF", "12345", "Task Complete"))
                       else "clean")
        reply.write_text('{"ok":false,"description":"Bad Request"}')
        cls.send("true")
        cls.rejected = ok_and_id(line_last(log))
        rc.write_text("7\n")
        cls.send("true")
        rc.unlink()
        cls.failed = f"{wc_l(log)} {ok_and_id(line_last(log))}"
        log.unlink(missing_ok=True)
        reply.write_text('{"ok":true,"result":{"message_id":43}}')
        cls.send("")
        cls.without_key = "present" if log.exists() else "absent"
        cls.send("true", dry=True)
        cls.dry = "present" if log.exists() else "absent"
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text("".join(f"old {number}\n" for number in range(1, 501)))
        cls.send("true")
        text = log.read_text()
        cls.trimmed = (f"{wc_l(log)} {line(text, 1)} "
                       f"{'yes' if grep(line_last(log), 'message_id=43$') else 'no'}")

    @classmethod
    def send(cls, value, dry=False):
        """One Claude Code completion, with NOTIFY_DELIVERY_LOG=<value> unless value is empty."""
        (cls.home / ".config/ai-notify/config").write_text(
            'TELEGRAM_ENABLED=true\nTELEGRAM_BOT_TOKEN="123:abcDEF"\nTELEGRAM_CHAT_ID="12345"\nNOTIFY_LEVEL=all\n'
            + (f"NOTIFY_DELIVERY_LOG={value}\n" if value else ""))
        cls.hook("stop", "Claude Code", stdin='{"hook_event_name":"Stop","session_id":"abc","cwd":"/tmp/dl"}',
                 home=cls.home, clean=True, dry_run=dry, env={"PATH": cls.path})

    def test_delivery_log_01(self):
        """DELIVERY-LOG-01: an accepted delivery adds one line with Telegram's answer"""
        self.assertEqual("1 yes", self.accepted)

    def test_delivery_log_02(self):
        """DELIVERY-LOG-01: the line holds no message text, token or chat ID"""
        self.assertEqual("clean", self.private)

    def test_delivery_log_03(self):
        """DELIVERY-LOG-02: a rejected delivery is logged as ok=false"""
        self.assertEqual("ok=false message_id=-", self.rejected)

    def test_delivery_log_04(self):
        """DELIVERY-LOG-02: a failed curl call is logged as ok=false"""
        self.assertEqual("3 ok=false message_id=-", self.failed)

    def test_delivery_log_05(self):
        """DELIVERY-LOG-03: no log without NOTIFY_DELIVERY_LOG"""
        self.assertEqual("absent", self.without_key)

    def test_delivery_log_06(self):
        """DELIVERY-LOG-03: no log in dry-run"""
        self.assertEqual("absent", self.dry)

    def test_delivery_log_07(self):
        """DELIVERY-LOG-04: the log keeps its newest 500 lines"""
        self.assertEqual("500 old 2 yes", self.trimmed)


def line_last(path: Path) -> str:
    """tail -n 1 path: the last physical line, even when blank; empty when the file is missing."""
    if not path.exists():
        return ""
    text = path.read_text()
    return (text[:-1] if text.endswith("\n") else text).split("\n")[-1]


if __name__ == "__main__":
    unittest.main()
