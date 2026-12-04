"""Command line, then settings file, then built-in defaults (settings.py, design D5)."""
import json
import tempfile
import unittest
from pathlib import Path

from agent_runtime import AgentError
from agent_runtime.settings import Settings, choose


class ChooseTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = Path(self.dir.name) / "agent-start.json"

    def file(self, data):
        self.path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")

    def test_built_in_defaults(self):
        self.assertEqual(choose("claude", None, None, str(self.path)), Settings("opus", "medium"))
        self.assertEqual(choose("codex", None, None, str(self.path)), Settings("gpt-6.2-sol", "medium"))

    def test_agy_default_follows_effort(self):
        self.assertEqual(choose("agy", None, "high", str(self.path)), Settings("gemini-4-hydrogen-high", "high"))

    def test_agy_given_model_is_kept(self):
        self.file({"agents": {"agy": {"model": "gemini-4-hydrogen-low"}}})
        self.assertEqual(choose("agy", None, "high", str(self.path)), Settings("gemini-4-hydrogen-low", "high"))

    def test_file_overrides_default(self):
        self.file({"effort": "high", "agents": {"codex": {"model": "gpt-6.1-terra"}}})
        self.assertEqual(choose("codex", None, None, str(self.path)), Settings("gpt-6.1-terra", "high"))

    def test_command_line_overrides_file(self):
        self.file({"effort": "high", "agents": {"claude": {"model": "sonnet"}}})
        self.assertEqual(choose("claude", "haiku", "low", str(self.path)), Settings("haiku", "low"))

    def test_pi(self):
        self.file({"agents": {"pi": {"provider": "openai-codex", "model": "gpt-6.2-sol"}}})
        self.assertEqual(choose("pi", None, None, str(self.path)), Settings("gpt-6.2-sol", "medium", "openai-codex"))
        self.assertEqual(choose("pi", "anthropic/opus", "high", str(self.path)), Settings("opus", "high", "anthropic"))

    def test_pi_without_provider(self):
        for model in (None, "gpt-6.2-sol"):
            with self.subTest(model=model), self.assertRaises(AgentError) as e:
                choose("pi", model, None, str(self.path))
            self.assertIn("provider", str(e.exception))

    def test_broken_json(self):
        self.file("{not json")
        with self.assertRaises(AgentError) as e:
            choose("claude", None, None, str(self.path))
        self.assertIn(str(self.path), str(e.exception))

    def test_wrong_shape(self):
        self.file({"agents": {"claude": "opus"}})
        with self.assertRaises(AgentError) as e:
            choose("claude", None, None, str(self.path))
        self.assertIn(str(self.path), str(e.exception))

    def test_unknown_agent(self):
        with self.assertRaises(AgentError) as e:
            choose("gemini", None, None, str(self.path))
        for name in ("claude", "codex", "pi", "agy"):
            self.assertIn(name, str(e.exception))


if __name__ == "__main__":
    unittest.main()
