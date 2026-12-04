"""Behavior test for doc-updater/scripts/resolve-range.

Each scenario of the Bash file (changes, branches, dirty) is one class whose methods run in the original order and
share its repository; the method numbers follow the original output order across all classes. Fixture git commands
ignore the caller's hooks and git configuration.
"""
import os
import shutil
import subprocess
import tempfile
import unittest

from commitcases import RESOLVE_RANGE, check, git_env, run

ENV = git_env(unset=("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"))


def none(reason, source):
    return "status=none\nreason=%s\nsource=%s" % (reason, source)


class Repo:
    """A fixture repository under a scratch directory; the Bash file's `cd` is the cwd attribute."""

    def __init__(self, scratch, name):
        self.cwd = os.path.join(scratch, name)
        os.makedirs(self.cwd)
        self.git("init", "-q", "-b", "main")
        for key, value in [("user.name", "Fixture"), ("user.email", "fixture@example.test"),
                           ("commit.gpgsign", "false"), ("core.hooksPath", "/dev/null")]:
            self.git("config", key, value)

    def raw(self, *args, cwd=None, stdin=None):
        done = subprocess.run(["git", *args], cwd=cwd or self.cwd, env=ENV, input=stdin, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE)
        if done.returncode:
            raise AssertionError("git %s failed: %s" % (" ".join(args), done.stderr.decode(errors="replace")))
        return done.stdout

    def git(self, *args, **kw):
        return self.raw(*args, **kw).decode("utf-8", "surrogateescape").rstrip("\n")

    def write(self, name, text):
        with open(os.path.join(self.cwd, name), "w") as f:
            f.write(text)

    def record(self, title):
        self.git("add", "-A")
        self.git("commit", "-qm", title)
        return self.git("rev-parse", "HEAD")

    def resolve(self, t, name, rc, expected, *args, cwd=None):
        check(t, name, run([RESOLVE_RANGE, *args], cwd=cwd or self.cwd, env=ENV), rc, expected)


class Scratch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scratch = tempfile.mkdtemp()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.scratch)

    def resolve(self, name, rc, expected, *args, cwd=None):
        check(self, name, run([RESOLVE_RANGE, *args], cwd=cwd or self.scratch, env=ENV), rc, expected)


class ArgumentTests(Scratch):
    def test_001(self):
        """scope is required"""
        self.resolve("scope is required", 64, "")

    def test_002(self):
        """two scopes conflict"""
        self.resolve("two scopes conflict", 64, "", "--change", "sample", "--branch", "main")

    def test_003(self):
        """repeated scope conflicts"""
        self.resolve("repeated scope conflicts", 64, "", "--change", "sample", "--change", "sample")

    def test_004(self):
        """base is branch-only"""
        self.resolve("base is branch-only", 64, "", "--range", "A..B", "--base", "main")

    def test_005(self):
        """missing flag value"""
        self.resolve("missing flag value", 64, "", "--branch", "--base", "main")


class ChangeScopeTests(Scratch):
    def test_006(self):
        """exact, non-contiguous change scope and raw paths"""
        r = type(self).r = Repo(self.scratch, "changes")
        weird = "a space\\backslash"
        r.write(weird, "first\n")
        r.write("removed", "removed\n")
        first = r.record("feat(sample): first")
        r.write("prefix", "unrelated\n")
        r.record("feat(sample-extra): prefix scope")
        r.write("body", "unrelated\n")
        r.git("add", "body")
        r.git("commit", "-qm", "chore: unrelated subject", "-m", "fix(sample): body only")
        os.rename(os.path.join(r.cwd, "removed"), os.path.join(r.cwd, "replacement"))
        last = r.record("fix(sample)!: move old file")
        r.resolve(self, "exact, non-contiguous change scope and raw paths", 0,
                  "status=resolved\nsource=change\ncommit=%s feat(sample): first\ncommit=%s fix(sample)!: move old file\n"
                  "path=present %s\npath=absent removed\npath=present replacement" % (first, last, weird), "--change", "sample")

    def test_007(self):
        """missing change"""
        self.r.resolve(self, "missing change", 3, none("no-commits", "change"), "--change", "missing")

    def test_008(self):
        """invalid change name"""
        self.r.resolve(self, "invalid change name", 3, none("invalid-change", "change"), "--change", "sample_BAD")

    def test_009(self):
        """newline path fails atomically"""
        self.r.write("two\nlines", "newline\n")
        self.r.record("feat(newline): add newline path")
        self.r.resolve(self, "newline path fails atomically", 3, none("unsupported-path", "change"), "--change", "newline")


def resolved_branch(base, head, *lines):
    return "status=resolved\nsource=branch\nbase=%s\nhead=%s\n%s" % (base, head, "\n".join(lines))


class BranchScopeTests(Scratch):
    """Exact parent graphs, constructed without relying on a merge strategy."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        r = cls.r = Repo(cls.scratch, "branches")
        r.write("root", "root\n")
        cls.root = r.record("root")
        r.write("merge-only", "merge-only\n")
        r.git("add", "merge-only")
        cls.merge_tree = r.git("write-tree")
        r.git("reset", "-q", "--hard", "HEAD")
        r.git("branch", "release")
        r.write("main", "main\n")
        cls.main = r.record("main")
        r.git("switch", "-q", "release")
        r.write("release", "release\n")
        cls.release = r.record("release")
        r.git("switch", "-qc", "topic/feature", cls.root)
        r.write("topic", "topic\n")
        cls.tip = r.record("topic")
        offline = os.path.join(cls.scratch, "offline")
        r.git("remote", "add", "origin", offline)
        r.git("remote", "add", "upstream", offline)
        r.git("update-ref", "refs/remotes/origin/topic/feature", cls.tip)
        r.git("update-ref", "refs/remotes/upstream/topic/feature", cls.main)

    def merge_commit(self, title, *parents):
        args = [a for p in parents for a in ("-p", p)]
        return self.r.git("commit-tree", self.merge_tree, *args, "-m", title)

    def topic(self, base=None):
        c = type(self)
        return resolved_branch(base or c.root, c.tip, "commit=%s topic" % c.tip, "path=present topic")

    def go(self, name, rc, expected, *args):
        self.r.resolve(self, name, rc, expected, *args)

    def test_010(self):
        """local branch wins and main is the default"""
        self.go("local branch wins and main is the default", 0, self.topic(), "--branch", "topic/feature")

    def test_011(self):
        """remote-tracking branch"""
        self.r.git("update-ref", "refs/remotes/origin/remote-only", self.tip)
        self.go("remote-tracking branch", 0, self.topic(), "--branch", "remote-only")

    def test_012(self):
        """equal remote-tracking tips agree"""
        self.r.git("update-ref", "refs/remotes/upstream/remote-only", self.tip)
        self.go("equal remote-tracking tips agree", 0, self.topic(), "--branch", "remote-only")

    def test_013(self):
        """different remote-tracking tips"""
        self.r.git("update-ref", "refs/remotes/upstream/remote-only", self.main)
        self.go("different remote-tracking tips", 3, none("ambiguous-branch", "branch"), "--branch", "remote-only")

    def test_014(self):
        """branch is missing"""
        self.go("branch is missing", 3, none("branch-not-found", "branch"), "--branch", "feature")

    def test_015(self):
        """remote name with a slash"""
        self.r.git("remote", "add", "team/upstream", os.path.join(self.scratch, "offline"))
        self.r.git("update-ref", "refs/remotes/team/upstream/topic", self.tip)
        self.go("remote name with a slash", 0, self.topic(), "--branch", "topic")

    def test_016(self):
        """remote namespace is not part of the branch name"""
        self.go("remote namespace is not part of the branch name", 3, none("branch-not-found", "branch"),
                "--branch", "upstream/topic")

    def test_017(self):
        """a slash-named remote can disagree with another remote"""
        self.r.git("remote", "add", "mirror", os.path.join(self.scratch, "offline"))
        self.r.git("update-ref", "refs/remotes/mirror/topic", self.root)
        self.go("a slash-named remote can disagree with another remote", 3, none("ambiguous-branch", "branch"),
                "--branch", "topic")

    def test_018(self):
        """a similarly qualified tag is not a branch"""
        self.r.git("tag", "refs/heads/phantom", self.tip)
        self.go("a similarly qualified tag is not a branch", 3, none("branch-not-found", "branch"), "--branch", "phantom")

    def test_019(self):
        """base is missing"""
        self.go("base is missing", 3, none("base-not-found", "branch"), "--branch", "topic/feature", "--base", "missing")

    def test_020(self):
        """branch has no own commits"""
        self.r.git("branch", "no-work", self.root)
        self.go("branch has no own commits", 3, none("no-commits", "branch"), "--branch", "no-work")

    def test_021(self):
        """branch merged into main"""
        c = type(self)
        c.main_merge = self.merge_commit("merge into main", self.main, self.tip)
        c.release_merge = self.merge_commit("merge into release", self.release, self.tip)
        self.r.git("update-ref", "refs/heads/main", c.main_merge)
        self.r.git("update-ref", "refs/heads/release", c.release_merge)
        self.r.git("switch", "-q", "main")
        self.go("branch merged into main", 0, resolved_branch(self.root, self.tip, "commit=%s topic" % self.tip,
                "merge=%s merge into main" % c.main_merge, "path=absent topic"), "--branch", "topic/feature")

    def test_022(self):
        """specified base uses release merge even on main"""
        self.go("specified base uses release merge even on main", 0, resolved_branch(
            self.root, self.tip, "commit=%s topic" % self.tip, "merge=%s merge into release" % self.release_merge,
            "path=absent topic"), "--branch", "topic/feature", "--base", "release")

    def test_023(self):
        """multiple landing merges"""
        c = type(self)
        c.twice = self.merge_commit("merge same tip again", c.main_merge, self.tip)
        self.r.git("branch", "twice", c.twice)
        self.go("multiple landing merges", 3, none("ambiguous-merge", "branch"), "--branch", "topic/feature", "--base", "twice")

    def test_024(self):
        """new commits since an earlier merge"""
        c = type(self)
        self.r.git("switch", "-q", "topic/feature")
        self.r.write("added", "new\n")
        c.added = self.r.record("added")
        self.go("new commits since an earlier merge", 0, resolved_branch(
            self.tip, c.added, "commit=%s added" % c.added, "path=present added"), "--branch", "topic/feature")

    def test_025(self):
        """topic tip reachable on another branch"""
        self.r.git("switch", "-qc", "contains-tip")
        self.r.write("extra", "extra\n")
        self.r.record("extra")
        self.go("topic tip reachable on another branch", 0, resolved_branch(
            self.tip, self.added, "commit=%s added" % self.added, "path=present added"), "--branch", "topic/feature")

    def test_026(self):
        """new topic tip unreachable on base"""
        self.r.git("switch", "-q", "main")
        self.go("new topic tip unreachable on base", 3, none("head-not-reachable", "branch"), "--branch", "topic/feature")

    def test_027(self):
        """unreachable tip takes precedence over multiple merge bases"""
        cross_base = self.merge_commit("merge side into base", self.main_merge, self.release)
        cross_tip = self.merge_commit("merge side into topic", self.added, self.release)
        self.r.git("branch", "cross-base", cross_base)
        self.r.git("branch", "cross-topic", cross_tip)
        self.go("unreachable tip takes precedence over multiple merge bases", 3, none("head-not-reachable", "branch"),
                "--branch", "cross-topic", "--base", "cross-base")

    def test_028(self):
        """criss-cross merge bases after an earlier landing"""
        self.r.git("switch", "-q", "cross-topic")
        self.go("criss-cross merge bases after an earlier landing", 3, none("ambiguous-merge-base", "branch"),
                "--branch", "cross-topic", "--base", "cross-base")

    def test_029(self):
        """branch and base have no shared ancestor"""
        unrelated = self.r.git("commit-tree", self.merge_tree, "-m", "unrelated")
        self.r.git("branch", "unrelated", unrelated)
        self.go("branch and base have no shared ancestor", 3, none("no-merge-base", "branch"),
                "--branch", "cross-topic", "--base", "unrelated")

    def test_030(self):
        """fast-forward has no landing merge"""
        self.r.git("branch", "fast-forward", self.added)
        self.go("fast-forward has no landing merge", 3, none("no-commits", "branch"),
                "--branch", "topic/feature", "--base", "fast-forward")

    def test_031(self):
        """merge inside branch scope excludes its own paths"""
        self.r.git("switch", "-q", "--detach", self.main_merge)
        self.go("merge inside branch scope excludes its own paths", 0, resolved_branch(
            self.main, self.main_merge, "commit=%s topic" % self.tip, "merge=%s merge into main" % self.main_merge,
            "path=absent topic"), "--branch", "main", "--base", self.main)

    def test_032(self):
        """unmerged branch with explicit base"""
        self.go("unmerged branch with explicit base", 0, resolved_branch(
            self.root, self.main_merge, "commit=%s main" % self.main, "commit=%s topic" % self.tip,
            "merge=%s merge into main" % self.main_merge, "path=absent main", "path=absent topic"),
            "--branch", "main", "--base", self.release)

    def test_033(self):
        """explicit range"""
        self.go("explicit range", 0, "status=resolved\nsource=range\nbase=%s\nhead=%s\ncommit=%s topic\n"
                "merge=%s merge into main\npath=absent topic" % (self.main, self.main_merge, self.tip, self.main_merge),
                "--range", "%s..HEAD" % self.main)

    def test_034(self):
        """missing range start"""
        self.go("missing range start", 3, none("range-start-not-found", "range"), "--range", "missing..HEAD")

    def test_035(self):
        """missing range end"""
        self.go("missing range end", 3, none("range-end-not-found", "range"), "--range", "HEAD..missing")

    def test_036(self):
        """backward range"""
        self.go("backward range", 3, none("range-not-ancestral", "range"), "--range", "HEAD..%s" % self.main)

    def test_037(self):
        """triple-dot is not a range"""
        self.go("triple-dot is not a range", 3, none("invalid-range", "range"), "--range", "%s...HEAD" % self.main)

    def test_038(self):
        """equal ends"""
        self.go("equal ends", 3, none("no-commits", "range"), "--range", "HEAD..HEAD")

    def test_039(self):
        """range end outside checkout"""
        self.go("range end outside checkout", 3, none("head-not-reachable", "range"), "--range", "%s..%s" % (self.root, self.added))

    def test_040(self):
        """merge-only range"""
        self.r.git("switch", "-q", "--detach", self.twice)
        self.go("merge-only range", 3, none("merge-only", "range"), "--range", "HEAD^1..HEAD")


DIRTY_PATHS = ["both", "staged", "unstaged", "revived", "untracked", "new\nline"]


class DirtyTests(Scratch):
    def state(self):
        """index bytes, `status --porcelain=v1 -z`, refs, config and the blobs of the dirty paths."""
        r = self.r
        with open(os.path.join(r.cwd, r.git("rev-parse", "--git-path", "index")), "rb") as f:  # relative to cwd
            index = f.read()
        return index, r.raw("for-each-ref"), r.raw("config", "--list"), r.raw("hash-object", *DIRTY_PATHS)

    def test_041(self):
        """only touched paths can be dirty and staged changes survive worktree cancellation"""
        r = type(self).r = Repo(self.scratch, "dirty")
        for path in ["both", "staged", "unstaged", "revived", ":(glob)*"]:
            r.write(path, "original\n")
        first = r.record("feat(dirty): add files")
        r.git("rm", "-q", "revived")
        last = r.record("fix(dirty): remove revived")
        for path in ["both", "staged"]:
            r.write(path, "staged\n")
        r.git("add", "both", "staged")
        with open(os.path.join(r.cwd, "both"), "wb") as f:
            f.write(r.raw("show", "HEAD:both"))
        r.write("unstaged", "unstaged\n")
        r.write("revived", "untracked\n")
        r.write("untracked", "unrelated\n")
        r.write("new\nline", "unrelated\n")
        type(self).status = r.raw("status", "--porcelain=v1", "-z")
        type(self).before = self.state()
        os.mkdir(os.path.join(r.cwd, "invocation"))
        r.resolve(self, "only touched paths can be dirty and staged changes survive worktree cancellation", 0,
                  "status=resolved\nsource=change\ncommit=%s feat(dirty): add files\ncommit=%s fix(dirty): remove revived\n"
                  "path=present :(glob)*\npath=present both\npath=absent revived\npath=present staged\npath=present unstaged\n"
                  "dirty=both\ndirty=revived\ndirty=staged\ndirty=unstaged" % (first, last), "--change", "dirty",
                  cwd=os.path.join(r.cwd, "invocation"))

    def test_042(self):
        """resolver leaves worktree, index, refs and config unchanged"""
        index, refs, config, blobs = self.state()
        self.assertEqual(self.before[0], index)
        self.assertEqual(self.status, self.r.raw("-c", "core.fsmonitor=false", "--no-optional-locks", "status",
                                                 "--porcelain=v1", "-z"))
        self.assertEqual(self.before[1], refs)
        self.assertEqual(self.before[2], config)
        self.assertEqual(self.before[3], blobs)


class OutsideTests(Scratch):
    def test_043(self):
        """outside a Git repository"""
        self.resolve("outside a Git repository", 3, none("not-a-repository", "change"), "--change", "dirty")


class FilterTests(Scratch):
    def test_044(self):
        """modified filtered file is still dirty"""
        r = type(self).r = Repo(self.scratch, "filters")
        r.git("config", "filter.probe.clean", "touch filter-was-run && cat")
        r.git("config", "filter.probe.required", "true")
        r.write(".gitattributes", "filtered filter=probe\n")
        r.write("filtered", "original\n")
        first = r.record("feat(filters): add filtered file")
        marker = os.path.join(r.cwd, "filter-was-run")
        if os.path.lexists(marker):
            os.remove(marker)
        r.write("filtered", "modified\n")
        r.resolve(self, "modified filtered file is still dirty", 0,
                  "status=resolved\nsource=change\ncommit=%s feat(filters): add filtered file\npath=present .gitattributes\n"
                  "path=present filtered\ndirty=filtered" % first, "--change", "filters")

    def test_045(self):
        """configured clean filter was not executed"""
        self.assertFalse(os.path.exists(os.path.join(self.r.cwd, "filter-was-run")),
                         "configured clean filter ran and wrote to the worktree")
