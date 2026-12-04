"""The events.tsv lookup: exact key, "<prefix>:*" fallback, handoff attention."""
import sys
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2] / "scripts" / "notify"
sys.path.insert(0, str(ROOT))
from notify_runtime import events  # noqa: E402

TABLE = ROOT / "telegram/events.tsv"


class EventTests(unittest.TestCase):
    def test_exact_key(self):
        self.assertEqual(events.Event("completion", "completion", ""), events.lookup(TABLE, "codex-stop"))
        self.assertEqual(events.Event("failure", "stopped", "max invocations reached"),
                         events.lookup(TABLE, "antigravity-stop:max_invocations"))

    def test_prefix_fallback(self):
        self.assertEqual(events.Event("failure", "stopped", "execution stopped"),
                         events.lookup(TABLE, "antigravity-stop:something_new"))
        self.assertEqual("none", events.lookup(TABLE, "notification:auth_success").category)

    def test_absent_key_is_generic(self):
        self.assertEqual(events.Event("unknown", "generic", ""), events.lookup(TABLE, "not-in-table"))

    def test_handoff_attention_without_its_row(self):
        with tempfile.TemporaryDirectory() as folder:
            table = Path(folder) / "events.tsv"
            table.write_text("".join(line + "\n" for line in TABLE.read_text().splitlines()
                                     if not line.startswith("handoff:attention")))
            self.assertEqual(events.Event("attention", "handoff-attention", ""),
                             events.lookup(table, "handoff:attention"))
            self.assertEqual(events.Event("attention", "handoff-attention", ""),
                             events.lookup(Path(folder) / "missing.tsv", "handoff:attention"))

    def test_tab_runs_and_missing_last_newline(self):
        with tempfile.TemporaryDirectory() as folder:
            table = Path(folder) / "events.tsv"
            table.write_text("a\t\tfailure\tstopped\tsome reason\nlast\tcompletion\tcompletion")
            self.assertEqual(events.Event("failure", "stopped", "some reason"), events.lookup(table, "a"))
            self.assertEqual(events.Event(), events.lookup(table, "last"))


if __name__ == "__main__":
    unittest.main()
