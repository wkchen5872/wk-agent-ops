"""Each agent's command line (agents.AGENTS)."""
import json
import os
import unittest

from agent_runtime.agents import AGENTS, Launch


class ArgvTest(unittest.TestCase):
    def test_claude(self):
        self.assertEqual(AGENTS["claude"].argv(Launch("opus", "high", name="claude - x")),
                         ["claude", "--model", "opus", "--effort", "high", "--name", "claude - x"])

    def test_codex(self):
        self.assertEqual(AGENTS["codex"].argv(Launch("gpt-6.2-sol", "medium")),
                         ["codex", "-m", "gpt-6.2-sol", "-c", "model_reasoning_effort=medium"])
        self.assertEqual(AGENTS["codex"].argv(Launch("gpt-6.2-sol", "medium", profile="work")),
                         ["codex", "-m", "gpt-6.2-sol", "-c", "model_reasoning_effort=medium", "-p", "work"])

    def test_pi(self):
        self.assertEqual(AGENTS["pi"].argv(Launch("gpt-6.2-sol", "high", provider="openai-codex")),
                         ["pi", "--provider", "openai-codex", "--model", "gpt-6.2-sol", "--thinking", "high"])

    def test_agy(self):
        settings = json.dumps({"trustedWorkspaces": [os.path.realpath("/tmp")]}, separators=(",", ":"))
        base = ["agy", "--model", "gemini-4-hydrogen-high", "--effort", "high", "--settings", settings]
        self.assertEqual(AGENTS["agy"].argv(Launch("gemini-4-hydrogen-high", "high", worktree="/tmp")), base)
        self.assertEqual(AGENTS["agy"].argv(Launch("gemini-4-hydrogen-high", "high", worktree="/tmp",
                                                   task_follows=True)), base + ["-i"])

    def test_prompt_comes_last(self):
        launch = dict(model="m", effort="e", name="n", worktree="/tmp", provider="p", prompt="run the tests")
        for agent in ("claude", "codex", "pi"):
            with self.subTest(agent=agent):
                self.assertEqual(AGENTS[agent].argv(Launch(**launch))[-1], "run the tests")
        self.assertEqual(AGENTS["agy"].argv(Launch(**launch))[-2:], ["-i", "run the tests"])

    def test_default_models(self):
        self.assertEqual([AGENTS[a].default_model("high") for a in ("claude", "codex", "pi", "agy")],
                         ["opus", "gpt-6.2-sol", "", "gemini-4-hydrogen-high"])


if __name__ == "__main__":
    unittest.main()
