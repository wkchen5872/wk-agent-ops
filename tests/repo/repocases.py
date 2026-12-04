"""Helpers shared by two or more tests/repo test files."""
import collections
import os
import subprocess
import tempfile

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

