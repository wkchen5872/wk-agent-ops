"""Helpers shared by two or more tests/workflow test files."""
import collections
import hashlib
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
WORKFLOW = os.path.join(ROOT, "scripts", "workflow")
OPSX_BRANCH = os.path.join(WORKFLOW, "opsx-branch.sh")
HOOK = os.path.join(WORKFLOW, "openspec-branch-creator", "hook.sh")

Result = collections.namedtuple("Result", "rc out err")


def run(argv, cwd=None, env=None, stdin=None, merge=False):
    """Run argv; out and err as text without trailing newlines, as $(...) gives. merge puts stderr into out (2>&1)."""
    done = subprocess.run(argv, cwd=cwd, env=env, input=(stdin or "").encode(), stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT if merge else subprocess.PIPE)
    out = done.stdout.decode("utf-8", "surrogateescape").rstrip("\n")
    err = "" if merge else done.stderr.decode("utf-8", "surrogateescape").rstrip("\n")
    return Result(done.returncode, out, err)


def new_repo(path, env=None):
    """git init on main with a local identity, signing off, and one seed commit."""
    def git(*args):
        subprocess.run(["git", *args], env=env, check=True, stdout=subprocess.DEVNULL)
    git("init", "-q", "-b", "main", path)
    git("-C", path, "config", "user.email", "test@example.com")
    git("-C", path, "config", "user.name", "Workflow Test")
    git("-C", path, "config", "commit.gpgsign", "false")
    with open(os.path.join(path, "README.md"), "w") as f:
        f.write("seed\n")
    git("-C", path, "add", "README.md")
    git("-C", path, "commit", "-qm", "seed")


def hook_stub(directory):
    """An opsx-branch stand-in: appends "$PWD|$*" to $HOOK_LOG and exits with $HOOK_EXIT (default 0)."""
    path = os.path.join(directory, "opsx-branch-stub")
    with open(path, "w") as f:
        f.write('#!/usr/bin/env bash\nprintf "%s|%s\\n" "$PWD" "$*" >> "$HOOK_LOG"\nexit "${HOOK_EXIT:-0}"\n')
    os.chmod(path, 0o755)
    return path


def contents(*paths):
    """The bytes of each path (None when missing): compares before and after, as the cksum checks did."""
    out = []
    for path in paths:
        try:
            with open(path, "rb") as f:
                out.append(hashlib.sha256(f.read()).hexdigest())
        except OSError:
            out.append(None)
    return out
