"""handoff-set: the round limit of a running loop (--max-round) and replacing the implementer, black box against the
fake CLIs (rename-handoff-role-to-set)."""
import json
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

    def test_no_finish_stage(self):
        """handoff-set finish and handoff-finish refuse a loop whose workflow has no finish stage, changing nothing
        (move-design-review-to-workflow D2)"""
        path = self.loop()
        loop = path / HANDOFF / "loop.yaml"
        loop.write_text(read(loop).replace("stage_finish:\n  next: end\n", ""), encoding="utf-8")
        before = read(loop)
        for result in (self.set(path, "finish", "codex:gpt-6.2-sol:high"),
                       self.box.finish_in(path, "add-export", stderr=subprocess.STDOUT)):
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn("no finish stage", result.stdout)
            self.assertEqual(read(loop), before)
        self.assertEqual((self.box.created(), self.box.msgs()), ("0", ""))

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

    # Cases that start their own loop (a custom prompt, a reviewer worktree or the herdr host) call begin themselves.
    CUSTOM = ("test_custom_prompt_gets_report", "test_report_in_review_worktree", "test_herdr_dialog_first_round",
              "test_herdr_dialog_repair", "test_herdr_dialog_other_model",
              "test_herdr_dialog_rerun_other_settings", "test_herdr_dialog_close_fails")

    def setUp(self):
        self.box = Sandbox()
        self.addCleanup(self.box.close)
        if self._testMethodName not in self.CUSTOM:
            self.begin()

    def begin(self, *, prompt=None, review=None, herdr=False):
        project = self.box.tmp / "p"
        if herdr:
            self.box.herdr_project(project)
        else:
            self.box.new_project(project)
            self.box.use_project(project)
        if prompt:
            self.box.stage_set(project, "implement", "prompt", prompt)
        if review:
            self.box.stage_set(project, "review", "worktree", review)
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

    def test_uncommitted_progress(self):
        """an implementer replaced with uncommitted work in the shared worktree: the new one gets the repair round and
        the work stays (codex-handoff-set-impl-r01/F-01)"""
        self.implement()
        self.changes()
        (self.work / "work.txt").write_text("half done\n", encoding="utf-8")
        result = self.set("implement", self.OVERRIDE, "--replace")
        self.assertEqual((result.returncode, self.box.created(), self.value("implementer.session")), (0, "3", "sess-3"),
                         result.stdout)
        self.assertIn("第 2 輪", self.opened(3))
        self.assertEqual(read(self.work / "work.txt"), "half done\n")

    def test_committed_progress(self):
        """an implementer replaced after committing part of the repair: the new one gets the repair round and HEAD
        stays (codex-handoff-set-impl-r01/F-01)"""
        self.implement()
        self.changes()
        self.box.commit_in(self.work, "partial fix")
        head = self.box.git(self.work, "rev-parse", "HEAD")
        result = self.set("implement", self.OVERRIDE, "--replace")
        self.assertEqual((result.returncode, self.box.created()), (0, "3"), result.stdout)
        self.assertEqual(self.box.git(self.work, "rev-parse", "HEAD"), head)

    def test_custom_prompt_gets_report(self):
        """a custom implement prompt without {report}: the new implementer still gets the verdict and the report
        (codex-handoff-set-impl-r01/F-02)"""
        self.begin(prompt='"$openspec-apply-change {change}。請完成第 {round} 輪的任務。"')
        self.assertNotIn("r.md", self.opened(1))
        self.implement()
        self.changes()
        result = self.set("implement", self.OVERRIDE, "--replace")
        self.assertEqual((result.returncode, self.box.created()), (0, "3"), result.stdout)
        goal = self.opened(3)
        self.assertIn("請完成第 2 輪的任務", goal)
        self.assertIn("changes-required", goal)
        self.assertIn(str(self.work / "r.md"), goal)

    def test_report_in_review_worktree(self):
        """with the reviewer in its own worktree the new implementer gets the report's absolute path there"""
        self.begin(review="new")
        self.implement()
        review = Path(f"{self.work}-review")
        self.box.wrpt(review)
        self.box.hw(review, *CHANGES).check_returncode()
        self.box.route_in(review)
        result = self.set("implement", self.OVERRIDE, "--replace")
        self.assertEqual((result.returncode, self.box.created()), (0, "3"), result.stdout)
        self.assertIn(str(review / "r.md"), self.opened(3))

    def herdr_set(self, *args):
        return self.box.role_in(self.work, "add-export", *args, stderr=subprocess.STDOUT)

    def test_herdr_dialog_first_round(self):
        """a new implementer stopped at a dialog in round 1: rerunning without --replace sends the prompt to the same
        pane and clears the pending prompt (codex-handoff-set-impl-r01/F-03)"""
        self.begin(herdr=True)
        (self.box.hs() / "not-ready").touch()
        result = self.herdr_set("implement", self.OVERRIDE, "--replace")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("without --replace", result.stdout)
        pane = self.value("implementer.session")
        self.assertEqual(self.value("implementer.pending_prompt"), "true", result.stdout)
        (self.box.hs() / "not-ready").unlink()
        again = self.herdr_set("implement", self.OVERRIDE)
        self.assertEqual(again.returncode, 0, again.stdout)
        self.assertEqual((self.value("implementer.session"), self.value("implementer.pending_prompt")), (pane, ""))
        self.assertTrue([l for l in self.box.herdr_prompts().splitlines() if l.startswith(pane + "\t") and "第 1 輪" in l],
                        self.box.herdr_prompts())

    def test_herdr_dialog_repair(self):
        """a new implementer stopped at a dialog in a repair round: rerunning sends the repair round to the same pane
        and clears the pending prompt (codex-handoff-set-impl-r01/F-03)"""
        self.begin(herdr=True)
        self.box.commit_in(self.work, "impl")
        self.box.hw(self.work, *IMPLEMENT).check_returncode()
        self.box.route_in(self.work, "--foreground")
        self.box.hw(self.work, *CHANGES).check_returncode()
        self.box.route_in(self.work, "--foreground")
        (self.box.hs() / "not-ready").touch()
        result = self.herdr_set("implement", self.OVERRIDE, "--replace")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        pane = self.value("implementer.session")
        self.assertEqual(self.value("implementer.pending_prompt"), "true", result.stdout)
        (self.box.hs() / "not-ready").unlink()
        again = self.herdr_set("implement", self.OVERRIDE)
        self.assertEqual(again.returncode, 0, again.stdout)
        self.assertEqual((self.value("implementer.session"), self.value("implementer.pending_prompt")), (pane, ""))
        self.assertTrue([l for l in self.box.herdr_prompts().splitlines() if l.startswith(pane + "\t") and "第 2 輪" in l],
                        self.box.herdr_prompts())

    def test_failed_send_not_resent(self):
        """a repair round whose first send failed, given to the new implementer, is processed: routing does not send it
        again (codex-handoff-set-impl-r03/F-05)"""
        self.implement()
        (self.box.state / "msg-fail").write_text("")
        self.changes()
        (self.box.state / "msg-fail").unlink()
        self.assertFalse(self.box.routed(self.work, "02-review.yaml"))
        result = self.set("implement", self.OVERRIDE, "--replace")
        self.assertEqual((result.returncode, self.box.created()), (0, "3"), result.stdout)
        self.assertTrue(self.box.routed(self.work, "02-review.yaml"))
        self.box.route_in(self.work, "--foreground")
        self.assertEqual([m for m in self.box.msgs().splitlines() if m.startswith("sess-3\t")], [], self.box.msgs())

    def test_herdr_dialog_other_model(self):
        """a pane waiting at a dialog, replaced with --replace and another model: a new pane runs the new model
        (codex-handoff-set-impl-r03/F-06)"""
        self.begin(herdr=True)
        (self.box.hs() / "not-ready").touch()
        self.herdr_set("implement", self.OVERRIDE, "--replace")
        pane = self.value("implementer.session")
        (self.box.hs() / "not-ready").unlink()
        result = self.herdr_set("implement", "codex:gpt-6.1-sol:medium", "--replace")
        self.assertEqual(result.returncode, 0, result.stdout)
        new = self.value("implementer.session")
        self.assertNotEqual(new, pane, result.stdout)
        self.assertEqual(self.value("implement_template.model"), "gpt-6.1-sol")
        self.assertIn("gpt-6.1-sol", read(self.box.hs() / f"argv-{new}"))

    def test_herdr_dialog_rerun_other_settings(self):
        """a pane waiting at a dialog, rerun without --replace with another model or effort: refused before anything
        changes, naming --replace (codex-handoff-set-impl-r03/F-06)"""
        self.begin(herdr=True)
        (self.box.hs() / "not-ready").touch()
        self.herdr_set("implement", self.OVERRIDE, "--replace")
        (self.box.hs() / "not-ready").unlink()
        before, prompts = read(self.loop), self.box.herdr_prompts()
        for override in ("codex:gpt-6.1-sol:medium", "codex:gpt-6.2-sol:medium"):
            with self.subTest(override=override):
                result = self.herdr_set("implement", override)
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn("--replace", result.stdout)
                self.assertEqual((read(self.loop), self.box.herdr_prompts()), (before, prompts))

    def test_herdr_dialog_close_fails(self):
        """--replace on a pane waiting at a dialog that herdr will not close: loop.yaml and the pending prompt stay"""
        self.begin(herdr=True)
        (self.box.hs() / "not-ready").touch()
        self.herdr_set("implement", self.OVERRIDE, "--replace")
        (self.box.hs() / "not-ready").unlink()
        pane = self.value("implementer.session")
        self.box.lset(self.loop, "implementer.native_session", "native-mine")
        (self.box.hs() / f"native-{pane}").write_text("native-other")
        before = read(self.loop)
        result = self.herdr_set("implement", "codex:gpt-6.1-sol:medium", "--replace")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("was not closed", result.stdout)
        self.assertEqual((read(self.loop), self.value("implementer.pending_prompt")), (before, "true"))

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


class HappReplaceCases(unittest.TestCase):
    """handoff-set --replace on the Herdr app host: the role's own tab is closed and its terminal removed
    (add-herdr-app-role-replace). The loop: implementer t1 in tab tb1, reviewer t2 in tab tb2, both in space sp1."""
    OVERRIDE = "codex:gpt-6.2-sol:high"

    def setUp(self):
        self.box = Sandbox()
        self.addCleanup(self.box.close)
        self.work, self.loop = self.box.happ_loop(self.box.tmp / "p", "s")

    def set(self, stage):
        return self.box.role_in(self.work, "add-export", stage, self.OVERRIDE, "--replace", stderr=subprocess.STDOUT)

    def value(self, key):
        return kvfile.load(str(self.loop)).value(key)

    def tabs(self):
        return [l.split("\t")[0] for l in read(self.box.ha() / "tabs").splitlines()]

    def removed(self):
        return read(self.box.hc() / "removed").split()

    def changes(self):
        self.box.hw(self.work, *CHANGES).check_returncode()
        self.box.route_in(self.work)

    def refused(self, stage, *says):
        """The command fails saying why, and closes, removes and changes nothing."""
        before = read(self.loop)
        result = self.set(stage)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        for s in says:
            self.assertIn(s, result.stdout)
        self.assertEqual((read(self.loop), self.box.happ_do("tab.close"), self.box.happ_do("space.close"), self.removed()),
                         (before, "", "", []))

    def test_reviewer_replaced(self):
        """the reviewer's tab is closed and its terminal removed; the implementer's tab and the space stay"""
        self.changes()
        result = self.set("review")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual((self.tabs(), self.removed(), self.box.happ_do("space.close")), (["tb1"], ["t2"], ""))
        self.assertEqual((self.value("review_template.model"), self.value("reviewer.session")), ("gpt-6.2-sol", ""))

    def test_implementer_replaced(self):
        """with a changes-required review waiting, the implementer's tab is closed and a new tab opens with the repair task"""
        self.changes()
        result = self.set("implement")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual((self.tabs(), self.removed()), (["tb2", "tb3"], ["t1"]), result.stdout)
        opened = self.box.happ_do("tab.new").splitlines()[-1]
        self.assertEqual((self.box.happ_opt(opened, "space"), self.value("implementer.session")), ("sp1", "t3"))
        self.assertIn("第 2 輪", self.box.happ_opt(opened, "task"))

    def test_both_roles_of_one_space(self):
        """the reviewer replaced and not reopened, then the implementer replaced as the space's last tab: the new
        implementer opens in a new space, and no space is closed by the command (codex-herdr-role-r01/F-01)"""
        (self.box.ha() / "last-tab-closes-space").touch()
        self.changes()
        self.assertEqual(self.set("review").returncode, 0)
        result = self.set("implement")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.box.happ_opt(self.box.happ_do("tab.new"), "space"), "sp1", result.stdout)
        opened = self.box.happ_do("space.new").splitlines()[-1]
        self.assertIn("第 2 輪", self.box.happ_opt(opened, "task"))
        self.assertEqual((self.value("implementer.happ_space"), self.box.happ_do("space.close")), ("sp2", ""))

    def test_foreign_terminal_in_tab(self):
        """a tab that also holds a terminal the loop did not open is not closed, and the message names it"""
        tabs = self.box.ha() / "tabs"
        tabs.write_text("".join(l + ("\tt99" if l.startswith("tb2\t") else "") + "\n" for l in read(tabs).splitlines()),
                        encoding="utf-8")
        self.refused("review", "t99", "was not closed")

    def test_terminal_runs_another_agent(self):
        """a reviewer terminal that now runs another agent tool is not closed"""
        term = self.box.hc() / "term-t2"
        data = json.loads(read(term))
        data["argv"] = ["claude"]
        term.write_text(json.dumps(data), encoding="utf-8")
        self.refused("review", "claude", "was not closed")

    def test_terminal_query_fails(self):
        """herdr-core cannot say what the reviewer's terminal runs: nothing is closed (codex-herdr-app-role-replace-r02/F-01)"""
        for switch in ("get-unavailable", "get-exit"):
            with self.subTest(switch=switch):
                (self.box.hc() / switch).touch()
                self.refused("review", "could not say what terminal t2 runs")
                (self.box.hc() / switch).unlink()

    def test_terminal_state_unreadable(self):
        """hc get exits 0 but its answer gives no terminal state, or a live terminal's foreground program cannot be read:
        nothing is closed (codex-herdr-app-role-replace-r03, -r04)"""
        for answer in ('{"state":"live","foreground":', '{"turn":3}', '{"state":"live","foreground":"claude"}'):
            with self.subTest(answer=answer):
                (self.box.hc() / "get-answer").write_text(answer, encoding="utf-8")
                self.refused("review", "could not say what terminal t2 runs")
                (self.box.hc() / "get-answer").unlink()

    def test_app_not_open(self):
        """with the Herdr app closed nothing is closed and the message says the app is not open"""
        (self.box.ha() / "app-closed").touch()
        self.refused("review", "Herdr app is not open")

    def test_repeat_after_failed_rm(self):
        """the tab closed but herdr-core did not remove the terminal: the command stops, and running it again removes
        the terminal and replaces the role"""
        self.changes()
        (self.box.hc() / "rm-fail").touch()
        before = read(self.loop)
        result = self.set("review")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual((read(self.loop), self.tabs()), (before, ["tb1"]), result.stdout)
        # The message says the tab is already closed (codex-herdr-app-role-replace-r02/F-02).
        self.assertIn("tab tb2 was closed", result.stdout)
        self.assertNotIn("nothing was changed", result.stdout)
        (self.box.hc() / "rm-fail").unlink()
        again = self.set("review")
        self.assertEqual(again.returncode, 0, again.stdout)
        self.assertEqual((self.removed(), self.value("reviewer.session")), (["t2"], ""))

    def test_reused_reviewer(self):
        """a reviewer session the loop did not open (no tab recorded) is not closed"""
        self.box.lset(self.loop, "reviewer.happ_tab", "")
        self.box.lset(self.loop, "reviewer.happ_space", "")
        self.refused("review", "did not open")


if __name__ == "__main__":
    unittest.main()
