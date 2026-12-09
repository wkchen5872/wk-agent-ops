"""route.decide (generalize-handoff-stages D4): the next step for a record, from the record, loop.yaml and the
repository facts collected before. Cases follow the scenarios of agent-handoff-routing, with auto-deployment
(deployment -> log -> end, log a gate back to deployment) and a four-stage workflow."""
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
AUTO = ("change: add-export\nworkflow: auto-deployment\nstart: deployment\n"
        "stage_deployment:\n  next: log\n  max_round: 3\nstage_log:\n  next: end\n  failure: deployment\n"
        "session_deployment:\n  worktree: /w/app\n")
# build -> deployment -> log -> report -> end; log sends work back to deployment, report has a limit of its own.
FOUR = ("change: add-export\nstart: build\nstage_build:\n  next: deployment\n"
        "stage_deployment:\n  next: log\n  max_round: 2\nstage_log:\n  next: report\n  failure: deployment\n"
        "stage_report:\n  next: end\n  max_round: 1\n")
REVIEW = ("change: add-export\nstart: implement\nstage_implement:\n  next: review\n  max_round: 3\n"
          "stage_review:\n  next: end\n  failure: implement\n")
DESIGN = REVIEW.replace("start: implement", "phase: design\nstart: implement") + "session_implement:\n  worktree: /w/author\n"
# A loop.yaml written by an earlier runtime: no start (design D10).
OLD = "change: add-export\nmax_rounds: 3\nimplementer:\n  session: s\nfinish:\n  trigger: auto\n"


def rec(**fields):
    fields.setdefault("head", HEAD)
    fields.setdefault("round", "1")
    return Record.from_kv(KV("".join("%s: %s\n" % kv for kv in fields.items())))


def decide(record, loop=AUTO, head=HEAD, clean=True, mismatch=None, base="02-log.yaml", **counts):
    return route.decide(base, record, Loop.from_kv(KV(loop)), Facts(ROOT, head, clean, mismatch, counts))


def stop(action, detail, next, target=""):
    return Decision(Step.STOP, action, detail, next, target)


def to(stage):
    return Decision(Step.HAND_OVER, target=stage)


LIMIT = ("deployment 已寫 3 張交件單，達到 3 輪上限；02-log.yaml 未交給 deployment。",
         "決定是否繼續：執行 handoff-set add-export deployment --max-round <n> 提高上限，迴圈會接著交給 deployment；或結束迴圈。")
CASES = [
    ("done goes to the stage's next", decide(rec(role="deployment", status="done"), deployment=1), to("log")),
    ("failure goes to the stage's failure below its limit", decide(rec(role="log", status="failure"), deployment=2),
     to("deployment")),
    ("failure stops when the failure stage has written max_round records",
     decide(rec(role="log", status="failure"), deployment=3, log=3), stop("user:round-limit", *LIMIT, "deployment")),
    ("done at a stage whose next is end completes the loop",
     decide(rec(role="log", status="done", round="2")),
     Decision(Step.END, "end", "", "log 第 2 輪完成（commit 0123456），迴圈完成。要清理請執行：handoff-cleanup add-export --yes")),
    ("a blocked record of any stage stops for the user",
     decide(rec(role="log", status="blocked", note="no log")),
     stop("user:blocked", "02-log.yaml 為 blocked：no log", "處理後請 Agent 寫新的交件單。")),
    ("a blocked record in a dirty worktree is still a blocked record",
     decide(rec(role="deployment", status="blocked", note="ask"), clean=False).action, "user:blocked"),
    ("a record of a stage the loop does not have stops for the user",
     decide(rec(role="verify", status="done"), base="07-verify.yaml"),
     stop("user:unknown-record", "無法判讀交件單 07-verify.yaml（這個迴圈的階段：deployment, log）。",
          "請 Agent 依 agent-handoff Skill 寫新的交件單。")),
    ("failure from a stage without failure is unreadable",
     decide(rec(role="deployment", status="failure")).action, "user:unknown-record"),
    ("an unreadable status asks for a new record",
     decide(rec(role="log", status="done", verdict="maybe")).action, "user:unknown-record"),
    ("a record whose head is not the worktree's HEAD stops the loop",
     decide(rec(role="deployment", status="done"), head="feed"),
     stop("user:unclean-head", "02-log.yaml：worktree 的 HEAD feed 與交件單的 head %s 不同，未交接。" % HEAD,
          "把 worktree 移回交件單的 commit，或請 Agent 寫新的交件單。")),
    ("uncommitted changes stop the loop",
     decide(rec(role="deployment", status="done"), clean=False),
     stop("user:unclean-worktree", "02-log.yaml：%s 有未提交的變更，未交接。" % ROOT, "提交或清掉變更後，請 Agent 寫新的交件單。")),
    ("a Pi record that does not match its template stops the loop",
     decide(rec(role="deployment", status="done"), mismatch="model 範本為 a、實際為 b"),
     stop("user:pi-mismatch", "02-log.yaml：Pi 角色與 deployment 範本不符（model 範本為 a、實際為 b），未交接。",
          "修正角色設定或 Session 的模型後，請 Agent 寫新的交件單。")),
    ("a max_round that is not an integer stops the hand-over",
     decide(rec(role="log", status="failure"), loop=AUTO.replace("max_round: 3", "max_round: 1+1")),
     stop("user:invalid-max-rounds", "loop.yaml 的 stage_deployment.max_round「1+1」不是整數，無法判斷 deployment 是否已達上限；未交接。",
          "把 stage_deployment.max_round 改成整數後，請 Agent 寫新的交件單，或結束迴圈。", "deployment")),
    ("a loop.yaml without start stops for the user and names the cleanup",
     decide(rec(role="review", status="done"), loop=OLD, base="04-review.yaml"),
     stop("user:old-loop", "04-review.yaml：這個迴圈由舊版 runtime 啟動（loop.yaml 沒有 start），新版無法繼續，未交接。",
          "執行 handoff-cleanup add-export --abandon 清理後，以 handoff-start 重新啟動迴圈。")),
    ("a loop.yaml without start stops before any other check",
     decide(rec(role="implement", status="done"), loop=OLD, head="feed", clean=False).action, "user:old-loop"),
    # Four stages: every stage is reached by its own keys.
    ("the start stage hands to its next", decide(rec(role="build", status="done"), loop=FOUR), to("deployment")),
    ("a stage without max_round has no limit", decide(rec(role="build", status="done"), loop=FOUR.replace(
        "  max_round: 2\n", ""), deployment=8), to("deployment")),
    ("the limit applies on next as on failure",
     decide(rec(role="build", status="done"), loop=FOUR, deployment=2).target, "deployment"),
    ("a gate's done goes to its next", decide(rec(role="log", status="done"), loop=FOUR, report=0), to("report")),
    ("a later stage at its limit stops the next", decide(rec(role="log", status="done"), loop=FOUR, report=1).action,
     "user:round-limit"),
    ("the gate sends work back within the limit", decide(rec(role="log", status="failure"), loop=FOUR, deployment=1),
     to("deployment")),
    ("the last stage completes", decide(rec(role="report", status="done"), loop=FOUR).step, Step.END),
    # The example workflows stop where they did.
    ("the second review failure goes back to implement", decide(rec(role="review", status="failure"), loop=REVIEW,
                                                                implement=2), to("implement")),
    ("the third review failure stops at implement's limit",
     decide(rec(role="review", status="failure"), loop=REVIEW, implement=3).action, "user:round-limit"),
    ("an earlier changes-required review goes back to implement",
     decide(rec(role="review", status="done", verdict="changes-required"), loop=REVIEW, implement=1), to("implement")),
    ("a review stage at its own limit stops the next implement record",
     decide(rec(role="implement", status="done"), loop=REVIEW.replace("  failure: implement\n",
                                                                      "  failure: implement\n  max_round: 5\n"), review=5).target,
     "review"),
    ("a design loop's end stops for the user with the cleanup and --worktree here commands",
     decide(rec(role="review", status="done", round="2"), loop=DESIGN),
     stop("user:design-pass", "第 2 輪設計審查通過（commit 0123456）。實作需要你的指示。",
          "handoff-cleanup add-export --yes，再在 /w/author 執行 handoff-start add-export --worktree here")),
    ("a design loop's review at its limit stops the author's next record",
     decide(rec(role="implement", status="done"), loop=DESIGN.replace("  failure: implement\n",
                                                                      "  failure: implement\n  max_round: 1\n"), review=1).action,
     "user:round-limit"),
]


class DecideTest(unittest.TestCase):
    def test_decide(self):
        for name, got, want in CASES:
            with self.subTest(name):
                self.assertEqual(got, want)


class CompleteTest(unittest.TestCase):
    def test_complete(self):
        """a loop is complete when its newest record is done and its stage's next is end"""
        def complete(loop, **fields):
            return route.complete(rec(**fields), Loop.from_kv(KV(loop)))
        self.assertTrue(complete(AUTO, role="log", status="done"))
        self.assertFalse(complete(AUTO, role="deployment", status="done"))
        self.assertFalse(complete(AUTO, role="log", status="failure"))
        self.assertFalse(complete(AUTO, role="log", status="blocked"))
        self.assertTrue(complete(REVIEW, role="review", status="done", verdict="pass"))
        self.assertFalse(complete(REVIEW, role="review", status="done", verdict="maybe"))
        self.assertFalse(complete(REVIEW, role="review", status="blocked", verdict="pass"))
        self.assertFalse(complete(OLD, role="review", status="done"))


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

    def test_number_too_long_for_int(self):
        """a hand-edited max_round longer than any round limit stops for the user, the same on every Python version
        (codex-add-handoff-workflows-r01/F-02, r03/F-06)"""
        huge = "1" + "0" * 30  # past what a round limit can be, on every Python version
        self.assertIsNone(route._number(huge))
        got = decide(rec(role="log", status="failure"), loop=AUTO.replace("max_round: 3", "max_round: " + huge))
        self.assertEqual(got.action, "user:invalid-max-rounds")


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
