import json
import re
import unittest
from pathlib import Path

from handoffcases import FAKES, Sandbox, grep, read

HANDOFF = ".agent-handoff/add-export"
IMPLEMENT = ("--role", "implement", "--status", "done", "--head", "HEAD")
REVIEW_ROLE = ("--role", "review", "--head", "HEAD", "--report", "r.md")
REVIEW = (*REVIEW_ROLE, "--status", "done")
PASS = REVIEW
CHANGES = (*REVIEW_ROLE, "--status", "failure")
FINISH = ("--role", "finish", "--status", "done", "--head", "HEAD")
NATIVE_PAYLOAD = '{"session_id":"native-1"}'


class NotifyCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.addClassCleanup(cls.box.close)

    def notice(self, *, detail=None, next_step=None, **expected):
        def matches(event):
            return (all(event.get(key) == value for key, value in expected.items())
                    and (detail is None or re.search(detail, event["detail"]) is not None)
                    and (next_step is None or re.search(next_step, event["next"]) is not None))
        self.assertTrue(self.box.jt(matches), self.box.jl())

    def loop(self, name, state, mode="shared", trigger="ask", rounds=3, *, report=False):
        path = self.box.tmp / name
        self.box.new_loop(path, mode, trigger, rounds)
        self.box.use_project(path)
        self.box.fresh_state(state)
        if report:
            self.box.rpt(path)
        return path

    def one_record(self, name, state, *args):
        path = self.box.tmp / name
        self.box.one_record(path, state, *args)
        return path

    def write_and_route(self, path, *args):
        self.box.hw(path, *args)
        return self.box.route_in(path)

    def agent(self, name, payload):
        repo = self.one_record(f"n-agent-{name}", name, *IMPLEMENT)
        (self.box.state / "session.json").write_text(json.dumps(payload) + "\n")
        self.box.route_in(repo)
        line = self.box.last_notice_line()
        return json.loads(line).get("agent") if line.strip() else ""

    def stopped(self, repo, detail, next_step):
        self.notice(kind="attention", detail=detail, next_step=next_step)
        directory = repo / HANDOFF
        latest = sorted(path.name for path in directory.iterdir() if re.match(r"^[0-9]{2}-", path.name))[-1]
        self.assertTrue(self.box.routed(repo, latest), self.box.jl())
        before = self.box.ncount()
        self.box.route_in(repo)
        self.assertEqual(self.box.ncount(), before, "notified again")

    def retryable(self, repo, record, detail):
        self.notice(kind="attention", detail=detail, next_step="handoff-route --foreground")
        self.assertFalse(self.box.routed(repo, record), self.box.jl())
        before = self.box.ncount()
        self.box.route_in(repo)
        self.assertEqual(self.box.ncount(), before, self.box.jl())
        self.assertFalse(self.box.routed(repo, record), "second run")

    def send_failure(self, repo, record, detail):
        (self.box.state / "msg-fail").touch()
        result = self.box.route_in(repo)
        self.assertEqual((result.returncode, self.box.kinds()), (0, "attention"), self.box.jl())
        self.assertIn("send-failed", read(repo / HANDOFF / "routing.log"))
        self.retryable(repo, record, detail)

    def received_after_retry(self, repo, session, kind, record):
        (self.box.state / "msg-fail").unlink()
        self.box.route_in(repo)
        self.assertEqual(len(grep(self.box.msgs(), f"^{session}\t")), 1, self.box.msgs())
        self.assertEqual(self.box.kinds(), f"attention {kind}", self.box.jl())
        self.assertTrue(self.box.routed(repo, record))

    def finish_retry(self, name, state):
        repo = self.loop(name, state, trigger="auto", report=True)
        self.box.lset(repo / HANDOFF / "loop.yaml", "finish_template.worktree", "new")
        self.box.hw(repo, *IMPLEMENT)
        self.box.hw(repo, *PASS)
        self.box.env["FAKE_PROJECT_PATH"] = str(self.box.tmp / "nowhere")
        self.box.route_in(repo)
        return repo, Path(f"{repo}-finish")

    def route_none(self, repo):
        return self.box.run_entry("route", repo, ("--foreground",),
                                  {"HANDOFF_NOTIFY": self.box.tmp / "no-such-notify.py",
                                   "HANDOFF_CREATE_WAIT": "2", "CHIRP_SESSION_ID": "chirp-1"}).returncode

    def test_notify_01(self):
        """notifies through the handoff event without an environment override"""
        cls = type(self)
        cls.main_loop = self.loop("n-loop", "n1", report=True)
        self.box.commit_in(self.main_loop, "one")
        cls.first_head = self.box.git(self.main_loop, "rev-parse", "HEAD")
        self.write_and_route(self.main_loop, *IMPLEMENT)
        notes = self.box.notes()
        self.assertTrue(grep(notes, "^event=handoff action_required=unset "))
        self.assertNotIn("action_required=true", notes)

    def test_notify_02(self):
        """implementation handover names change, round, 7-character commit and the reviewer step"""
        self.notice(kind="implement", change="add-export", round="1", commit=self.first_head[:7],
                    cwd=str(self.main_loop), next_step="審查者")
        self.notice(next_step="1")

    def test_notify_03(self):
        """agent label comes from Xirp's tool, model and effort"""
        self.notice(agent="Claude / fake-model / high")

    def test_notify_04(self):
        """changes-required sends a review notice that the implementer was asked"""
        self.write_and_route(self.main_loop, *CHANGES)
        self.notice(kind="review", verdict="changes-required", round="1", next_step="實作者")

    def test_notify_05(self):
        """a later handover names round 2 and its commit"""
        self.box.commit_in(self.main_loop, "two")
        head = self.box.git(self.main_loop, "rev-parse", "HEAD")
        self.write_and_route(self.main_loop, *IMPLEMENT)
        self.notice(kind="implement", round="2", commit=head[:7], next_step="第 2 輪")

    def test_notify_06(self):
        """a pass with trigger ask is an attention notice to run handoff-finish"""
        self.write_and_route(self.main_loop, *PASS)
        self.notice(kind="attention", next_step="handoff-finish add-export")

    def test_notify_07(self):
        """a finish record sends a finish notice"""
        self.write_and_route(self.main_loop, *FINISH)
        self.notice(kind="finish")

    def test_notify_08(self):
        """notices follow the loop in order"""
        self.assertEqual(self.box.kinds(), "implement review implement attention finish")

    def test_notify_09(self):
        """an agent stopping again sends nothing new"""
        before = self.box.ncount()
        self.box.route_in(self.main_loop)
        self.assertEqual(self.box.ncount(), before)

    def test_notify_10(self):
        """a pass with trigger auto opens finish and sends a review notice"""
        path = self.loop("n-auto", "n2", trigger="auto", report=True)
        self.box.hw(path, *IMPLEMENT)
        self.write_and_route(path, *PASS)
        self.assertEqual((self.box.created(), self.box.kinds()), ("1", "review"), self.box.jl())
        self.notice(verdict="pass", next_step="收尾")

    def test_notify_11(self):
        """an unknown effort is left out of the agent label"""
        data = {"currentAgent": "codex", "model": "gpt-6.1-sol", "agentLaunchOptions": {"options": {"reasoning_effort": None}}}
        self.assertEqual(self.agent("a1", data), "Codex / gpt-6.1-sol")

    def test_notify_12(self):
        """Codex effort is read from reasoning_effort"""
        data = {"currentAgent": "codex", "model": "gpt-6.1-sol", "agentLaunchOptions": {"options": {"reasoning_effort": "xhigh"}}}
        self.assertEqual(self.agent("a2", data), "Codex / gpt-6.1-sol / xhigh")

    def test_notify_13(self):
        """the agent label shows the model in use, not the one requested at launch"""
        data = {"currentAgent": "claude", "model": "claude-sonnet-5-5", "requestedModel": "opus",
                "agentLaunchOptions": {"options": {"model": "opus", "effort": "high"}}}
        self.assertEqual(self.agent("a3", data), "Claude / claude-sonnet-5-5 / high")

    def test_notify_14(self):
        """agent values are passed as reported"""
        self.assertEqual(self.agent("a4", {"currentAgent": "codex", "model": "gpt_6*x"}), "Codex / gpt_6*x")

    def test_notify_15(self):
        """when Xirp cannot report the session the record is routed and notified without agent parts"""
        path = self.one_record("n-agent-a5", "a5", *IMPLEMENT)
        out = self.box.route_in(path, env={"T_SID": "missing-1"})
        self.assertEqual((out.returncode, self.box.created()), (0, "1"), out.stdout)
        self.notice(kind="implement", agent="")

    def test_notify_16(self):
        """the notice carries the native session id from the hook input"""
        path = self.one_record("n-sid", "n3", *IMPLEMENT)
        self.box.route_in(path, stdin=NATIVE_PAYLOAD)
        self.notice(session_id="native-1")

    def test_notify_17(self):
        """a manual foreground run routes the record and leaves out the agent and session label"""
        path = self.one_record("n-manual", "n5", *IMPLEMENT)
        self.box.run_entry("route", path, ("--foreground",),
                           {"HANDOFF_NOTIFY": FAKES / "notify.py", "HANDOFF_CREATE_WAIT": "2", "CHIRP_SESSION_ID": "chirp-1"},
                           stdin=NATIVE_PAYLOAD)
        self.assertEqual(self.box.created(), "1")
        self.notice(kind="implement", agent="", session_id="")

    def test_notify_18(self):
        """a failing notifier changes neither routing nor the exit status"""
        path = self.one_record("n-rc", "n4", *IMPLEMENT)
        out = self.box.route_in(path, env={"FAKE_NOTIFY_RC": "1"})
        self.assertEqual((out.returncode, self.box.created()), (0, "1"), out.stdout)
        self.assertTrue(self.box.routed(path, "01-implement.yaml"))

    def test_notify_19(self):
        """a blocked record is one attention notice with its note"""
        path = self.one_record("n-blocked", "s1", "--role", "implement", "--status", "blocked", "--head", "HEAD",
                               "--note", "need a decision")
        self.box.route_in(path)
        self.stopped(path, "need a decision", ".")

    def test_notify_20(self):
        """the round limit is one attention notice and the implementer gets no message"""
        path = self.loop("n-limit", "s2", rounds=1, report=True)
        self.box.hw(path, *IMPLEMENT)
        self.write_and_route(path, *CHANGES)
        self.assertEqual(self.box.msgs(), "")
        self.stopped(path, "上限", ".")

    def test_notify_21(self):
        """an unclean worktree is one attention notice"""
        path = self.one_record("n-dirty", "s3", *IMPLEMENT)
        (path / "wip.txt").write_text("wip\n")
        self.box.route_in(path)
        self.stopped(path, "未提交", ".")

    def test_notify_22(self):
        """a worktree at another head is one attention notice"""
        path = self.one_record("n-moved", "s4", *IMPLEMENT)
        self.box.commit_in(path, "moved")
        self.box.route_in(path)
        self.stopped(path, "HEAD", ".")

    def test_notify_23(self):
        """an unreadable record is one attention notice"""
        path = self.loop("n-unknown", "s5")
        head = self.box.git(path, "rev-parse", "HEAD")
        (path / HANDOFF / "01-review.yaml").write_text(
            f"change: add-export\nround: 1\nrole: review\nstatus: done\nverdict: weird\nhead: {head}\n")
        self.box.route_in(path)
        self.stopped(path, "01-review.yaml", ".")

    def test_notify_24(self):
        """a stopped finish is one attention notice with the reason and the retry command"""
        path = self.one_record("n-fblocked", "s6", "--role", "finish", "--status", "blocked", "--head", "HEAD",
                               "--note", "push rejected")
        self.box.route_in(path)
        self.stopped(path, "push rejected", "handoff-finish add-export")

    def test_notify_25(self):
        """a pass that completes the loop is notified once with the finish and cleanup commands"""
        path = self.one_record("n-ask", "s7", *PASS)
        self.box.route_in(path)
        self.stopped(path, "迴圈完成", "^要收尾請執行：handoff-finish add-export；不收尾時執行：handoff-cleanup add-export --yes$")

    def test_notify_26(self):
        """a refused automatic finish is one attention notice"""
        path = self.loop("n-refuse", "s8", "new", "auto")
        review = Path(f"{path}-review")
        self.box.commit_in(path, "one")
        self.write_and_route(path, *IMPLEMENT)
        self.box.wrpt(review)
        self.box.hw(review, *PASS)
        self.box.commit_in(path, "moved-on")
        self.box.route_in(review)
        self.assertEqual(self.box.created(), "1")
        self.stopped(review, "收尾", "handoff-finish add-export")

    def test_notify_27(self):
        """a message the reviewer did not get is one attention notice and stays unprocessed"""
        type(self).reviewer_retry = self.one_record("n-sendrev", "f1", *IMPLEMENT)
        loop = self.reviewer_retry / HANDOFF / "loop.yaml"
        self.box.lset(loop, "reviewer.session", "sess-r")
        self.box.lset(loop, "reviewer.worktree", self.reviewer_retry)
        self.send_failure(self.reviewer_retry, "01-implement.yaml", "審查者")

    def test_notify_28(self):
        """a retry that reaches the reviewer sends the message and the progress notice once"""
        self.received_after_retry(self.reviewer_retry, "sess-r", "implement", "01-implement.yaml")

    def test_notify_29(self):
        """a retried record's notice leaves out the agent and session label of whoever triggered the retry"""
        first = json.loads(self.box.jl().splitlines()[0])
        self.assertEqual(first.get("agent"), "Claude / fake-model / high")
        self.notice(agent="", session_id="")

    def test_notify_30(self):
        """a message the implementer did not get is one attention notice and stays unprocessed"""
        type(self).implementer_retry = self.one_record("n-sendimpl", "f2", *IMPLEMENT)
        self.box.hw(self.implementer_retry, *CHANGES)
        self.send_failure(self.implementer_retry, "02-review.yaml", "實作者")

    def test_notify_31(self):
        """a retry that reaches the implementer sends the message and the review notice once"""
        self.received_after_retry(self.implementer_retry, "impl-1", "review", "02-review.yaml")

    def test_notify_32(self):
        """a reviewer that cannot be opened is one attention notice and stays unprocessed"""
        type(self).open_retry = self.one_record("n-open", "f3", *IMPLEMENT)
        self.box.env["FAKE_PROJECT_PATH"] = str(self.box.tmp / "nowhere")
        self.box.route_in(self.open_retry)
        self.assertEqual(self.box.created(), "0")
        self.retryable(self.open_retry, "01-implement.yaml", "審查")

    def test_notify_33(self):
        """a later run opens the reviewer and sends the progress notice"""
        self.box.use_project(self.open_retry)
        self.box.route_in(self.open_retry)
        self.assertEqual((self.box.created(), self.box.kinds()), ("1", "attention implement"), self.box.jl())
        self.assertTrue(self.box.routed(self.open_retry, "01-implement.yaml"))

    def test_notify_34(self):
        """a review worktree that cannot be created is one attention notice and stays unprocessed"""
        type(self).create_retry = self.loop("n-wtfail", "f4", "new")
        self.box.hw(self.create_retry, *IMPLEMENT)
        Path(f"{self.create_retry}-review").touch()
        self.box.route_in(self.create_retry)
        self.assertEqual(self.box.created(), "0")
        self.retryable(self.create_retry, "01-implement.yaml", "worktree")

    def test_notify_35(self):
        """a later run creates the review worktree and opens the reviewer"""
        review = Path(f"{self.create_retry}-review")
        review.unlink()
        self.box.route_in(self.create_retry)
        self.assertEqual(self.box.created(), "1")
        self.assertTrue(review.is_dir())
        self.assertTrue(self.box.routed(self.create_retry, "01-implement.yaml"))

    def test_notify_36(self):
        """a review worktree that cannot be moved is one attention notice and stays unprocessed"""
        path = self.one_record("n-movefail", "f5", *IMPLEMENT)
        other = self.box.tmp / "n-not-a-worktree"
        self.box.lset(path / HANDOFF / "loop.yaml", "reviewer.session", "sess-r")
        self.box.lset(path / HANDOFF / "loop.yaml", "reviewer.worktree", other)
        other.mkdir()
        self.box.route_in(path)
        self.assertEqual(self.box.msgs(), "")
        self.retryable(path, "01-implement.yaml", "worktree")

    def test_notify_37(self):
        """a finish session that cannot be opened leaves the prepared finish worktree and the record unprocessed"""
        type(self).finish_path, type(self).finish_worktree = self.finish_retry("n-finretry", "f6")
        self.assertTrue(self.finish_worktree.is_dir())
        self.assertEqual((self.box.created(), self.box.kinds()), ("0", "attention"), self.box.jl())
        self.assertFalse(self.box.routed(self.finish_path, "02-review.yaml"))

    def test_notify_38(self):
        """a retry reuses that finish worktree, opens one finish session and sends one review notice"""
        self.box.use_project(self.finish_path)
        self.box.route_in(self.finish_path)
        self.assertEqual((self.box.created(), self.box.kinds()), ("1", "attention review"), self.box.jl())
        self.notice(verdict="pass")
        self.assertTrue(self.box.routed(self.finish_path, "02-review.yaml"))
        data = json.loads(read(self.box.state / "create-1.json"))
        self.assertEqual(data.get("placement"), {"kind": "directory", "path": str(self.finish_worktree)})

    def test_notify_39(self):
        """an unclean finish worktree is not reused and its content is kept"""
        path, finish = self.finish_retry("n-findirty", "f8")
        stray = finish / "stray.txt"
        stray.write_text("mine\n")
        self.box.use_project(path)
        self.box.route_in(path)
        self.assertEqual((self.box.created(), read(stray).rstrip("\n")), ("0", "mine"))
        self.assertFalse(self.box.routed(path, "02-review.yaml"))

    def test_notify_40(self):
        """an unclean reused review worktree stops for the user without opening the reviewer"""
        type(self).dirty_review = self.loop("n-revretry", "f7", "new")
        self.box.hw(self.dirty_review, *IMPLEMENT)
        self.box.env["FAKE_PROJECT_PATH"] = str(self.box.tmp / "nowhere")
        self.box.route_in(self.dirty_review)
        review = Path(f"{self.dirty_review}-review")
        head = self.box.git(review, "rev-parse", "HEAD")
        stray = review / "stray.txt"
        stray.write_text("keep me\n")
        self.box.use_project(self.dirty_review)
        self.box.route_in(self.dirty_review)
        self.assertEqual((self.box.created(), self.box.kinds(), read(stray).rstrip("\n"),
                          self.box.git(review, "rev-parse", "HEAD")), ("0", "attention attention", "keep me", head))
        self.notice(detail="未提交")
        self.assertTrue(self.box.routed(self.dirty_review, "01-implement.yaml"))

    def test_notify_41(self):
        """that stop is not notified again"""
        before = self.box.ncount()
        self.box.route_in(self.dirty_review)
        self.assertEqual((self.box.ncount(), self.box.created()), (before, "0"))

    def test_notify_42(self):
        """without a notification hook nothing is sent, records are processed and the reviewer is opened"""
        cases = (("ask", "u1", "review", PASS),
                 ("blocked", "u2", "implement", ("--role", "implement", "--status", "blocked", "--head", "HEAD", "--note", "x")),
                 ("impl", "u3", "implement", IMPLEMENT))
        results = []
        for name, state, kind, args in cases:
            repo = self.one_record(f"n-none-{name}", state, *args)
            results.append((repo, self.box.state, kind, self.route_none(repo)))
        for repo, state, kind, rc in results:
            self.assertEqual(rc, 0, repo)
            self.assertFalse((state / "notified").exists(), repo)
            self.assertTrue(self.box.routed(repo, f"01-{kind}.yaml"), repo)
        self.assertEqual(self.box.created(), "1")
