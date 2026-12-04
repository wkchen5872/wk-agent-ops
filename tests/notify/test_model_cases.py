"""The model on the message's tool line (line 3), moved from the former Bash suite."""

from __future__ import annotations

import unittest

from shellcases import ShellCase, add_case, codex_model, jq_c, line, pi_payload


def claude_stop(transcript) -> str:
    return jq_c({"hook_event_name": "Stop", "session_id": "s", "cwd": "/tmp/p", "transcript_path": str(transcript)})


class ModelLabelTests(ShellCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.records = cls.tmp / "model-records"
        cls.records.mkdir()

    def tool_line(self, event, tool, payload):
        return line(self.hook(event, tool, stdin=payload, clean=True), 3)

    def claude_record(self, name, *models):
        """A session record whose assistant entries use these models in order."""
        path = self.records / name
        path.write_text("".join(
            jq_c({"type": "assistant", "message": {"role": "assistant", "model": model,
                                                   "content": [{"type": "text", "text": "hi"}]}}) + "\n"
            + jq_c({"type": "user", "message": {"role": "user", "content": "next"}}) + "\n" for model in models))
        return path

    def test_model_01(self):
        """MODEL-01: Codex payload model is shown as is"""
        self.assertEqual("🤖 Codex (gpt-6.1-terra)", self.tool_line("codex-stop", "Codex", codex_model("gpt-6.1-terra")))

    def test_model_02(self):
        """MODEL-02: Pi on a GPT model"""
        self.assertEqual("🤖 Pi (gpt-6.1-sol)",
                         self.tool_line("pi-stop", "Pi", pi_payload("Stop", "completed", "gpt-6.1-sol")))

    def test_model_03(self):
        """MODEL-02: Pi on a Claude model"""
        self.assertEqual("🤖 Pi (Opus 5.5)",
                         self.tool_line("pi-stop", "Pi", pi_payload("Stop", "completed", "claude-opus-5-5")))

    def test_model_04(self):
        """MODEL-02: Pi question carries the model too"""
        self.assertEqual("🤖 Pi (gpt-6.1-sol)",
                         self.tool_line("pi-question", "Pi", pi_payload("UserInputWaiting", "", "gpt-6.1-sol")))

    def test_model_05(self):
        """MODEL-03: Claude Code model comes from the session record"""
        record = self.claude_record("plain.jsonl", "claude-sonnet-4-5", "claude-opus-5-5")
        self.assertEqual("🤖 Claude Code (Opus 5.5)", self.tool_line("stop", "Claude Code", claude_stop(record)))

    def test_model_06(self):
        """MODEL-04: a synthetic newest entry is skipped"""
        record = self.claude_record("synthetic.jsonl", "claude-fable-5-2", "<synthetic>")
        self.assertEqual("🤖 Claude Code (Fable 5.2)", self.tool_line("stop", "Claude Code", claude_stop(record)))

    def test_model_07(self):
        """MODEL-05: payload model wins over the session record"""
        record = self.claude_record("plain.jsonl", "claude-sonnet-4-5", "claude-opus-5-5")
        payload = jq_c({"hook_event_name": "Stop", "cwd": "/tmp/p", "transcript_path": str(record),
                        "model": "claude-sonnet-4-5"})
        self.assertEqual("🤖 Claude Code (Sonnet 4.5)", self.tool_line("stop", "Claude Code", payload))

    def test_model_08(self):
        """MODEL-06: only Claude Code reads the session record"""
        record = self.claude_record("plain.jsonl", "claude-sonnet-4-5", "claude-opus-5-5")
        self.assertEqual("🤖 Codex", self.tool_line("codex-stop", "Codex", claude_stop(record)))

    def test_model_09(self):
        """MODEL-07: no model shows the tool name alone"""
        self.assertEqual("🤖 Claude Code",
                         self.tool_line("stop", "Claude Code", '{"hook_event_name":"Stop","cwd":"/tmp/p"}'))

    def test_model_10(self):
        """MODEL-07: an unreadable session record shows the tool name alone"""
        self.assertEqual("🤖 Claude Code",
                         self.tool_line("stop", "Claude Code", claude_stop(self.records / "missing.jsonl")))

    def test_model_11(self):
        """MODEL-07: a non-string model is ignored"""
        self.assertEqual("🤖 Codex", self.tool_line(
            "codex-stop", "Codex", '{"hook_event_name":"Stop","cwd":"/tmp/p","model":{"id":"x"}}'))

    def test_model_12(self):
        """MODEL-08: context-size suffix is removed"""
        self.assertEqual("🤖 Claude Code (Opus 5.5)",
                         self.tool_line("stop", "Claude Code", codex_model("claude-opus-5-5[1m]")))

    def test_model_13(self):
        """MODEL-08: backticks and spaces are dropped"""
        self.assertEqual("🤖 Codex (gpt-6x)", self.tool_line("codex-stop", "Codex", codex_model("gpt-6 `x`")))

    def test_model_14(self):
        """MODEL-08: a model made only of unsafe characters counts as none"""
        self.assertEqual("🤖 Codex", self.tool_line("codex-stop", "Codex", codex_model("` `")))

    def test_model_22(self):
        """MODEL-10: a long model is cut to 64 characters"""
        self.assertEqual(f"🤖 Codex ({'a' * 64})", self.tool_line("codex-stop", "Codex", codex_model("a" * 80)))


for number, (model, shown) in enumerate((
        ("claude-sonnet-4-5-20250929", "Sonnet 4.5"), ("claude-opus-4-20250514", "Opus 4"),
        ("claude-3-5-sonnet-20241022", "Sonnet 3.5"), ("opus", "Opus"), ("claude-haiku-4-5", "Haiku 4.5"),
        ("gemini-3.1-pro", "gemini-3.1-pro"), ("us.anthropic.claude-opus-5-5", "us.anthropic.claude-opus-5-5")), 15):
    @add_case(ModelLabelTests, f"test_model_{number:02d}", f"MODEL-09: {model} is shown as {shown}")
    def _(self, model=model, shown=shown):
        self.assertEqual(f"🤖 Codex ({shown})", self.tool_line("codex-stop", "Codex", codex_model(model)))


if __name__ == "__main__":
    unittest.main()
