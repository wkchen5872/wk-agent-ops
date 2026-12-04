"""Helpers shared by two or more tests/repo test files."""
import collections
import os
import subprocess
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TEMPLATE = os.path.join(ROOT, "template", "common")

Result = collections.namedtuple("Result", "rc out err")


def run(argv, cwd=None, env=None, stdin=None):
    """Run argv; stdout and stderr as UTF-8 text with trailing newlines removed, as $(...) does."""
    done = subprocess.run(argv, cwd=cwd, env=env, input=b"" if stdin is None else stdin.encode(),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return Result(done.returncode, done.stdout.decode("utf-8", "surrogateescape").rstrip("\n"),
                  done.stderr.decode("utf-8", "surrogateescape").rstrip("\n"))


def fake_bin(directory, names, mark):
    """Create, for each name, a program that appends its name to mark and exits 99."""
    os.makedirs(directory, exist_ok=True)
    for name in names:
        path = os.path.join(directory, name)
        with open(path, "w") as f:
            f.write('#!/bin/sh\necho %s >> "%s"\nexit 99\n' % (name, mark))
        os.chmod(path, 0o755)


def git_env(base=None, **extra):
    """The environment with system and global git config ignored and the C locale."""
    env = dict(os.environ if base is None else base, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null", LC_ALL="C")
    env.update(extra)
    return env


def new_target(tmproot, *init_args):
    """A fresh <tmp>/<random>/repo initialised on main; the install log goes to its parent."""
    d = tempfile.mkdtemp(prefix="t.", dir=tmproot)
    repo = os.path.join(d, "repo")
    os.makedirs(repo)
    subprocess.run(["git", "init", "-q", "-b", "main", *init_args, repo], check=True)
    return repo


def install(target, env=None):
    """Run the installer on target, log to <target>/../install.log; return its exit code."""
    with open(os.path.join(target, "..", "install.log"), "wb") as log:
        return subprocess.run(["bash", os.path.join(ROOT, "scripts", "skills", "install.sh"), "--target", target],
                              stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, env=env).returncode



class Cases:
    """Cases registered in the original order; install() turns each into test_NNN with its description as docstring.

    A check the Bash file printed only on failure and that stands between cases is registered with after(): it runs at
    the start of the next registered case (design D2), or at the end of the last case when none follows."""

    def __init__(self):
        self.items, self.pending = [], []

    def __call__(self, desc):
        def add(fn):
            self.items.append((desc, self.pending, fn))
            self.pending = []
            return fn
        return add

    def after(self, fn):
        self.pending.append(fn)
        return fn

    def install(self, cls):
        if self.pending:
            desc, checks, fn = self.items[-1]
            tail = self.pending
            self.items[-1] = (desc, checks, lambda t, fn=fn: (fn(t), [c(t) for c in tail]))
        for n, (desc, checks, fn) in enumerate(self.items, 1):
            def method(self, checks=checks, fn=fn):
                # A failed carried-over check must not stop this case's own setup, which later cases depend on.
                failed = []
                for check in checks:
                    try:
                        check(self)
                    except self.failureException as e:
                        failed.append(str(e))
                try:
                    fn(self)
                except self.failureException as e:
                    failed.append(str(e))
                except unittest.SkipTest:
                    if not failed:
                        raise
                if failed:
                    self.fail("\n".join(failed))
            method.__doc__ = desc
            method.__name__ = "test_%03d" % n
            setattr(cls, method.__name__, method)
