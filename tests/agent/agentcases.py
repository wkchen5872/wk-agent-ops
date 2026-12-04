"""A sandbox for black-box agent-start runs: a temporary HOME, fake agent and host CLIs on PATH, Git repositories."""
from __future__ import annotations

import json
import os
import pty
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ENTRY = ROOT / "scripts" / "agent" / "agent-start"
FAKES = Path(__file__).resolve().with_name("fakes")
HOST_VARS = ("HC_TERMINAL_ID", "HERDR_ENV", "HERDR_PANE_ID", "HERDR_SESSION", "CHIRP_SESSION_ID")
GIT_ID = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
          "GIT_COMMITTER_EMAIL": "t@example.com", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}


FAKE_GIT = """#!/bin/sh
case "$*" in *"worktree list"*)
  [ -n "%s" ] && { echo "fatal: cannot list worktrees" >&2; exit 128; }
  for a in "$@"; do [ "$a" = -z ] && { echo "error: unknown switch \\`z'" >&2; exit 129; }; done ;;
esac
exec "%s" "$@"
"""


class Sandbox:
    def __init__(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(os.path.realpath(self._tmp.name))
        self.home, self.fake = self.tmp / "home", self.tmp / "fake"
        self.home.mkdir()
        self.fake.mkdir()
        self.env = {k: v for k, v in os.environ.items() if k not in HOST_VARS}
        self.env.update(GIT_ID, HOME=str(self.home), AGENT_FAKE_DIR=str(self.fake),
                        PATH="%s:%s" % (FAKES, os.environ.get("PATH", "")))

    def close(self):
        self._tmp.cleanup()

    def git(self, d, *args):
        return subprocess.run(["git", "-C", str(d)] + list(args), env=self.env, check=True, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, encoding="utf-8").stdout.strip()

    def repo(self, name="wk-agent-ops", branches=()):
        """A repository under <tmp>/src with one commit on main and the given branches."""
        d = self.tmp / "src" / name
        d.mkdir(parents=True)
        self.git(d, "init", "-q", "-b", "main")
        self.git(d, "commit", "-q", "--allow-empty", "-m", "init")
        for b in branches:
            self.git(d, "branch", b)
        return d

    def run(self, args, cwd, tty=False, env=None, entry=ENTRY):
        """agent-start's exit code and output (stdout and stderr together); with tty, on a pseudo-terminal."""
        env = {**self.env, **(env or {})}
        argv = ["python3", str(entry)] + list(args)
        if not tty:
            r = subprocess.run(argv, cwd=str(cwd), env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, encoding="utf-8")
            return r.returncode, r.stdout
        master, slave = pty.openpty()
        p = subprocess.Popen(argv, cwd=str(cwd), env=env, stdin=slave, stdout=slave, stderr=slave, close_fds=True)
        os.close(slave)
        chunks = []
        while True:
            try:
                data = os.read(master, 4096)
            except OSError:
                break
            if not data:
                break
            chunks.append(data)
        os.close(master)
        return p.wait(), b"".join(chunks).decode("utf-8", "replace").replace("\r\n", "\n")

    def calls(self, prog=None):
        try:
            lines = (self.fake / "calls").read_text(encoding="utf-8").splitlines()
        except OSError:
            return []
        return [c for c in map(json.loads, lines) if prog is None or c["prog"] == prog]

    def reset(self):
        for f in self.fake.iterdir():
            f.unlink()

    def fail(self, prog):
        (self.fake / (prog + "-fail")).touch()

    def settings(self, data):
        path = self.home / ".config" / "wk-workflow" / "agent-start.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")

    def git_without_z(self, broken=False):
        """A PATH whose git rejects `worktree list -z` like Git before 2.36; with broken, every worktree list fails."""
        bindir = self.tmp / ("git-broken" if broken else "git-without-z")
        bindir.mkdir(exist_ok=True)
        fake = bindir / "git"
        fake.write_text(FAKE_GIT % ("1" if broken else "", shutil.which("git")))
        fake.chmod(0o755)
        return "%s:%s" % (bindir, self.env["PATH"])

    def xirp_project(self, path):
        (self.fake / "xirp-projects").write_text(json.dumps([{"id": "pj1", "path": str(path)}]), encoding="utf-8")
