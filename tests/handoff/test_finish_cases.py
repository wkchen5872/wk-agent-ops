"""handoff-finish, black box (generalize-handoff-stages D7): a shortcut that opens the closer role alone in the worktree
git reports the loop's branch checked out in, as handoff-start --role closer --prompt <change> would there; with the
fake agents and hosts of tests/agent on PATH, in a temporary repository."""
import importlib.util
import json
import unittest
from pathlib import Path

from handoffcases import ROOT, entry

# agent-start's sandbox, loaded by path: tests/agent on sys.path would shadow this directory's test modules.
_spec = importlib.util.spec_from_file_location("agentcases", ROOT / "tests" / "agent" / "agentcases.py")
agentcases = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(agentcases)

ROLES = """closer:
  host: herdr-app
  harness: codex
  model: gpt-6.2-sol
  effort: medium
  name: "codex - finish - {change}"
  instructions: "Finish with openspec-commit."
"""
LOOP = ("change: add-export\nworkflow: coding-review-flow\n{phase}start: implement\nstage_implement:\n  next: review\n"
        "  max_round: 3\nstage_review:\n  next: end\n  failure: implement\nsession_implement:\n  session: s1\n"
        "  worktree: {start}\nsession_review:\n  session: s2\n  worktree: {review}\n")


class FinishCases(unittest.TestCase):
    def setUp(self):
        self.box = agentcases.Sandbox()
        self.addCleanup(self.box.close)
        self.repo = self.box.repo(branches=("feature/add-export",))
        (self.repo / ".agent-handoff").mkdir()
        (self.repo / ".agent-handoff" / "roles.yaml").write_text(ROLES, encoding="utf-8")

    def loop(self, start, review="", phase=""):
        """loop.yaml in the start worktree and, when given, in the review stage's own worktree."""
        text = LOOP.format(start=start, review=review, phase=phase)
        for wt in filter(None, (start, review)):
            d = Path(wt) / ".agent-handoff" / "add-export"
            d.mkdir(parents=True, exist_ok=True)
            (d / "loop.yaml").write_text(text, encoding="utf-8")
        return Path(start) / ".agent-handoff" / "add-export" / "loop.yaml"

    def start_worktree(self):
        wt = self.box.tmp / "src" / "wk-agent-ops-add-export"
        self.box.git(self.repo, "worktree", "add", "-q", str(wt), "feature/add-export")
        return wt

    def finish(self, cwd=None):
        return self.box.run(["add-export"], cwd or self.repo, entry=entry("finish"))

    def opened(self):
        """The one herdr-app call: (agent argv, folder, task)."""
        (call,) = self.box.calls("herdr-app")
        a = call["argv"]
        return json.loads(a[a.index("--argv") + 1]), a[a.index("--folder") + 1], a[a.index("--task") + 1]

    def worktrees(self):
        return self.box.git(self.repo, "worktree", "list", "--porcelain").count("worktree ")

    def refused(self, result, *phrases):
        code, out = result
        self.assertNotEqual(code, 0, out)
        for p in phrases:
            self.assertIn(p, out)
        self.assertEqual(self.box.calls("herdr-app"), [])

    def test_branch_in_start_worktree(self):
        """the closer opens in the start worktree on the branch, its first message the instructions then the change,
        and loop.yaml is unchanged"""
        wt = self.start_worktree()
        loop = self.loop(wt)
        before, count = loop.read_text(), self.worktrees()
        code, out = self.finish()
        self.assertEqual(code, 0, out)
        argv, folder, task = self.opened()
        self.assertEqual((Path(folder).resolve(), task), (wt.resolve(), "Finish with openspec-commit. add-export"))
        self.assertEqual(argv[:3], ["codex", "-m", "gpt-6.2-sol"])
        self.assertEqual(self.box.git(folder, "branch", "--show-current"), "feature/add-export")
        self.assertEqual((loop.read_text(), self.worktrees()), (before, count))

    def test_branch_in_last_stage_worktree(self):
        """with the branch in the last stage's own worktree the closer opens there; the start worktree stays detached"""
        wt = self.start_worktree()
        review = Path(str(wt) + "-review")
        self.box.git(wt, "checkout", "-q", "--detach")
        self.box.git(self.repo, "worktree", "add", "-q", str(review), "feature/add-export")
        self.loop(wt, str(review))
        code, out = self.finish(wt)
        self.assertEqual(code, 0, out)
        _, folder, _ = self.opened()
        self.assertEqual(Path(folder).resolve(), review.resolve())
        self.assertEqual(self.box.git(wt, "branch", "--show-current"), "")

    def test_loop_started_here_elsewhere(self):
        """a loop started with --worktree here in a checkout of the user's choice: the closer opens in that checkout and
        no worktree is created"""
        here = self.box.tmp / "elsewhere" / "my-checkout"
        self.box.git(self.repo, "worktree", "add", "-q", str(here), "feature/add-export")
        self.loop(here)
        count = self.worktrees()
        code, out = self.finish()
        self.assertEqual(code, 0, out)
        _, folder, _ = self.opened()
        self.assertEqual((Path(folder).resolve(), self.worktrees()), (here.resolve(), count))

    def test_loop_state_not_checked(self):
        """a blocked newest record and a dirty start worktree do not stop the shortcut"""
        wt = self.start_worktree()
        loop = self.loop(wt)
        (loop.parent / "01-implement.yaml").write_text("change: add-export\nround: 1\nrole: implement\n"
                                                      "status: blocked\nnote: n\n", encoding="utf-8")
        (wt / "wip.txt").write_text("wip\n")
        code, out = self.finish()
        self.assertEqual(code, 0, out)
        self.assertEqual(len(self.box.calls("herdr-app")), 1)

    def test_no_worktree_has_the_branch(self):
        wt = self.start_worktree()
        self.loop(wt)
        self.box.git(wt, "checkout", "-q", "--detach")
        self.refused(self.finish(), "no worktree has feature/add-export checked out")

    def test_no_closer_role(self):
        wt = self.start_worktree()
        self.loop(wt)
        (self.repo / ".agent-handoff" / "roles.yaml").write_text(ROLES.replace("closer:", "other:"), encoding="utf-8")
        self.refused(self.finish(), "roles.yaml has no closer role")

    def test_no_loop(self):
        self.start_worktree()
        self.refused(self.finish(), "no loop for 'add-export'", "handoff-start --role closer --prompt add-export")

    def test_task_loop_refused(self):
        """a task loop has no OpenSpec change to finish"""
        self.loop(self.repo, phase="phase: task\n")
        self.refused(self.finish(), "task loop", "no OpenSpec change to finish")


if __name__ == "__main__":
    unittest.main()
