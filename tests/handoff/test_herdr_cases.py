from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import subprocess
import time
import unittest

from handoffcases import FAKES, grep, jq_c, read
from handoff_runtime import kvfile
from loopfixture import Fixture


CHANGE = "add-export"
LOOP = Path(".agent-handoff") / CHANGE
ROLES = Path(".agent-handoff/roles.yaml")
IMPLEMENT = ("--role", "implement", "--status", "done", "--head", "HEAD")
FINISH = ("--role", "finish", "--status", "done", "--head", "HEAD")


class HerdrCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.box = Fixture()
        cls.addClassCleanup(cls.box.close)

    def project(self, name, state, *lines):
        project = self.box.tmp / name
        self.box.herdr_project(project, *lines)
        self.box.fresh_state(state)
        return project

    def preflight(self, env=None):
        return self.box.pf(self.doctor, self.doctor / ROLES, "implement", "review", "finish", env=env)

    def start(self, project, *args):
        return self.box.start_in(project, CHANGE, *args, stderr=subprocess.STDOUT)

    def worktree(self, project):
        return Path(f"{project}-{CHANGE}")

    def loop_path(self, worktree):
        return worktree / LOOP / "loop.yaml"

    def loop(self, worktree):
        return kvfile.load(str(self.loop_path(worktree)))

    def advance(self, worktree, message):
        self.box.commit_in(worktree, message)
        self.box.hw(worktree, *IMPLEMENT)

    def review(self, worktree, status):
        self.box.hw(worktree, "--role", "review", "--status", status, "--head", "HEAD",
                    "--report", "r.md")

    def blocked_finish(self, worktree, note="push rejected"):
        self.box.hw(worktree, "--role", "finish", "--status", "blocked", "--head", "HEAD", "--note", note)

    def finish(self, worktree):
        return self.box.finish_in(worktree, CHANGE, stderr=subprocess.STDOUT)

    def replace(self, worktree, role):
        return self.box.role_in(worktree, CHANGE, role, "codex:gpt-6.2-sol:high", "--replace",
                                stderr=subprocess.STDOUT)

    def clean(self, project, *args):
        return self.box.hclean(project, CHANGE, *args, stderr=subprocess.STDOUT)

    def route(self, worktree, *, foreground=False, stdin=None, env=None):
        args = ("--foreground",) if foreground else ()
        options = {"HANDOFF_NOTIFY": FAKES / "notify.py", "HANDOFF_CREATE_WAIT": "2", **(env or {})}
        if foreground:
            return self.box.run_entry("route", worktree, args, env=options, stdin=stdin, stderr=subprocess.STDOUT)
        return self.box.route_in(worktree, env=options, stdin=stdin, stderr=subprocess.STDOUT)

    def launched(self, name, state):
        project = self.box.tmp / name
        worktree = Path(self.box.herdr_loop(project, state))
        return project, worktree

    def finish_ready(self, name, state):
        _, worktree = self.launched(name, state)
        self.review(worktree, "done")
        self.finish(worktree)
        self.box.commit_in(worktree, "archive")
        self.blocked_finish(worktree)
        return worktree

    def opened(self, name, state):
        project = self.project(name, state)
        self.start(project)
        worktree = self.worktree(project)
        self.advance(worktree, "impl")
        self.route(worktree)
        return worktree

    def log(self, worktree):
        return read(worktree / LOOP / "routing.log")

    def closed(self):
        return read(self.box.hs() / "closed").rstrip("\n")

    def prompt_count(self, pattern=None):
        prompts = self.box.herdr_prompts()
        return len(prompts.splitlines()) if pattern is None else len(grep(prompts, pattern))

    def unconfirmed(self, worktree, role):
        return worktree / LOOP / f"{role}-unconfirmed.txt"

    def notice(self, *, kind=None, detail=(), next_step=()):
        return self.box.jt(lambda item: (kind is None or item["kind"] == kind)
                           and all(re.search(pattern, item["detail"]) for pattern in detail)
                           and all(re.search(pattern, item["next"]) for pattern in next_step))

    def reviewed(self, name, state, *flags):
        _, worktree = self.launched(name, state)
        self.box.commit_in(worktree, "two")
        self.review(worktree, "failure")
        for flag in flags:
            (self.box.hs() / flag).touch()
        return worktree, self.prompt_count(), self.box.ncount()

    def retry_count(self):
        # The finish pane's messages with the finish record line, less the one that opened it.
        return len(grep("\n".join(grep(self.box.herdr_prompts(), "^w2:p3")), "--role finish", fixed=True)) - 1

    def test_herdr_01(self):
        """a herdr loop checks herdr and the server of herdr_session, and not Xirp"""
        type(self).doctor = self.project("herdr-doc", "h1", "herdr_session: work")
        result = self.preflight()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertTrue(grep(result.stdout, "^ok host .*herdr 0.9.5"), result.stdout)
        self.assertTrue(grep(result.stdout, "^ok host .*work"), result.stdout)
        self.assertNotIn("xirp", result.stdout)
        self.assertTrue(grep(self.box.herdr_calls(), "^work\tstatus server"), self.box.herdr_calls())

    def test_herdr_02(self):
        """inside a herdr pane the check uses the pane's session"""
        (self.box.hs() / "calls").write_text("", encoding="utf-8")
        self.preflight({"HERDR_ENV": "1", "HERDR_SESSION": "dev"})
        calls = self.box.herdr_calls()
        self.assertTrue(grep(calls, "^dev\tstatus server"), calls)
        self.assertFalse(grep(calls, "^work\t"), calls)

    def test_herdr_03(self):
        """a herdr server that is not running fails the host check"""
        (self.box.hs() / "server-down").touch()
        result = self.preflight()
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertTrue(grep(result.stdout, "^fail host .*not running"), result.stdout)

    def test_herdr_04(self):
        """handoff-start refuses when the herdr server is not running and opens nothing on any host"""
        result = self.start(self.doctor)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.box.created(), "0", result.stdout)
        self.assertFalse(self.worktree(self.doctor).exists(), result.stdout)
        self.assertTrue(grep(result.stdout, "handoff-start: fail host .*not running"), result.stdout)
        calls = self.box.herdr_calls()
        self.assertFalse(grep(calls, r"agent start\|workspace create\|worktree open"), calls)

    def test_herdr_05(self):
        """a missing herdr integration for a herdr role's tool is a warning"""
        (self.box.hs() / "server-down").unlink()
        (self.box.hs() / "no-integration-codex").touch()
        result = self.preflight()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertTrue(grep(result.stdout, "^warn harness review, finish: .*herdr.*codex.*integration"), result.stdout)
        self.assertFalse(grep(result.stdout, "^warn harness implement: .*integration"), result.stdout)

    def test_herdr_06(self):
        """a missing herdr command fails the host check"""
        result = self.preflight({"PF_PATH": self.box.path_without("herdr")})
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertTrue(grep(result.stdout, "^fail host .*herdr command was not found"), result.stdout)

    def test_herdr_07(self):
        """a missing repository workspace is opened, then the loop's worktree workspace under it"""
        project = self.project("herdr-open", "h2")
        type(self).shared = self.worktree(project)
        result = self.start(project)
        calls = self.box.herdr_calls()
        sequence = "\n".join(" ".join(line.split("\t")[1].split()[:2]) for line in calls.splitlines())
        sequence = grep(sequence, r"^status server\|^integration status\|^--version", invert=True)
        self.assertEqual(result.returncode, 0, (result.stdout, calls))
        self.assertEqual(sequence, ["workspace list", "workspace create", "worktree open", "tab rename",
                                    "agent start", "agent prompt", "agent get"], (result.stdout, calls))
        self.assertIn(f"workspace create --cwd {project} --label {project.name} --no-focus", calls)
        self.assertIn(f"worktree open --workspace w1 --path {self.shared} --label add-export --no-focus", calls)

    def test_herdr_08(self):
        """the implementer's tab is named after the template"""
        renamed = read(self.box.hs() / "renamed")
        self.assertIn("w2:t1\tclaude - impl - add-export", renamed)

    def test_herdr_09(self):
        """Claude Code starts with the template's model, effort and name"""
        calls = "\n".join(grep(self.box.herdr_calls(), "agent start"))
        self.assertTrue(grep(calls, "agent start impl-[a-z0-9]+ --kind claude --pane w2:p1 -- "
                             "--model opus --effort high --name claude - impl - add-export$", extended=True), calls)

    def test_herdr_10(self):
        """the implement prompt is sent separately and waits only until the agent starts working"""
        prompts = self.box.herdr_prompts()
        self.assertTrue(grep(prompts, "^w2:p1\t.*--role implement"), prompts)
        calls = "\n".join(grep(self.box.herdr_calls(), "agent prompt"))
        self.assertTrue(grep(calls, "--wait --until working --until blocked --timeout [0-9]"), calls)

    def test_herdr_11(self):
        """every workspace and tab opens without focus"""
        opened = grep(self.box.herdr_calls(), "workspace create|worktree open|tab create", extended=True)
        self.assertFalse(grep("\n".join(opened), "--no-focus", invert=True) if opened else [], opened)

    def test_herdr_12(self):
        """loop.yaml records the pane, herdr session, native session ID, tab and the workspace the loop opened"""
        loop = self.loop(self.shared)
        keys = ("implementer.session", "implementer.native_session", "implementer.herdr_session",
                "implementer.herdr_tab", "herdr.workspaces")
        self.assertEqual([loop.value(key) for key in keys], ["w2:p1", "native-w2:p1", "default", "w2:t1", "w2"],
                         read(self.loop_path(self.shared)))
        self.assertNotEqual(loop.value("implementer.pending_prompt"), "true")
        self.assertEqual(self.box.created(), "0")

    def test_herdr_13(self):
        """a shared herdr reviewer opens in a new tab of the loop's workspace with Codex's model and effort"""
        self.advance(self.shared, "impl")
        self.route(self.shared)
        calls = self.box.herdr_calls()
        loop = self.loop(self.shared)
        self.assertEqual(loop.value("reviewer.session"), "w2:p2", calls)
        self.assertIn(f"tab create --workspace w2 --cwd {self.shared} --label codex - review - add-export --no-focus", calls)
        self.assertTrue(grep("\n".join(grep(calls, "agent start")),
                             "review-[a-z0-9]+ --kind codex --pane w2:p2 -- -m gpt-6.2-sol -c "
                             "model_reasoning_effort=high$", extended=True), calls)
        self.assertTrue(grep(self.box.herdr_prompts(), "^w2:p2\t.*--role review"), calls)
        self.assertEqual(loop.value("herdr.workspaces"), "w2", calls)
        self.assertEqual(len(grep(calls, f"worktree open --workspace w1 --path {self.shared} --label add-export --no-focus")),
                         2, calls)

    def test_herdr_14(self):
        """changes-required is sent to the implementer's pane"""
        self.box.wrpt(self.shared)
        self.review(self.shared, "failure")
        self.route(self.shared)
        # The pane holds its opening prompt and the repair message, each with the implement record line.
        self.assertEqual(len(grep(self.box.herdr_prompts(), "^w2:p1\t.*--role implement")), 2, self.box.herdr_prompts())
        self.assertTrue(self.box.routed(self.shared, "02-review.yaml"), self.log(self.shared))

    def test_herdr_15(self):
        """the routing log shows a herdr role's model from its template, marked as such"""
        log = self.log(self.shared)
        self.assertTrue(grep(log, "02-review.yaml action=implementer:messaged:w2:p1 .*model=gpt-6.2-sol(template)"), log)

    def test_herdr_16(self):
        """a reviewer pane that now runs a shell gets no text and the record stays unprocessed"""
        self.advance(self.shared, "two")
        (self.box.hs() / "shell-w2:p2").touch()
        type(self).prompts, type(self).notices = self.prompt_count(), self.box.ncount()
        self.route(self.shared)
        self.assertEqual(self.prompt_count(), self.prompts, self.log(self.shared))
        self.assertEqual(self.box.ncount(), self.notices + 1, self.log(self.shared))
        self.assertFalse(self.box.routed(self.shared, "03-implement.yaml"), self.log(self.shared))
        self.assertIn("reviewer:send-failed:w2:p2", self.log(self.shared))

    def test_herdr_17(self):
        """a reviewer waiting on a dialog gets no text and no second notice"""
        (self.box.hs() / "shell-w2:p2").unlink()
        (self.box.hs() / "blocked").touch()
        self.route(self.shared)
        self.assertEqual(self.prompt_count(), self.prompts, self.log(self.shared))
        self.assertEqual(self.box.ncount(), self.notices + 1, self.log(self.shared))
        self.assertFalse(self.box.routed(self.shared, "03-implement.yaml"), self.log(self.shared))

    def test_herdr_18(self):
        """a pane whose agent has another native session is treated as gone"""
        (self.box.hs() / "blocked").unlink()
        self.box.lset(self.loop_path(self.shared), "reviewer.native_session", "other-session")
        self.route(self.shared)
        self.assertEqual(self.prompt_count(), self.prompts, self.log(self.shared))
        self.assertFalse(self.box.routed(self.shared, "03-implement.yaml"), self.log(self.shared))

    def test_herdr_19(self):
        """a retry sends the review message to the recorded pane once"""
        self.box.lset(self.loop_path(self.shared), "reviewer.native_session", "native-w2:p2")
        self.route(self.shared)
        prompts = self.box.herdr_prompts()
        self.assertTrue(grep(prompts.splitlines()[-1], "^w2:p2\t.*第 2 輪"), prompts)
        self.assertTrue(self.box.routed(self.shared, "03-implement.yaml"), self.log(self.shared))
        self.assertEqual(len(grep(prompts, "^w2:p2\t.*第 2 輪")), 1, prompts)
        calls = grep(self.box.herdr_calls(), "agent prompt w2:p2")
        self.assertIn("--wait --until working", calls[-1])

    def test_herdr_20(self):
        """a reviewer stopped at a trust dialog keeps its pane, sends one notice naming its workspace and tab, and answers nothing"""
        project = self.project("herdr-trust", "h5")
        self.start(project)
        type(self).trust = self.worktree(project)
        self.advance(self.trust, "impl")
        (self.box.hs() / "not-ready").touch()
        self.route(self.trust)
        self.assertEqual(self.box.kinds(), "attention", self.box.jl())
        loop = self.loop(self.trust)
        self.assertEqual(loop.value("reviewer.session"), "w2:p2", self.log(self.trust))
        self.assertEqual(loop.value("reviewer.pending_prompt"), "true", self.log(self.trust))
        self.assertFalse(self.box.routed(self.trust, "01-implement.yaml"), self.log(self.trust))
        self.assertTrue(self.notice(detail=("w2:t2", "codex - review - add-export", "w2[^:]"),
                                    next_step=("handoff-route --foreground",)), self.box.jl())
        self.assertFalse(grep(self.box.herdr_prompts(), "^w2:p2"), self.box.herdr_prompts())
        self.assertNotIn("send-keys", self.box.herdr_calls())

    def test_herdr_21(self):
        """the dialog is notified only once"""
        self.route(self.trust)
        self.assertEqual(self.box.ncount(), 1, (self.box.notes(), self.log(self.trust)))

    def test_herdr_22(self):
        """a foreground retry sends the review prompt to the same pane and marks the record processed"""
        (self.box.hs() / "not-ready").unlink()
        tabs = len(grep(self.box.herdr_calls(), "tab create"))
        self.route(self.trust, foreground=True)
        calls = self.box.herdr_calls()
        self.assertEqual(len(grep(calls, "tab create")), tabs, calls)
        self.assertEqual(len(grep(calls, "agent start")), 2, calls)
        self.assertEqual(self.loop(self.trust).value("reviewer.pending_prompt"), "", calls)
        self.assertTrue(grep(self.box.herdr_prompts(), "^w2:p2\t.*--role review"), calls)
        self.assertTrue(self.box.routed(self.trust, "01-implement.yaml"), calls)

    def test_herdr_23(self):
        """an implementer stopped at a dialog keeps its pane and handoff-start says to run it again"""
        type(self).trust_start = self.project("herdr-trust-start", "h6")
        (self.box.hs() / "not-ready").touch()
        result = self.start(self.trust_start)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.loop(self.worktree(self.trust_start)).value("implementer.pending_prompt"), "true", result.stdout)
        self.assertIn("w2:t1", result.stdout)
        self.assertIn("handoff-start add-export", result.stdout)

    def test_herdr_24(self):
        """running handoff-start again sends the implement prompt to the same pane"""
        (self.box.hs() / "not-ready").unlink()
        result = self.start(self.trust_start)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(len(grep(self.box.herdr_calls(), "worktree open")), 1, result.stdout)
        self.assertEqual(self.loop(self.worktree(self.trust_start)).value("implementer.session"), "w2:p1", result.stdout)
        self.assertTrue(grep(self.box.herdr_prompts(), "^w2:p1\t.*--role implement"), result.stdout)

    def test_herdr_25(self):
        """with the implementer on Xirp and the reviewer on herdr, each message goes through its receiver's host"""
        type(self).mixed = self.box.tmp / "herdr-mixed"
        self.box.new_loop(self.mixed)
        self.box.use_project(self.mixed)
        self.box.fresh_state("h7")
        self.box.rpt(self.mixed)
        self.box.lset(self.loop_path(self.mixed), "review_template.host", "herdr")
        self.box.lset(self.loop_path(self.mixed), "reviewer.herdr_session", "default")
        self.box.hw(self.mixed, *IMPLEMENT)
        self.route(self.mixed)
        self.review(self.mixed, "failure")
        self.route(self.mixed)
        self.assertEqual(self.box.created(), "0", self.box.msgs())
        self.assertEqual(self.loop(self.mixed).value("reviewer.session"), "w1:p2", self.box.herdr_calls())
        self.assertTrue(grep(self.box.herdr_prompts(), "^w1:p2\t.*--role review"), self.box.herdr_calls())
        self.assertTrue(grep(self.box.msgs(), "^impl-1\t.*--role implement"), self.box.msgs())

    def test_herdr_26(self):
        """a herdr loop is routed on a machine without xirp"""
        type(self).noxirp = self.project("herdr-noxirp", "h8")
        self.start(self.noxirp)
        type(self).noxirp_wt = self.worktree(self.noxirp)
        self.advance(self.noxirp_wt, "impl")
        self.route(self.noxirp_wt, env={"PATH": self.box.path_without("xirp"), "CHIRP_SESSION_ID": None})
        self.assertTrue(self.box.routed(self.noxirp_wt, "01-implement.yaml"), self.log(self.noxirp_wt))
        self.assertTrue(grep(self.box.herdr_prompts(), "^w2:p2\t.*--role review"), self.log(self.noxirp_wt))

    def test_herdr_27(self):
        """the cleanup preview lists the herdr workspace the loop opened and closes nothing"""
        self.box.wrpt(self.noxirp_wt)
        self.review(self.noxirp_wt, "done")
        self.box.hw(self.noxirp_wt, *FINISH)
        result = self.clean(self.noxirp)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.closed(), "", result.stdout)
        self.assertIn("herdr workspace w2", result.stdout)
        self.assertNotIn("herdr workspace w1", result.stdout)

    def test_herdr_28(self):
        """cleanup closes the loop's herdr workspace once, before its worktree is removed, and keeps the repository workspace"""
        result = self.clean(self.noxirp, "--yes")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.closed(), "workspace close w2 exists=yes", result.stdout)
        self.assertFalse(self.noxirp_wt.exists(), result.stdout)

    def test_herdr_29(self):
        """cleanup of a loop in the main worktree closes only the loop's tabs"""
        project = self.project("herdr-clean-here", "h9")
        self.box.git(project, "switch", "-q", "feature/add-export")
        self.start(project, "--worktree", "here")
        self.advance(project, "impl")
        self.route(project)
        result = self.clean(project, "--abandon", "--yes")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(sorted(self.closed().splitlines()), ["tab close w1:t2 exists=yes", "tab close w1:t3 exists=yes"],
                         result.stdout)
        self.assertTrue((project / ".git").is_dir(), result.stdout)

    def test_herdr_30(self):
        """cleanup of a loop on both hosts deletes the Xirp session and closes the herdr tab"""
        result = self.clean(self.mixed, "--abandon", "--yes")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("impl-1", self.box.deleted().splitlines(), result.stdout)
        self.assertIn("tab close w1:t2", self.closed(), result.stdout)

    def test_herdr_31(self):
        """cleanup keeps the worktrees and fails when herdr cannot close the loop's workspace (codex-herdr-r01/F-01)"""
        type(self).fail_project, type(self).fail_worktree = self.launched("herdr-f1", "h11")
        self.review(self.fail_worktree, "done")
        self.box.hw(self.fail_worktree, *FINISH)
        (self.box.hs() / "server-down").touch()
        result = self.clean(self.fail_project, "--yes")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertTrue(self.fail_worktree.is_dir(), result.stdout)
        self.assertTrue(self.loop_path(self.fail_worktree).is_file(), result.stdout)
        self.assertIn("herdr workspace w2", result.stdout)

    def test_herdr_32(self):
        """a rerun of cleanup treats a workspace herdr no longer has as closed"""
        (self.box.hs() / "server-down").unlink()
        (self.box.hs() / "gone-w2").touch()
        result = self.clean(self.fail_project, "--yes")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertFalse(self.fail_worktree.exists(), result.stdout)

    def test_herdr_33(self):
        """cleanup closes the herdr workspace of a loop whose path has spaces"""
        (self.box.tmp / "herdr sp").mkdir()
        project, worktree = self.launched("herdr sp/p", "h12")
        self.review(worktree, "done")
        self.box.hw(worktree, *FINISH)
        result = self.clean(project, "--yes")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertFalse(worktree.exists(), result.stdout)
        self.assertIn("workspace close w2 exists=yes", self.closed(), result.stdout)

    def test_herdr_34(self):
        """a reused herdr reviewer's native session ID is recorded (codex-herdr-r01/F-02)"""
        project = self.project("herdr-f2", "h13")
        (self.box.hs() / "pane-w9:p1").write_text("codex\n", encoding="utf-8")
        result = self.start(project, "--reviewer-session", "w9:p1")
        type(self).reuse = self.worktree(project)
        self.assertEqual(result.returncode, 0, result.stdout)
        loop = self.loop(self.reuse)
        self.assertEqual(loop.value("reviewer.session"), "w9:p1", result.stdout)
        self.assertEqual(loop.value("reviewer.native_session"), "native-w9:p1", result.stdout)

    def test_herdr_35(self):
        """a reused pane now running another session of the same tool gets no prompt"""
        (self.box.hs() / "native-w9:p1").write_text("native-replacement\n", encoding="utf-8")
        self.advance(self.reuse, "impl")
        self.route(self.reuse)
        self.assertFalse(grep(self.box.herdr_prompts(), "^w9:p1"), self.box.herdr_prompts())
        self.assertFalse(self.box.routed(self.reuse, "01-implement.yaml"), self.log(self.reuse))

    def test_herdr_36(self):
        """an unconfirmed submission is not resent: one notice, the message kept in a file, the record processed (codex-herdr-r01/F-03)"""
        worktree, prompts, notices = self.reviewed("herdr-f3", "h14", "prompt-timeout")
        self.route(worktree)
        self.route(worktree)
        (self.box.hs() / "prompt-timeout").unlink()
        self.route(worktree)
        self.assertEqual(self.prompt_count(), prompts + 1, self.box.herdr_prompts())
        self.assertEqual(self.box.ncount(), notices + 1, self.box.jl())
        self.assertTrue(self.box.routed(worktree, "02-review.yaml"), self.log(worktree))
        self.assertTrue(self.notice(kind="attention", detail=("w2:p1",)), self.box.jl())
        self.assertIn("--role implement", read(self.unconfirmed(worktree, "implementer")))

    def test_herdr_37(self):
        """a stalled prompt gets one more Enter and counts as delivered once the agent starts working"""
        worktree, prompts, notices = self.reviewed("herdr-stall", "h14s", "stall")
        self.route(worktree)
        (self.box.hs() / "stall").unlink()
        calls = self.box.herdr_calls()
        self.assertEqual(self.prompt_count(), prompts + 1, calls)
        self.assertEqual(self.box.ncount(), notices + 1, self.box.jl())
        self.assertIn("agent send-keys w2:p1 enter", calls)
        self.assertIn("agent wait w2:p1 --until working --until blocked --timeout", calls)
        self.assertTrue(self.box.routed(worktree, "02-review.yaml"), self.log(worktree))
        self.assertFalse(self.unconfirmed(worktree, "implementer").exists())
        self.assertTrue(self.notice(kind="review"), self.box.jl())

    def test_herdr_38(self):
        """a prompt still not taken after the extra Enter is kept unconfirmed: one notice, never resent"""
        worktree, prompts, notices = self.reviewed("herdr-stall2", "h14t", "stall", "enter-ignored")
        self.route(worktree)
        self.route(worktree)
        (self.box.hs() / "stall").unlink()
        (self.box.hs() / "enter-ignored").unlink()
        calls = self.box.herdr_calls()
        self.assertEqual(self.prompt_count(), prompts + 1, calls)
        self.assertEqual(self.box.ncount(), notices + 1, self.box.jl())
        self.assertEqual(len(grep(calls, "agent send-keys")), 1, calls)
        self.assertTrue(self.box.routed(worktree, "02-review.yaml"), self.log(worktree))
        self.assertIn("--role implement", read(self.unconfirmed(worktree, "implementer")))
        self.assertTrue(self.notice(kind="attention", detail=("w2:p1",)), self.box.jl())

    def test_herdr_39(self):
        """an open reviewer waiting on a dialog gets one notice naming its workspace and tab (codex-herdr-r01/F-05)"""
        _, worktree = self.launched("herdr-f5", "h15")
        self.advance(worktree, "two")
        (self.box.hs() / "blocked").touch()
        self.route(worktree)
        self.assertTrue(self.notice(kind="attention", detail=("workspace w2", "w2:t2", "codex - review - add-export")),
                        self.box.jl())
        self.assertFalse(self.box.routed(worktree, "03-implement.yaml"), self.log(worktree))

    def test_herdr_40(self):
        """a pass waiting for handoff-finish is notified when the finish host is not installed (codex-herdr-r01/F-04)"""
        project = self.box.tmp / "herdr-f4"
        self.box.new_loop(project)
        self.box.use_project(project)
        self.box.fresh_state("h16")
        self.box.rpt(project)
        self.box.lset(self.loop_path(project), "finish_template.host", "herdr")
        self.box.hw(project, *IMPLEMENT)
        self.review(project, "done")
        self.route(project, env={"PATH": self.box.path_without("herdr"), "HANDOFF_CREATE_WAIT": None})
        self.assertEqual(self.box.ncount(), 1, self.box.notes())
        self.assertTrue(self.box.routed(project, "02-review.yaml"), self.box.notes())
        self.assertTrue(self.notice(kind="attention", next_step=("handoff-finish add-export",)), self.box.notes())

    def test_herdr_41(self):
        """a host that is not exactly xirp or herdr fails doctor and start, and nothing is created (codex-herdr-r01/F-06)"""
        project = self.box.tmp / "herdr-f6"
        self.box.new_project(project)
        self.box.use_project(project)
        self.box.fresh_state("h17")
        roles = project / ROLES
        roles.write_text(read(roles).replace("engineer:\n", 'engineer:\n  host: "xirp herdr"\n', 1), encoding="utf-8")
        doctor = self.box.doctor_in(project, stderr=subprocess.STDOUT)
        result = self.start(project)
        self.assertNotEqual(doctor.returncode, 0, doctor.stdout)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertFalse(self.worktree(project).exists(), result.stdout)
        self.assertEqual(self.box.created(), "0", result.stdout)
        self.assertTrue(grep(doctor.stdout, "^fail role implement"), doctor.stdout)
        self.assertIn("fail role implement", result.stdout)

    def test_herdr_42(self):
        """an unconfirmed automatic finish prompt is shown, kept and not taken as opened on the next hook (codex-herdr-r03, r01/F-03)"""
        _, worktree = self.launched("herdr-r3a", "h21")
        type(self).finish_unconfirmed = worktree
        self.box.lset(self.loop_path(worktree), "stage_review.next", "finish")
        self.review(worktree, "done")
        (self.box.hs() / "prompt-timeout").touch()
        self.route(worktree)
        (self.box.hs() / "prompt-timeout").unlink()
        self.route(worktree)
        self.assertEqual(self.prompt_count("^w2:p3"), 1, self.log(worktree))
        self.assertTrue(self.unconfirmed(worktree, "finish").is_file(), self.log(worktree))
        self.assertFalse(self.box.routed(worktree, "02-review.yaml"), self.log(worktree))
        self.assertNotIn("finish:opened", self.log(worktree))
        self.assertTrue(self.notice(kind="attention", detail=("finish-unconfirmed.txt",)), self.box.jl())

    def test_herdr_43(self):
        """after the user removes the file, the finish counts as opened without sending the prompt again"""
        worktree = self.finish_unconfirmed
        self.unconfirmed(worktree, "finish").unlink()
        self.route(worktree, foreground=True)
        self.assertEqual(self.prompt_count("^w2:p3"), 1, self.log(worktree))
        self.assertTrue(self.box.routed(worktree, "02-review.yaml"), self.log(worktree))
        self.assertIn("finish:opened:w2:p3", self.log(worktree))

    def test_herdr_44(self):
        """a finish retry whose prompt herdr did not confirm is not sent again by the next handoff-finish (codex-herdr-r03, r01/F-03)"""
        worktree = self.finish_ready("herdr-r3b", "h22")
        (self.box.hs() / "prompt-timeout").touch()
        first = self.finish(worktree)
        (self.box.hs() / "prompt-timeout").unlink()
        prompts = self.prompt_count("^w2:p3")
        second = self.finish(worktree)
        self.assertNotEqual(first.returncode, 0, first.stdout)
        self.assertNotEqual(second.returncode, 0, second.stdout)
        self.assertEqual(self.prompt_count("^w2:p3"), prompts, second.stdout)
        self.assertIn("finish-unconfirmed.txt", first.stdout)
        self.assertIn("finish-unconfirmed.txt", second.stdout)

    def test_herdr_45(self):
        """a reused reviewer waiting on a dialog gets one notice naming its actual workspace and tab (codex-herdr-r03, r01/F-05)"""
        type(self).dialog_reuse = self.project("herdr-r3c", "h23")
        for path, value in (("pane-w9:p1", "codex\n"), ("panes", "w9:p1\tw9:t4\n"), ("tablabels", "w9:t4\tmy review\n")):
            with (self.box.hs() / path).open("a", encoding="utf-8") as stream:
                stream.write(value)
        self.start(self.dialog_reuse, "--reviewer-session", "w9:p1")
        worktree = self.worktree(self.dialog_reuse)
        self.advance(worktree, "impl")
        (self.box.hs() / "blocked").touch()
        self.route(worktree)
        self.assertEqual(self.box.ncount(), 1, self.box.jl())
        self.assertTrue(self.notice(detail=("workspace w9", "tab w9:t4", "my review")), self.box.jl())
        self.assertFalse(self.box.routed(worktree, "01-implement.yaml"), self.log(worktree))

    def test_herdr_46(self):
        """cleanup never closes a reused reviewer's tab"""
        (self.box.hs() / "blocked").unlink()
        self.clean(self.dialog_reuse, "--abandon", "--yes")
        self.assertNotIn("w9", self.closed())

    def test_herdr_47(self):
        """a herdr stop is logged with its herdr pane and native session, not the inherited Xirp ID (codex-herdr-r03/F-01)"""
        _, worktree = self.launched("herdr-r3d", "h24")
        self.advance(worktree, "two")
        self.route(worktree, stdin='{"session_id":"native-w2:p1"}',
                   env={"HERDR_ENV": "1", "HERDR_PANE_ID": "w2:p1", "CHIRP_SESSION_ID": "chirp-inherited"})
        log = self.log(worktree)
        self.assertTrue(grep(log, "02-implement.yaml action=reviewer:messaged:w2:p2 session=herdr:w2:p1 "
                                  "native=native-w2:p1 model=opus(template)"), log)
        self.assertNotIn("chirp-inherited", log)

    def test_herdr_48(self):
        """after the user clears an unconfirmed finish retry, handoff-finish does not resend it for the same record (codex-herdr-r04, r01/F-03)"""
        worktree = self.finish_ready("herdr-r4a", "h31")
        (self.box.hs() / "prompt-timeout").touch()
        self.finish(worktree)
        (self.box.hs() / "prompt-timeout").unlink()
        prompts = self.prompt_count("^w2:p3")
        self.unconfirmed(worktree, "finish").unlink(missing_ok=True)
        result = self.finish(worktree)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.prompt_count("^w2:p3"), prompts, result.stdout)
        self.assertTrue(grep(result.stdout, "already sent.*03-finish.yaml"), result.stdout)

    def test_herdr_49(self):
        """a delivered finish retry is sent once per blocked record"""
        worktree = self.finish_ready("herdr-r4b", "h32")
        self.finish(worktree)
        self.finish(worktree)
        self.box.commit_in(worktree, "again")
        self.blocked_finish(worktree, "push rejected again")
        self.finish(worktree)
        self.assertEqual(self.retry_count(), 2, self.box.herdr_prompts())

    def test_herdr_50(self):
        """two overlapping handoff-finish runs submit the retry for one blocked record once (codex-herdr-r05, r01/F-03)"""
        worktree = self.finish_ready("herdr-r5a", "h41")
        marker = self.box.hs() / "prompt-delay"
        marker.write_text("2\n", encoding="utf-8")
        with ThreadPoolExecutor(max_workers=2) as jobs:
            first = jobs.submit(self.finish, worktree)
            time.sleep(0.5)
            second = jobs.submit(self.finish, worktree)
            first, second = first.result(), second.result()
        marker.unlink()
        self.assertEqual(self.retry_count(), 1, (first.stdout, second.stdout))
        self.assertEqual((first.returncode, second.returncode), (0, 0), (first.stdout, second.stdout))
        self.assertIn("already sent", second.stdout)

    def test_herdr_51(self):
        """a finish retry herdr did not send (a dialog) can be retried once the dialog is answered"""
        worktree = self.finish_ready("herdr-r5b", "h42")
        (self.box.hs() / "blocked").touch()
        first = self.finish(worktree)
        (self.box.hs() / "blocked").unlink()
        second = self.finish(worktree)
        self.assertNotEqual(first.returncode, 0, first.stdout)
        self.assertEqual(second.returncode, 0, second.stdout)
        self.assertEqual(self.retry_count(), 1, self.box.herdr_prompts())

    def test_herdr_52(self):
        """a manual run logs the stopping session as unknown and names who ran it separately (codex-herdr-r04, r03/F-01)"""
        _, worktree = self.launched("herdr-r4c", "h33")
        self.advance(worktree, "two")
        self.route(worktree, foreground=True,
                   env={"HERDR_ENV": "1", "HERDR_PANE_ID": "w1:p9", "CHIRP_SESSION_ID": "chirp-inherited"})
        log = self.log(worktree)
        self.assertTrue(grep(log, "02-implement.yaml action=reviewer:messaged:w2:p2 session=unknown "
                                  "trigger=herdr:w1:p9 model=opus(template)"), log)

    def test_herdr_53(self):
        """an open repository workspace is reused, and a busy new pane is retried"""
        project = self.project("herdr-busy", "h3")
        (self.box.hs() / "busy").write_text("1\n", encoding="utf-8")
        workspace = {"workspace_id": "w9", "label": "repo", "worktree": {"checkout_path": str(project)}}
        (self.box.hs() / "workspaces").write_text(jq_c(workspace) + "\n", encoding="utf-8")
        result = self.start(project, "--impl", "codex:gpt-x:low")
        calls = self.box.herdr_calls()
        starts = grep(calls, "agent start")
        self.assertEqual(result.returncode, 0, (result.stdout, calls))
        self.assertEqual(len(starts), 2, calls)
        self.assertNotIn("workspace create", calls)
        self.assertIn("worktree open --workspace w9 ", calls)
        self.assertTrue(grep(starts[-1], "--kind codex --pane w1:p1 -- -m gpt-x -c model_reasoning_effort=low$",
                             extended=True), calls)

    def test_herdr_54(self):
        """an implementer in the main worktree opens a tab in the repository workspace"""
        project = self.project("herdr-here", "h4")
        self.box.git(project, "switch", "-q", "feature/add-export")
        result = self.start(project, "--worktree", "here")
        calls = self.box.herdr_calls()
        loop = self.loop(project)
        self.assertEqual(result.returncode, 0, (result.stdout, calls))
        self.assertEqual(loop.value("implementer.session"), "w1:p2", calls)
        self.assertEqual(loop.value("implementer.herdr_tab"), "w1:t2", calls)
        self.assertEqual(loop.value("herdr.workspaces"), "", calls)
        self.assertNotIn("worktree open", calls)
        self.assertIn(f"tab create --workspace w1 --cwd {project} --label claude - impl - add-export --no-focus", calls)

    def test_herdr_55(self):
        """replacing a herdr reviewer closes only its tab and clears its session"""
        worktree = self.opened("herdr-replace", "h9")
        self.box.wrpt(worktree)
        self.review(worktree, "failure")
        result = self.replace(worktree, "review")
        loop = self.loop(worktree)
        self.assertEqual(result.returncode, 0, (result.stdout, self.closed()))
        self.assertEqual([loop.value(f"reviewer.{key}") for key in ("session", "herdr_tab", "native_session")],
                         ["", "", ""], result.stdout)
        self.assertTrue(grep(self.closed(), "^tab close w2:t2 "), self.closed())
        self.assertFalse(grep(self.closed(), "^workspace close"), self.closed())

    def test_herdr_56(self):
        """a herdr reviewer pane that now runs another session is not closed (codex-role-review-r01/F-02)"""
        type(self).replace_other = self.opened("herdr-replace-other", "h10")
        self.box.wrpt(self.replace_other)
        self.review(self.replace_other, "failure")
        (self.box.hs() / "native-w2:p2").write_text("other-session\n", encoding="utf-8")
        path = self.loop_path(self.replace_other)
        prior = path.read_bytes()
        result = self.replace(self.replace_other, "review")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(path.read_bytes(), prior, result.stdout)
        self.assertEqual(self.closed(), "", result.stdout)
        self.assertIn("native", result.stdout)

    def test_herdr_57(self):
        """a herdr reviewer without a recorded tab is not closed (codex-role-review-r01/F-02)"""
        (self.box.hs() / "native-w2:p2").unlink()
        path = self.loop_path(self.replace_other)
        self.box.lset(path, "reviewer.herdr_tab", "")
        prior = path.read_bytes()
        result = self.replace(self.replace_other, "review")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(path.read_bytes(), prior, result.stdout)
        self.assertEqual(self.closed(), "", result.stdout)
        self.assertIn("tab", result.stdout)

    def test_herdr_58(self):
        """a replacement whose new prompt herdr did not confirm is not sent again (codex-role-review-r02/F-03)"""
        worktree = self.opened("herdr-replace-unconfirmed", "h12")
        (self.box.hs() / "prompt-timeout").touch()
        result = self.replace(worktree, "review")
        (self.box.hs() / "prompt-timeout").unlink()
        pane = self.loop(worktree).value("reviewer.session")
        processed = self.box.routed(worktree, "01-implement.yaml")
        unconfirmed = self.unconfirmed(worktree, "reviewer")
        held = unconfirmed.is_file()
        unconfirmed.unlink(missing_ok=True)
        self.route(worktree, foreground=True, env={"CLAUDE_PROJECT_DIR": worktree, "HANDOFF_CREATE_WAIT": None})
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertTrue(processed, result.stdout)
        self.assertTrue(held, result.stdout)
        self.assertTrue(pane, result.stdout)
        self.assertEqual(self.prompt_count(f"^{pane}\t"), 1, result.stdout)
        self.assertIn("unconfirmed", result.stdout)

    def test_herdr_59(self):
        """replacing a finish role whose prompt herdr did not confirm opens the new one with one prompt (codex-role-review-r01/F-05)"""
        worktree = self.opened("herdr-fin-replace", "h11")
        self.box.wrpt(worktree)
        self.review(worktree, "done")
        (self.box.hs() / "prompt-timeout").touch()
        self.finish(worktree)
        (self.box.hs() / "prompt-timeout").unlink()
        prior = self.loop(worktree).value("finish.session")
        result = self.replace(worktree, "finish")
        pane = self.loop(worktree).value("finish.session")
        self.assertTrue(prior, result.stdout)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertTrue(pane, result.stdout)
        self.assertNotEqual(pane, prior, result.stdout)
        self.assertFalse(self.unconfirmed(worktree, "finish").exists(), result.stdout)
        self.assertEqual(self.prompt_count(f"^{pane}\t"), 1, result.stdout)
        self.assertTrue(grep(self.closed(), "^tab close"), result.stdout)

    def test_herdr_60(self):
        """a name with spaces reaches herdr as one argument (codex-extract-handoff-r01/F-02)"""
        project = self.project("herdr-argv", "h-argv")
        self.start(project)
        argv = read(self.box.hs() / "argv-w2:p1").rstrip("\n")
        self.assertEqual(argv, '["--model","opus","--effort","high","--name","claude - impl - add-export"]')

    def test_herdr_61(self):
        """an empty name reaches herdr as the empty value of --name (codex-extract-handoff-r02/F-01)"""
        project = self.project("herdr-argv-empty", "h-argv-empty")
        roles = project / ROLES
        text = read(roles)
        start = text.index("\nreviewer:\n")
        stop = text.index("\n\n", start)
        review = text[start:stop].replace("harness: codex", "harness: claude").replace("model: gpt-6.2-sol", "model: opus")
        review = re.sub(r'name: .*', 'name: "{report}"', review)
        roles.with_suffix(".yaml.bak").write_text(text, encoding="utf-8")
        roles.write_text(text[:start] + review + text[stop:], encoding="utf-8")
        self.start(project)
        worktree = self.worktree(project)
        self.advance(worktree, "impl")
        self.route(worktree)
        argv = read(self.box.hs() / "argv-w2:p2").rstrip("\n")
        self.assertEqual(argv, '["--model","opus","--effort","high","--name",""]', self.box.herdr_calls())
