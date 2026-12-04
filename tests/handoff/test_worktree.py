"""worktree.placement: where a role opens (the rules of ho_harness_role_change_files and ho_finish_worktree)."""
import unittest

import handoffcases as handoffcases
from handoff_runtime import kvfile
from handoff_runtime.model import Loop, Role
from handoff_runtime.worktree import Placement, placement

IMPL = "/r/p-add-export"


def loop(finish_wt=""):
    return Loop.from_kv(kvfile.KV("change: add-export\nimplementer:\n  worktree: %s\nfinish:\n  worktree: %s\n" % (IMPL, finish_wt)))


def impl_head():
    return "c0ffee1"


def never():
    raise AssertionError("the implementer's HEAD is read only for a blocked finish that moves")


class PlacementTest(unittest.TestCase):
    def test_placement(self):
        for name, args, want in (
            ("a shared review opens in the implementer worktree as it is",
             (loop(), Role.REVIEW, "shared", "implement/done/", "abc", never), Placement(IMPL)),
            ("a new review opens in its own worktree at the implementer's record head",
             (loop(), Role.REVIEW, "new", "implement/done/", "abc", never), Placement(IMPL + "-review", "abc")),
            ("a new review before an implement/done record opens at a commit decided later",
             (loop(), Role.REVIEW, "new", "review/done/changes-required", "abc", never), Placement(IMPL + "-review", "")),
            ("a shared finish opens in the implementer worktree as it is",
             (loop(), Role.FINISH, "shared", "review/done/pass", "abc", never), Placement(IMPL)),
            ("a new finish opens in its own worktree at the passing review's head",
             (loop(), Role.FINISH, "new", "review/done/pass", "abc", never), Placement(IMPL + "-finish", "abc")),
            ("a new finish before a passing review opens at a commit decided later",
             (loop(), Role.FINISH, "new", "implement/done/", "abc", never), Placement(IMPL + "-finish", "")),
            ("a shared blocked finish stays in the worktree it ran in",
             (loop(IMPL), Role.FINISH, "shared", "finish/blocked/", "abc", never), Placement(IMPL)),
            ("a blocked finish with no recorded worktree stays in the implementer worktree",
             (loop(), Role.FINISH, "shared", "finish/blocked/", "abc", never), Placement(IMPL)),
            ("a new blocked finish that ran in the implementer worktree moves to its own at the implementer's HEAD",
             (loop(IMPL), Role.FINISH, "new", "finish/blocked/", "abc", impl_head), Placement(IMPL + "-finish", "c0ffee1")),
            ("a new blocked finish stays in the finish worktree it ran in",
             (loop(IMPL + "-finish"), Role.FINISH, "new", "finish/blocked/", "abc", never), Placement(IMPL + "-finish")),
            ("an implementer opens in its worktree as it is",
             (loop(), Role.IMPLEMENT, "new", "review/done/changes-required", "abc", never), Placement(IMPL)),
        ):
            with self.subTest(name):
                self.assertEqual(placement(*args), want)


if __name__ == "__main__":
    unittest.main()
