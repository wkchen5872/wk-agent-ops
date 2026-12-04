"""branch-first entry point: opsx-branch.sh and the branch hook with each tool's payload format.

Design D4: every git, opsx-branch.sh and hook call here ignores the developer's global and system git configuration.
"""
import os
import shutil
import subprocess
import tempfile
import unittest

from workflowcases import HOOK, OPSX_BRANCH, hook_stub, new_repo, run

ENV = dict(os.environ, GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1")


def env(**extra):
    return dict(ENV, **extra)


def git(*args):
    return subprocess.run(["git", *args], env=ENV, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)


class BranchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="wk-workflow-branch.")
        cls.repo = os.path.join(cls.tmp, "repo")
        new_repo(cls.repo, env=ENV)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def opsx(self, change_id):
        return run(["bash", OPSX_BRANCH, change_id], cwd=self.repo, env=ENV, merge=True)

    def current(self):
        return git("-C", self.repo, "branch", "--show-current").stdout.decode().rstrip("\n")

    def test_001(self):
        """creates and switches to a new planning branch"""
        out = self.opsx("new-feature")
        self.assertEqual(0, out.rc, out.out)
        self.assertEqual("feature/new-feature", self.current())

    def test_002(self):
        """switches to an existing planning branch"""
        git("-C", self.repo, "switch", "-q", "main")
        git("-C", self.repo, "branch", "feature/existing-feature")
        out = self.opsx("existing-feature")
        self.assertEqual(0, out.rc, out.out)
        self.assertEqual("feature/existing-feature", self.current())

    def test_003(self):
        """rejects a branch held by another worktree"""
        git("-C", self.repo, "switch", "-q", "main")
        git("-C", self.repo, "branch", "feature/occupied-feature")
        occupied = os.path.join(self.tmp, "occupied")
        git("-C", self.repo, "worktree", "add", "-q", occupied, "feature/occupied-feature")
        occupied = os.path.realpath(occupied)
        out = self.opsx("occupied-feature")
        self.assertNotEqual(0, out.rc, "rejects a branch held by another worktree")
        self.assertIn(occupied, out.out, "reports the worktree holding the branch")

    def test_004(self):
        """rejects a non-kebab-case change ID"""
        out = self.opsx("Invalid Name")
        self.assertNotEqual(0, out.rc)
        self.assertIn("kebab-case", out.out, "explains invalid change ID format")

    # The four hook cases share one repository, stub and log.
    @classmethod
    def compat(cls):
        if not hasattr(cls, "compat_repo"):
            repo = os.path.join(cls.tmp, "compat-repo")
            new_repo(repo, env=ENV)
            cls.compat_repo = os.path.realpath(repo)
            cls.stub = hook_stub(cls.tmp)
            cls.log = os.path.join(cls.tmp, "hook.log")
        open(cls.log, "w").close()  # : > "$hook_log"
        return cls.compat_repo

    def hook(self, payload, **extra):
        return run(["bash", HOOK], cwd=self.compat_repo, stdin=payload, merge=True,
                   env=env(HOOK_LOG=self.log, OPSX_BRANCH_BIN=self.stub, **extra))

    def log_lines(self):
        with open(self.log) as f:
            return f.read().split("\n")

    def test_005(self):
        """hook delegates Claude/Codex payloads to opsx-branch"""
        repo = self.compat()
        out = self.hook('{"hook_event_name":"PostToolUse","cwd":"%s","tool_input":{"command":"openspec new change codex-feature"},'
                        '"tool_response":{"exit_code":0}}' % repo)
        self.assertEqual(0, out.rc, out.out)
        self.assertIn(repo + "|codex-feature", self.log_lines())

    def test_006(self):
        """hook normalizes Copilot camelCase payloads"""
        repo = self.compat()
        out = self.hook('{"cwd":"%s","toolName":"bash","toolArgs":"{\\"command\\":\\"openspec new change copilot-feature\\"}",'
                        '"toolResult":{"resultType":"success"}}' % repo)
        self.assertEqual(0, out.rc, out.out)
        self.assertIn(repo + "|copilot-feature", self.log_lines())

    def test_007(self):
        """hook ignores explicit Codex command failure"""
        repo = self.compat()
        out = self.hook('{"hook_event_name":"PostToolUse","cwd":"%s","tool_input":{"command":"openspec new change failed-feature"},'
                        '"tool_response":{"exit_code":1}}' % repo, CLAUDE_PROJECT_DIR=repo)
        self.assertEqual(0, out.rc, out.out)
        self.assertEqual(0, os.path.getsize(self.log))
        self.assertNotEqual(0, git("-C", repo, "show-ref", "--verify", "--quiet", "refs/heads/feature/failed-feature").returncode)

    def test_008(self):
        """delegated branch failure remains fail-soft"""
        repo = self.compat()
        out = self.hook('{"hook_event_name":"PostToolUse","cwd":"%s","tool_input":{"command":"openspec new change occupied-feature"},'
                        '"tool_response":{"exit_code":0}}' % repo, HOOK_EXIT="1")
        self.assertEqual(0, out.rc, out.out)
        self.assertIn(repo + "|occupied-feature", self.log_lines())
        self.assertIn("warning", out.out)
