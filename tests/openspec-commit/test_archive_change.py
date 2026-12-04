"""Behavior test for openspec-commit/scripts/archive-change, using the real OpenSpec CLI."""
import datetime
import os
import shutil
import subprocess
import tempfile
import unittest

from commitcases import ARCHIVE_CHANGE, git_env, run

ENV = git_env(unset=("CLAUDE_PROJECT_DIR",))
COMMIT = ["-c", "user.name=F", "-c", "user.email=f@example.test", "-c", "commit.gpgsign=false", "commit", "-q"]


def requirement(name, verb):
    return ("### Requirement: %s\nThe system SHALL %s.\n\n#### Scenario: %s works\n- **WHEN** used\n- **THEN** it %ss\n\n"
            % (name, verb, name, verb))


def git(*args):
    subprocess.run(["git", *args], env=ENV, check=True)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def make_repo(d, task, delta):
    """A repository with one capability spec and the change demo, committed as baseline."""
    os.makedirs(os.path.join(d, "openspec/specs/cap"))
    os.makedirs(os.path.join(d, "openspec/changes/demo"))
    git("-C", d, "init", "-q", "-b", "main")
    write(os.path.join(d, "openspec/specs/cap/spec.md"),
          "# cap Specification\n\n## Purpose\nFixture capability.\n\n## Requirements\n\n"
          + requirement("Keep", "keep") + requirement("Old", "do the old thing") + requirement("Gone", "vanish"))
    write(os.path.join(d, "openspec/changes/demo/proposal.md"), "## Why\nFixture.\n\n## What Changes\n- Fixture.\n")
    write(os.path.join(d, "openspec/changes/demo/tasks.md"), "## 1. Work\n\n%s 1.1 Do it\n" % task)
    if delta:
        write(os.path.join(d, "openspec/changes/demo/specs/cap/spec.md"), delta)
    git("-C", d, "add", "-A")
    git("-C", d, *COMMIT, "-m", "baseline")


# $(...) drops the trailing newline of each delta built by command substitution.
FULL_DELTA = ("## ADDED Requirements\n\n" + requirement("New", "do the new thing")
              + "## MODIFIED Requirements\n\n" + requirement("Old", "do the improved thing")
              + "## REMOVED Requirements\n\n### Requirement: Gone\n**Reason**: Obsolete.\n**Migration**: None.\n").rstrip("\n")


class ArchiveChangeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scratch = tempfile.mkdtemp()
        cls.archive_dir = "openspec/changes/archive/%s-demo" % datetime.date.today().strftime("%Y-%m-%d")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.scratch)

    def d(self, name):
        return os.path.join(self.scratch, name)

    def run_script(self, name, *args):
        return run([ARCHIVE_CHANGE, *args], cwd=self.d(name), env=ENV)

    def expect(self, result, rc, out):
        self.assertEqual((rc, out), (result.rc, result.out), result.err)

    def test_001(self):
        """delta specs are synced"""
        # Synced: ADDED + MODIFIED + REMOVED, identical to a direct CLI archive.
        make_repo(self.d("sync"), "- [x]", FULL_DELTA)
        shutil.copytree(self.d("sync"), self.d("direct"), symlinks=True)
        self.expect(self.run_script("sync", "demo"), 0, "status=ok\nchange=demo\narchive_path=%s\nspecs=synced\n"
                    "added=1\nmodified=1\nremoved=1\nrenamed=0" % self.archive_dir)

    def test_002(self):
        """result matches a direct openspec archive"""
        subprocess.run(["openspec", "archive", "demo", "-y"], cwd=self.d("direct"), env=ENV,
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.assertEqual(0, subprocess.run(["diff", "-r", self.d("sync/openspec"), self.d("direct/openspec")],
                                           stdout=subprocess.DEVNULL).returncode)

    def test_003(self):
        """no delta specs"""
        make_repo(self.d("none"), "- [x]", "")
        self.expect(self.run_script("none", "demo"), 0,
                    "status=ok\nchange=demo\narchive_path=%s\nspecs=none" % self.archive_dir)

    def test_004(self):
        """delta already synced"""
        # Delta already in the main specs: archive the synced repo's change again from its pre-archive copy.
        make_repo(self.d("again"), "- [x]", FULL_DELTA)
        shutil.copyfile(self.d("direct/openspec/specs/cap/spec.md"), self.d("again/openspec/specs/cap/spec.md"))
        git("-C", self.d("again"), *COMMIT, "-am", "synced")
        self.expect(self.run_script("again", "demo"), 0, "status=ok\nchange=demo\narchive_path=%s\nspecs=already-synced\n"
                    "added=0\nmodified=0\nremoved=0\nrenamed=0" % self.archive_dir)

    def porcelain(self, name):
        return subprocess.run(["git", "-C", self.d(name), "status", "--porcelain"], env=ENV,
                              stdout=subprocess.PIPE, text=True).stdout.rstrip("\n")

    def test_005(self):
        """incomplete tasks stop"""
        # Incomplete tasks: stop before archive, nothing changes.
        make_repo(self.d("tasks"), "- [ ]", FULL_DELTA)
        self.expect(self.run_script("tasks", "demo"), 3,
                    "status=stopped\nreason=incomplete-tasks\nchange=demo\nincomplete=1")

    def test_006(self):
        """incomplete tasks leave the tree untouched"""
        self.assertEqual("", self.porcelain("tasks"))

    def test_007(self):
        """validation failure stops"""
        # Invalid delta spec: CLI validation fails.
        make_repo(self.d("invalid"), "- [x]", "## ADDED Requirements\n\n### Requirement: Bad\nno normative keyword here\n")
        result = self.run_script("invalid", "demo")
        self.assertEqual(3, result.rc, result.out)
        self.assertIn("status=stopped\nreason=archive-failed\nchange=demo\ncode=archive_validation_failed\nmessage=", result.out)

    def test_008(self):
        """conflicting delta stops"""
        # ADDED requirement already exists with different content.
        make_repo(self.d("conflict"), "- [x]", ("## ADDED Requirements\n\n" + requirement("Keep", "keep differently")).rstrip("\n"))
        result = self.run_script("conflict", "demo")
        self.assertEqual(3, result.rc, result.out)
        self.assertIn("reason=archive-failed\nchange=demo\ncode=archive_spec_update_failed\n", result.out)

    def test_009(self):
        """conflicting delta leaves the tree untouched"""
        self.assertEqual("", self.porcelain("conflict"))

    def test_010(self):
        """missing argument"""
        self.expect(self.run_script("none"), 64, "")

    def test_011(self):
        """extra argument"""
        self.expect(self.run_script("none", "a", "b"), 64, "")
