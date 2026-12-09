import os
import shlex
import shutil
import subprocess
import unittest
from pathlib import Path

from handoffcases import Sandbox, grep, read

HANDOFF = ".agent-handoff/add-export"
ARCHIVE = ".agent-handoff/archive/add-export"
WI = "work-items/WI-20261119-x"
LINK_ITEM = "work-items/WI-20261203-l"
IMPLEMENT = ("--role", "implement", "--status", "done", "--head", "HEAD")
REVIEW = ("--role", "review", "--status", "done", "--head", "HEAD")
FINISH = ("--role", "finish", "--status", "done", "--head", "HEAD")


# A loop.yaml as the runtime before generalize-handoff-stages wrote it: fixed implementer, reviewer and finish sections.
OLD_LOOP = """change: add-export
workflow: coding-review-flow
stage_implement:
  next: review
  max_round: 3
stage_review:
  next: end
  failure: implement
implementer:
  session: impl-1
  worktree: {start}
reviewer:
  session: rev-1
  worktree: {review}
implement_template:
  host: xirp
  harness: claude
  model: opus
  effort: high
  name: "claude - impl - {{change}}"
  prompt: "implement {{change}}"
review_template:
  host: xirp
  worktree: {mode}
  harness: codex
  model: gpt-6.2-sol
  effort: high
  name: "codex - review - {{change}}"
  prompt: "review {{change}}"
"""


class LegacyLoopCleanup(unittest.TestCase):
    """A loop started by the runtime before stages were named is cleaned up whole with --abandon, then started again
    (codex-stages-impl-r01/F-01)."""

    def setUp(self):
        self.box = Sandbox()
        self.addCleanup(self.box.close)
        self.main = self.box.tmp / "old"
        self.box.new_project(self.main)
        self.box.use_project(self.main)
        self.box.fresh_state("old")
        self.start = Path(f"{self.main}-add-export")
        self.box.git(self.main, "worktree", "add", "-q", str(self.start), "feature/add-export")

    def refuse_second(self, review):
        """Clean up with git refusing, once, to remove the second worktree; then rerun the same command."""
        Path(f"{review}.refuse").touch()
        env = {"PATH": f"{self.box.gitshim}:{self.box.fake_path}", "FAKE_GIT_REFUSE_REMOVE": str(review)}
        first = self.box.hclean(self.main, "add-export", "--abandon", "--yes", env=env, stderr=subprocess.STDOUT)
        self.assertNotEqual(first.returncode, 0, first.stdout)
        self.assertFalse(self.start.exists(), first.stdout)
        self.assertTrue(review.is_dir(), first.stdout)
        again = self.box.hclean(self.main, "add-export", "--abandon", "--yes", env=env, stderr=subprocess.STDOUT)
        self.assertEqual(again.returncode, 0, again.stdout)
        self.assertFalse(review.exists(), again.stdout)
        archive = self.main / ARCHIVE
        self.assertTrue((archive / self.start.name / "01-implement.yaml").is_file(), again.stdout)
        self.assertTrue((archive / review.name / "02-review.yaml").is_file(), again.stdout)
        self.branch_kept()
        started = self.box.start_in(self.main, "add-export", stderr=subprocess.STDOUT)
        self.assertEqual(started.returncode, 0, started.stdout)

    def branch_kept(self):
        self.box.git(self.main, "show-ref", "--verify", "--quiet", "refs/heads/feature/add-export")

    def test_rerun_after_second_removal_refused(self):
        """only the second worktree's removal refused: rerunning the command finishes the old loop's cleanup
        (codex-stages-impl-r02 F-01)"""
        self.refuse_second(self.old_loop("new"))

    def test_rerun_after_second_removal_refused_new_format(self):
        """the same for a loop of the current format whose log stage has its own worktree"""
        review = self.old_loop("new", new_format=True)
        self.refuse_second(review)

    def old_loop(self, mode, new_format=False):
        review = Path(f"{self.start}-review") if mode == "new" else self.start
        if mode == "new":
            self.box.git(self.main, "worktree", "add", "-q", "--detach", str(review), "feature/add-export")
        text = OLD_LOOP.format(start=self.start, review=review if mode == "new" else "", mode=mode)
        if new_format:
            from handoff_runtime import worktree as wt_mod
            text = wt_mod.legacy_text(text)
        for wt in {self.start, review}:
            (wt / HANDOFF).mkdir(parents=True, exist_ok=True)
            (wt / HANDOFF / "loop.yaml").write_text(text, encoding="utf-8")
        (self.start / HANDOFF / "01-implement.yaml").write_text("change: add-export\nround: 1\nrole: implement\n"
                                                                "status: done\nnote: n\n", encoding="utf-8")
        (review / HANDOFF / "r1.md").write_text("finding\n", encoding="utf-8")
        (review / HANDOFF / "02-review.yaml").write_text("change: add-export\nround: 1\nrole: review\nstatus: failure\n"
                                                         f"report: {HANDOFF}/r1.md\nnote: n\n", encoding="utf-8")
        return review

    def test_separate_review_worktree(self):
        review = self.old_loop("new")
        preview = self.box.hclean(self.main, "add-export", "--abandon", stderr=subprocess.STDOUT)
        for part in ("impl-1", "rev-1", str(self.start), str(review)):
            self.assertIn(part, preview.stdout)
        out = self.box.hclean(self.main, "add-export", "--abandon", "--yes", stderr=subprocess.STDOUT)
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertEqual(sorted(self.box.deleted().splitlines()), ["impl-1", "rev-1"], out.stdout)
        self.assertFalse(self.start.exists() or review.exists(), out.stdout)
        archive = self.main / ARCHIVE
        for path in (archive / self.start.name / "01-implement.yaml", archive / review.name / "02-review.yaml",
                     archive / review.name / "r1.md"):
            self.assertTrue(path.is_file(), out.stdout)
        started = self.box.start_in(self.main, "add-export", stderr=subprocess.STDOUT)
        self.assertEqual(started.returncode, 0, started.stdout)

    def test_shared_worktree(self):
        self.old_loop("shared")
        out = self.box.hclean(self.main, "add-export", "--abandon", "--yes", stderr=subprocess.STDOUT)
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertEqual(sorted(self.box.deleted().splitlines()), ["impl-1", "rev-1"], out.stdout)
        self.assertFalse(self.start.exists(), out.stdout)


class CleanupCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.addClassCleanup(cls.box.close)

    @staticmethod
    def worktree(project):
        return Path(f"{project}-add-export")

    def project(self, name, state):
        project = self.box.tmp / f"clean-{name}"
        self.box.new_project(project)
        self.box.use_project(project)
        self.box.fresh_state(state)
        return project

    def exclude(self, directory, pattern):
        gitdir = Path(self.box.git(directory, "rev-parse", "--path-format=absolute", "--git-common-dir"))
        (gitdir / "info").mkdir(exist_ok=True)
        with (gitdir / "info/exclude").open("a") as stream:
            stream.write(pattern + "\n")

    def clean(self, directory, *args, path=None):
        env = {"PATH": path} if path is not None else None
        return self.box.hclean(directory, "add-export", *args, env=env, stderr=subprocess.STDOUT)

    def sessions(self):
        return sorted(self.box.deleted().splitlines())

    def branch(self, directory):
        self.box.git(directory, "show-ref", "--verify", "--quiet", "refs/heads/feature/add-export")

    def hold_loop(self, result, success):
        if success:
            self.assertEqual(result.returncode, 0, result.stdout)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.box.deleted(), "", result.stdout)
        for path in (self.impl, self.review, self.finish):
            self.assertTrue(path.is_dir(), result.stdout)

    def init_retry_shim(self):
        directory = self.box.tmp / "git-refuse-remove"
        marker = shlex.quote(str(self.box.tmp / "refuse-remove"))
        git = shlex.quote(shutil.which("git"))
        shim = f"""#!/usr/bin/env bash
if [[ -e {marker} && " $* " == *" worktree remove "* ]]; then
    rm -f {marker}
    echo "fatal: refused" >&2
    exit 1
fi
exec {git} "$@"
"""
        self.box._executable(directory / "git", shim)
        type(self).retry_path = f"{directory}:{self.box.fake_path}"

    def retry_fixture(self, name, *, work_item=True):
        cls = type(self)
        cls.retry_project = self.project(name, f"c-{name}")
        self.box.start_in(self.retry_project, "add-export", stderr=subprocess.STDOUT)
        cls.retry_wt = self.worktree(self.retry_project)
        self.box.commit_in(self.retry_wt, "impl")
        self.box.hw(self.retry_wt, *IMPLEMENT)
        self.exclude(self.retry_project, "/work-items/WI-*/")
        if work_item:
            item = self.retry_wt / LINK_ITEM
            item.mkdir(parents=True)
            (item / "README.md").write_text("wi\n")
        cls.retry_archive = self.retry_project / ARCHIVE / self.retry_wt.name

    def retry_cleanup(self, *, refuse_once=False):
        if refuse_once:
            (self.box.tmp / "refuse-remove").touch()
        return self.clean(self.retry_project, "--abandon", "--yes", path=self.retry_path)

    def link_start(self, name, path, target):
        self.retry_fixture(name)
        link = self.retry_wt / path
        link.symlink_to(target)
        result = self.retry_cleanup(refuse_once=True)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertTrue(self.retry_wt.is_dir(), result.stdout)
        self.assertFalse((self.box.tmp / "refuse-remove").exists(), result.stdout)
        self.assertEqual(os.readlink(link), target, result.stdout)

    def retry_success(self):
        result = self.retry_cleanup()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertFalse(self.retry_wt.exists(), result.stdout)
        self.branch(self.retry_project)

    def assert_link(self, path, target):
        link = self.retry_archive / path
        self.assertTrue(link.is_symlink())
        self.assertEqual(os.readlink(link), target)
        self.assertTrue(link.is_file())

    def file_to_link(self, name, wt_path, target, archive_path):
        self.retry_fixture(name)
        path = self.retry_wt / wt_path
        path.write_text("old\n")
        result = self.retry_cleanup(refuse_once=True)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertTrue(self.retry_wt.is_dir(), result.stdout)
        archived = self.retry_archive / archive_path
        self.assertTrue(archived.is_file() and not archived.is_symlink(), result.stdout)
        type(self).conversion = (path, target)

    def retry_file_to_link(self):
        path, target = self.conversion
        path.unlink()
        path.symlink_to(target)
        self.retry_success()

    def link_to_file(self, name, wt_path, target, archive_path, archived_target):
        self.retry_fixture(name)
        path = self.retry_wt / wt_path
        path.symlink_to(target)
        result = self.retry_cleanup(refuse_once=True)
        cls = type(self)
        cls.target_before = read(self.retry_archive / archived_target)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertTrue(self.retry_wt.is_dir(), result.stdout)
        self.assertTrue((self.retry_archive / archive_path).is_symlink(), result.stdout)
        cls.conversion_path = path

    def retry_link_to_file(self):
        self.conversion_path.unlink()
        self.conversion_path.write_text("new content\n")
        self.retry_success()

    def assert_file(self, path):
        file = self.retry_archive / path
        self.assertTrue(file.is_file() and not file.is_symlink())
        self.assertEqual(read(file).rstrip("\n"), "new content")

    def listing(self, directory):
        listing = self.box.run(["ls", "-l", "."], cwd=directory, check=True).stdout
        return listing, read(directory / "a.txt")

    def dir_link_start(self, name, wt_prefix, archive_prefix):
        self.retry_fixture(name)
        origin = self.retry_wt / wt_prefix
        archive = self.retry_archive / archive_prefix
        (origin / "dd").mkdir()
        (origin / "dd/a.txt").write_text("kept\n")
        (origin / "ll").symlink_to("dd")
        result = self.retry_cleanup(refuse_once=True)
        type(self).dir_state = (origin, archive, self.listing(archive / "dd"))
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertTrue(self.retry_wt.is_dir(), result.stdout)
        self.assertTrue((archive / "ll").is_symlink(), result.stdout)

    def reject_archive(self, *, keep_branch=False):
        result = self.retry_cleanup()
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertTrue(self.retry_wt.is_dir(), result.stdout)
        if keep_branch:
            self.branch(self.retry_project)
        self.assertIn("could not archive", result.stdout)
        self.assertIn("Not a directory", result.stdout)

    def retry_dir_link(self):
        origin, _, _ = self.dir_state
        (origin / "ll").unlink()
        (origin / "ll").mkdir()
        (origin / "ll/b.txt").write_text("new\n")
        self.reject_archive(keep_branch=True)

    def assert_dir_link(self):
        _, archive, before = self.dir_state
        link = archive / "ll"
        self.assertTrue(link.is_symlink())
        self.assertEqual(os.readlink(link), "dd")
        self.assertEqual(self.listing(archive / "dd"), before)

    def test_cleanup_01(self):
        """a coding-auto-flow loop whose finish is not done is refused and the newest record named"""
        cls = type(self)
        cls.main = self.project("p", "c1")
        self.box.stage_set(self.main, "review", "worktree", "new")
        self.box.stage_set(self.main, "finish", "worktree", "new")
        self.box.start_in(self.main, "add-export", "--workflow", "coding-auto-flow", stderr=subprocess.STDOUT)
        cls.impl = self.worktree(self.main)
        cls.review = Path(f"{self.impl}-review")
        cls.finish = Path(f"{self.impl}-finish")
        self.exclude(self.main, "/rv/")
        self.box.commit_in(self.impl, "impl")
        self.box.hw(self.impl, *IMPLEMENT)
        self.box.route_in(self.impl, stderr=subprocess.STDOUT)
        report = self.review / "rv/r01.md"
        report.parent.mkdir()
        report.write_text("review\n")
        self.box.hw(self.review, *REVIEW, "--report", "rv/r01.md")
        self.box.route_in(self.review, stderr=subprocess.STDOUT)
        self.assertTrue(self.review.is_dir() and self.finish.is_dir(), "cleanup fixture has review and finish worktrees")
        self.exclude(self.main, "/work-items/WI-*/")
        item = self.impl / WI / "agents/drill.md"
        item.parent.mkdir(parents=True)
        item.write_text("drill\n")
        out = self.clean(self.impl, "--yes")
        self.hold_loop(out, False)
        self.assertTrue(grep(out.stdout, "review"), out.stdout)

    def test_cleanup_02(self):
        """a worktree with uncommitted changes stops cleanup and is named"""
        self.box.hw(self.finish, *FINISH)
        stray = self.review / "stray.txt"
        stray.write_text("x\n")
        try:
            out = self.clean(self.main, "--yes")
            self.hold_loop(out, False)
            self.assertTrue(grep(out.stdout, str(self.review)), out.stdout)
        finally:
            stray.unlink()

    def test_cleanup_03(self):
        """without --yes it lists the sessions and worktrees and changes nothing"""
        out = self.clean(self.main)
        type(self).preview = out.stdout
        self.hold_loop(out, True)
        for pattern in ("sess-1", "sess-2", "sess-3", str(self.impl), str(self.review), str(self.finish), "--yes"):
            self.assertTrue(grep(self.preview, pattern), self.preview)

    def test_cleanup_04(self):
        """the preview names the Work Items it will archive"""
        self.assertTrue(grep(self.preview, WI), self.preview)
        self.assertTrue((self.impl / WI / "agents/drill.md").is_file(), self.preview)

    def test_cleanup_05(self):
        """records and review reports are archived in the main worktree"""
        out = self.clean(self.main, "--yes")
        type(self).archive = self.main / ARCHIVE
        self.assertEqual(out.returncode, 0, out.stdout)
        for path in (self.archive / self.impl.name / "01-implement.yaml",
                     self.archive / self.review.name / "02-review.yaml",
                     self.archive / self.review.name / "worktree/rv/r01.md"):
            self.assertTrue(path.is_file(), out.stdout)
        finish_files = (self.archive / self.finish.name).glob("*-finish.yaml")
        self.assertTrue(any(not path.name.startswith(".") for path in finish_files), out.stdout)

    def test_cleanup_06(self):
        """a Work Item in a removed worktree is archived with its files"""
        self.assertTrue((self.archive / self.impl.name / WI / "agents/drill.md").is_file())
        self.assertFalse(self.impl.exists())

    def test_cleanup_07(self):
        """each loop session is deleted once"""
        self.assertEqual(self.sessions(), ["sess-1", "sess-2", "sess-3"])

    def test_cleanup_08(self):
        """loop worktrees are removed and the feature branch is kept"""
        for path in (self.impl, self.review, self.finish):
            self.assertFalse(path.exists())
        self.assertEqual(len(self.box.git(self.main, "worktree", "list").splitlines()), 1)
        self.branch(self.main)
        self.assertNotIn("--force", read(self.box.state / "calls"))

    def test_cleanup_09(self):
        """the archive stays out of Git"""
        self.assertEqual(self.box.git(self.main, "status", "--short"), "")

    def test_cleanup_10(self):
        """an implementer in the main worktree keeps the main worktree"""
        path = self.project("here", "c2")
        type(self).here = path
        self.box.git(path, "switch", "-q", "feature/add-export")
        self.box.start_in(path, "add-export", "--worktree", "here", "--workflow", "coding-auto-flow",
                          stderr=subprocess.STDOUT)
        (path / ".agent-handoff/r.md").write_text("r\n")
        self.box.hw(path, *IMPLEMENT)
        self.box.hw(path, *REVIEW, "--report", ".agent-handoff/r.md")
        self.box.hw(path, *FINISH)
        self.box.lset(path / HANDOFF / "loop.yaml", "session_review.session", "rev-2")
        self.exclude(path, "/work-items/WI-*/")
        item = path / WI / "README.md"
        item.parent.mkdir(parents=True)
        item.write_text("wi\n")
        out = self.clean(path, "--yes")
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertTrue((path / ".git").is_dir(), out.stdout)
        self.assertEqual(self.sessions(), ["rev-2", "sess-1"], out.stdout)
        self.assertTrue((path / ARCHIVE / path.name / "03-finish.yaml").is_file(), out.stdout)

    def test_cleanup_review_flow_pass(self):
        """a coding-review-flow loop is cleaned up at its passing review, keeping the branch"""
        path = self.project("review-flow", "c2r")
        self.box.start_in(path, "add-export", stderr=subprocess.STDOUT)
        wt = self.worktree(path)
        self.box.commit_in(wt, "impl")
        self.box.hw(wt, *IMPLEMENT)
        (wt / ".agent-handoff/r.md").write_text("r\n")
        self.box.hw(wt, *REVIEW, "--report", ".agent-handoff/r.md")
        out = self.clean(path, "--yes")
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertFalse(wt.is_dir(), out.stdout)
        self.assertTrue((path / ARCHIVE / wt.name / "02-review.yaml").is_file(), out.stdout)
        self.branch(path)

    def test_cleanup_archives_linked_report_content(self):
        """an earlier record whose report is a link in the loop directory to a file elsewhere in the worktree: the
        archive keeps that file's content after the worktree is removed (codex-status-impl-r01/F-01)"""
        path = self.project("linked-report", "c2l")
        self.box.start_in(path, "add-export", stderr=subprocess.STDOUT)
        wt = self.worktree(path)
        self.box.commit_in(wt, "impl")
        self.box.hw(wt, *IMPLEMENT)
        (wt / ".agent-handoff/review-evidence.md").write_text("evidence\n")
        (wt / HANDOFF / "reviews").mkdir(exist_ok=True)
        (wt / HANDOFF / "reviews/current.md").symlink_to("../../review-evidence.md")
        self.box.hw(wt, *REVIEW, "--report", ".agent-handoff/review-evidence.md")
        rec = wt / HANDOFF / "02-review.yaml"
        rec.write_text(read(rec).replace("report: .agent-handoff/review-evidence.md",
                                         "report: .agent-handoff/add-export/reviews/current.md") + "verdict: pass\n")
        out = self.clean(path, "--yes")
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertFalse(wt.is_dir(), out.stdout)
        archived = path / ARCHIVE / wt.name / "worktree/.agent-handoff/review-evidence.md"
        self.assertEqual(read(archived), "evidence\n", out.stdout)

    def test_cleanup_archives_report_through_link_and_parent(self):
        """an earlier record whose report path goes through a linked directory and then ..: the archive keeps the
        file that path opened, not the loop file of the same name (codex-status-impl-r01/F-01)"""
        path = self.project("link-parent", "c2p")
        self.box.start_in(path, "add-export", stderr=subprocess.STDOUT)
        wt = self.worktree(path)
        self.box.commit_in(wt, "impl")
        self.box.hw(wt, *IMPLEMENT)
        legacy = wt / ".agent-handoff/legacy-reports"
        (legacy / "out").mkdir(parents=True)
        (legacy / "evidence.md").write_text("original review evidence\n")
        (wt / HANDOFF / "reviews").mkdir(exist_ok=True)
        (wt / HANDOFF / "reviews/evidence.md").write_text("different report\n")
        (wt / HANDOFF / "reviews/current").symlink_to("../../legacy-reports/out")
        self.box.hw(wt, *REVIEW, "--report", ".agent-handoff/legacy-reports/evidence.md")
        rec = wt / HANDOFF / "02-review.yaml"
        recorded = ".agent-handoff/add-export/reviews/current/../evidence.md"
        rec.write_text(read(rec).replace("report: .agent-handoff/legacy-reports/evidence.md", "report: " + recorded)
                       + "verdict: pass\n")
        self.assertEqual(read(wt / recorded), "original review evidence\n")
        out = self.clean(path, "--yes")
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertFalse(wt.is_dir(), out.stdout)
        arc = path / ARCHIVE / wt.name
        self.assertEqual(read(arc / "worktree/.agent-handoff/legacy-reports/evidence.md"), "original review evidence\n",
                         out.stdout)
        self.assertEqual(read(arc / "reviews/evidence.md"), "different report\n", out.stdout)

    def test_cleanup_unknown_verdict_refused(self):
        """an earlier review record with an unknown verdict does not finish the loop"""
        path = self.project("review-flow-maybe", "c2m")
        self.box.start_in(path, "add-export", stderr=subprocess.STDOUT)
        wt = self.worktree(path)
        self.box.commit_in(wt, "impl")
        self.box.hw(wt, *IMPLEMENT)
        (wt / ".agent-handoff/r.md").write_text("r\n")
        self.box.hw(wt, *REVIEW, "--report", ".agent-handoff/r.md")
        rec = wt / HANDOFF / "02-review.yaml"
        rec.write_text(read(rec) + "verdict: maybe\n")
        out = self.clean(path, "--yes")
        self.assertNotEqual(out.returncode, 0, out.stdout)
        self.assertTrue(wt.is_dir(), out.stdout)

    def test_cleanup_archives_finish_report(self):
        """a report a finish record references, outside the loop directory, is archived with the records"""
        path = self.project("finish-report", "c2x")
        self.box.start_in(path, "add-export", "--workflow", "coding-auto-flow", stderr=subprocess.STDOUT)
        wt = self.worktree(path)
        self.box.commit_in(wt, "impl")
        self.box.hw(wt, *IMPLEMENT)
        (wt / ".agent-handoff/r.md").write_text("r\n")
        self.box.hw(wt, *REVIEW, "--report", ".agent-handoff/r.md")
        (wt / ".agent-handoff/finish-notes.md").write_text("finish notes\n")
        self.box.hw(wt, *FINISH, "--report", ".agent-handoff/finish-notes.md")
        out = self.clean(path, "--yes")
        self.assertEqual(out.returncode, 0, out.stdout)
        archived = path / ARCHIVE / wt.name / "worktree/.agent-handoff/finish-notes.md"
        self.assertTrue(archived.is_file(), out.stdout)
        self.assertEqual(read(archived), "finish notes\n")

    def test_cleanup_closer_outside_loop(self):
        """a coding-review-flow loop is complete at its passing review: a closer would be opened outside the loop and
        is not recorded, so cleanup proceeds without --abandon and closes only the loop's own session"""
        path = self.project("open-finish", "c2f")
        self.box.start_in(path, "add-export", stderr=subprocess.STDOUT)
        wt = self.worktree(path)
        self.box.commit_in(wt, "impl")
        self.box.hw(wt, *IMPLEMENT)
        (wt / ".agent-handoff/r.md").write_text("r\n")
        self.box.hw(wt, *REVIEW, "--report", ".agent-handoff/r.md")
        out = self.clean(path, "--yes")
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertEqual(self.sessions(), ["sess-1"], out.stdout)

    def test_cleanup_auto_flow_pass_refused(self):
        """a coding-auto-flow loop at its passing review is not finished"""
        path = self.project("auto-flow", "c2a")
        self.box.start_in(path, "add-export", "--workflow", "coding-auto-flow", stderr=subprocess.STDOUT)
        wt = self.worktree(path)
        self.box.commit_in(wt, "impl")
        self.box.hw(wt, *IMPLEMENT)
        (wt / ".agent-handoff/r.md").write_text("r\n")
        self.box.hw(wt, *REVIEW, "--report", ".agent-handoff/r.md")
        out = self.clean(path, "--yes")
        self.assertNotEqual(out.returncode, 0, out.stdout)
        self.assertIn("02-review.yaml", out.stdout)
        self.assertTrue(wt.is_dir(), out.stdout)

    def test_cleanup_11(self):
        """a Work Item in the kept main worktree stays in place"""
        self.assertTrue((self.here / WI / "README.md").is_file())

    def test_cleanup_12(self):
        """--abandon without --yes lists the plan for an unfinished loop and changes nothing"""
        type(self).abandoned = self.project("abandon", "c3")
        self.box.start_in(self.abandoned, "add-export", stderr=subprocess.STDOUT)
        type(self).abandoned_wt = self.worktree(self.abandoned)
        self.box.commit_in(self.abandoned_wt, "impl")
        self.box.hw(self.abandoned_wt, *IMPLEMENT)
        out = self.clean(self.abandoned, "--abandon")
        self.assertEqual((out.returncode, self.box.deleted()), (0, ""), out.stdout)
        self.assertTrue(self.abandoned_wt.is_dir(), out.stdout)
        self.assertTrue(grep(out.stdout, "abandon", ignore_case=True), out.stdout)

    def test_cleanup_13(self):
        """--abandon still refuses a worktree with uncommitted changes"""
        stray = self.abandoned_wt / "stray.txt"
        stray.write_text("x\n")
        try:
            out = self.clean(self.abandoned, "--abandon", "--yes")
            self.assertNotEqual(out.returncode, 0, out.stdout)
            self.assertEqual(self.box.deleted(), "", out.stdout)
            self.assertTrue(self.abandoned_wt.is_dir(), out.stdout)
        finally:
            stray.unlink()

    def test_cleanup_14(self):
        """--abandon --yes archives, deletes the sessions and worktrees, and keeps the branch"""
        out = self.clean(self.abandoned, "--abandon", "--yes")
        self.assertEqual((out.returncode, self.box.deleted()), (0, "sess-1"), out.stdout)
        self.assertFalse(self.abandoned_wt.exists(), out.stdout)
        self.assertTrue((self.abandoned / ARCHIVE / self.abandoned_wt.name / "01-implement.yaml").is_file(), out.stdout)
        self.branch(self.abandoned)

    def test_cleanup_15(self):
        """rerun-records: a refused worktree removal fails cleanup and leaves the worktree and its symlink"""
        self.init_retry_shim()
        self.link_start("rerun-records", f"{HANDOFF}/latest", "01-implement.yaml")

    def test_cleanup_16(self):
        """rerun-records: the rerun completes, removes the worktree and keeps the branch"""
        self.retry_success()

    def test_cleanup_17(self):
        """rerun-records: the symlink stays a symlink with its target in the archive"""
        self.assert_link("latest", "01-implement.yaml")

    def test_cleanup_21(self):
        """relink-records: the failed run archived the file"""
        self.file_to_link("relink-records", f"{HANDOFF}/latest", "01-implement.yaml", "latest")

    def test_cleanup_22(self):
        """relink-records: the rerun completes, removes the worktree and keeps the branch"""
        self.retry_file_to_link()

    def test_cleanup_23(self):
        """relink-records: the archive holds the symlink with its target"""
        self.assert_link("latest", "01-implement.yaml")

    def test_cleanup_27(self):
        """unlink-records: the failed run archived the symlink"""
        self.link_to_file("unlink-records", f"{HANDOFF}/latest", "01-implement.yaml", "latest", "01-implement.yaml")

    def test_cleanup_28(self):
        """unlink-records: the rerun completes, removes the worktree and keeps the branch"""
        self.retry_link_to_file()

    def test_cleanup_29(self):
        """unlink-records: the archive holds a regular file with the new content"""
        self.assert_file("latest")

    def test_cleanup_30(self):
        """unlink-records: the former link target in the archive is untouched"""
        self.assertEqual(read(self.retry_archive / "01-implement.yaml"), self.target_before)

    def test_cleanup_35(self):
        """dirlink-records: the failed run archived the directory and its symlink"""
        self.dir_link_start("dirlink-records", HANDOFF, "")

    def test_cleanup_36(self):
        """dirlink-records: the rerun is refused, naming the archive failure, and keeps the worktree and branch"""
        self.retry_dir_link()

    def test_cleanup_37(self):
        """dirlink-records: the archive is unchanged and the link target was not written through"""
        self.assert_dir_link()

    def test_cleanup_41(self):
        """rootlink: the failed run archived a symlink where the Work Item's archive will go"""
        self.retry_fixture("rootlink", work_item=False)
        root = self.retry_wt / HANDOFF / "work-items"
        (root / "dd").mkdir(parents=True)
        (root / "dd/a.txt").write_text("kept\n")
        (root / "WI-20261203-r").symlink_to("dd")
        result = self.retry_cleanup(refuse_once=True)
        archives = self.retry_archive / "work-items"
        type(self).root_before = self.listing(archives / "dd")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertTrue(self.retry_wt.is_dir(), result.stdout)
        self.assertTrue((archives / "WI-20261203-r").is_symlink(), result.stdout)

    def test_cleanup_42(self):
        """rootlink: the rerun is refused and keeps the worktree"""
        item = self.retry_wt / "work-items/WI-20261203-r"
        item.mkdir(parents=True)
        (item / "README.md").write_text("new\n")
        self.reject_archive()

    def test_cleanup_43(self):
        """rootlink: the archived directory the symlink points to is unchanged"""
        archive = self.retry_archive / "work-items"
        link = archive / "WI-20261203-r"
        self.assertTrue(link.is_symlink())
        self.assertEqual(os.readlink(link), "dd")
        self.assertEqual(self.listing(archive / "dd"), self.root_before)

    def test_cleanup_by_branch(self):
        """the full feature branch name cleans up the loop of its change and keeps the branch"""
        path = self.project("by-branch", "c-branch")
        self.box.git(path, "switch", "-q", "feature/add-export")
        self.box.start_in(path, "add-export", "--worktree", "here", "--workflow", "coding-auto-flow",
                          stderr=subprocess.STDOUT)
        self.box.hw(path, *IMPLEMENT)
        (path / ".agent-handoff/r.md").write_text("r\n")
        self.box.hw(path, *REVIEW, "--report", ".agent-handoff/r.md")
        self.box.hw(path, *FINISH)
        refused = self.box.hclean(path, "session/add-export", "--yes", stderr=subprocess.STDOUT)
        self.assertNotEqual(refused.returncode, 0, refused.stdout)
        self.assertIn("feature/<change-id>", refused.stdout)
        self.assertTrue((path / HANDOFF / "loop.yaml").is_file(), refused.stdout)
        out = self.box.hclean(path, "feature/add-export", "--yes", stderr=subprocess.STDOUT)
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertTrue((path / ARCHIVE / path.name / "03-finish.yaml").is_file(), out.stdout)
        self.branch(path)
