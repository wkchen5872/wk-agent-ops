"""Task loops (agent-handoff-task-loop): handoff-start --name <loop-name> --prompt <text> runs an implement–review loop
in the current checkout with no OpenSpec change, no new branch and no new worktree."""
import json
import subprocess
import unittest
from pathlib import Path

from handoffcases import SKILL, WRITE_ARG, Sandbox, grep, read, role_hosts
from handoff_runtime import kvfile

NAME = "fix-readme"
D = Path(".agent-handoff") / NAME
TASK = 'tidy the "README"\nkeep the seed line\n'
IMPLEMENT = ("--role", "implement", "--status", "done", "--head", "HEAD")


def review(status, report):
    return ("--role", "review", "--status", status, "--head", "HEAD", "--report", report)


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.addClassCleanup(cls.box.close)

    @classmethod
    def project(cls, name, *, roles=True):
        path = cls.box.tmp / name
        cls.box.new_repo(path)
        if roles:
            (path / ".agent-handoff").mkdir()
            (path / ".agent-handoff/roles.yaml").write_text(role_hosts(read(SKILL / "roles.example.yaml"), "xirp"),
                                                            encoding="utf-8")
            cls.box.seed_workflows(path)
        cls.box.use_project(path)
        cls.box.fresh_state(name)
        return path

    @classmethod
    def tstart(cls, path, *args, env=None):
        return cls.box.start_in(path, *args, env=env, stderr=subprocess.STDOUT)

    @classmethod
    def task(cls, path, *args, env=None):
        return cls.tstart(path, "--name", NAME, "--prompt", TASK, *args, env=env)

    @classmethod
    def hw(cls, path, *args):
        note = () if "--note" in args else ("--note", "test round")
        return cls.box.run_write(path, ("--change", NAME, *args, *note), stderr=subprocess.STDOUT)

    @classmethod
    def report(cls, path, n, status):
        rel = "%s/reviews/r%d.md" % (D, n)
        (path / rel).parent.mkdir(parents=True, exist_ok=True)
        (path / rel).write_text("findings %d\n" % n, encoding="utf-8")
        out = cls.hw(path, *review(status, rel))
        assert out.returncode == 0, out.stdout
        return rel

    @staticmethod
    def loop(path):
        return kvfile.load(str(path / D / "loop.yaml"))

    @classmethod
    def goal(cls, n):
        return json.loads(read(cls.box.state / f"create-{n}.json"))

    def reject(self, out, path, *phrases):
        self.assertNotEqual(out.returncode, 0, out.stdout)
        self.assertEqual(self.box.created(), "0", out.stdout)
        self.assertFalse((path / D).exists(), out.stdout)
        for phrase in phrases:
            self.assertIn(phrase, out.stdout)


class StartTask(Base):
    """1.1: starting a task loop and its refusals."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.main = cls.project("task-start")
        cls.head = cls.box.git(cls.main, "rev-parse", "HEAD")
        cls.branches = cls.box.git(cls.main, "branch", "--list")
        cls.out = cls.task(cls.main)
        cls.created_start = cls.goal(1)

    def test_starts_in_the_checkout(self):
        """exit 0, the implementer opens in this checkout, and no branch or worktree is created"""
        self.assertEqual(self.out.returncode, 0, self.out.stdout)
        self.assertEqual(self.created_start["placement"]["path"], str(self.main))
        self.assertEqual(self.box.git(self.main, "branch", "--list"), self.branches)
        self.assertEqual(len(self.box.git(self.main, "worktree", "list").splitlines()), 1)

    def test_loop_yaml(self):
        """phase task, base, the workflow and its implement and review stages; nothing of finish"""
        kv = self.loop(self.main)
        expected = {"change": NAME, "phase": "task", "base": self.head, "workflow": "task-review-flow",
                    "stage_implement.next": "review", "stage_review.next": "end",
                    "implementer.worktree": str(self.main), "implementer.session": "sess-1"}
        self.assertEqual({k: kv.value(k) for k in expected}, expected)
        self.assertEqual((kv.section("stage_finish"), kv.section("finish"), kv.section("finish_template")), ({}, {}, {}))
        self.assertTrue(kv.value("review_template.harness"))

    def test_task_file(self):
        """task.md holds the text exactly as given"""
        self.assertEqual(read(self.main / D / "task.md"), TASK)

    def test_implementer_prompt(self):
        """names the task file and the writer for the loop, and calls no OpenSpec skill"""
        goal = self.created_start["goal"]
        self.assertIn(".agent-handoff/fix-readme/task.md", goal)
        self.assertIn(WRITE_ARG + " --change fix-readme --role implement", goal)
        self.assertNotIn("openspec", goal)

    def test_no_task_default(self):
        """a workflows file without task_default refuses a task loop without --workflow, naming both"""
        path = self.project("task-no-default")
        text = read(SKILL / "workflows.example.yaml")
        (path / ".agent-handoff/workflows.yaml").write_text(text.replace("task_default: task-review-flow\n", ""),
                                                           encoding="utf-8")
        self.reject(self.task(path), path, "task_default", "--workflow")

    def test_task_default_refused_by_doctor(self):
        """a task_default naming a workflow that finishes is refused by handoff-start and handoff-doctor alike"""
        path = self.project("task-default-auto")
        text = read(SKILL / "workflows.example.yaml")
        (path / ".agent-handoff/workflows.yaml").write_text(
            text.replace("task_default: task-review-flow", "task_default: coding-auto-flow"), encoding="utf-8")
        out = self.task(path)
        self.reject(out, path, "task_default", "end")
        doctor = self.box.doctor_in(path, stderr=subprocess.STDOUT)
        self.assertNotEqual(doctor.returncode, 0, doctor.stdout)
        line = [l for l in doctor.stdout.splitlines() if l.startswith("fail ")]
        self.assertTrue(line and line[0].split(" ", 2)[2] in out.stdout, (doctor.stdout, out.stdout))

    def test_prompt_without_role_or_name(self):
        """--prompt alone names --role and --name"""
        path = self.project("task-prompt-alone")
        out = self.tstart(path, "add-export", "--prompt", "be quick")
        self.assertNotEqual(out.returncode, 0, out.stdout)
        self.assertIn("--role", out.stdout)
        self.assertIn("--name", out.stdout)

    def test_refusals(self):
        """each refusal writes and opens nothing"""
        cases = {
            "no-prompt": (("--name", NAME), ("--name", "--prompt")),
            "kebab": (("--name", "Fix README", "--prompt", "tidy"), ("kebab-case",)),
            "branch": (("add-export", "--name", NAME, "--prompt", "tidy"), ("--name",)),
            "worktree": (("--name", NAME, "--prompt", "tidy", "--worktree", "new"), ("--name", "--worktree")),
            "role": (("--role", "reviewer", "--name", NAME, "--prompt", "review"), ("--role", "--name")),
            "auto": (("--name", NAME, "--prompt", "tidy", "--workflow", "coding-auto-flow"), ("finish",)),
            "design": (("--name", NAME, "--prompt", "tidy", "--workflow", "design-review-flow"), ("starter",)),
        }
        for key, (args, phrases) in cases.items():
            with self.subTest(key):
                path = self.project("task-refuse-" + key)
                self.reject(self.tstart(path, *args), path, *phrases)

    def test_archive_name_refused(self):
        """the name archive is the archive directory's (codex-handoff-task-loop-impl-r01/F-01)"""
        path = self.project("task-refuse-archive")
        out = self.tstart(path, "--name", "archive", "--prompt", "tidy")
        self.assertNotEqual(out.returncode, 0, out.stdout)
        self.assertEqual(self.box.created(), "0", out.stdout)
        self.assertIn("archive", out.stdout)
        self.assertFalse((path / ".agent-handoff/archive/loop.yaml").exists())

    def test_no_closer_needed(self):
        """the finish role is not needed by a task loop (codex-handoff-task-loop-impl-r01/F-05)"""
        path = self.project("task-no-closer")
        roles = path / ".agent-handoff/roles.yaml"
        text = read(roles)
        start = text.index("\ncloser:\n")
        stop = text.find("\n\n", start + 1)
        roles.write_text(text[:start] + (text[stop:] if stop != -1 else "\n"), encoding="utf-8")
        self.assertNotIn("closer:", read(roles))
        out = self.task(path)
        self.assertEqual(out.returncode, 0, out.stdout)
        out = self.tstart(path, "add-export")
        self.assertNotEqual(out.returncode, 0, out.stdout)
        self.assertIn("closer", out.stdout)

    def test_review_worktree_new_refused(self):
        """a workflow whose review sets worktree: new is refused"""
        path = self.project("task-refuse-new")
        self.box.stage_set(path, "review", "worktree", "new", tasks=True)
        self.reject(self.task(path), path, "worktree")

    def test_unclean_checkout(self):
        path = self.project("task-unclean")
        (path / "README.md").write_text("changed\n", encoding="utf-8")
        self.reject(self.task(path), path, str(path))

    def test_name_in_use_elsewhere(self):
        """a loop of that name in another worktree refuses, naming it"""
        path = self.project("task-in-use")
        other = self.box.tmp / "task-in-use-other"
        self.box.git(path, "worktree", "add", "-q", "-b", "other", str(other))
        (other / D).mkdir(parents=True)
        (other / D / "loop.yaml").write_text("change: fix-readme\n", encoding="utf-8")
        self.reject(self.task(path), path, str(other / D))

    def test_reviewer_session_adopted(self):
        path = self.project("task-reuse")
        out = self.task(path, "--reviewer-session", "rev-9")
        self.assertEqual(out.returncode, 0, out.stdout)
        kv = self.loop(path)
        self.assertEqual((kv.value("reviewer.session"), kv.value("reviewer.adopted")), ("rev-9", "true"))

    def test_stage_prompt_as_written(self):
        path = self.project("task-stage-prompt")
        self.box.stage_set(path, "implement", "prompt", '"Do {change}, round {round}"')
        out = self.task(path)
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertTrue(self.goal(1)["goal"].startswith("Do fix-readme, round 1"), self.goal(1)["goal"])

    def test_change_loop_refused_by_task_loop(self):
        """a task loop refuses the change loop and the design loop of its name, creating nothing"""
        path = self.project("task-blocks")
        self.assertEqual(self.task(path).returncode, 0)
        self.box.git(path, "switch", "-q", "-c", "feature/fix-readme")
        (path / "openspec/changes/fix-readme").mkdir(parents=True)
        (path / "openspec/changes/fix-readme/proposal.md").write_text("p\n", encoding="utf-8")
        self.box.git(path, "add", "openspec")
        self.box.git(path, "commit", "-qm", "change")
        self.box.git(path, "switch", "-q", "main")
        before = self.box.created()
        out = self.tstart(path, "fix-readme")
        self.assertNotEqual(out.returncode, 0, out.stdout)
        self.assertIn("task loop", out.stdout)
        self.assertIn("handoff-cleanup", out.stdout)
        self.assertFalse(Path(f"{path}-fix-readme").exists(), out.stdout)
        self.assertEqual(self.box.created(), before)
        design = self.box.tmp / "task-blocks-design"
        self.box.git(path, "worktree", "add", "-q", str(design), "feature/fix-readme")
        out = self.box.dstart(design, change="fix-readme", stderr=subprocess.STDOUT)
        self.assertNotEqual(out.returncode, 0, out.stdout)
        self.assertIn("task loop", out.stdout)
        self.assertFalse((design / D).exists(), out.stdout)
        self.assertEqual(self.box.created(), before)


class Rounds(Base):
    """2.1: routing, messages and handoff-set in a task loop, one loop walked through its rounds."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        p = cls.main = cls.project("task-rounds")
        cls.box.author_term("tS", "claude", p)
        out = cls.task(p, env={"HC_TERMINAL_ID": "tS"})
        assert out.returncode == 0, out.stdout
        cls.box.commit_in(p, "round 1")
        cls.head1 = cls.box.git(p, "rev-parse", "HEAD")
        cls.hw(p, *IMPLEMENT)
        cls.box.route_in(p)
        cls.reviewer = cls.goal(2)
        cls.r1 = cls.report(p, 1, "failure")
        cls.box.route_in(p)
        cls.repair = "\n".join(grep(cls.box.msgs(), "^sess-1\t"))
        cls.box.commit_in(p, "round 2")
        cls.head2 = cls.box.git(p, "rev-parse", "HEAD")
        cls.hw(p, *IMPLEMENT)
        cls.box.route_in(p)
        cls.second = "\n".join(grep(cls.box.msgs(), "^sess-2\t"))
        cls.report(p, 2, "done")
        cls.box.route_in(p)

    def test_reviewer_opened_in_the_checkout(self):
        goal = self.reviewer["goal"]
        self.assertEqual(self.reviewer["placement"]["path"], str(self.main))
        for part in (".agent-handoff/fix-readme/task.md", self.head1, ".agent-handoff/fix-readme/reviews/",
                     WRITE_ARG + " --change fix-readme --role review"):
            self.assertIn(part, goal)
        self.assertNotIn("change-impl-review", goal)

    def test_repair_request(self):
        for part in ("task.md", self.r1, WRITE_ARG, "--change fix-readme --role implement"):
            self.assertIn(part, self.repair)
        self.assertNotIn("openspec", self.repair)

    def test_second_review_round(self):
        for part in (self.head2, "task.md"):
            self.assertIn(part, self.second)
        self.assertNotIn("change-impl-review", self.second)

    def test_pass_completes_and_tells_the_starter(self):
        sends = grep(self.box.hc_sends(), "^tS\t")
        self.assertEqual(len(sends), 1, self.box.hc_sends())
        self.assertIn("handoff-cleanup fix-readme", sends[0])

    def test_finish_refused(self):
        for out in (self.box.finish_in(self.main, NAME, stderr=subprocess.STDOUT),
                    self.box.role_in(self.main, NAME, "finish", "codex:gpt-x:low", stderr=subprocess.STDOUT)):
            self.assertNotEqual(out.returncode, 0, out.stdout)
            self.assertIn("no finish stage", out.stdout)

    def test_max_round(self):
        out = self.box.role_in(self.main, NAME, "implement", "--max-round", "6", stderr=subprocess.STDOUT)
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertEqual(self.loop(self.main).value("stage_implement.max_round"), "6")


class SetReviewer(Base):
    """2.1: handoff-set review in a task loop."""

    def started(self, name):
        p = self.project(name)
        out = self.task(p)
        self.assertEqual(out.returncode, 0, out.stdout)
        return p

    def assert_refused(self, p, *args):
        before = read(p / D / "loop.yaml")
        worktrees = self.box.git(p, "worktree", "list")
        out = self.box.role_in(p, NAME, "review", *args, stderr=subprocess.STDOUT)
        self.assertNotEqual(out.returncode, 0, out.stdout)
        self.assertIn("checkout", out.stdout)
        self.assertEqual(read(p / D / "loop.yaml"), before)
        self.assertEqual(self.box.deleted(), "")
        self.assertEqual(self.box.git(p, "worktree", "list"), worktrees)

    def test_worktree_new_refused(self):
        """refused before the reviewer opened, and with --replace after"""
        p = self.started("task-set-new")
        self.assert_refused(p, "--worktree", "new")
        self.box.commit_in(p, "one")
        self.hw(p, *IMPLEMENT)
        self.box.route_in(p)
        self.assertEqual(self.loop(p).value("reviewer.session"), "sess-2")
        self.assert_refused(p, "codex:gpt-6.2-sol:high", "--worktree", "new", "--replace")

    def test_replace_in_the_checkout(self):
        p = self.started("task-set-replace")
        self.box.commit_in(p, "one")
        self.hw(p, *IMPLEMENT)
        self.box.route_in(p)
        out = self.box.role_in(p, NAME, "review", "codex:gpt-6.2-sol:high", "--replace", stderr=subprocess.STDOUT)
        self.assertEqual(out.returncode, 0, out.stdout)
        kv = self.loop(p)
        self.assertEqual((kv.value("reviewer.session"), kv.value("reviewer.worktree")), ("sess-3", str(p)), out.stdout)
        self.assertEqual(self.goal(3)["placement"]["path"], str(p))


class Cleanup(Base):
    """3.1: cleanup of a task loop keeps the checkout and the branch."""

    def passed(self, path, *args, work="work"):
        out = self.task(path, *args)
        self.assertEqual(out.returncode, 0, out.stdout)
        self.box.commit_in(path, work)
        self.hw(path, *IMPLEMENT)
        self.box.route_in(path)
        rel = self.report(path, 1, "done")
        self.box.route_in(path)
        return rel

    def clean(self, path, *args):
        return self.box.hclean(path, NAME, *args, stderr=subprocess.STDOUT)

    def test_passed_loop(self):
        p = self.project("task-clean")
        rel = self.passed(p)
        plan = self.clean(p)
        self.assertEqual(plan.returncode, 0, plan.stdout)
        removal = plan.stdout.split("worktrees to remove:", 1)[1].split("\n  ", 1)
        self.assertNotIn(str(p), removal[0], plan.stdout)
        out = self.clean(p, "--yes")
        self.assertEqual(out.returncode, 0, out.stdout)
        arc = p / ".agent-handoff/archive" / NAME / "task-01" / p.name
        for f in ("01-implement.yaml", "02-review.yaml", "task.md", "loop.yaml", rel.split(NAME + "/", 1)[1]):
            self.assertTrue((arc / f).is_file(), f + "\n" + out.stdout)
        self.assertEqual(sorted(self.box.deleted().splitlines()), ["sess-1", "sess-2"])
        self.assertFalse((p / D).exists())
        self.assertTrue(p.is_dir())
        self.assertEqual(self.box.git(p, "branch", "--show-current"), "main")
        # The name can be used again: the next cleanup archives to task-02.
        self.box.fresh_state("task-clean-2")
        self.passed(p, work="work again")
        before = sorted(x.name for x in arc.iterdir())
        out = self.clean(p, "--yes")
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertTrue((p / ".agent-handoff/archive" / NAME / "task-02" / p.name / "task.md").is_file(), out.stdout)
        self.assertEqual(sorted(x.name for x in arc.iterdir()), before)

    def test_report_named_like_a_loop_file(self):
        """an implement report at the checkout's task.md is archived beside, not over, the loop's task.md
        (codex-status-impl-r01/F-01)"""
        p = self.project("task-clean-collide")
        out = self.task(p)
        self.assertEqual(out.returncode, 0, out.stdout)
        self.box.commit_in(p, "work")
        (p / "task.md").write_text("implementation evidence\n", encoding="utf-8")
        with (p / ".git/info/exclude").open("a", encoding="utf-8") as stream:
            stream.write("/task.md\n")
        self.assertEqual(self.hw(p, *IMPLEMENT, "--report", "task.md").returncode, 0)
        self.box.route_in(p)
        self.report(p, 1, "done")
        self.box.route_in(p)
        out = self.clean(p, "--yes")
        self.assertEqual(out.returncode, 0, out.stdout)
        arc = p / ".agent-handoff/archive" / NAME / "task-01" / p.name
        self.assertEqual(read(arc / "task.md"), TASK, out.stdout)
        self.assertEqual(read(arc / "worktree/task.md"), "implementation evidence\n", out.stdout)

    def test_linked_worktree_kept(self):
        main = self.project("task-clean-linked")
        other = self.box.tmp / "task-clean-linked-other"
        self.box.git(main, "worktree", "add", "-q", "-b", "other", str(other))
        self.passed(other)
        out = self.clean(other, "--yes")
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertTrue(other.is_dir())
        self.assertEqual(self.box.git(other, "branch", "--show-current"), "other")
        self.assertTrue((main / ".agent-handoff/archive" / NAME / "task-01" / other.name / "task.md").is_file(), out.stdout)

    def test_reused_reviewer_kept(self):
        p = self.project("task-clean-reuse")
        out = self.task(p, "--reviewer-session", "rev-9")
        self.assertEqual(out.returncode, 0, out.stdout)
        self.box.commit_in(p, "work")
        self.hw(p, *IMPLEMENT)
        self.box.route_in(p)
        self.report(p, 1, "done")
        out = self.clean(p, "--yes")
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertEqual(self.box.deleted().splitlines(), ["sess-1"])

    def test_replaced_reused_reviewer_closed(self):
        """a reviewer that replaced the reused one is the loop's own (codex-handoff-task-loop-impl-r01/F-02)"""
        p = self.project("task-clean-reuse-replaced")
        self.assertEqual(self.task(p, "--reviewer-session", "rev-9").returncode, 0)
        self.box.commit_in(p, "work")
        self.hw(p, *IMPLEMENT)
        self.box.route_in(p)
        out = self.box.role_in(p, NAME, "review", "codex:gpt-6.2-sol:high", "--replace", stderr=subprocess.STDOUT)
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertEqual(self.loop(p).value("reviewer.session"), "sess-2", out.stdout)
        self.report(p, 1, "done")
        out = self.clean(p, "--yes")
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertEqual(sorted(self.box.deleted().splitlines()), ["rev-9", "sess-1", "sess-2"])

    def test_session_not_deleted(self):
        """a session Xirp did not delete and still lists stops cleanup with the loop kept (codex-handoff-task-loop-impl-r01/F-06)"""
        p = self.project("task-clean-delete-fail")
        self.passed(p)
        (self.box.state / "delete-fail").touch()
        out = self.clean(p, "--yes")
        self.assertNotEqual(out.returncode, 0, out.stdout)
        self.assertTrue((p / D / "loop.yaml").is_file(), out.stdout)
        (self.box.state / "delete-fail").unlink()
        out = self.clean(p, "--yes")
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertFalse((p / D).exists(), out.stdout)

    def test_no_xirp(self):
        """without the Xirp CLI the sessions stay open, so cleanup stops with the loop kept (codex-handoff-task-loop-impl-r02/F-06)"""
        p = self.project("task-clean-no-xirp")
        self.passed(p)
        out = self.box.hclean(p, NAME, "--yes", env={"PATH": self.box.path_without("xirp")}, stderr=subprocess.STDOUT)
        self.assertNotEqual(out.returncode, 0, out.stdout)
        self.assertTrue((p / D / "loop.yaml").is_file(), out.stdout)
        out = self.clean(p, "--yes")
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertEqual(sorted(self.box.deleted().splitlines()), ["sess-1", "sess-2"])

    def test_not_passed(self):
        p = self.project("task-clean-open")
        self.assertEqual(self.task(p).returncode, 0)
        self.box.commit_in(p, "work")
        self.hw(p, *IMPLEMENT)
        self.box.route_in(p)
        self.report(p, 1, "failure")
        out = self.clean(p, "--yes")
        self.assertNotEqual(out.returncode, 0, out.stdout)
        self.assertIn("02-review.yaml", out.stdout)
        self.assertTrue((p / D / "loop.yaml").is_file())
        self.assertEqual(self.box.deleted(), "")

    def test_unclean(self):
        p = self.project("task-clean-dirty")
        self.passed(p)
        (p / "README.md").write_text("dirty\n", encoding="utf-8")
        out = self.clean(p, "--yes")
        self.assertNotEqual(out.returncode, 0, out.stdout)
        self.assertIn(str(p), out.stdout)
        self.assertFalse((p / ".agent-handoff/archive").exists())
        self.assertEqual(self.box.deleted(), "")


if __name__ == "__main__":
    unittest.main()


class DialogResume(Base):
    """An implementer stopped at a dialog is sent the task by the same command (codex-handoff-task-loop-impl-r01/F-03)."""

    def test_rerun_resumes(self):
        p = self.box.tmp / "task-dialog"
        self.box.new_repo(p)
        (p / ".agent-handoff").mkdir()
        self.box._host_roles(p, "herdr", [])
        self.box.seed_workflows(p)
        self.box.use_project(p)
        self.box.fresh_state("task-dialog")
        (self.box.hs() / "not-ready").touch()
        out = self.task(p)
        self.assertNotEqual(out.returncode, 0, out.stdout)
        self.assertEqual(self.loop(p).value("implementer.pending_prompt"), "true", out.stdout)
        self.assertIn("handoff-start --name fix-readme", out.stdout)
        (self.box.hs() / "not-ready").unlink()
        # Another checkout of the repository does not resume it (codex-handoff-task-loop-impl-r02/F-03).
        other = self.box.tmp / "task-dialog-other"
        self.box.git(p, "worktree", "add", "-q", "-b", "other", str(other))
        prompts = self.box.herdr_prompts()
        out = self.task(other)
        self.assertNotEqual(out.returncode, 0, out.stdout)
        self.assertIn(str(p / D), out.stdout)
        self.assertEqual(self.loop(p).value("implementer.pending_prompt"), "true", out.stdout)
        self.assertEqual(self.box.herdr_prompts(), prompts)
        self.assertFalse((other / D).exists())
        out = self.task(p)
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertTrue(grep(self.box.herdr_prompts(), "task.md"), self.box.herdr_prompts())
        self.assertEqual(read(p / D / "task.md"), TASK)
        out = self.task(p)
        self.assertNotEqual(out.returncode, 0, out.stdout)
        self.assertIn("already exists", out.stdout)
