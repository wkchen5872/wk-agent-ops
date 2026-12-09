"""worktree: the worktree a stage works in (design D6), the records each stage wrote, and which worktree has a branch."""
import unittest
from pathlib import Path

import handoffcases as handoffcases
from handoff_runtime import kvfile, worktree
from handoff_runtime.model import Loop

START = "/r/p-add-export"


def loop(log_mode="shared"):
    return Loop.from_kv(kvfile.KV("change: add-export\nstart: deployment\nstage_deployment:\n  next: log\n"
                                  "stage_log:\n  next: end\nsession_deployment:\n  worktree: %s\n"
                                  "template_log:\n  worktree: %s\n" % (START, log_mode)))


class StageWorktreeTest(unittest.TestCase):
    def test_stage_worktree(self):
        for name, args, want in (
            ("a shared stage works in the start worktree", (loop(), "log"), START),
            ("a stage with worktree new works in <start worktree>-<stage>", (loop("new"), "log"), START + "-log"),
            ("the mode given wins over the recorded one", (loop(), "log", "new"), START + "-log"),
            ("the start stage keeps the start worktree", (loop(), "deployment", "new"), START),
        ):
            with self.subTest(name):
                self.assertEqual(worktree.stage_worktree(*args), want)


class CountsAndHolderTest(unittest.TestCase):
    def setUp(self):
        self.box = handoffcases.Sandbox()
        self.addCleanup(self.box.close)

    def test_stage_counts(self):
        """each stage's records are counted across the loop's worktrees, each real directory once"""
        a, b = self.box.tmp / "a", self.box.tmp / "a-log"
        for wt in (a, b):
            (wt / ".agent-handoff/add-export").mkdir(parents=True)
        text = ("change: add-export\nstart: deployment\nstage_deployment:\n  next: log\nstage_log:\n  next: end\n"
                "session_deployment:\n  worktree: %s\nsession_log:\n  worktree: %s\n" % (a, b))
        for wt in (a, b):
            (wt / ".agent-handoff/add-export/loop.yaml").write_text(text, encoding="utf-8")
        for wt, name in ((a, "01-deployment.yaml"), (b, "02-log.yaml"), (a, "03-deployment.yaml"), (a, "04-smoke-test.yaml"),
                         (a, "notes.yaml")):
            (wt / ".agent-handoff/add-export" / name).write_text("x\n", encoding="utf-8")
        self.assertEqual(worktree.stage_counts(str(a / ".agent-handoff/add-export")),
                         {"deployment": 2, "log": 1, "smoke-test": 1})

    def test_branch_holder(self):
        """the worktree that has a branch is the one git reports; none when no worktree has it"""
        repo = self.box.tmp / "repo"
        self.box.new_repo(repo)
        self.box.git(repo, "branch", "feature/x")
        other = self.box.tmp / "repo-x"
        self.box.git(repo, "worktree", "add", "-q", str(other), "feature/x")
        self.assertEqual(Path(worktree.branch_holder(str(repo), "feature/x")).resolve(), other.resolve())
        self.box.git(other, "checkout", "-q", "--detach")
        self.assertIsNone(worktree.branch_holder(str(repo), "feature/x"))


if __name__ == "__main__":
    unittest.main()
