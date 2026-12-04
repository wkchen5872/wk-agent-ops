"""Claude Code session record reading; expected values are what the Bash hook's jq printed."""
import json
import os
import sys
from pathlib import Path
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "notify"))
from notify_runtime import transcript  # noqa: E402


def tool_use(call_id, name=None, model="claude-opus-5-5"):
    item = {"type": "tool_use", "id": call_id}
    if name is not None:
        item["name"] = name
    return json.dumps({"type": "assistant", "message": {"model": model, "content": [item]}})


def result(call_id, spaced=False):
    entry = {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": call_id}]}}
    return json.dumps(entry) if spaced else json.dumps(entry, separators=(",", ":"))


class TranscriptTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def record(self, *lines, newline=True):
        path = self.folder / f"r{len(list(self.folder.iterdir()))}.jsonl"
        path.write_text("\n".join(lines) + ("\n" if newline else ""))
        return str(path)

    def test_open_call(self):
        path = self.record('{"type":"user","message":{"role":"user","content":"hi"}}', tool_use("toolu_A", "Bash"))
        self.assertEqual("toolu_A\tBash", transcript.pending_call(path))
        self.assertFalse(transcript.has_result(path, "toolu_A"))
        self.assertEqual("claude-opus-5-5", transcript.last_model(path))

    def test_answered_call_with_spaced_json(self):
        path = self.record(tool_use("toolu_A", "Bash"), result("toolu_A", spaced=True))
        self.assertEqual("", transcript.pending_call(path))
        self.assertTrue(transcript.has_result(path, "toolu_A"))

    def test_mixed_lines_and_numeric_ids(self):
        mixed = json.dumps({"type": "assistant", "message": {"model": "<synthetic>", "content": [
            {"type": "tool_use", "id": 7}, {"type": "tool_use", "id": "toolu_B", "name": "AskUserQuestion"}, "x",
            {"type": "tool_result", "tool_use_id": 7}]}})
        path = self.record("not json", '{"message":"str"}', '{"message":{"content":"str"}}', mixed, "null")
        self.assertEqual("toolu_B\tAskUserQuestion", transcript.pending_call(path))
        self.assertEqual("", transcript.last_model(path))

    def test_a_line_jq_cannot_index_fails_the_record(self):
        path = self.record("[1,2]", tool_use("toolu_A", "Bash"), result("toolu_A"))
        self.assertIsNone(transcript.pending_call(path))
        # grep keeps only the lines naming the call, so the bad line does not reach jq here.
        self.assertTrue(transcript.has_result(path, "toolu_A"))
        self.assertEqual("claude-opus-5-5", transcript.last_model(path))

    def test_numeric_id_and_false_name(self):
        path = self.record(tool_use(12, False, "claude-fable-5-2"),
                           json.dumps({"type": "assistant", "message": {"model": "<synthetic>", "content": []}}))
        self.assertEqual("12\t", transcript.pending_call(path))
        self.assertEqual("claude-fable-5-2", transcript.last_model(path))

    def test_only_the_last_400_lines(self):
        path = self.record(tool_use("toolu_OLD", "Bash", "claude-old"),
                           *['{"type":"user","message":{"content":"pad"}}'] * 400)
        self.assertEqual("", transcript.pending_call(path))
        self.assertEqual("", transcript.last_model(path))

    def test_last_line_without_newline(self):
        path = self.record(tool_use("toolu_C", "Edit", "claude-sonnet-4-5"), newline=False)
        self.assertEqual("toolu_C\tEdit", transcript.pending_call(path))
        self.assertEqual("claude-sonnet-4-5", transcript.last_model(path))

    def test_unreadable_record(self):
        self.assertIsNone(transcript.pending_call(str(self.folder / "missing.jsonl")))
        self.assertIsNone(transcript.pending_call(""))
        self.assertEqual("", transcript.last_model(str(self.folder / "missing.jsonl")))
        if os.geteuid() != 0:
            path = self.record(tool_use("toolu_A", "Bash"))
            os.chmod(path, 0)
            self.assertIsNone(transcript.pending_call(path))


if __name__ == "__main__":
    unittest.main()
