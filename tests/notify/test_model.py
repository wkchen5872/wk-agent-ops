"""Model names on the tool line, as the spec lists them."""
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "notify"))
from notify_runtime import model  # noqa: E402


class ModelTests(unittest.TestCase):
    def test_suffixes(self):
        cases = {
            "claude-opus-5-5": (" (Opus 5.5)", " (Opus)"),
            "claude-fable-5-2": (" (Fable 5.2)", " (Fable)"),
            "claude-sonnet-4-5-20250929": (" (Sonnet 4.5)", " (Sonnet)"),
            "claude-opus-4-20250514": (" (Opus 4)", " (Opus)"),
            "claude-opus-4-1-20250805": (" (Opus 4.1)", " (Opus)"),
            "claude-3-5-sonnet-20241022": (" (Sonnet 3.5)", " (Sonnet)"),
            "claude-3-haiku-20240307": (" (Haiku 3)", " (Haiku)"),
            "opus": (" (Opus)", " (Opus)"),
            "fable": (" (Fable)", " (Fable)"),
            "gpt-6.1-terra": (" (gpt-6.1-terra)", " (gpt-6.1-terra)"),
            "": ("", ""),
        }
        for model_id, expected in cases.items():
            with self.subTest(model=model_id):
                self.assertEqual(expected, model.suffixes(model.clean(model_id)))

    def test_clean(self):
        self.assertEqual("claude-opus-5-5", model.clean("claude-opus-5-5[1m]"))
        self.assertEqual("ab", model.clean("a b;$"))
        self.assertEqual("a" * 64, model.clean("a" * 80))


if __name__ == "__main__":
    unittest.main()
