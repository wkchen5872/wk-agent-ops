import subprocess
import unittest
from types import SimpleNamespace

from handoffcases import LINK_FAULT, Sandbox, kvfile, read

IMPLEMENT = ("--role", "implement", "--status", "done", "--head", "HEAD")
REVIEW_ROLE = ("--role", "review", "--head", "HEAD")
REVIEW = (*REVIEW_ROLE, "--status", "done")


LOOP = ("change: add-export\nworkflow: auto-deployment\nstart: deployment\nstage_deployment:\n  next: log\n"
        "  max_round: 3\nstage_log:\n  next: end\n  failure: deployment\nsession_deployment:\n  worktree: {wt}\n")


STAGES = "start: implement\nstage_implement:\n  next: review\nstage_review:\n  next: end\n  failure: implement\n"


class LoopStageCases(unittest.TestCase):
    """handoff-write in a loop: --role is a stage of its workflow, failure only from a stage that sets failure, and a
    record's round counts its own stage's records (generalize-handoff-stages D3)."""

    def setUp(self):
        self.box = Sandbox()
        self.addCleanup(self.box.close)
        self.repo = self.box.tmp / "stage-repo"
        self.box.new_repo(self.repo)
        self.directory = self.repo / ".agent-handoff/add-export"
        self.directory.mkdir(parents=True)
        (self.directory / "loop.yaml").write_text(LOOP.format(wt=self.repo), encoding="utf-8")
        self.box.rpt(self.repo)

    def write(self, *args):
        return self.box.run_write(self.repo, ("--change", "add-export", "--head", "HEAD", "--note", "n", *args),
                                  stderr=subprocess.STDOUT)

    def records(self):
        return sorted(p.name for p in self.directory.iterdir() if p.name[:2].isdigit())

    def test_any_stage_of_the_loop(self):
        """a record of each stage is NN-<stage>.yaml; a stage of another workflow is refused naming the loop's stages"""
        self.assertEqual(self.write("--role", "deployment", "--status", "done").returncode, 0)
        self.assertEqual(self.write("--role", "log", "--status", "done").returncode, 0)
        out = self.write("--role", "review", "--status", "done")
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("deployment, log", out.stdout)
        self.assertEqual(self.records(), ["01-deployment.yaml", "02-log.yaml"])

    def test_failure_only_from_a_gate(self):
        """failure from a stage without failure is refused, saying so; the gate's failure is written"""
        out = self.write("--role", "deployment", "--status", "failure", "--report", "r.md")
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("the deployment stage has no failure route", out.stdout)
        self.assertEqual(self.records(), [])
        self.assertEqual(self.write("--role", "log", "--status", "failure", "--report", "r.md").returncode, 0)
        self.assertEqual(kvfile.load(str(self.directory / "01-log.yaml")).value("status"), "failure")

    def test_round_counts_the_stage(self):
        """a stage's round is its own records so far, this one included"""
        for role in ("deployment", "log", "deployment", "log", "deployment", "log"):
            self.assertEqual(self.write("--role", role, "--status", "done").returncode, 0)
        rounds = [kvfile.load(str(self.directory / n)).value("round") for n in self.records()]
        self.assertEqual(rounds, ["1", "1", "2", "2", "3", "3"])
        self.write("--role", "deployment", "--status", "blocked")
        self.assertEqual(kvfile.load(str(self.directory / "07-deployment.yaml")).value("round"), "4")


class WriteCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.addClassCleanup(cls.box.close)
        cls.repo = cls.box.tmp / "write-repo"
        cls.box.new_repo(cls.repo)
        cls.head = cls.box.git(cls.repo, "rev-parse", "HEAD")
        cls.directory = cls.repo / ".agent-handoff/add-export"
        cls.first = cls.directory / "01-implement.yaml"

    def write(self, directory, *args, change="add-export"):
        return self.box.run_write(directory, ("--change", change, *args), stderr=subprocess.STDOUT)

    def get(self, path, key):
        value = kvfile.load(str(path)).get(key)
        return SimpleNamespace(stdout=value or "", returncode=0 if value is not None else 1)

    def reject(self, *args, names=()):
        result = self.write(self.repo, *args)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(len([path for path in self.directory.iterdir() if not path.name.startswith(".")]),
                         self.count, "left a file")
        for name in names:
            self.assertIn(name, result.stdout)
        return result

    def test_write_01(self):
        """writes the first record as 01-implement.yaml"""
        out = self.write(self.repo, *IMPLEMENT, "--note", "round one")
        self.assertTrue(out.returncode == 0 and self.first.is_file(), out.stdout)

    def test_write_02(self):
        """records change, round, role, status, full head, note and at, in that order"""
        expected = {"change": "add-export", "role": "implement", "status": "done",
                    "head": self.head, "round": "1", "note": "round one"}
        self.assertEqual({key: self.get(self.first, key).stdout for key in expected}, expected)
        keys = [line.split(":", 1)[0] for line in read(self.first).splitlines() if line and line[0] != " "]
        self.assertEqual(keys[:7], ["change", "round", "role", "status", "head", "note", "at"])

    def test_write_03(self):
        """implement record has no verdict"""
        self.assertNotEqual(self.get(self.first, "verdict").returncode, 0)

    def test_write_04(self):
        """at is ISO 8601 with offset"""
        self.assertRegex(self.get(self.first, "at").stdout,
                         r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}[+-][0-9]{2}:[0-9]{2}$")

    def test_write_05(self):
        """record does not show in git status"""
        self.assertEqual(self.box.git(self.repo, "status", "--porcelain"), "")

    def test_write_06(self):
        """a failure review is 02-review.yaml with status failure, report, note, round 1 and no verdict"""
        (self.repo / "reports").mkdir()
        (self.repo / "reports/r01.md").write_text("report\n", encoding="utf-8")
        with (self.repo / ".git/info/exclude").open("a", encoding="utf-8") as stream:
            stream.write("/reports/\n")
        out = self.write(self.repo, *REVIEW_ROLE, "--status", "failure", "--report", "reports/r01.md",
                         "--note", "two findings")
        path = self.directory / "02-review.yaml"
        self.assertTrue(out.returncode == 0 and path.is_file(), out.stdout)
        self.assertEqual([self.get(path, key).stdout for key in ("status", "report", "note", "round")],
                         ["failure", "reports/r01.md", "two findings", "1"])
        self.assertNotEqual(self.get(path, "verdict").returncode, 0)

    def test_write_07(self):
        """next implement record is 03 in round 2 and earlier files are unchanged"""
        before = read(self.first)
        self.write(self.repo, *IMPLEMENT, "--note", "round two")
        path = self.directory / "03-implement.yaml"
        self.assertTrue(path.is_file())
        self.assertEqual(self.get(path, "round").stdout, "2")
        self.assertEqual(read(self.first), before)
        type(self).count = len([path for path in self.directory.iterdir() if not path.name.startswith(".")])

    def test_write_08(self):
        """rejects an unknown status and names the allowed values"""
        out = self.reject(*REVIEW_ROLE, "--status", "approve", "--report", "reports/r01.md", "--note", "n",
                          names=("--status",))
        for value in ("done", "failure", "blocked"):
            self.assertIn(value, out.stdout)

    def test_write_09(self):
        """rejects a role that is not a stage name, with no loop.yaml as with one"""
        for role in ("End", "end", "my stage"):
            with self.subTest(role):
                self.reject("--role", role, "--status", "done", "--head", "HEAD", "--note", "n", names=("--role",))

    def test_write_10(self):
        """rejects an unknown status with one handoff-write line on stderr and exit 1"""
        out = self.box.run_write(self.repo, ("--change", "add-export", *REVIEW_ROLE, "--status", "approve",
                                             "--note", "n"), stderr=subprocess.PIPE)
        self.assertEqual(out.returncode, 1)
        lines = out.stderr.splitlines()
        self.assertEqual(len(lines), 1, out.stderr)
        self.assertTrue(lines[0].startswith("handoff-write:"), out.stderr)

    def test_write_11(self):
        """rejects a head that is not a commit"""
        self.reject("--role", "implement", "--status", "done", "--head", "deadbeefdeadbeef", "--note", "n")

    def test_write_12(self):
        """rejects a failure without a report"""
        self.reject(*REVIEW_ROLE, "--status", "failure", "--note", "n", names=("--report",))

    def test_write_13(self):
        """rejects a report that does not exist"""
        self.reject(*REVIEW_ROLE, "--status", "done", "--report", "reports/none.md", "--note", "n",
                    names=("--report",))

    def test_write_15(self):
        """rejects --verdict and names the --status that replaces the call"""
        cases = ((("--status", "done", "--verdict", "pass"), "--status done"),
                 (("--status", "done", "--verdict", "changes-required"), "--status failure"),
                 (("--status", "blocked", "--verdict", "pass"), "--status blocked"),
                 (("--status", "blocked", "--verdict", "changes-required"), "--status blocked"),
                 (("--status", "done", "--verdict", "blocked"), "--status blocked"))
        for args, replacement in cases:
            with self.subTest(args):
                self.reject(*REVIEW_ROLE, *args, "--report", "reports/r01.md", "--note", "n",
                            names=("--verdict", "with " + replacement))

    def test_write_15a(self):
        """rejects a missing or blank note"""
        self.reject(*IMPLEMENT, names=("--note",))
        self.reject(*IMPLEMENT, "--note", "  ", names=("--note",))

    def test_write_15b(self):
        """rejects a report that leaves the worktree by .. or by a symbolic link"""
        outside = self.box.tmp / "notes"
        outside.mkdir(exist_ok=True)
        (outside / "r.md").write_text("r\n", encoding="utf-8")
        link = self.repo / "reports/link.md"
        link.symlink_to(outside / "r.md")
        for report in ("../notes/r.md", "reports/link.md"):
            with self.subTest(report):
                self.reject(*REVIEW_ROLE, "--status", "failure", "--report", report, "--note", "n",
                            names=("--report", "inside this worktree"))

    def test_write_16(self):
        """rejects a change id that leaves .agent-handoff/"""
        self.assertNotEqual(self.write(self.repo, *IMPLEMENT, "--note", "n", change="../escape").returncode, 0)
        self.assertFalse((self.repo / ".agent-handoff/escape").exists())
        self.assertFalse((self.repo / "escape").exists())

    def test_write_17(self):
        """sequence continues across the implementer and review worktrees"""
        wa, wb = self.box.tmp / "seq-a", self.box.tmp / "seq-b"
        self.box.new_repo(wa)
        self.box.git(wa, "worktree", "add", "-q", "--detach", wb, "HEAD")
        loopdir = ".agent-handoff/add-export"
        for directory in (wa, wb):
            loop = directory / loopdir / "loop.yaml"
            loop.parent.mkdir(parents=True)
            loop.write_text(f"change: add-export\n{STAGES}session_implement:\n  worktree: {wa}\n"
                            f"session_review:\n  worktree: {wb}\n", encoding="utf-8")
        self.write(wa, *IMPLEMENT, "--note", "n")
        (wb / "reports").mkdir()
        (wb / "reports/r.md").write_text("r\n", encoding="utf-8")
        self.write(wb, *REVIEW_ROLE, "--status", "failure", "--report", "reports/r.md", "--note", "n")
        self.write(wa, *IMPLEMENT, "--note", "n")
        for directory, filename in ((wa, "01-implement.yaml"), (wb, "02-review.yaml"), (wa, "03-implement.yaml")):
            self.assertTrue((directory / loopdir / filename).is_file(), filename)

    def test_write_18(self):
        """a worktree listed for several roles is counted once"""
        project = self.box.tmp / "seq-shared"
        self.box.new_repo(project)
        loop = project / ".agent-handoff/add-export/loop.yaml"
        loop.parent.mkdir(parents=True)
        (project / "r").mkdir()
        (project / "r/x.md").write_text("r\n", encoding="utf-8")
        with (project / ".git/info/exclude").open("a", encoding="utf-8") as stream:
            stream.write("/r/\n")
        loop.write_text(f"change: add-export\n{STAGES}session_implement:\n  worktree: {project}\n"
                        f"session_review:\n  worktree: {project}\n", encoding="utf-8")
        self.write(project, *IMPLEMENT, "--note", "n")
        self.write(project, *REVIEW, "--report", "r/x.md", "--note", "n")
        self.assertEqual(self.get(loop.with_name("02-review.yaml"), "round").stdout, "1")


class FullLoopCases(unittest.TestCase):
    """a loop holds records 01 to 99; the writer refuses a 100th (codex-add-handoff-workflows-r03/F-07)"""

    def test_record_past_99_refused(self):
        box = Sandbox()
        self.addCleanup(box.close)
        repo = box.tmp / "full"
        box.new_repo(repo)
        directory = repo / ".agent-handoff/add-export"
        directory.mkdir(parents=True)
        (repo / "r.md").write_text("r\n")
        for n in range(1, 99):
            (directory / ("%02d-%s.yaml" % (n, "implement" if n % 2 else "review"))).write_text("role: x\n")
        last = box.run_write(repo, ("--change", "add-export", *IMPLEMENT, "--note", "n"), stderr=subprocess.STDOUT)
        self.assertEqual(last.returncode, 0, last.stdout)
        self.assertTrue((directory / "99-implement.yaml").is_file(), last.stdout)
        out = box.run_write(repo, ("--change", "add-export", *REVIEW, "--report", "r.md", "--note", "n"),
                            stderr=subprocess.STDOUT)
        self.assertNotEqual(out.returncode, 0, out.stdout)
        self.assertIn("99", out.stdout)
        self.assertIn("handoff-cleanup add-export --abandon", out.stdout)
        self.assertEqual(sorted(p.name for p in directory.iterdir() if p.name[:1].isdigit())[-1], "99-implement.yaml")


class PublishFaultCases(unittest.TestCase):
    """A record whose publication is refused once (codex-handoff-write-impl-r01/F-01)."""

    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.addClassCleanup(cls.box.close)
        cls.repo = cls.box.tmp / "publish-repo"
        cls.box.new_repo(cls.repo)
        cls.directory = cls.repo / ".agent-handoff/add-export"
        assert cls.box.run_write(cls.repo, ("--change", "add-export", *IMPLEMENT, "--note", "n")).returncode == 0

    def faulty_write(self, mode):
        return self.box.run_write(self.repo, ("--change", "add-export", *IMPLEMENT, "--note", "n"),
                                  env={"PYTHONPATH": LINK_FAULT, "PYTHONDONTWRITEBYTECODE": "1", "HANDOFF_TEST_LINK": mode}, stderr=subprocess.STDOUT)

    def listing(self):
        return sorted(path.name for path in self.directory.iterdir())

    def test_refused_publication_is_a_handoff_write_error(self):
        """a refused publication exits 1 with a handoff-write reason, keeps the records and leaves no new file"""
        before = (self.listing(), (self.directory / "01-implement.yaml").read_bytes())
        result = self.faulty_write("eacces")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertRegex(result.stdout, r"^handoff-write: .*Permission denied")
        self.assertNotIn("Traceback", result.stdout)
        self.assertEqual((self.listing(), (self.directory / "01-implement.yaml").read_bytes()), before, result.stdout)

    def test_record_appearing_while_writing_is_not_overwritten(self):
        """a record that appears while writing is kept as it is and the write fails"""
        result = self.faulty_write("exists")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("handoff-write: record", result.stdout)
        self.assertIn("appeared while writing", result.stdout)
        self.assertEqual(read(self.directory / "02-implement.yaml"), "someone else\n")
        self.assertEqual(self.listing(), ["01-implement.yaml", "02-implement.yaml"], result.stdout)


class AcceptCases(unittest.TestCase):
    """records the writer accepts besides the round of WriteCases (agent-handoff-records)"""

    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.addClassCleanup(cls.box.close)
        cls.repo = cls.box.tmp / "accept-repo"
        cls.box.new_repo(cls.repo)
        cls.directory = cls.repo / ".agent-handoff/add-export"
        (cls.repo / "out").mkdir()
        (cls.repo / "out/notes.md").write_text("n\n", encoding="utf-8")
        with (cls.repo / ".git/info/exclude").open("a", encoding="utf-8") as stream:
            stream.write("/out/\n")

    def write(self, *args):
        out = self.box.run_write(self.repo, ("--change", "add-export", *args), stderr=subprocess.STDOUT)
        self.assertEqual(out.returncode, 0, out.stdout)
        return kvfile.load(out.stdout.strip().splitlines()[-1])

    def test_absolute_report_inside(self):
        """an absolute report path inside the worktree is stored relative to its root"""
        record = self.write("--role", "finish", "--status", "done", "--head", "HEAD", "--note", "archived",
                            "--report", str(self.repo / "out/notes.md"))
        self.assertEqual(record.value("report"), "out/notes.md")

    def test_review_done_without_report(self):
        """a passing review without --report has no report field"""
        record = self.write("--role", "review", "--status", "done", "--head", "HEAD", "--note", "passed")
        self.assertEqual((record.value("status"), record.get("report"), record.get("verdict")), ("done", None, None))

    def test_link_then_parent_names_the_file_read(self):
        """a path through a linked directory and then .. records the file that path opens, not its lexical twin
        (codex-status-impl-r01/F-02)"""
        (self.repo / "drafts/out").mkdir(parents=True)
        (self.repo / "drafts/notes.md").write_text("drafts\n", encoding="utf-8")
        (self.repo / "notes.md").write_text("root\n", encoding="utf-8")
        (self.repo / "latest").symlink_to("drafts/out")
        with (self.repo / ".git/info/exclude").open("a", encoding="utf-8") as stream:
            stream.write("/drafts/\n/notes.md\n/latest\n")
        record = self.write("--role", "finish", "--status", "done", "--head", "HEAD", "--note", "n",
                            "--report", "latest/../notes.md")
        self.assertEqual(read(self.repo / record.value("report")), "drafts\n")

    def test_unopenable_path_refused(self):
        """a path through a missing directory or a file, then .., cannot be opened and is refused
        (codex-status-impl-r01/F-02)"""
        (self.repo / "reports").mkdir(exist_ok=True)
        (self.repo / "reports/evidence.md").write_text("e\n", encoding="utf-8")
        with (self.repo / ".git/info/exclude").open("a", encoding="utf-8") as stream:
            stream.write("/reports/\n")
        for report in ("reports/renamed/../evidence.md", "reports/evidence.md/../evidence.md"):
            with self.subTest(report):
                before = sorted(p.name for p in self.directory.iterdir()) if self.directory.is_dir() else []
                out = self.box.run_write(self.repo, ("--change", "add-export", "--role", "review", "--status",
                                                     "failure", "--head", "HEAD", "--report", report, "--note", "n"),
                                         stderr=subprocess.STDOUT)
                self.assertNotEqual(out.returncode, 0, out.stdout)
                self.assertIn("--report", out.stdout)
                after = sorted(p.name for p in self.directory.iterdir()) if self.directory.is_dir() else []
                self.assertEqual(after, before)
