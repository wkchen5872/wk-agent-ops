import subprocess
import unittest
from types import SimpleNamespace

from handoffcases import LINK_FAULT, Sandbox, kvfile, read

IMPLEMENT = ("--role", "implement", "--status", "done", "--head", "HEAD")
REVIEW = ("--role", "review", "--status", "done", "--head", "HEAD")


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

    def reject(self, *args):
        result = self.write(self.repo, *args)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(len([path for path in self.directory.iterdir() if not path.name.startswith(".")]),
                         self.count, "left a file")

    def test_write_01(self):
        """writes the first record as 01-implement.yaml"""
        out = self.write(self.repo, *IMPLEMENT, "--note", "round one")
        self.assertTrue(out.returncode == 0 and self.first.is_file(), out.stdout)

    def test_write_02(self):
        """records change, role, status, full head, round and note"""
        expected = {"change": "add-export", "role": "implement", "status": "done",
                    "head": self.head, "round": "1", "note": "round one"}
        self.assertEqual({key: self.get(self.first, key).stdout for key in expected}, expected)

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
        """review record is 02-review.yaml with verdict, report and round 1"""
        (self.repo / "reports").mkdir()
        (self.repo / "reports/r01.md").write_text("report\n", encoding="utf-8")
        with (self.repo / ".git/info/exclude").open("a", encoding="utf-8") as stream:
            stream.write("/reports/\n")
        out = self.write(self.repo, *REVIEW, "--verdict", "changes-required", "--report", "reports/r01.md")
        path = self.directory / "02-review.yaml"
        self.assertTrue(out.returncode == 0 and path.is_file(), out.stdout)
        self.assertEqual([self.get(path, key).stdout for key in ("verdict", "report", "round")],
                         ["changes-required", "reports/r01.md", "1"])

    def test_write_07(self):
        """next implement record is 03 in round 2 and earlier files are unchanged"""
        before = read(self.first)
        self.write(self.repo, *IMPLEMENT)
        path = self.directory / "03-implement.yaml"
        self.assertTrue(path.is_file())
        self.assertEqual(self.get(path, "round").stdout, "2")
        self.assertEqual(read(self.first), before)
        type(self).count = len([path for path in self.directory.iterdir() if not path.name.startswith(".")])

    def test_write_08(self):
        """rejects an unknown verdict"""
        self.reject(*REVIEW, "--verdict", "approve", "--report", "reports/r01.md")

    def test_write_09(self):
        """rejects an unknown role"""
        self.reject("--role", "planner", "--status", "done", "--head", "HEAD")

    def test_write_10(self):
        """rejects an unknown status"""
        self.reject("--role", "implement", "--status", "ok", "--head", "HEAD")

    def test_write_11(self):
        """rejects a head that is not a commit"""
        self.reject("--role", "implement", "--status", "done", "--head", "deadbeefdeadbeef")

    def test_write_12(self):
        """rejects a review without a report"""
        self.reject(*REVIEW, "--verdict", "pass")

    def test_write_13(self):
        """rejects a report that does not exist"""
        self.reject(*REVIEW, "--verdict", "pass", "--report", "reports/none.md")

    def test_write_14(self):
        """rejects a verdict on an implement record"""
        self.reject(*IMPLEMENT, "--verdict", "pass")

    def test_write_15(self):
        """rejects a review without a verdict"""
        self.reject(*REVIEW, "--report", "reports/r01.md")

    def test_write_16(self):
        """rejects a change id that leaves .agent-handoff/"""
        self.assertNotEqual(self.write(self.repo, *IMPLEMENT, change="../escape").returncode, 0)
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
            loop.write_text(f"change: add-export\nmax_rounds: 3\nimplementer:\n  worktree: {wa}\n"
                            f"reviewer:\n  worktree: {wb}\n", encoding="utf-8")
        self.write(wa, *IMPLEMENT)
        (wb / "reports").mkdir()
        (wb / "reports/r.md").write_text("r\n", encoding="utf-8")
        self.write(wb, *REVIEW, "--verdict", "changes-required", "--report", "reports/r.md")
        self.write(wa, *IMPLEMENT)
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
        loop.write_text(f"change: add-export\nimplementer:\n  worktree: {project}\nreviewer:\n  worktree: {project}\n",
                        encoding="utf-8")
        self.write(project, *IMPLEMENT)
        self.write(project, *REVIEW, "--verdict", "pass", "--report", "r/x.md")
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
        last = box.run_write(repo, ("--change", "add-export", *IMPLEMENT), stderr=subprocess.STDOUT)
        self.assertEqual(last.returncode, 0, last.stdout)
        self.assertTrue((directory / "99-implement.yaml").is_file(), last.stdout)
        out = box.run_write(repo, ("--change", "add-export", *REVIEW, "--verdict", "pass", "--report", "r.md"),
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
        assert cls.box.run_write(cls.repo, ("--change", "add-export", *IMPLEMENT)).returncode == 0

    def faulty_write(self, mode):
        return self.box.run_write(self.repo, ("--change", "add-export", *IMPLEMENT),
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
