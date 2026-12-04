"""route.decide (design D9): the next step for a record, from the record, loop.yaml and the repository facts collected
before. Cases follow the scenarios of agent-handoff-routing; the strings are the bash handoff-route's."""
import importlib
import sys
import unittest

import handoffcases as handoffcases
from handoff_runtime import route
from handoff_runtime.kvfile import KV
from handoff_runtime.model import Loop, Record
from handoff_runtime.route import Decision, Facts, Step

HEAD = "0123456789abcdef0123456789abcdef01234567"
ROOT = "/w/repo"
LOOP = "change: add-export\nmax_rounds: 3\nfinish:\n  trigger: ask\n"
DESIGN = "change: add-export\nphase: design\nmax_rounds: 3\nimplementer:\n  worktree: /w/author\n"


def rec(**fields):
    fields.setdefault("head", HEAD)
    fields.setdefault("round", "1")
    return Record.from_kv(KV("".join("%s: %s\n" % kv for kv in fields.items())))


def decide(record, loop=LOOP, head=HEAD, clean=True, mismatch=None, base="02-review.yaml"):
    return route.decide(base, record, Loop.from_kv(KV(loop)), Facts(ROOT, head, clean, mismatch))


def stop(action, detail, next):
    return Decision(Step.STOP, action, detail, next)


CHANGES = dict(role="review", status="done", verdict="changes-required", round="2")
CASES = [
    ("a record whose head is not the worktree's HEAD stops the loop",
     decide(rec(role="implement", status="done"), head="feed"),
     stop("user:unclean-head", "02-review.yaml：worktree 的 HEAD feed 與交件單的 head %s 不同，未交接。" % HEAD,
          "把 worktree 移回交件單的 commit，或請 Agent 寫新的交件單。")),
    ("uncommitted changes stop the loop",
     decide(rec(role="implement", status="done"), clean=False),
     stop("user:unclean-worktree", "02-review.yaml：%s 有未提交的變更，未交接。" % ROOT, "提交或清掉變更後，請 Agent 寫新的交件單。")),
    ("a blocked finish in an unclean worktree still reaches the user with both next steps",
     decide(rec(role="finish", status="blocked", note="step 5: doc-updater stopped"), clean=False),
     stop("user:finish-blocked", "收尾停下（02-review.yaml）：step 5: doc-updater stopped",
          "尚未封存：排除原因並讓工作區乾淨後執行 handoff-finish add-export。已封存：手動補完剩餘步驟，確認各工作區乾淨後執行 "
          "handoff-cleanup add-export --abandon。")),
    ("a done finish in an unclean worktree stops for the worktree",
     decide(rec(role="finish", status="done"), clean=False).action, "user:unclean-worktree"),
    ("a Pi record that does not match its template stops the loop",
     decide(rec(role="implement", status="done"), mismatch="model 範本為 a、實際為 b"),
     stop("user:pi-mismatch", "02-review.yaml：Pi 角色與 implement 範本不符（model 範本為 a、實際為 b），未交接。",
          "修正角色設定或 Session 的模型後，請 Agent 寫新的交件單。")),
    ("a done finish completes the loop",
     decide(rec(role="finish", status="done")), Decision(Step.FINISH_DONE, "user:finish-done", "", "收尾結束（status done），迴圈完成。")),
    ("a blocked review only informs the user",
     decide(rec(role="review", status="blocked", verdict="changes-required", note="reply timed out")),
     stop("user:blocked", "02-review.yaml 為 blocked：reply timed out", "處理後請 Agent 寫新的交件單。")),
    ("a done review with verdict blocked keeps its technical verdict from routing",
     decide(rec(role="review", status="done", verdict="blocked")),
     stop("user:blocked", "02-review.yaml 為 blocked：", "處理後請 Agent 寫新的交件單。")),
    ("a blocked implementation only informs the user",
     decide(rec(role="implement", status="blocked")).action, "user:blocked"),
    ("implementation is handed to the reviewer", decide(rec(role="implement", status="done")), Decision(Step.TO_REVIEWER)),
    ("changes-required below the round limit goes back to the implementer", decide(rec(**CHANGES)), Decision(Step.TO_IMPLEMENTER)),
    ("changes-required at the round limit stops automatic repair",
     decide(rec(**dict(CHANGES, round="3"))),
     stop("user:round-limit", "已達 3 輪上限，第 3 輪審查仍為 changes-required；不再自動退回。",
          "決定是否繼續：提高 max_rounds 後請實作者修正，或結束迴圈。")),
    ("a max_rounds that is not an integer stops automatic repair (codex-handoff-python-impl-r02/F-02)",
     decide(rec(**CHANGES), loop=LOOP.replace("max_rounds: 3", "max_rounds: 1+1")),
     stop("user:invalid-max-rounds", "loop.yaml 的 max_rounds「1+1」不是整數，無法判斷第 2 輪是否已達上限；不再自動退回。",
          "把 max_rounds 改成整數後，請實作者修正，或結束迴圈。")),
    ("a round that is not an integer stops automatic repair",
     decide(rec(**dict(CHANGES, round="x"))),
     stop("user:invalid-round", "02-review.yaml 的 round「x」不是整數，無法判斷是否已達 3 輪上限；不再自動退回。",
          "請 Agent 寫新的交件單。")),
    ("a loop.yaml without max_rounds has a limit of 3",
     decide(rec(**dict(CHANGES, round="3")), loop="change: add-export\n").action, "user:round-limit"),
    ("pass with trigger ask only notifies the user",
     decide(rec(role="review", status="done", verdict="pass", round="2")),
     stop("user:pass-ask", "第 2 輪審查通過（commit 0123456）。", "請執行：handoff-finish add-export")),
    ("pass without a finish trigger asks the user", decide(rec(role="review", status="done", verdict="pass"),
                                                           loop="change: add-export\n").action, "user:pass-ask"),
    ("pass with trigger auto opens the finish session",
     decide(rec(role="review", status="done", verdict="pass"), loop=LOOP.replace("trigger: ask", "trigger: auto")),
     Decision(Step.OPEN_FINISH)),
    ("an unreadable record asks for a new one",
     decide(rec(role="review", status="done", verdict="maybe")),
     stop("user:unknown-record", "無法判讀交件單 02-review.yaml。", "請 Agent 依 agent-handoff Skill 寫新的交件單。")),
    ("a record without a role is unreadable", decide(rec(status="done")).action, "user:unknown-record"),
    ("a design pass stops for the user with the cleanup and --worktree here commands",
     decide(rec(role="review", status="done", verdict="pass", round="2"), loop=DESIGN),
     stop("user:design-pass", "第 2 輪設計審查通過（commit 0123456）。實作需要你的指示。",
          "handoff-cleanup add-export --yes，再在 /w/author 執行 handoff-start add-export --worktree here")),
    ("a design pass ignores the finish trigger",
     decide(rec(role="review", status="done", verdict="pass"), loop=DESIGN + "finish:\n  trigger: auto\n").action,
     "user:design-pass"),
]
# Every other branch decides the same in a design loop as in an implementation loop.
SAME = [rec(role="implement", status="done"), rec(role="implement", status="blocked", note="ask"), rec(**CHANGES),
        rec(**dict(CHANGES, round="3")), rec(role="review", status="blocked", verdict="pass"),
        rec(role="review", status="done", verdict="maybe")]


class DecideTest(unittest.TestCase):
    def test_decide(self):
        for name, got, want in CASES:
            with self.subTest(name):
                self.assertEqual(got, want)

    def test_design_shares_other_branches(self):
        """a design loop decides every branch but pass as an implementation loop does"""
        for r in SAME:
            for kw in ({}, {"head": "feed"}, {"clean": False}):
                self.assertEqual(decide(r, loop=DESIGN, **kw), decide(r, **kw), (r, kw))


# How the bash route read max_rounds and round through (( round >= max )), recorded from bash 3.2 and 5.x
# (codex-handoff-python-impl-r01/F-02): blank is 0, a leading 0 is octal, 0x is hex; None is an arithmetic error.
NUMBERS = {"": 0, " ": 0, "0": 0, "1": 1, "2": 2, "3": 3, "8": 8, "10": 10, " 2": 2, "2 ": 2, "\t2": 2, "  2  ": 2,
           "010": 8, "007": 7, "08": None, "0x10": 16, "0X0a": 10, "-1": -1, "+3": 3, " -2 ": -2, "2x": None,
           "+": None, "1.5": None}


class LimitTest(unittest.TestCase):
    def test_numbers_read_as_bash_did(self):
        """each round or max_rounds value reads as the bash route's arithmetic did"""
        for text, want in NUMBERS.items():
            self.assertEqual(route._number(text), want, repr(text))

    def test_limit(self):
        """the round limit is round >= max_rounds, and unknown when either is not an integer"""
        self.assertTrue(route._at_limit("3", "3"))
        self.assertTrue(route._at_limit("010", "8"))
        self.assertFalse(route._at_limit("2", "3"))
        self.assertIsNone(route._at_limit("2x", "3"))
        self.assertIsNone(route._at_limit("2", "08"))


class ImportTest(unittest.TestCase):
    def test_imports(self):
        """route imports no proc, git or host"""
        saved = {k: v for k, v in sys.modules.items() if k.startswith("handoff_runtime")}
        try:
            for k in saved:
                del sys.modules[k]
            importlib.import_module("handoff_runtime.route")
            loaded = {k for k in sys.modules if k.startswith("handoff_runtime")}
        finally:
            for k in [k for k in sys.modules if k.startswith("handoff_runtime")]:
                del sys.modules[k]
            sys.modules.update(saved)
        self.assertFalse(loaded & {"handoff_runtime.proc", "handoff_runtime.git", "handoff_runtime.hosts"}, sorted(loaded))


if __name__ == "__main__":
    unittest.main()
