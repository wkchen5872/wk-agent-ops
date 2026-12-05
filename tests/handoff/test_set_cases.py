"""handoff-set: the round limit of a running loop (--max-round) and replacing the implementer, black box against the
fake CLIs (rename-handoff-role-to-set)."""
import subprocess
import unittest
from pathlib import Path

from handoffcases import Sandbox, read
from handoff_runtime import kvfile

HANDOFF = ".agent-handoff/add-export"
IMPLEMENT = ("--role", "implement", "--status", "done", "--head", "HEAD")
CHANGES = ("--role", "review", "--status", "done", "--head", "HEAD", "--verdict", "changes-required", "--report", "r.md")


class SetCases(unittest.TestCase):
    def setUp(self):
        self.fresh()

    def fresh(self):
        self.box = Sandbox()
        self.addCleanup(self.box.close)

    # A loop from the fixture loop.yaml: implementer impl-1 (no template), the reviewer opened by the route.
    def loop(self, mode="shared", rounds=3):
        path = self.box.tmp / "p"
        self.box.new_loop(path, mode, "ask", rounds)
        self.box.use_project(path)
        self.box.fresh_state("s")
        self.box.wrpt(path)
        return path

    def implement(self, path, message="impl"):
        self.box.commit_in(path, message)
        self.box.hw(path, *IMPLEMENT).check_returncode()
        self.box.route_in(path)

    def changes(self, wt):
        self.box.hw(wt, *CHANGES).check_returncode()
        self.box.route_in(wt)

    def set(self, cwd, *args):
        return self.box.role_in(cwd, "add-export", *args, stderr=subprocess.STDOUT)

    def value(self, path, key):
        return kvfile.load(str(Path(path) / HANDOFF / "loop.yaml")).value(key)

    def log(self, path):
        return read(Path(path) / HANDOFF / "routing.log")

    def actions(self, path, base):
        return [l.split(" action=", 1)[1].split(" ", 1)[0] for l in self.log(path).splitlines() if " %s action=" % base in l]

    def to_impl(self):
        return [m for m in self.box.msgs().splitlines() if m.startswith("impl-1\t")]

    def stopped_at_implement_limit(self, mode="shared"):
        """Round 1 reviewed changes-required with implement limit 1: stopped at the limit."""
        path = self.loop(mode, rounds=1)
        self.implement(path)
        review = Path(f"{path}-review") if mode == "new" else path
        if mode == "new":
            self.box.wrpt(review)
        self.changes(review)
        self.assertEqual(self.actions(review, "02-review.yaml"), ["user:round-limit"], self.log(review))
        return path, review

    # 2.1 the limit is written, checked, and kept apart from a role change.

    def test_limit_written_for_each_stage(self):
        """--max-round writes the implement and the review limit and opens or messages nothing"""
        path = self.loop()
        loop = path / HANDOFF / "loop.yaml"
        for stage, key in (("implement", "stage_implement.max_round"), ("review", "stage_review.max_round")):
            with self.subTest(stage=stage):
                result = self.set(path, stage, "--max-round", "8")
                self.assertEqual(result.returncode, 0, result.stdout)
                self.assertEqual(kvfile.load(str(loop)).value(key), "8")
                self.assertIn("8", result.stdout)
        self.assertEqual((self.box.created(), self.box.msgs()), ("0", ""))

    def test_limit_prints_old_and_new(self):
        """the command prints the old and the new limit"""
        path = self.loop(rounds=5)
        result = self.set(path, "implement", "--max-round", "8")
        self.assertRegex(result.stdout, r"5\D+8")

    def test_limit_out_of_range(self):
        """0, 41 and ten are refused naming the range, and loop.yaml is unchanged"""
        path = self.loop()
        before = read(path / HANDOFF / "loop.yaml")
        for value in ("0", "41", "ten"):
            with self.subTest(value=value):
                result = self.set(path, "implement", "--max-round", value)
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn("1 to 40", result.stdout)
                self.assertEqual(read(path / HANDOFF / "loop.yaml"), before)

    def test_limit_with_role_change(self):
        """an override, --worktree or --replace with --max-round is refused, and loop.yaml is unchanged"""
        path = self.loop()
        before = read(path / HANDOFF / "loop.yaml")
        for extra in (("codex:gpt-6.2-sol:high",), ("--worktree", "new"), ("--replace",)):
            with self.subTest(extra=extra):
                result = self.set(path, "review", *extra, "--max-round", "4")
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn("separately", result.stdout)
                self.assertEqual(read(path / HANDOFF / "loop.yaml"), before)

    def test_limit_finish(self):
        """the finish stage has no round limit"""
        path = self.loop()
        result = self.set(path, "finish", "--max-round", "2")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("no round limit", result.stdout)

    # 2.2 raising the limit resumes a loop stopped at it.

    def test_resume_implement_limit(self):
        """raised past the implement limit, the stopped review goes back to the implementer"""
        path, _ = self.stopped_at_implement_limit()
        result = self.set(path, "implement", "--max-round", "2")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(len(self.to_impl()), 1, self.box.msgs())
        self.assertIn("changes-required", self.to_impl()[0])
        self.assertEqual(self.actions(path, "02-review.yaml"), ["user:round-limit", "implementer:messaged:impl-1"])
        again = self.set(path, "implement", "--max-round", "2")
        self.assertEqual((again.returncode, len(self.to_impl())), (0, 1), again.stdout)

    def test_resume_review_limit(self):
        """raised past the review limit, the stopped implementation goes to the reviewer"""
        path = self.loop()
        self.box.lset(path / HANDOFF / "loop.yaml", "stage_review.max_round", "1")
        self.implement(path)
        self.changes(path)
        self.implement(path, "fix")
        self.assertEqual(self.actions(path, "03-implement.yaml"), ["user:round-limit"], self.log(path))
        result = self.set(path, "review", "--max-round", "2")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.actions(path, "03-implement.yaml"), ["user:round-limit", "reviewer:messaged:sess-1"])

    def test_resume_still_reached(self):
        """a new limit the round still reaches routes nothing and says so"""
        path, _ = self.stopped_at_implement_limit()
        result = self.set(path, "implement", "--max-round", "1")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("already reached", result.stdout)
        self.assertEqual((self.to_impl(), self.actions(path, "02-review.yaml")), ([], ["user:round-limit"]))

    def test_not_stopped(self):
        """a loop not stopped at the limit only gets the new value"""
        path = self.loop()
        self.implement(path)
        msgs, log = self.box.msgs(), self.log(path)
        result = self.set(path, "implement", "--max-round", "5")
        self.assertEqual((result.returncode, self.box.msgs(), self.log(path)), (0, msgs, log), result.stdout)
        self.assertEqual(self.value(path, "stage_implement.max_round"), "5")

    def test_resume_from_reviewer_worktree(self):
        """with the reviewer in its own worktree, both copies get the limit from either worktree and the review is
        routed once from the reviewer's directory"""
        for where in ("implementer", "reviewer"):
            with self.subTest(where=where):
                self.fresh()
                path, review = self.stopped_at_implement_limit("new")
                result = self.set(path if where == "implementer" else review, "implement", "--max-round", "2")
                self.assertEqual(result.returncode, 0, result.stdout)
                self.assertEqual((self.value(path, "stage_implement.max_round"),
                                  self.value(review, "stage_implement.max_round")), ("2", "2"))
                self.assertEqual(len(self.to_impl()), 1, self.box.msgs())
                self.assertEqual(self.actions(review, "02-review.yaml"), ["user:round-limit", "implementer:messaged:impl-1"])

    def test_rerun_completes(self):
        """running the command again completes the hand-off from each point before routing"""
        def some_copies(path, review):
            self.box.lset(review / HANDOFF / "loop.yaml", "stage_implement.max_round", "2")

        def all_copies(path, review):
            some_copies(path, review)
            self.box.lset(path / HANDOFF / "loop.yaml", "stage_implement.max_round", "2")

        def unrouted(path, review):
            all_copies(path, review)
            (review / HANDOFF / ".routed").write_text("")

        def unmarked(path, review):
            unrouted(path, review)
            (review / HANDOFF / ".notified").unlink(missing_ok=True)

        for name, stop in (("some", some_copies), ("all", all_copies), ("routed", unrouted), ("marks", unmarked)):
            with self.subTest(stopped_after=name):
                self.fresh()
                path, review = self.stopped_at_implement_limit("new")
                stop(path, review)
                result = self.set(path, "implement", "--max-round", "2")
                self.assertEqual(result.returncode, 0, result.stdout)
                self.assertEqual(len(self.to_impl()), 1, self.box.msgs())

    def test_resume_send_failed(self):
        """after a failed send the command routes nothing again and handoff-route --foreground retries"""
        path, _ = self.stopped_at_implement_limit()
        (self.box.state / "msg-fail").write_text("")
        result = self.set(path, "implement", "--max-round", "2")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("handoff-route --foreground", result.stdout)
        self.assertFalse(self.box.routed(path, "02-review.yaml"))
        (self.box.state / "msg-fail").unlink()
        again = self.set(path, "implement", "--max-round", "2")
        self.assertEqual((again.returncode, self.to_impl()), (0, []), again.stdout)
        self.box.route_in(path, "--foreground")
        self.assertEqual(len(self.to_impl()), 1, self.box.msgs())


class ReplaceImplementerCases(unittest.TestCase):
    """A loop started by handoff-start: the implementer sess-1 opened from its template."""

    OVERRIDE = "codex:gpt-6.2-sol:high"

    def setUp(self):
        self.box = Sandbox()
        self.addCleanup(self.box.close)
        project = self.box.tmp / "p"
        self.box.new_project(project)
        self.box.use_project(project)
        self.box.fresh_state("s")
        self.box.start_in(project, "add-export", stderr=subprocess.STDOUT, check=True)
        self.work = Path(f"{project}-add-export")
        self.box.wrpt(self.work)
        self.loop = self.work / HANDOFF / "loop.yaml"

    def set(self, *args):
        return self.box.role_in(self.work, "add-export", *args, stderr=subprocess.STDOUT)

    def value(self, key):
        return kvfile.load(str(self.loop)).value(key)

    def implement(self, message="impl"):
        self.box.commit_in(self.work, message)
        self.box.hw(self.work, *IMPLEMENT).check_returncode()
        self.box.route_in(self.work)

    def changes(self):
        self.box.hw(self.work, *CHANGES).check_returncode()
        self.box.route_in(self.work)

    def opened(self, n):
        return read(self.box.state / f"create-{n}.json")

    def test_without_replace(self):
        """an open implementer is refused without --replace, and loop.yaml is unchanged"""
        before = read(self.loop)
        result = self.set("implement", self.OVERRIDE)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("--replace", result.stdout)
        self.assertEqual((read(self.loop), self.box.deleted()), (before, ""))

    def test_first_round(self):
        """with no record the new implementer opens with the round 1 prompt"""
        result = self.set("implement", self.OVERRIDE, "--replace")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual((self.box.deleted(), self.box.created()), ("sess-1", "2"), result.stdout)
        self.assertEqual((self.value("implement_template.harness"), self.value("implementer.session")), ("codex", "sess-2"))
        self.assertIn("第 1 輪", self.opened(2))

    def test_repair_waiting(self):
        """with a changes-required review waiting the new implementer opens with the next round's repair task"""
        self.implement()
        self.changes()
        result = self.set("implement", self.OVERRIDE, "--replace")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual((self.box.deleted(), self.box.created()), ("sess-1", "3"), result.stdout)
        self.assertIn("第 2 輪", self.opened(3))
        self.assertIn("r.md", self.opened(3))
        self.assertIn("02-review.yaml action=implementer:opened:sess-3", read(self.work / HANDOFF / "routing.log"))

    def test_reviewer_working(self):
        """with an implement record newest nothing opens until the review hands the work back"""
        self.implement()
        result = self.set("implement", self.OVERRIDE, "--replace")
        self.assertEqual((result.returncode, self.box.created()), (0, "2"), result.stdout)
        self.changes()
        self.assertEqual((self.box.created(), self.value("implementer.session")), ("3", "sess-3"))
        self.assertIn("第 2 輪", self.opened(3))

    def test_one_round_before_limit(self):
        """replaced one round before the limit, the next round opens"""
        self.box.lset(self.loop, "stage_implement.max_round", "2")
        self.implement()
        self.changes()
        result = self.set("implement", self.OVERRIDE, "--replace")
        self.assertEqual((result.returncode, self.box.created()), (0, "3"), result.stdout)

    def test_stopped_at_limit(self):
        """replaced with the review stopped at the limit nothing opens and the message names --max-round; raising the
        limit afterwards opens the new implementer"""
        self.box.lset(self.loop, "stage_implement.max_round", "1")
        self.implement()
        self.changes()
        result = self.set("implement", self.OVERRIDE, "--replace")
        self.assertEqual((result.returncode, self.box.created()), (0, "2"), result.stdout)
        self.assertIn("handoff-set add-export implement --max-round", result.stdout)
        self.assertEqual(self.value("implement_template.harness"), "codex")
        raised = self.set("implement", "--max-round", "2")
        self.assertEqual((raised.returncode, self.box.created(), self.value("implementer.session")), (0, "3", "sess-3"),
                         raised.stdout)

    def test_worktree_new_refused(self):
        """--worktree new is refused for the implement stage and nothing changes"""
        before = read(self.loop)
        result = self.set("implement", self.OVERRIDE, "--worktree", "new", "--replace")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("implement stage keeps the loop's worktree", result.stdout)
        self.assertEqual((read(self.loop), self.box.deleted()), (before, ""))

    def test_failed_check(self):
        """a failed check leaves the old session and loop.yaml untouched"""
        before = read(self.loop)
        result = self.box.role_in(self.work, "add-export", "implement", "pi:openai/not-a-model:high:api", "--replace",
                                  stderr=subprocess.STDOUT)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual((read(self.loop), self.box.deleted()), (before, ""))


if __name__ == "__main__":
    unittest.main()
