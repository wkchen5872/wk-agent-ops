import json
import subprocess
import unittest
from pathlib import Path

from handoffcases import Sandbox, grep, read
from handoff_runtime import kvfile

LOOP = ".agent-handoff/add-export/loop.yaml"
IMPLEMENT = ("--role", "implement", "--status", "done", "--head", "HEAD")
REVIEW = ("--role", "review", "--head", "HEAD")
FINISH = ("--role", "finish", "--status", "done", "--head", "HEAD")


class FinishCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.addClassCleanup(cls.box.close)

    def setup_loop(self, name, state, *, mode="shared", verdict="pass", status="done", retry=None, commit=True):
        path = self.box.tmp / f"fin-{name}"
        self.box.new_loop(path)
        if mode != "shared":
            self.box.lset(path / LOOP, "finish_template.worktree", mode)
        self.box.rpt(path)
        if commit:
            with (path / ".git/info/exclude").open("a") as stream:
                stream.write("/l.tmp\n")
            self.box.commit_in(path, "impl")
        self.box.hw(path, *IMPLEMENT)
        self.box.hw(path, *REVIEW, "--status", status, "--verdict", verdict, "--report", "r.md")
        if retry is not None:
            self.box.commit_in(path, "before-archive")
            self.box.lset(path / LOOP, "finish.session", retry)
            self.box.hw(path, "--role", "finish", "--status", "blocked", "--head", "HEAD",
                        "--note", "step 3: spec sync failed")
        self.box.use_project(path)
        self.box.fresh_state(state)
        return path

    def finish(self, path):
        return self.box.finish_in(path, "add-export", stderr=subprocess.STDOUT)

    def replace(self, path, *args, env=None):
        return self.box.role_in(path, "add-export", "finish", "claude:sonnet:high", *args,
                                env=env, stderr=subprocess.STDOUT)

    def created(self):
        return json.loads(read(self.box.state / "create-1.json"))

    def config(self, path, key):
        return kvfile.load(str(path / LOOP)).value(key)

    def refused(self, path, pattern):
        out = self.finish(path)
        self.assertNotEqual(out.returncode, 0, out.stdout)
        self.assertEqual(self.box.created(), "0", out.stdout)
        self.assertTrue(grep(out.stdout, pattern), out.stdout)

    def legacy(self, phase, field):
        label = f"{phase}-{field}"
        path = self.setup_loop(f"legacy-{label}", f"f-legacy-{label}", retry="fin-9" if phase == "retry" else None)
        loop = path / LOOP
        self.box.lset(loop, "finish_template.worktree", "new")
        expected = self.add_legacy(loop, field)
        before = read(loop)
        out = self.finish(path)
        self.assertNotEqual(out.returncode, 0, out.stdout)
        self.assertEqual((self.box.created(), self.box.msgs(), Path(f"{path}-finish").is_dir(), read(loop)),
                         ("0", "", False, before), out.stdout)
        self.assertEqual(self.box.git(path, "branch", "--show-current"), "feature/add-export", out.stdout)
        self.assertIn(str(loop), out.stdout)
        self.assertIn(expected, out.stdout)

    def add_legacy(self, loop, field):
        if field == "prompt":
            self.box.lset(loop, "finish_template.prompt", "$openspec-commit {change} {delivery}")
            return "{delivery}"
        self.box.lset(loop, "finish_template.delivery" if field == "template" else "finish.delivery", "local")
        return "finish.delivery"

    def legacy_replace(self, field):
        path = self.setup_loop(f"replace-legacy-{field}", f"f-replace-legacy-{field}")
        self.finish(path)
        loop = path / LOOP
        expected = self.add_legacy(loop, field)
        before = read(loop)
        out = self.replace(path, "--worktree", "new", "--replace")
        self.assertNotEqual(out.returncode, 0, out.stdout)
        self.assertEqual((self.box.created(), self.box.deleted(), self.box.msgs(),
                          Path(f"{path}-finish").is_dir(), read(loop)), ("1", "", "", False, before), out.stdout)
        self.assertIn(expected, out.stdout)

    def archive_files(self):
        return tuple((path / LOOP).read_bytes() for path in (self.archived, self.archive_worktree))

    def host_snapshot(self):
        return {path.relative_to(self.box.state): path.read_bytes() if path.is_file() else None
                for path in self.box.state.rglob("*")}

    def moved_refused(self, path, pattern):
        out = self.replace(path, "--worktree", "new", "--replace")
        self.assertNotEqual(out.returncode, 0, out.stdout)
        self.assertEqual(self.box.created(), "0", out.stdout)
        self.assertFalse(Path(f"{path}-finish").is_dir(), out.stdout)
        self.assertTrue(grep(out.stdout, pattern), out.stdout)

    def test_finish_01(self):
        """a current passing review opens one finish session"""
        path = self.setup_loop("ok", "f1")
        out = self.finish(path)
        data = self.created()
        self.assertEqual((out.returncode, self.box.created(), data.get("worktreePath"), data.get("customName"),
                          self.config(path, "finish.session")), (0, "1", str(path), "codex - finish - add-export", "sess-1"),
                         out.stdout)

    def test_finish_review_flow_complete(self):
        """in a coding-review-flow loop handoff-finish opens the finish stage's role, and its finish/done record leaves
        the loop complete for cleanup"""
        path = self.setup_loop("review-flow", "f1w")
        self.assertEqual(self.config(path, "workflow"), "coding-review-flow")
        out = self.finish(path)
        self.assertEqual((out.returncode, self.box.created()), (0, "1"), out.stdout)
        self.box.hw(path, *FINISH)
        plan = self.box.hclean(path, "add-export", stderr=subprocess.STDOUT)
        self.assertEqual(plan.returncode, 0, plan.stdout)

    def test_finish_unrecordable_opens_nothing(self):
        """a finish that cannot be recorded in loop.yaml is not opened, and cleanup still sees no running finish
        (codex-add-handoff-workflows-r03/F-01)"""
        path = self.setup_loop("readonly", "f1ro")
        loop_dir = (path / LOOP).parent
        loop_dir.chmod(0o555)
        try:
            out = self.finish(path)
        finally:
            loop_dir.chmod(0o755)
        self.assertNotEqual(out.returncode, 0, out.stdout)
        self.assertEqual(self.box.created(), "0", out.stdout)
        self.assertIn("loop.yaml", out.stdout)
        self.assertEqual(self.config(path, "finish.session"), "")

    def test_finish_02(self):
        """a template without profile sends no Codex profile"""
        agent = self.created().get("agent")
        options = agent.get("options") if agent is not None else None
        if options is not None:
            self.assertIsInstance(options, dict)
            self.assertNotIn("profile", options)

    def test_finish_03(self):
        """a Codex template profile is passed to the new session"""
        path = self.setup_loop("profile", "f1p")
        self.box.lset(path / LOOP, "finish_template.profile", '"handoff-net"')
        out = self.finish(path)
        self.assertEqual((out.returncode, self.created()["agent"]["options"].get("profile")), (0, "handoff-net"), out.stdout)

    def test_finish_04(self):
        """a second handoff-finish reuses the open finish session"""
        path = self.setup_loop("again", "f1r")
        self.finish(path)
        out = self.finish(path)
        self.assertEqual((out.returncode, self.box.created(), self.config(path, "finish.session")), (0, "1", "sess-1"), out.stdout)
        self.assertTrue(grep(out.stdout, "already open.*sess-1"), out.stdout)

    def test_finish_05(self):
        """a recorded finish session that is gone is replaced by a new one"""
        path = self.setup_loop("gone", "f1g")
        self.box.lset(path / LOOP, "finish.session", "missing-3")
        out = self.finish(path)
        self.assertEqual((out.returncode, self.box.created(), self.config(path, "finish.session")), (0, "1", "sess-1"), out.stdout)

    def test_finish_06(self):
        """refuses a changes-required review"""
        self.refused(self.setup_loop("cr", "f2", verdict="changes-required", commit=False), "changes-required")

    def test_finish_07(self):
        """refuses a blocked pass"""
        self.refused(self.setup_loop("blocked", "f3", status="blocked", commit=False), "blocked")

    def test_finish_08(self):
        """refuses a pass after a new commit and names both commits"""
        path = self.setup_loop("moved", "f4")
        head = self.box.git(path, "rev-parse", "HEAD")
        self.box.commit_in(path, "later")
        self.refused(path, head)

    def test_finish_09(self):
        """refuses a pass superseded by a new implement record"""
        path = self.setup_loop("superseded", "f5")
        self.box.hw(path, *IMPLEMENT)
        self.refused(path, "implement")

    def test_finish_10(self):
        """refuses when the worktree has uncommitted changes"""
        path = self.setup_loop("dirty", "f6")
        (path / "dirty.txt").write_text("x\n")
        self.refused(path, "uncommitted")

    def test_finish_11(self):
        """refuses when the loop already finished"""
        path = self.setup_loop("done", "f7")
        self.box.hw(path, *FINISH)
        self.refused(path, "finish")

    def test_finish_12(self):
        """a blocked finish is retried by messaging the existing finish session"""
        path = self.setup_loop("retry", "f11", retry="fin-9")
        out = self.finish(path)
        self.assertEqual((out.returncode, self.box.created()), (0, "0"), out.stdout)
        self.assertTrue(grep(self.box.msgs(), "^fin-9"), out.stdout)
        self.assertTrue(grep("\n".join(grep(self.box.msgs(), "fin-9")), "--role finish"), out.stdout)

    def test_finish_13(self):
        """the finish retry message keeps tasks pending final acceptance unticked without asking"""
        message = "\n".join(grep(self.box.msgs(), "fin-9"))
        self.assertIn("尚待最後驗收", message)
        self.assertIn("保持未勾選", message)

    def test_finish_14(self):
        """an unarchived blocked finish asks to run openspec-commit again"""
        self.assertIn("重新執行 openspec-commit add-export", "\n".join(grep(self.box.msgs(), "^fin-9")))

    def test_finish_15(self):
        """a blocked finish whose session is gone opens a new finish session"""
        path = self.setup_loop("retry-gone", "f12", retry="missing-7")
        out = self.finish(path)
        self.assertEqual((out.returncode, self.box.created(), self.config(path, "finish.session")), (0, "1", "sess-1"), out.stdout)

    def test_finish_16(self):
        """a clean archived finish worktree refuses retry and directs the user to manual completion"""
        cls = type(self)
        cls.archived = self.setup_loop("retry-archived", "f16")
        loop = self.archived / LOOP
        self.box.lset(loop, "finish_template.worktree", "new")
        self.finish(self.archived)
        cls.archive_worktree = Path(f"{self.archived}-finish")
        (self.archive_worktree / "openspec/changes/archive").mkdir()
        self.box.git(self.archive_worktree, "mv", "openspec/changes/add-export", "openspec/changes/archive/add-export")
        self.box.git(self.archive_worktree, "commit", "-qm", "archive")
        self.box.hw(self.archive_worktree, "--role", "finish", "--status", "blocked", "--head", "HEAD",
                    "--note", "step 5: doc-updater stopped")
        before = read(loop)
        out = self.finish(self.archived)
        self.assertNotEqual(out.returncode, 0, out.stdout)
        self.assertEqual((self.box.created(), self.box.msgs(), read(loop)), ("1", "", before), out.stdout)
        self.assertIn("handoff-cleanup add-export --abandon", out.stdout)

    def test_finish_17(self):
        """the archived replacement fixture has a clean separate finish worktree, open session and retry claim"""
        cls = type(self)
        cls.claim = (self.archived / LOOP).with_name(".finish-retry-03-finish.yaml")
        self.claim.mkdir()
        self.assertTrue((self.archived / "openspec/changes/add-export").is_dir())
        self.assertTrue((self.archive_worktree / "openspec/changes/archive/add-export").is_dir())
        self.assertEqual(self.config(self.archive_worktree, "finish.session"), "sess-1")
        self.assertEqual(self.box.git(self.archive_worktree, "status", "--porcelain"), "")
        cls.archive_snapshot = self.archive_files()
        cls.host_before = self.host_snapshot()
        cls.worktrees = self.box.git(self.archived, "worktree", "list", "--porcelain")

    def test_finish_18(self):
        """an archived finish replacement refuses and directs the user to manual completion"""
        out = self.replace(self.archived, "--worktree", "new", "--replace")
        self.assertEqual(out.returncode, 1, out.stdout)
        self.assertIn("Complete the remaining steps by hand", out.stdout)
        self.assertIn("handoff-cleanup add-export --abandon", out.stdout)
        self.assertNotIn("retry with: handoff-finish", out.stdout)

    def test_finish_19(self):
        """an archived finish replacement leaves the fake host state unchanged"""
        self.assertEqual(self.host_snapshot(), self.host_before)

    def test_finish_20(self):
        """an archived finish replacement leaves both loop copies unchanged"""
        self.assertEqual(self.archive_files(), self.archive_snapshot)

    def test_finish_21(self):
        """an archived finish replacement leaves the retry claim in place"""
        self.assertTrue(self.claim.is_dir())

    def test_finish_22(self):
        """an archived finish replacement leaves the worktrees in place"""
        self.assertEqual(self.box.git(self.archived, "worktree", "list", "--porcelain"), self.worktrees)

    def test_finish_23(self):
        """an archived finish with a recorded session gives manual guidance even without --replace"""
        out = self.replace(self.archived)
        self.assertEqual(out.returncode, 1, out.stdout)
        self.assertIn("handoff-cleanup add-export --abandon", out.stdout)

    def test_finish_24(self):
        """the archived fixture also supports a finish with no recorded session"""
        for path in (self.archived, self.archive_worktree):
            self.box.lset(path / LOOP, "finish.session", "")
        type(self).archive_snapshot = self.archive_files()

    def test_finish_25(self):
        """an archived finish with no recorded session refuses a template change"""
        out = self.replace(self.archived)
        self.assertEqual(out.returncode, 1, out.stdout)
        self.assertIn("handoff-cleanup add-export --abandon", out.stdout)

    def test_finish_26(self):
        """an archived finish with no recorded session leaves both loop copies unchanged"""
        self.assertEqual(self.archive_files(), self.archive_snapshot)

    def test_finish_27(self):
        """first finish refuses legacy delivery before touching the session, loop or worktree"""
        self.legacy("first", "delivery")

    def test_finish_28(self):
        """first finish refuses legacy prompt before touching the session, loop or worktree"""
        self.legacy("first", "prompt")

    def test_finish_29(self):
        """retry finish refuses legacy delivery before touching the session, loop or worktree"""
        self.legacy("retry", "delivery")

    def test_finish_30(self):
        """retry finish refuses legacy prompt before touching the session, loop or worktree"""
        self.legacy("retry", "prompt")

    def test_finish_31(self):
        """a blocked finish is not retried with uncommitted changes"""
        path = self.setup_loop("retry-dirty", "f13", retry="fin-9")
        (path / "dirty.txt").write_text("x\n")
        self.refused(path, "uncommitted")

    def test_finish_32(self):
        """a finished loop is not retried"""
        path = self.setup_loop("retry-done", "f14", retry="fin-9")
        self.box.hw(path, *FINISH)
        self.refused(path, "finish")

    def test_finish_33(self):
        """a blocked finish is not retried when HEAD does not build on the passing review"""
        path = self.setup_loop("retry-off", "f15", retry="fin-9")
        self.box.git(path, "checkout", "-q", "--orphan", "other")
        self.box.git(path, "commit", "-qm", "unrelated", "--allow-empty")
        self.box.hw(path, "--role", "finish", "--status", "blocked", "--head", "HEAD", "--note", "again")
        self.refused(path, "pass")

    def test_finish_34(self):
        """finish replacement refuses legacy template without closing the old session or rewriting loop.yaml"""
        self.legacy_replace("template")

    def test_finish_35(self):
        """finish replacement refuses legacy delivery without closing the old session or rewriting loop.yaml"""
        self.legacy_replace("delivery")

    def test_finish_36(self):
        """finish replacement refuses legacy prompt without closing the old session or rewriting loop.yaml"""
        self.legacy_replace("prompt")

    def test_finish_37(self):
        """a blocked finish whose role is replaced opens a new finish session with the finish prompt"""
        path = self.setup_loop("replace-blocked", "f17", retry="fin-9")
        self.finish(path)
        out = self.replace(path, "--replace")
        data = self.created()
        self.assertEqual((out.returncode, self.box.deleted(), self.box.created(), self.config(path, "finish.session"),
                          data["agent"].get("agentName"), data.get("customName")),
                         (0, "fin-9", "1", "sess-1", "claude", "claude - finish - add-export"), out.stdout)
        self.assertRegex(data["goal"], "openspec-commit add-export")
        self.assertTrue(grep(read((path / LOOP).with_name("routing.log")), "finish.yaml action=finish:opened:sess-1"), out.stdout)

    def test_finish_38(self):
        """a finish session opened for a passing review is replaced by a new one"""
        path = self.setup_loop("replace-open", "f18")
        self.finish(path)
        out = self.replace(path, "--replace")
        self.assertEqual((out.returncode, self.box.deleted(), self.box.created(), self.config(path, "finish.session")),
                         (0, "sess-1", "2", "sess-2"), out.stdout)

    def test_finish_39(self):
        """a passing review whose finish has not opened only changes the finish role"""
        path = self.setup_loop("replace-pass", "f19")
        out = self.replace(path, "--replace")
        self.assertEqual((out.returncode, self.box.created(), self.config(path, "finish_template.harness")),
                         (0, "0", "claude"), out.stdout)

    def test_finish_40(self):
        """a blocked shared finish moved to its own worktree resumes there on the feature branch (codex-role-review-r01/F-08)"""
        path = self.setup_loop("replace-move", "f20", retry="fin-9")
        head = self.box.git(path, "rev-parse", "HEAD")
        out = self.replace(path, "--worktree", "new", "--replace")
        finish = Path(f"{path}-finish")
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertTrue(finish.is_dir(), out.stdout)
        self.assertEqual(self.box.git(finish, "branch", "--show-current"), "feature/add-export")
        self.assertEqual(self.box.git(finish, "rev-parse", "HEAD"), head)
        self.assertEqual((self.config(path, "finish.worktree"), self.box.created(), self.created().get("worktreePath")),
                         (str(finish), "1", str(finish)), out.stdout)

    def test_finish_41(self):
        """a finish that cannot open after a replacement sends one attention notice"""
        path = self.setup_loop("replace-fail", "f21", retry="fin-9")
        flag = self.box.state / "create-fail"
        flag.touch()
        before = self.box.ncount()
        out = self.replace(path, "--replace")
        flag.unlink()
        self.assertNotEqual(out.returncode, 0, out.stdout)
        self.assertEqual(self.box.ncount() - before, 1, self.box.jl())
        self.assertTrue(self.box.jt(lambda event: event.get("kind") == "attention"), self.box.jl())
        self.assertIn("handoff-finish add-export", out.stdout)

    def test_finish_42(self):
        """a blocked finish is not moved onto a feature branch tip other than its commit (codex-role-review-r02/F-08)"""
        path = self.setup_loop("move-tip", "f22", retry="fin-9")
        self.box.git(path, "checkout", "-q", "--detach")
        self.box.git(path, "branch", "-f", "feature/add-export", "HEAD~1")
        self.moved_refused(path, "feature/add-export")

    def test_finish_43(self):
        """a blocked finish is not moved from a worktree that no longer holds its commit (codex-role-review-r03/F-08)"""
        path = self.setup_loop("move-back", "f25", retry="fin-9")
        self.box.git(path, "reset", "-q", "--hard", "HEAD~1")
        self.moved_refused(path, "blocked finish")

    def test_finish_44(self):
        """a finish worktree that checked out another commit is not opened (codex-role-review-r03/F-08)"""
        path = self.setup_loop("move-race", "f26", retry="fin-9")
        env = {"PATH": f"{self.box.gitshim}:{self.box.fake_path}", "FAKE_GIT_MOVE_TO": self.box.git(path, "rev-parse", "HEAD~2")}
        out = self.replace(path, "--worktree", "new", "--replace", env=env)
        self.assertNotEqual(out.returncode, 0, out.stdout)
        self.assertEqual(self.box.created(), "0", out.stdout)
        self.assertIn("not opened", out.stdout)

    def test_finish_45(self):
        """a pass in the separate review worktree lets A finish"""
        path = self.box.tmp / "fin-sep"
        self.box.new_loop(path, "new")
        self.box.use_project(path)
        self.box.fresh_state("f8")
        review = Path(f"{path}-review")
        self.box.commit_in(path, "impl")
        self.box.hw(path, *IMPLEMENT)
        self.box.route_in(path)
        (report := review / "rv/r.md").parent.mkdir()
        report.write_text("ok\n")
        common = Path(self.box.git(review, "rev-parse", "--path-format=absolute", "--git-common-dir"))
        with (common / "info/exclude").open("a") as stream:
            stream.write("/rv/\n")
        self.box.hw(review, *REVIEW, "--status", "done", "--verdict", "pass", "--report", "rv/r.md")
        out = self.finish(path)
        self.assertEqual((out.returncode, self.box.created()), (0, "2"), out.stdout)

    def test_finish_46(self):
        """finish worktree new detaches A at the head and opens the finish session on the branch"""
        path = self.setup_loop("new", "f9", mode="new")
        head = self.box.git(path, "rev-parse", "HEAD")
        out = self.finish(path)
        finish = Path(f"{path}-finish")
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertTrue(finish.is_dir(), out.stdout)
        self.assertEqual(self.box.git(finish, "branch", "--show-current"), "feature/add-export")
        self.assertEqual(self.box.git(finish, "rev-parse", "HEAD"), head)
        self.assertEqual(self.box.git(path, "branch", "--show-current"), "")
        self.assertEqual(self.box.git(path, "rev-parse", "HEAD"), head)
        self.assertTrue((path / "work.txt").is_file())
        self.assertEqual((self.created().get("worktreePath"), self.config(path, "finish.worktree")), (str(finish), str(finish)))

    def test_finish_47(self):
        """finish worktree new does nothing when A is unclean"""
        path = self.setup_loop("new-dirty", "f10", mode="new")
        (path / "dirty.txt").write_text("x\n")
        out = self.finish(path)
        self.assertNotEqual(out.returncode, 0, out.stdout)
        self.assertEqual(self.box.created(), "0", out.stdout)
        self.assertFalse(Path(f"{path}-finish").is_dir(), out.stdout)
        self.assertEqual(self.box.git(path, "branch", "--show-current"), "feature/add-export")
