"""Workflows with stages of any name (generalize-handoff-stages): an auto-deployment loop (deployment -> log -> end, log a
gate with a worktree of its own) run end to end through the fake Xirp, the branch following the work between the
worktrees, the start options that name stages, and a task loop that runs every stage."""
import json
import subprocess
import unittest
from pathlib import Path

from handoffcases import Sandbox, grep, kvfile, read

HANDOFF = ".agent-handoff/add-export"
ROLES = """deployer:
  host: xirp
  harness: claude
  model: opus
  effort: high
  name: "claude - deploy - {change}"
logger:
  host: xirp
  harness: codex
  model: gpt-6.2-sol
  effort: high
  name: "codex - log - {change}"
"""
FLOW = """default: auto-deployment

auto-deployment:
  start: deployment
  deployment:
    role: deployer
    prompt: "deploy {change} round {round} report [{report}]"
    next: log
    max_round: 2
  log:
    role: logger
    prompt: "log {change} round {round} at {head}"
    worktree: new
    failure: deployment
    next: end
"""
DEPLOYED = ("--role", "deployment", "--status", "done", "--head", "HEAD")


class AutoDeploymentLoop(unittest.TestCase):
    """One loop, step by step: each test continues where the previous one stopped."""

    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.addClassCleanup(cls.box.close)
        cls.main = cls.box.tmp / "deploy"
        cls.box.new_project(cls.main)
        (cls.main / ".agent-handoff/roles.yaml").write_text(ROLES, encoding="utf-8")
        (cls.main / ".agent-handoff/workflows.yaml").write_text(FLOW, encoding="utf-8")
        cls.box.use_project(cls.main)
        cls.box.fresh_state("deploy")
        cls.start = Path(f"{cls.main}-add-export")
        cls.log = Path(f"{cls.start}-log")

    def kv(self, wt=None):
        return kvfile.load(str((wt or self.start) / HANDOFF / "loop.yaml"))

    def branch(self, wt):
        return self.box.git(wt, "branch", "--show-current")

    def head(self, wt):
        return self.box.git(wt, "rev-parse", "HEAD")

    def records(self):
        return sorted(p.name for wt in (self.start, self.log) if (wt / HANDOFF).is_dir()
                      for p in (wt / HANDOFF).iterdir() if p.name[:2].isdigit())

    def test_01_start(self):
        """handoff-start opens only the start stage and records the loop in sections named after the stages"""
        out = self.box.start_in(self.main, "add-export", stderr=subprocess.STDOUT)
        self.assertEqual((out.returncode, self.box.created()), (0, "1"), out.stdout)
        kv = self.kv()
        self.assertEqual((kv.value("start"), kv.value("session_deployment.session"), kv.value("session_log.session"),
                          kv.value("template_log.worktree"), kv.value("stage_log.failure")),
                         ("deployment", "sess-1", "", "new", "deployment"))
        for sec in ("implementer", "reviewer", "finish", "stage_implement"):
            self.assertEqual(kv.section(sec), {}, sec)
        self.assertIn("deploy add-export round 1", json.loads(read(self.box.state / "create-1.json"))["goal"])

    def test_02_next_moves_the_branch(self):
        """deployment's done record goes to log: its own worktree is created, the branch moves there at the record's
        head, the start worktree stays detached at it, log opens, and one next notice names both stages"""
        self.box.commit_in(self.start, "deploy one")
        type(self).x = self.head(self.start)
        self.box.hw(self.start, *DEPLOYED).check_returncode()
        self.box.route_in(self.start)
        self.assertEqual((self.branch(self.log), self.head(self.log)), ("feature/add-export", self.x))
        self.assertEqual((self.branch(self.start), self.head(self.start)), ("", self.x))
        self.assertEqual(self.box.created(), "2")
        self.assertEqual(self.kv(self.log).value("session_log.worktree"), str(self.log))
        self.assertEqual(self.kv().value("session_log.session"), "sess-2")
        goal = json.loads(read(self.box.state / "create-2.json"))["goal"]
        self.assertTrue(goal.startswith("log add-export round 1 at %s " % self.x), goal)
        self.assertIn("--role log --status <done|failure|blocked> --head %s" % self.x, goal)
        self.assertEqual(self.box.kinds(), "next")
        self.assertTrue(self.box.jt(lambda e: (e["stage"], e["target"]) == ("deployment", "log")), self.box.jl())
        self.assertIn("01-deployment.yaml action=log:opened:sess-2", read(self.start / HANDOFF / "routing.log"))

    def test_03_failure_moves_the_branch_back(self):
        """log's failure goes back to deployment: the branch returns to the start worktree, log's worktree stays
        detached, deployment is messaged for its round 2 with log's report"""
        self.box.wrpt(self.log)
        out = self.box.hw(self.log, "--role", "log", "--status", "failure", "--head", self.x, "--report", "r.md")
        self.assertEqual(out.returncode, 0, out.stdout)
        self.box.route_in(self.log)
        self.assertEqual((self.branch(self.start), self.branch(self.log)), ("feature/add-export", ""))
        message = grep(self.box.msgs(), "^sess-1\t")[-1]
        self.assertIn("deploy add-export round 2 report [%s/r.md]" % self.log, message)
        self.assertEqual(self.box.kinds(), "next failure")
        self.assertEqual(self.records(), ["01-deployment.yaml", "02-log.yaml"])

    def test_04_round_limit_on_the_failure_stage(self):
        """a second failure after deployment's second record stops at deployment's max_round of 2"""
        self.box.commit_in(self.start, "deploy two")
        type(self).y = self.head(self.start)
        self.box.hw(self.start, *DEPLOYED).check_returncode()
        self.box.route_in(self.start)
        self.assertEqual(self.head(self.log), self.y)
        self.assertEqual(kvfile.load(str(self.start / HANDOFF / "03-deployment.yaml")).value("round"), "2")
        self.box.hw(self.log, "--role", "log", "--status", "failure", "--head", self.y, "--report", "r.md")
        sends = len(grep(self.box.msgs(), "^sess-1\t"))
        self.box.route_in(self.log)
        self.assertEqual(len(grep(self.box.msgs(), "^sess-1\t")), sends)
        self.assertTrue(self.box.jt(lambda e: e["kind"] == "attention"
                                    and "handoff-set add-export deployment --max-round" in e["next"]), self.box.jl())

    def test_05_raised_limit_and_end(self):
        """raising the limit hands the failure back once; then deployment and log finish the loop with an end notice"""
        out = self.box.role_in(self.start, "add-export", "deployment", "--max-round", "3", stderr=subprocess.STDOUT)
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertEqual(self.branch(self.start), "feature/add-export")
        self.assertIn("round 3", grep(self.box.msgs(), "^sess-1\t")[-1])
        self.box.commit_in(self.start, "deploy three")
        self.box.hw(self.start, *DEPLOYED).check_returncode()
        self.box.route_in(self.start)
        self.box.hw(self.log, "--role", "log", "--status", "done", "--head", "HEAD", "--report", "r.md")
        self.box.route_in(self.log)
        self.assertEqual(self.box.kinds().split()[-1], "end")
        self.assertEqual(self.records()[-1], "06-log.yaml")
        out = self.box.hclean(self.main, "add-export", "--yes", stderr=subprocess.STDOUT)
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertFalse(self.start.exists() or self.log.exists(), out.stdout)


class BranchMoveFailures(unittest.TestCase):
    """The branch stays where it was when a move cannot be made (design D6)."""

    def setUp(self):
        self.box = Sandbox()
        self.addCleanup(self.box.close)
        self.main = self.box.tmp / "move"
        self.box.new_project(self.main)
        (self.main / ".agent-handoff/roles.yaml").write_text(ROLES, encoding="utf-8")
        (self.main / ".agent-handoff/workflows.yaml").write_text(FLOW, encoding="utf-8")
        self.box.use_project(self.main)
        self.box.fresh_state("move")
        self.box.start_in(self.main, "add-export", stderr=subprocess.STDOUT, check=True)
        self.start = Path(f"{self.main}-add-export")
        self.log = Path(f"{self.start}-log")
        self.box.wrpt(self.start)
        self.box.commit_in(self.start, "one")
        self.box.hw(self.start, *DEPLOYED).check_returncode()
        self.box.route_in(self.start)
        self.box.wrpt(self.log)
        self.box.hw(self.log, "--role", "log", "--status", "failure", "--head", "HEAD", "--report", "r.md").check_returncode()
        self.box.route_in(self.log)
        self.box.commit_in(self.start, "two")
        self.y = self.box.git(self.start, "rev-parse", "HEAD")
        self.box.hw(self.start, *DEPLOYED).check_returncode()

    def gitdir(self, wt):
        return Path(self.box.git(wt, "rev-parse", "--path-format=absolute", "--git-dir"))

    def test_unclean_receiving_worktree(self):
        """a dirty log worktree stops the hand-over naming it; the branch stays in the start worktree, log gets nothing"""
        (self.log / "stray.txt").write_text("x\n")
        sends = self.box.msgs()
        self.box.route_in(self.start)
        self.assertEqual(self.box.git(self.start, "branch", "--show-current"), "feature/add-export")
        self.assertEqual(self.box.msgs(), sends)
        self.assertTrue(self.box.jt(lambda e: e["kind"] == "attention" and str(self.log) in e["detail"]), self.box.jl())
        self.assertTrue(self.box.routed(self.start, "03-deployment.yaml"))

    def test_checkout_refused_after_the_source_let_go(self):
        """git refusing the branch in the log worktree after the start worktree let it go: the start worktree takes the
        branch back at its commit, the log worktree is unchanged, and nothing is handed over"""
        before = self.box.git(self.log, "rev-parse", "HEAD")
        lock = self.gitdir(self.log) / "index.lock"
        lock.touch()
        try:
            sends = self.box.msgs()
            self.box.route_in(self.start)
        finally:
            lock.unlink()
        self.assertEqual((self.box.git(self.start, "branch", "--show-current"), self.box.git(self.start, "rev-parse", "HEAD")),
                         ("feature/add-export", self.y))
        self.assertEqual((self.box.git(self.log, "branch", "--show-current"), self.box.git(self.log, "rev-parse", "HEAD")),
                         ("", before))
        self.assertEqual(self.box.msgs(), sends)
        self.assertIn("03-deployment.yaml action=user:branch-move-failed", read(self.start / HANDOFF / "routing.log"))

    def test_holder_lookup_fails(self):
        """git failing once to list the worktrees that hold the branch: the hand-over stops with one notice, the
        branch stays in the start worktree, and log is neither opened nor messaged (codex-stages-impl-r01/F-03)"""
        # The log worktree is clean at the record's commit, so only the holder check can stop the hand-over.
        self.box.git(self.log, "checkout", "-q", "--detach", self.y)
        marker = self.box.tmp / "list-fail"
        marker.touch()
        before = self.box.git(self.log, "rev-parse", "HEAD")
        sends, created = self.box.msgs(), self.box.created()
        self.box.route_in(self.start, env={"PATH": f"{self.box.gitshim}:{self.box.fake_path}",
                                           "FAKE_GIT_LIST_FAIL": marker})
        self.assertFalse(marker.exists(), "the injected failure was not hit")
        self.assertEqual((self.box.git(self.start, "branch", "--show-current"), self.box.git(self.start, "rev-parse", "HEAD")),
                         ("feature/add-export", self.y))
        self.assertEqual((self.box.git(self.log, "branch", "--show-current"), self.box.git(self.log, "rev-parse", "HEAD")),
                         ("", before))
        self.assertEqual((self.box.msgs(), self.box.created()), (sends, created))
        self.assertTrue(self.box.jt(lambda e: e["kind"] == "attention"), self.box.jl())
        self.assertIn("03-deployment.yaml action=user:branch-unknown", read(self.start / HANDOFF / "routing.log"))

    def test_receiving_checkout_moved_while_delivery_waited(self):
        """the branch moved to log, the message failed, then log's HEAD moved on: the retry stops naming both commits;
        a retry with log still at the record's commit hands it over once"""
        (self.box.state / "msg-fail").touch()
        self.box.route_in(self.start)
        (self.box.state / "msg-fail").unlink()
        self.assertEqual(self.box.git(self.log, "branch", "--show-current"), "feature/add-export")
        self.assertFalse(self.box.routed(self.start, "03-deployment.yaml"))
        self.box.commit_in(self.log, "moved on")
        z = self.box.git(self.log, "rev-parse", "HEAD")
        self.box.route_in(self.start)
        self.assertEqual(len(grep(self.box.msgs(), "^sess-2\t")), 0, self.box.msgs())
        self.assertTrue(self.box.jt(lambda e: self.y[:7] in e["detail"] and z[:7] in e["detail"]), self.box.jl())
        self.assertEqual(self.box.git(self.log, "rev-parse", "HEAD"), z)

    def test_retry_with_the_receiving_checkout_unchanged(self):
        (self.box.state / "msg-fail").touch()
        self.box.route_in(self.start)
        (self.box.state / "msg-fail").unlink()
        self.box.route_in(self.start)
        self.assertEqual(len(grep(self.box.msgs(), "^sess-2\t")), 1, self.box.msgs())
        self.assertTrue(self.box.routed(self.start, "03-deployment.yaml"))


class StartOptions(unittest.TestCase):
    """--set and --session name stages; the removed options say what replaces them (design D11)."""

    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.addClassCleanup(cls.box.close)

    def project(self, name):
        path = self.box.tmp / name
        self.box.new_project(path)
        (path / ".agent-handoff/roles.yaml").write_text(ROLES, encoding="utf-8")
        (path / ".agent-handoff/workflows.yaml").write_text(FLOW, encoding="utf-8")
        self.box.use_project(path)
        self.box.fresh_state(name)
        return path

    def refused(self, path, *args):
        out = self.box.start_in(path, "add-export", *args, stderr=subprocess.STDOUT)
        self.assertNotEqual(out.returncode, 0, out.stdout)
        self.assertEqual(self.box.created(), "0", out.stdout)
        self.assertFalse(Path(f"{path}-add-export").exists(), out.stdout)
        return out.stdout

    def test_old_options(self):
        path = self.project("opt-old")
        self.assertIn("--set <stage>=<override>", self.refused(path, "--impl", "claude:opus:high"))
        self.assertIn("--set <stage>=<override>", self.refused(path, "--review", "codex:gpt-6.2-sol:high"))
        self.assertIn("--session <stage>=<session>", self.refused(path, "--reviewer-session", "s1"))

    def test_stage_not_in_workflow(self):
        out = self.refused(self.project("opt-stage"), "--set", "review=claude:opus:high")
        self.assertIn("'review' is not a stage of the workflow auto-deployment", out)
        self.assertIn("deployment, log", out)

    def test_session_for_the_start_stage(self):
        out = self.refused(self.project("opt-start"), "--session", "deployment=s1")
        self.assertIn("start stage", out)

    def test_two_stages_overridden(self):
        """each --set lands in its stage's template; roles.yaml is unchanged"""
        path = self.project("opt-set")
        before = read(path / ".agent-handoff/roles.yaml")
        out = self.box.start_in(path, "add-export", "--set", "deployment=codex:gpt-6.2-sol:medium",
                                "--set", "log=claude:sonnet:high", stderr=subprocess.STDOUT)
        self.assertEqual(out.returncode, 0, out.stdout)
        kv = kvfile.load(str(Path(f"{path}-add-export") / HANDOFF / "loop.yaml"))
        self.assertEqual((kv.value("template_deployment.harness"), kv.value("template_deployment.name"),
                          kv.value("template_log.model")), ("codex", "codex - deploy - {change}", "sonnet"))
        self.assertEqual(read(path / ".agent-handoff/roles.yaml"), before)


class TaskLoopStages(unittest.TestCase):
    def test_every_stage_runs(self):
        """a task loop of coding-auto-flow records the three stages and hands a passing review to finish"""
        box = Sandbox()
        self.addCleanup(box.close)
        path = box.tmp / "task-auto"
        box.new_project(path)
        box.use_project(path)
        box.fresh_state("task-auto")
        out = box.start_in(path, "--name", "fix-readme", "--prompt", "tidy", "--workflow", "coding-auto-flow",
                           stderr=subprocess.STDOUT)
        self.assertEqual(out.returncode, 0, out.stdout)
        loop = path / ".agent-handoff/fix-readme"
        kv = kvfile.load(str(loop / "loop.yaml"))
        self.assertEqual([kv.value("stage_%s.next" % s) for s in ("implement", "review", "finish")],
                         ["review", "finish", "end"])
        box.rpt(path)
        box.commit_in(path, "tidy")
        for args in (("--role", "implement", "--status", "done", "--head", "HEAD"),
                     ("--role", "review", "--status", "done", "--head", "HEAD", "--report", "r.md")):
            box.run_write(path, ("--change", "fix-readme", *args, "--note", "n"), stderr=subprocess.STDOUT).check_returncode()
            box.route_in(path)
        self.assertEqual((box.created(), kvfile.load(str(loop / "loop.yaml")).value("session_finish.session")),
                         ("3", "sess-3"))


if __name__ == "__main__":
    unittest.main()
