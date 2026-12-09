"""The starter of a loop (add-handoff-blocked-routing): handoff-start records the agent session that ran it, and routing
sends that session one report when a stage's blocked or the workflow's end says starter."""
import subprocess
import unittest
from pathlib import Path

from handoffcases import Sandbox, grep, read
from handoff_runtime import kvfile

HANDOFF = Path(".agent-handoff/add-export")
IMPLEMENT = ("--role", "implement", "--status", "done", "--head", "HEAD")
PASS = ("--role", "review", "--status", "done", "--head", "HEAD", "--report", "r.md")
STAGES = ("implement", "review")


class StartCases(unittest.TestCase):
    """handoff-start records the starter only for an agent session, and the stage and workflow targets."""

    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.addClassCleanup(cls.box.close)

    def start(self, name, env=None, workflows=None):
        main = self.box.tmp / name
        self.box.new_project(main)
        self.box.use_project(main)
        self.box.fresh_state(name)
        self.box.author_term("tS", "claude", main)
        self.box.author_term("tP", "zsh", main)
        if workflows is not None:
            (main / ".agent-handoff/workflows.yaml").write_text(workflows, encoding="utf-8")
        out = self.box.start_in(main, "add-export", env=env, stderr=subprocess.STDOUT)
        self.assertEqual(out.returncode, 0, out.stdout)
        return kvfile.load(str(Path(f"{main}-add-export") / HANDOFF / "loop.yaml"))

    def test_agent_session(self):
        """run from a Herdr app terminal running claude: loop.yaml records it, and the built-in targets"""
        loop = self.start("starter-agent", env={"HC_TERMINAL_ID": "tS"})
        self.assertEqual((loop.value("starter.session"), loop.value("starter_template.host"),
                          loop.value("starter_template.harness")), ("tS", "herdr-app", "claude"))
        self.assertEqual([loop.value("stage_%s.blocked" % s) for s in STAGES] + [loop.value("workflow_end")],
                         ["starter"] * 3)

    def test_plain_shell_or_no_host(self):
        """run from a shell in a Herdr app terminal, or outside any host: no starter"""
        for name, env in (("starter-shell", {"HC_TERMINAL_ID": "tP"}), ("starter-nohost", None)):
            with self.subTest(name):
                loop = self.start(name, env=env)
                self.assertEqual((loop.section("starter"), loop.section("starter_template")), ({}, {}))

    def test_workflow_without_targets(self):
        """a project workflows.yaml without blocked and end writes neither"""
        text = read(Path(__file__).resolve().parents[2] / "template/common/skills/agent-handoff/workflows.example.yaml")
        text = "\n".join(l for l in text.splitlines() if "blocked:" not in l and "end: starter" not in l) + "\n"
        loop = self.start("starter-nokeys", env={"HC_TERMINAL_ID": "tS"}, workflows=text)
        self.assertEqual(loop.value("starter.session"), "tS")
        self.assertEqual([loop.get("stage_%s.blocked" % s) for s in STAGES] + [loop.get("workflow_end")], [None] * 3)


class RouteBase(unittest.TestCase):
    """Routing messages the starter once per record, beside the user's notice."""

    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.addClassCleanup(cls.box.close)

    def loop(self, name, *, auto=False, rounds=3, blocked="starter", end="starter", host="herdr-app", program="claude"):
        path = self.box.tmp / name
        self.box.new_loop(path, "shared", "auto" if auto else "ask", rounds)
        self.box.use_project(path)
        self.box.fresh_state(name)
        y = path / HANDOFF / "loop.yaml"
        for s in STAGES + (("finish",) if auto else ()):
            if blocked:
                self.box.lset(y, "stage_%s.blocked" % s, blocked)
        if end:
            self.box.lset(y, "workflow_end", end)
        if host:
            session = {"herdr-app": "tS", "herdr": "w1:p1", "xirp": "x-9"}[host]
            self.box.lset(y, "starter.session", session)
            self.box.lset(y, "starter_template.host", host)
            self.box.lset(y, "starter_template.harness", "claude")
            if host == "herdr-app" and program:
                self.box.author_term("tS", program, path)
            if host == "herdr":
                self.box.lset(y, "starter.herdr_session", "default")
                (self.box.state / "herdr/pane-w1:p1").write_text(program + "\n")
        self.box.rpt(path)
        return path

    def sends(self):
        return "\n".join(grep(self.box.hc_sends(), "^tS\t"))

    def log(self, path):
        return read(path / HANDOFF / "routing.log")

    def blocked_record(self, path, note="needs a decision on D7"):
        self.box.hw(path, "--role", "implement", "--status", "blocked", "--head", "HEAD", "--note", note)
        self.box.route_in(path)

    def assert_once(self, path, text=None):
        sends = self.sends()
        self.assertEqual(len(sends.splitlines()), 1, sends + "\n" + self.log(path))
        self.assertEqual(self.log(path).count("starter:messaged:tS"), 1, self.log(path))
        for t in text or ():
            self.assertIn(t, sends)
        return sends

    def assert_none(self, path):
        self.assertEqual(self.sends(), "", self.log(path))
        self.assertNotIn("starter:messaged", self.log(path))


class RouteBlockedCases(RouteBase):
    """Blocked records, delivered hand-offs and stopped completions."""

    def test_blocked_record(self):
        """a blocked implement record messages the starter once with change, round, commit, note, next and loop dir;
        the user is notified"""
        path = self.loop("st-blocked")
        head = self.box.git(path, "rev-parse", "HEAD")[:7]
        self.blocked_record(path)
        self.assert_once(path, ("add-export", "1", head, "needs a decision on D7", "處理後請 Agent 寫新的交件單",
                                str(path / HANDOFF)))
        self.assertEqual(self.box.kinds(), "attention")
        self.box.route_in(path)
        self.assert_once(path)

    def test_delivered_handoff(self):
        """an implement record handed to the reviewer sends the starter nothing"""
        path = self.loop("st-delivered")
        self.box.hw(path, *IMPLEMENT)
        self.box.route_in(path)
        self.assertEqual(self.box.created(), "1")
        self.assert_none(path)

    def test_stopped_completion_follows_blocked(self):
        """a pass or finish/done stopped by a dirty worktree, a HEAD mismatch or a Pi mismatch follows blocked"""
        for why in ("dirty", "head", "pi", "finish-dirty"):
            for blocked, end, want in (("starter", "user", 1), ("user", "starter", 0)):
                name = "st-stop-%s-%s" % (why, blocked)
                with self.subTest(name):
                    path = self.loop(name, blocked=blocked, end=end, auto=why == "finish-dirty")
                    if why == "pi":
                        y = path / HANDOFF / "loop.yaml"
                        for k, v in (("harness", "pi"), ("provider", "openai-codex"), ("model", "gpt-6.2-sol"),
                                     ("effort", "high"), ("billing", "subscription")):
                            self.box.lset(y, "template_review." + k, v)
                    if why == "finish-dirty":
                        self.box.hw(path, "--role", "finish", "--status", "done", "--head", "HEAD")
                    else:
                        self.box.hw(path, *IMPLEMENT)
                        self.box.hw(path, *PASS)
                    if why.endswith("dirty"):
                        (path / "dirty.txt").write_text("x\n")
                    elif why == "head":
                        self.box.commit_in(path, "moved")
                    self.box.route_in(path)
                    self.assertRegex(self.log(path), "action=user:(unclean-worktree|unclean-head|pi-mismatch)")
                    if want:
                        self.assert_once(path)
                    else:
                        self.assert_none(path)

class RouteCompletionCases(RouteBase):
    """Completion, the round limit and retried deliveries."""

    def test_round_limit(self):
        """changes-required at the round limit messages the starter with the report's absolute path"""
        path = self.loop("st-limit", rounds=1)
        self.box.hw(path, *IMPLEMENT)
        self.box.route_in(path)
        self.box.hw(path, "--role", "review", "--status", "failure", "--head", "HEAD",
                    "--report", "r.md")
        self.box.route_in(path)
        self.assertIn("user:round-limit", self.log(path))
        self.assert_once(path, (str(path / "r.md"), "上限"))

    def test_undelivered_then(self):
        """one record going retry→retry, retry→delivered, or retry→stop messages the starter once"""
        for then in ("retry", "delivered", "stop"):
            with self.subTest(then):
                path = self.loop("st-retry-" + then)
                (self.box.state / "create-fail").touch()
                self.box.hw(path, *IMPLEMENT)
                self.box.route_in(path)
                self.assertIn("review:open-failed", self.log(path))
                self.assert_once(path)
                if then == "delivered":
                    (self.box.state / "create-fail").unlink()
                elif then == "stop":
                    (path / "dirty.txt").write_text("x\n")
                self.box.route_in(path)
                self.assert_once(path)
                if then == "stop":
                    self.assertIn("user:unclean-worktree", self.log(path))
                    self.assertEqual(self.box.kinds(), "attention attention")

    def test_completion(self):
        """a passing review to end, or finish/done, follows end and not blocked"""
        for name, kw, want in (("st-pass", {"blocked": "user"}, 1), ("st-pass-user", {"end": "user"}, 0),
                               ("st-done", {"auto": True, "blocked": "user"}, 1),
                               ("st-done-user", {"auto": True, "end": "user"}, 0)):
            with self.subTest(name):
                path = self.loop(name, **kw)
                if kw.get("auto"):
                    self.box.hw(path, "--role", "finish", "--status", "done", "--head", "HEAD")
                else:
                    self.box.hw(path, *IMPLEMENT)
                    self.box.hw(path, *PASS)
                self.box.route_in(path)
                self.assertRegex(self.log(path), "action=end ")
                if want:
                    self.assert_once(path, ("迴圈完成",))
                else:
                    self.assert_none(path)

class RouteHostCases(RouteBase):
    """Which starters are messaged on each host, and stages that name the user."""

    def test_stage_says_user(self):
        """blocked: user, no blocked key, or no starter: only the user is notified"""
        for name, kw in (("st-user", {"blocked": "user"}), ("st-nokey", {"blocked": "", "end": ""}),
                         ("st-nostarter", {"host": ""})):
            with self.subTest(name):
                path = self.loop(name, **kw)
                self.blocked_record(path)
                self.assert_none(path)
                self.assertEqual(self.box.kinds(), "attention")

    def test_working_herdr_app(self):
        """a working Herdr app starter gets the one attempt: the user is notified and the record is routed once"""
        path = self.loop("st-working")
        (self.box.state / "hc/working-tS").touch()
        self.blocked_record(path)
        self.box.route_in(path)
        self.assert_once(path)
        self.assertEqual(self.box.kinds(), "attention")
        self.assertTrue(self.box.routed(path, "01-implement.yaml"))

    def test_not_messaged(self):
        """a closed starter, another program, or a starter at a dialog (blocked) is not messaged; the user is notified
        and the record is routed once"""
        for name, kw, switch in (("st-closed", {"program": ""}, None), ("st-other", {"program": "codex"}, None),
                                 ("st-dialog", {}, "hc/blocked")):
            with self.subTest(name):
                path = self.loop(name, **kw)
                if switch:
                    (self.box.state / switch).touch()
                self.blocked_record(path)
                self.box.route_in(path)
                self.assertEqual(self.sends(), "")
                self.assertEqual(self.log(path).count("starter:not-messaged:tS:"), 1, self.log(path))
                self.assertEqual(self.box.kinds(), "attention")
                self.assertTrue(self.box.routed(path, "01-implement.yaml"))

    def test_herdr_and_xirp(self):
        """a herdr or Xirp starter gets the one attempt, working or not, and the host's result is logged"""
        path = self.loop("st-herdr", host="herdr")
        (self.box.state / "herdr/working-w1:p1").touch()
        self.blocked_record(path)
        self.box.route_in(path)
        self.assertEqual(len(grep(self.box.herdr_prompts(), "^w1:p1\t")), 1)
        self.assertEqual(self.log(path).count("starter:messaged:w1:p1"), 1, self.log(path))
        path = self.loop("st-xirp", host="xirp")
        self.blocked_record(path)
        self.assertEqual(len(grep(self.box.msgs(), "^x-9\t")), 1)
        self.assertIn("starter:messaged:x-9", self.log(path))
        path = self.loop("st-xirp-fail", host="xirp")
        (self.box.state / "msg-fail").touch()
        self.blocked_record(path)
        self.box.route_in(path)
        self.assertEqual(self.log(path).count("starter:not-messaged:x-9:"), 1, self.log(path))
        self.assertEqual(self.box.kinds(), "attention")


if __name__ == "__main__":
    unittest.main()
