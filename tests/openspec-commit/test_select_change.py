"""Behavior test for openspec-commit/scripts/select-change.

The cases run in the original order in one class and share one evolving scratch directory; the Bash file's `cd` is
the shared working directory S.cwd. A variable given on a check (CLAUDE_PROJECT_DIR, GIT_TRACE, GIT_ATTR_SOURCE)
applies to every git call of that check, as a prefix on a shell function does. The snapshot and fetch checks the Bash
file printed only on failure are computed right after their case and reported by the next case (design D2); the last
one, with no case after it, is reported by its own case.
"""
import datetime
import hashlib
import os
import re
import shutil
import subprocess
import tempfile
import types
import unittest

from commitcases import SELECT_CHANGE, check, git_env, run

BASE_ENV = git_env(unset=("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "CLAUDE_PROJECT_DIR"))
S = types.SimpleNamespace()
CASES = []


def case(desc):
    def add(fn):
        CASES.append((desc, fn))
        return fn
    return add


def env(**extra):
    return dict(BASE_ENV, **extra)


def sh(*argv, cwd=None, extra=None, ok=True):
    """Run a setup command in the shared directory; a failure stops the case, as set -e did."""
    done = subprocess.run(list(argv), cwd=cwd or S.cwd, env=env(**(extra or {})), stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if ok and done.returncode:
        raise AssertionError("%s failed: %s" % (" ".join(argv), done.stderr.decode(errors="replace")))
    return done


def git(*args, **kw):
    return sh("git", *args, **kw)


def here(*parts):
    return os.path.join(S.cwd, *parts)


def write(path, text):
    with open(path, "w") as f:
        f.write(text)


def touch_t(path, year):
    """touch -t <year>01010000"""
    when = datetime.datetime(year, 1, 1).timestamp()
    os.utime(path, (when, when))


def index_checksum(extra):
    done = git("rev-parse", "--path-format=absolute", "--git-path", "index", extra=extra, ok=False)
    if done.returncode:
        return ""
    index = done.stdout.decode().rstrip("\n")
    if not os.path.isfile(index):
        return ""
    with open(index, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def stash_list(extra):
    return git("stash", "list", extra=extra, ok=False).stdout


def run_check(t, name, rc, expected, *args, **extra):
    """Exit code and stdout match, and the index and the stash list are unchanged."""
    before_index, before_stash = index_checksum(extra), stash_list(extra)
    check(t, name, run([SELECT_CHANGE, *args], cwd=S.cwd, env=env(**extra)), rc, expected)
    t.assertEqual((before_index, before_stash), (index_checksum(extra), stash_list(extra)),
                  "%s (index or stash changed)" % name)


def repo_snapshot():
    """find . -type f -exec shasum -a 256 {} + | sort"""
    out = []
    for d, _, files in os.walk(S.cwd):
        for n in files:
            path = os.path.join(d, n)
            if os.path.isfile(path) and not os.path.islink(path):
                with open(path, "rb") as f:
                    out.append((hashlib.sha256(f.read()).hexdigest(), os.path.relpath(path, S.cwd)))
    return sorted(out)


def carry_snapshot(label):
    """assert_snapshot: computed now, reported by the next case."""
    if repo_snapshot() != S.before:
        S.carried.append("%s (worktree or Git metadata changed)" % label)


def init_filter_repo(path):
    os.mkdir(path)
    S.cwd = path
    git("init", "-q", "-b", "main")
    for key, value in [("user.name", "Fixture"), ("user.email", "fixture@example.test"), ("commit.gpgsign", "false"),
                       ("core.hooksPath", "/dev/null")]:
        git("config", key, value)
    os.makedirs(here("openspec/changes/alpha"))


def scratch(*parts):
    return os.path.join(S.scratch, *parts)


OK_ALPHA = "status=ok\nchange=alpha"
STATUS_FAILED = "status=none\nreason=git-status-failed"


@case("outside Git")
def _(t):
    S.cwd = S.scratch
    run_check(t, "outside Git", 3, "status=none\nreason=not-git-worktree")


@case("extra arguments")
def _(t):
    run_check(t, "extra arguments", 64, "", "alpha", "beta")


@case("no changes directory")
def _(t):
    S.cwd = scratch("project")
    os.mkdir(S.cwd)
    git("init", "-q", "-b", "main")
    for key, value in [("user.name", "Fixture"), ("user.email", "fixture@example.test"), ("commit.gpgsign", "false"),
                       ("core.hooksPath", "/dev/null")]:
        git("config", key, value)
    write(here(".gitignore"), "/.agent-handoff/\n")
    write(here("tracked"), "initial\n")
    git("add", "-A")
    git("commit", "-qm", "baseline")
    write(here("tracked"), "existing stash\n")
    git("stash", "push", "-q", "-m", "fixture")
    run_check(t, "no changes directory", 3, "status=none\nreason=no-changes-directory")


@case("explicit active change")
def _(t):
    for name in ["archive/2026-12-01-previous", "beta", "alpha"]:
        os.makedirs(here("openspec/changes", name))
    write(here("openspec/changes/beta/.openspec.yaml"), "")
    git("add", "-A")
    git("commit", "-qm", "add registered change")
    run_check(t, "explicit active change", 0, "status=ok\nchange=beta", "beta")


for _desc, _rc, _out, _args in [
    ("mixed candidates sorted", 3, "status=choose\ncandidate=alpha\ncandidate=beta", ()),
    ("unknown name with candidates", 3, "status=none\nreason=not-unarchived\nchange=missing", ("missing",)),
    ("archive dated name refused", 3, "status=none\nreason=not-unarchived\nchange=2026-12-01-previous", ("2026-12-01-previous",)),
    ("archive directory refused", 3, "status=none\nreason=not-unarchived\nchange=archive", ("archive",)),
]:
    @case(_desc)
    def _(t, desc=_desc, rc=_rc, out=_out, args=_args):
        run_check(t, desc, rc, out, *args)


@case("only registered change")
def _(t):
    os.rmdir(here("openspec/changes/alpha"))
    run_check(t, "only registered change", 0, "status=ok\nchange=beta")


@case("only unregistered change")
def _(t):
    os.mkdir(here("openspec/changes/alpha"))
    git("rm", "-q", "openspec/changes/beta/.openspec.yaml")
    git("commit", "-qm", "remove registered change")
    run_check(t, "only unregistered change", 0, OK_ALPHA)


@case("unstaged path")
def _(t):
    write(here("tracked"), "edited\n")
    run_check(t, "unstaged path", 3, "status=dirty\nchange=alpha\npath=tracked")


@case("staged path")
def _(t):
    git("add", "tracked")
    run_check(t, "staged path", 3, "status=dirty\nchange=alpha\npath=tracked")


@case("untracked nested path")
def _(t):
    git("restore", "--source", "HEAD", "--staged", "--worktree", "--", "tracked")
    os.makedirs(here("untracked files"))
    write(here("untracked files/a.txt"), "")
    run_check(t, "untracked nested path", 3, 'status=dirty\nchange=alpha\npath="untracked files/a.txt"')


@case("ignored content")
def _(t):
    os.remove(here("untracked files/a.txt"))
    os.mkdir(here(".agent-handoff"))
    write(here(".agent-handoff/loop.yaml"), "")
    run_check(t, "ignored content", 0, OK_ALPHA)


@case("mtime-only change")
def _(t):
    touch_t(here("tracked"), 2000)
    run_check(t, "mtime-only change", 0, OK_ALPHA)


@case("matching finish worktree is clean")
def _(t):
    S.launch, S.finish = scratch("project"), scratch("finish")
    git("worktree", "add", "-q", "--detach", S.finish, "HEAD")
    os.makedirs(os.path.join(S.finish, "openspec/changes/alpha"))
    S.cwd = S.finish
    run_check(t, "matching finish worktree is clean", 0, OK_ALPHA, "alpha", CLAUDE_PROJECT_DIR=S.finish)


@case("unresolvable project directory stops")
def _(t):
    run_check(t, "unresolvable project directory stops", 3, "status=none\nreason=invalid-project-directory", "alpha",
              CLAUDE_PROJECT_DIR=scratch("missing"))


for _state, _path in [("untracked", "private-edits.txt"), ("unstaged", "tracked"), ("staged", "tracked")]:
    @case("different linked worktree cannot hide %s content" % _state)
    def _(t, state=_state):
        if state == "unstaged":
            os.remove(here("private-edits.txt"))  # the untracked round's cleanup
        if state == "untracked":
            write(here("private-edits.txt"), "private\n")
        elif state == "unstaged":
            write(here("tracked"), "private\n")
        else:
            git("add", "tracked")
        run_check(t, "different linked worktree cannot hide %s content" % state, 3,
                  "status=none\nreason=worktree-mismatch", "alpha", CLAUDE_PROJECT_DIR=S.launch)

    @case("matching finish worktree detects %s content" % _state)
    def _(t, state=_state, path=_path):
        run_check(t, "matching finish worktree detects %s content" % state, 3,
                  "status=dirty\nchange=alpha\npath=%s" % path, "alpha", CLAUDE_PROJECT_DIR=S.finish)


@case("archived leftovers are not resumed")
def _(t):
    S.cwd = S.launch
    os.rmdir(here("openspec/changes/alpha"))
    write(here("openspec/changes/archive/2026-12-01-previous/tasks.md"), "")
    run_check(t, "archived leftovers are not resumed", 3, "status=none\nreason=no-unarchived-change")


def snapshot_case(desc, label, rc, out, setup, after=None, **extra):
    """A check between a snapshot and assert_snapshot."""
    @case(desc)
    def _(t):
        setup()
        S.before = repo_snapshot()
        try:
            run_check(t, desc, rc, out, "alpha", **extra)
        finally:
            carry_snapshot(label)
            if after:
                after()


def _filters_setup():
    init_filter_repo(scratch("filters"))
    git("config", "filter.probe.clean", "touch filter-was-run && cat")
    write(here(".gitattributes"), "filtered filter=probe\n")
    write(here("filtered"), "original\n")
    touch_t(here("filtered"), 2000)
    git("add", ".gitattributes", "filtered")
    git("commit", "-qm", "add filtered file")
    if os.path.lexists(here("filter-was-run")):
        os.remove(here("filter-was-run"))


def _rm_marker():
    if os.path.lexists(here("filter-was-run")):
        os.remove(here("filter-was-run"))


snapshot_case("cached clean filtered file is accepted", "cached clean filtered file", 0, OK_ALPHA, _filters_setup)
snapshot_case("filtered mtime-only change stops without running clean filter", "marker filter", 3, STATUS_FAILED,
              lambda: touch_t(here("filtered"), 2001), after=_rm_marker)
snapshot_case("same-size filtered content change stops without running clean filter", "same-size filtered content", 3,
              STATUS_FAILED, lambda: write(here("filtered"), "modified\n"))


@case("untracked submodule content is still dirty")
def _(t):
    init_filter_repo(scratch("parent"))
    git("-c", "protocol.file.allow=always", "submodule", "add", "-q", scratch("filters"), "child")
    git("add", ".gitmodules", "child")
    git("commit", "-qm", "add child worktree")
    write(here("child/untracked"), "untracked\n")
    run_check(t, "untracked submodule content is still dirty", 3, "status=dirty\nchange=alpha\npath=child", "alpha")


def _submodule_filter():
    os.remove(here("child/untracked"))
    git("-C", "child", "config", "filter.probe.clean", "touch child-filter-was-run && cat")
    touch_t(here("child/filtered"), 2002)


snapshot_case("submodule filter cannot run during status", "submodule marker filter", 3, STATUS_FAILED, _submodule_filter)


def _empty_filter_repo():
    init_filter_repo(scratch("empty-filter"))
    write(here(".gitattributes"), "filtered filter=\n")
    write(here("filtered"), "original\n")
    git("add", ".gitattributes", "filtered")
    git("commit", "-qm", "add file with an empty filter name")


def _empty_filter_parent():
    init_filter_repo(scratch("empty-filter-parent"))
    git("-c", "protocol.file.allow=always", "submodule", "add", "-q", scratch("empty-filter"), "child")
    git("add", ".gitmodules", "child")
    git("commit", "-qm", "add child with an empty filter name")


for _checkout, _location, _repo in [(".", "root", _empty_filter_repo), ("child", "submodule", _empty_filter_parent)]:
    for _kind, _command in [("clean", "touch empty-filter-was-run && cat"),
                            ("process", "touch empty-filter-was-run && git-lfs filter-process")]:
        def _setup(checkout=_checkout, kind=_kind, command=_command, repo=_repo):
            if kind == "clean":
                repo()
            git("-C", checkout, "config", "filter..%s" % kind, command)
            touch_t(here(checkout, "filtered"), 2003)

        def _after(checkout=_checkout, kind=_kind):
            if os.path.lexists(here(checkout, "empty-filter-was-run")):
                os.remove(here(checkout, "empty-filter-was-run"))
            git("-C", checkout, "config", "--unset", "filter..%s" % kind)

        snapshot_case("empty-name %s filter in %s stops verification" % (_kind, _location),
                      "empty-name %s filter in %s" % (_kind, _location), 3, STATUS_FAILED, _setup, after=_after)


@case("same-size LFS content change stops without writing objects")
def _(t):
    if subprocess.run(["git", "lfs", "version"], env=BASE_ENV, stdout=subprocess.DEVNULL,
                      stderr=subprocess.DEVNULL).returncode:
        t.skipTest("same-size LFS content (git-lfs unavailable)")
    init_filter_repo(scratch("lfs"))
    git("lfs", "install", "--local", "--skip-repo")
    git("lfs", "track", "*.bin")
    write(here("sample.bin"), "1111\n")
    git("add", ".gitattributes", "sample.bin")
    git("commit", "-qm", "add LFS content")
    write(here("sample.bin"), "2222\n")
    S.before = repo_snapshot()
    try:
        run_check(t, "same-size LFS content change stops without writing objects", 3, STATUS_FAILED, "alpha")
    finally:
        carry_snapshot("LFS object set and Git index")


def partial_repo(t, name):
    if not getattr(S, "attributes_oid", None):
        init_filter_repo(scratch("partial-source"))
        git("config", "uploadpack.allowFilter", "true")
        write(here(".gitattributes"), "tracked text\n")
        write(here("tracked"), "original\n")
        git("add", ".gitattributes", "tracked")
        git("commit", "-qm", "add index attributes and content")
        S.attributes_oid = git("rev-parse", "HEAD:.gitattributes").stdout.decode().rstrip("\n")
        S.attributes_commit = git("rev-parse", "HEAD").stdout.decode().rstrip("\n")
    git("-c", "protocol.file.allow=always", "clone", "-q", "--filter=blob:none", "--no-checkout",
        "file://" + scratch("partial-source"), scratch(name))
    S.cwd = scratch(name)
    git("read-tree", "HEAD")
    os.makedirs(here("openspec/changes/alpha"))
    t.assertFalse(missing_blob_present({}), "partial clone fixture already has the attributes blob")


def missing_blob_present(extra):
    """GIT_NO_LAZY_FETCH=1 GIT_ALLOW_PROTOCOL= git cat-file -e <attributes blob>"""
    return git("cat-file", "-e", S.attributes_oid, extra=dict(extra, GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL=""),
               ok=False).returncode == 0


FETCH = re.compile(r"(^|\s)fetch(\s|$)|git-upload-pack|git-remote-")


def partial_case(label, trace_name, setup, extra=dict):
    """check_partial; extra() gives the variables set on it, which apply to all of its git calls."""
    @case(label)
    def _(t):
        setup(t)
        extra_env = extra()
        trace = scratch(trace_name + ".trace")
        S.before = repo_snapshot()
        try:
            run_check(t, label, 3, STATUS_FAILED, "alpha", GIT_TRACE=trace, **extra_env)
        finally:
            carry_snapshot(label)
            try:
                with open(trace, encoding="utf-8", errors="replace") as f:
                    fetched = any(FETCH.search(line) for line in f.read().split("\n"))
            except OSError:
                fetched = False
            if fetched or missing_blob_present(extra_env):
                S.carried.append("%s (attempted a fetch or obtained the missing blob)" % label)


def _partial_dirty(t):
    partial_repo(t, "partial-dirty")
    write(here("tracked"), "modified\n")


def _partial_clean(t):
    partial_repo(t, "partial-apparently-clean")
    git("update-index", "--skip-worktree", ".gitattributes")
    write(here("tracked"), "original\n")
    touch_t(here("tracked"), 2000)


def _partial_other(t):
    git("-C", scratch("partial-source"), "rm", "-q", ".gitattributes")
    git("-C", scratch("partial-source"), "commit", "-qm", "remove attributes from the current worktree")
    partial_repo(t, "partial-other-attributes")
    git("config", "attr.tree", S.attributes_commit)
    write(here("tracked"), "original\n")
    touch_t(here("tracked"), 2000)


partial_case("partial clone stops when index attributes are missing", "partial-dirty", _partial_dirty)
partial_case("partial clone never treats missing attributes as clean", "partial-apparently-clean", _partial_clean)
partial_case("partial clone stops when its configured attributes tree lacks a blob", "partial-other-attributes",
             _partial_other)


partial_case("partial clone stops when attributes specified in the environment are missing", "partial-env-attributes",
             lambda t: git("config", "--unset", "attr.tree"), extra=lambda: {"GIT_ATTR_SOURCE": S.attributes_commit})


@case("partial clone continues when its required attributes are local")
def _(t):
    git("cat-file", "blob", S.attributes_oid, extra={"GIT_ALLOW_PROTOCOL": "file"})
    S.before = repo_snapshot()
    try:
        run_check(t, "partial clone continues when its required attributes are local", 0, OK_ALPHA, "alpha",
                  GIT_ATTR_SOURCE=S.attributes_commit)
    finally:
        carry_snapshot("partial clone with local attributes")


@case("locally available attributes subtree is accepted")
def _(t):
    init_filter_repo(scratch("attribute-subtree"))
    os.mkdir(here("attributes"))
    write(here("attributes/.gitattributes"), "tracked text\n")
    write(here("tracked"), "original\n")
    git("add", "attributes/.gitattributes", "tracked")
    git("commit", "-qm", "add locally available attributes subtree")
    git("config", "attr.tree", "HEAD:attributes")
    touch_t(here("tracked"), 2000)
    t.assertEqual("tracked: text: set", git("check-attr", "text", "--", "tracked").stdout.decode().rstrip("\n"))
    S.before = repo_snapshot()
    run_check(t, "locally available attributes subtree is accepted", 0, OK_ALPHA, "alpha")
    carry_snapshot("locally available attributes subtree")  # no case follows: reported here


class SelectChangeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        S.__dict__.clear()
        S.scratch = tempfile.mkdtemp()
        S.cwd, S.carried = S.scratch, []

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(S.scratch, ignore_errors=True)


def _install():
    for n, (desc, fn) in enumerate(CASES, 1):
        def method(self, fn=fn, last=n == len(CASES)):
            # The previous case's snapshot and fetch results; they must not stop this case's own setup.
            failed, S.carried = S.carried, []
            try:
                fn(self)
            except self.failureException as e:
                failed.append(str(e))
            except unittest.SkipTest:
                if not failed:
                    raise
            if last:
                failed, S.carried = failed + S.carried, []
            if failed:
                self.fail("\n".join(failed))
        method.__doc__ = desc
        method.__name__ = "test_%03d" % n
        setattr(SelectChangeTests, method.__name__, method)


_install()
