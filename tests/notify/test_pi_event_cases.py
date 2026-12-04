"""Pi events (add-pi-notify-hook) and the switches and level acting on them, moved from the former Bash suite."""

from __future__ import annotations

import unittest

from shellcases import PATH, ShellCase, has, pi_payload

PI_DONE = pi_payload("Stop", "completed")
PI_ERROR = pi_payload("Stop", "error")
PI_QUESTION = pi_payload("UserInputWaiting")


class PiEventTests(ShellCase):
    def out(self, event, payload, **env):
        """Dry-run output for tool Pi."""
        return self.hook(event, "Pi", stdin=payload, clean=True, env=env)

    def test_pi_evt_01(self):
        """PI-EVT-01: completed is Task Complete for Pi with the session label"""
        output = self.out("pi-stop", PI_DONE)
        self.assertEqual("true true true", " ".join(has(output, part) for part in ("Task Complete", "(#c0ffee12)", "🤖 Pi")))

    def test_pi_evt_02(self):
        """PI-EVT-02: error is Task Stopped with reason error and no private text"""
        output = self.out("pi-stop", PI_ERROR)
        self.assertEqual("true true false false false", " ".join(has(output, part) for part in (
            "Task Stopped", "Execution ended: error #Stop", "Task Complete", "PRIVATE-PI", "/secret/path")))

    def test_pi_evt_03(self):
        """PI-EVT-03: aborted sends nothing"""
        self.assertEqual("", self.out("pi-stop", pi_payload("Stop", "aborted")))

    def test_pi_evt_04(self):
        """PI-EVT-03: an unknown stop reason sends nothing"""
        self.assertEqual("", self.out("pi-stop", pi_payload("Stop", "length")))

    def test_pi_evt_05(self):
        """PI-EVT-03: a missing stop reason sends nothing"""
        self.assertEqual("", self.out("pi-stop", pi_payload("Stop")))

    def test_pi_evt_06(self):
        """PI-EVT-04: question is Waiting for Your Response for Pi with the session label"""
        output = self.out("pi-question", PI_QUESTION)
        self.assertEqual("true true false", " ".join(has(output, part) for part in (
            "Waiting for Your Response", "(#c0ffee12)", "PRIVATE-PI")))

    def test_pi_evt_07(self):
        """PI-EVT-05: completion carries no private text"""
        self.assertEqual("false", has(self.out("pi-stop", PI_DONE), "PRIVATE-PI"))

    # Switches and level act on Pi events like on every other tool.
    def test_pi_sw_01(self):
        """PI-SW-01: NOTIFY_COMPLETION=false silences completed"""
        self.assertEqual("", self.out("pi-stop", PI_DONE, NOTIFY_COMPLETION="false"))

    def test_pi_sw_02(self):
        """PI-SW-02: NOTIFY_FAILURE=false silences error"""
        self.assertEqual("", self.out("pi-stop", PI_ERROR, NOTIFY_FAILURE="false"))

    def test_pi_sw_03(self):
        """PI-SW-03: NOTIFY_USER_INPUT=false silences question"""
        self.assertEqual("", self.out("pi-question", PI_QUESTION, NOTIFY_USER_INPUT="false"))

    def test_pi_sw_04(self):
        """PI-SW-04: attention_required silences completed"""
        self.assertEqual("", self.out("pi-stop", PI_DONE, NOTIFY_LEVEL="attention_required"))

    def test_pi_sw_05(self):
        """PI-SW-04: attention_required keeps error and question"""
        level = {"NOTIFY_LEVEL": "attention_required"}
        self.assertEqual("true true", f'{has(self.out("pi-stop", PI_ERROR, **level), "Task Stopped")} '
                         f'{has(self.out("pi-question", PI_QUESTION, **level), "Waiting for Your Response")}')

    def telegram(self, enabled, event, payload):
        """Whether curl was called."""
        home, fake_bin = self.tmp / "handoff-telegram-home", self.tmp / "handoff-telegram-bin"
        (home / ".config/ai-notify").mkdir(parents=True, exist_ok=True)
        fake_bin.mkdir(exist_ok=True)
        (fake_bin / "curl").write_text(f'#!/usr/bin/env bash\ntouch "{home}/curl-called"\n')
        (fake_bin / "curl").chmod(0o755)
        (home / "curl-called").unlink(missing_ok=True)
        (home / ".config/ai-notify/config").write_text(
            f'TELEGRAM_ENABLED={enabled}\nTELEGRAM_BOT_TOKEN="t"\nTELEGRAM_CHAT_ID="1"\n')
        self.hook(event, "Pi", stdin=payload, home=home, clean=True, dry_run=False, env={"PATH": f"{fake_bin}:{PATH}"})
        return "sent" if (home / "curl-called").exists() else "none"

    def test_pi_sw_06(self):
        """PI-SW-05: TELEGRAM_ENABLED=false sends nothing for any Pi event"""
        self.assertEqual("none none none", " ".join((
            self.telegram("false", "pi-stop", PI_DONE), self.telegram("false", "pi-stop", PI_ERROR),
            self.telegram("false", "pi-question", PI_QUESTION))))

    def test_pi_sw_07(self):
        """PI-SW-05: an enabled Telegram delivers a Pi completion"""
        self.assertEqual("sent", self.telegram("true", "pi-stop", PI_DONE))


if __name__ == "__main__":
    unittest.main()
