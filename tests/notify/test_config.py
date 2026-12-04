from __future__ import annotations

import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2] / "scripts" / "notify"
sys.path.insert(0, str(ROOT))


class ConfigTest(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        env = patch.dict(os.environ, {"HOME": home.name, "PREFERRED_LEVEL": "attention_required"})
        env.start()
        self.addCleanup(env.stop)
        self.path = Path(home.name) / ".config/ai-notify/config"
        self.path.parent.mkdir(parents=True)

    def test_reads_bash_values_and_preserves_category_precedence(self):
        from notify_runtime.config import Config

        cases = (
            ("NOTIFY_LEVEL=$'attention_required'\n", "attention_required"),
            ("NOTIFY_LEVEL=\n", ""),
            ('NOTIFY_LEVEL="$PREFERRED_LEVEL"\n', "attention_required"),
        )
        for assignment, expected in cases:
            with self.subTest(assignment=assignment), patch.dict(os.environ, {
                "NOTIFY_LEVEL": "all",
                "NOTIFY_CODEX_HUMAN_APPROVAL": "false",
            }):
                self.path.write_text(
                    assignment + "TELEGRAM_BOT_TOKEN=foo#bar\n"
                    "NOTIFY_AUTHORIZATION='true'\nNOTIFY_AUTHORIZATION='false'\n"
                    'NOTIFY_ACTION_REQUIRED="true"\nNOTIFY_USER_INPUT=invalid\n'
                )
                config = Config(self.path)
                values = config.read()
                self.assertEqual(values["NOTIFY_LEVEL"], expected)
                self.assertEqual(values["TELEGRAM_BOT_TOKEN"], "foo#bar")
                self.assertEqual(config.category_value("NOTIFY_AUTHORIZATION", expected), "false")
                self.assertEqual(config.category_value("NOTIFY_USER_INPUT", expected), "true")
                self.assertEqual(
                    config.category_value("NOTIFY_COMPLETION", expected),
                    "false" if expected == "attention_required" else "true",
                )

    def test_literal_update_and_prefix_removal(self):
        from notify_runtime.config import Config

        original = b"# Keep CRLF and spacing\r\nFOO=bar  \nTELEGRAM_OLD=discard\n"
        self.path.write_bytes(original)
        value = "Chat '$id' `command` \\ \t"
        config = Config(self.path)
        config.update_keys({"TELEGRAM_CHAT_ID": value}, drop=("TELEGRAM_OLD",))
        self.assertEqual(config.read()["TELEGRAM_CHAT_ID"], value)
        self.assertTrue(self.path.read_bytes().startswith(original.split(b"TELEGRAM_OLD")[0]))
        self.assertNotIn(b"TELEGRAM_OLD", self.path.read_bytes())
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)
        self.path.chmod(0o640)
        config.remove_prefix("TELEGRAM_")
        self.assertEqual(self.path.read_bytes(), original.split(b"TELEGRAM_OLD")[0])
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o640)

    def test_rejects_newline_and_nul_without_writing(self):
        original = b"TELEGRAM_CHAT_ID=10\n"
        for value in ("bad\nvalue", "bad\0value"):
            with self.subTest(value=value):
                self.path.write_bytes(original)
                from notify_runtime import NotifyError
                from notify_runtime.config import Config

                with self.assertRaises(NotifyError):
                    Config(self.path).update_keys({"TELEGRAM_CHAT_ID": value})
                self.assertEqual(self.path.read_bytes(), original)
