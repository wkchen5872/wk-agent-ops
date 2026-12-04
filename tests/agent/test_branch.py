"""Branch resolution and worktree paths (branch.py)."""
import unittest

from agent_runtime import AgentError
from agent_runtime.branch import resolve, short_name, worktree_path

BRANCHES = ["main", "fix/fix123", "feature/feature12345", "feature/x1", "fix/x1", "session/s1"]


class ResolveTest(unittest.TestCase):
    def test_exact_name(self):
        self.assertEqual(resolve("fix/fix123", BRANCHES), ("fix/fix123", False))
        self.assertEqual(resolve("main", BRANCHES), ("main", False))

    def test_prefix_added(self):
        self.assertEqual(resolve("feature12345", BRANCHES), ("feature/feature12345", False))
        self.assertEqual(resolve("fix123", BRANCHES), ("fix/fix123", False))
        self.assertEqual(resolve("s1", BRANCHES), ("session/s1", False))

    def test_several_matches(self):
        with self.assertRaises(AgentError) as e:
            resolve("x1", BRANCHES)
        self.assertIn("feature/x1", str(e.exception))
        self.assertIn("fix/x1", str(e.exception))

    def test_full_name_is_created(self):
        self.assertEqual(resolve("fix/new1", BRANCHES), ("fix/new1", True))

    def test_bare_name_stops(self):
        with self.assertRaises(AgentError) as e:
            resolve("new1", BRANCHES)
        self.assertIn("new1", str(e.exception))


class PathTest(unittest.TestCase):
    def test_short_name(self):
        self.assertEqual(short_name("fix/fix123"), "fix123")
        self.assertEqual(short_name("feature/a/b"), "a-b")
        self.assertEqual(short_name("wip/x"), "wip-x")
        self.assertEqual(short_name("feature/fix/x"), "fix-x")

    def test_default(self):
        self.assertEqual(worktree_path("/src/wk-agent-ops", None, "fix/fix123"), "/src/wk-agent-ops-fix123")
        self.assertEqual(worktree_path("/src/wk-agent-ops", None, "feature/feature12345"),
                         "/src/wk-agent-ops-feature12345")

    def test_named_directory(self):
        self.assertEqual(worktree_path("/src/wk-agent-ops", "scratch", "fix/fix123"), "/src/scratch")
        self.assertEqual(worktree_path("/src/wk-agent-ops", "scratch", ""), "/src/scratch")

    def test_path(self):
        self.assertEqual(worktree_path("/src/wk-agent-ops", "/tmp/wt", "fix/fix123"), "/tmp/wt")

    def test_no_value_and_no_branch(self):
        with self.assertRaises(AgentError):
            worktree_path("/src/wk-agent-ops", None, "")


if __name__ == "__main__":
    unittest.main()
