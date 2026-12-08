"""scripts/agent/install.sh in a temporary HOME."""
import os
import subprocess
import unittest

from agentcases import ROOT, Sandbox

INSTALL = ROOT / "scripts" / "agent" / "install.sh"


def tree(d):
    return sorted((os.path.relpath(os.path.join(r, f), d), open(os.path.join(r, f), "rb").read())
                  for r, _, fs in os.walk(d) for f in fs)


class InstallTest(unittest.TestCase):
    def setUp(self):
        self.box = Sandbox()
        self.addCleanup(self.box.close)

    def install(self, script=INSTALL, env=None, ok=True):
        r = subprocess.run(["bash", str(script)], env={**self.box.env, **(env or {})}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           encoding="utf-8")
        self.assertEqual(r.returncode == 0, ok, r.stdout)
        return tree(self.box.home)

    def test_twice_is_the_same(self):
        first = self.install()
        (self.box.home / ".config/wk-workflow/agent/agent_runtime/stale.py").write_text("x = 1\n")
        self.assertEqual(self.install(), first)
        self.assertIn(".local/bin/agent-start", [p for p, _ in first])

    def test_installs_herdr_attach_repo(self):
        self.install()
        entry = self.box.home / ".local/bin/herdr-attach-repo"
        self.assertTrue(os.access(entry, os.X_OK), entry)
        r = subprocess.run([str(entry), "--help"], cwd=str(self.box.tmp), env=self.box.env, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, encoding="utf-8")
        self.assertIn("Usage: herdr-attach-repo", r.stdout)

    def test_installed_entry_starts_the_agent(self):
        self.install()
        plain = self.box.tmp / "plain"
        plain.mkdir()
        code, out = self.box.run(["--agent", "claude"], plain, tty=True, entry=self.box.home / ".local/bin/agent-start")
        self.assertEqual(code, 0, out)
        (call,) = self.box.calls("claude")
        self.assertEqual(call["cwd"], str(plain))


    def test_failed_copy_keeps_the_installed_package(self):
        """a module that cannot be copied fails the upgrade and leaves both installed entries working"""
        self.install(ROOT / "scripts" / "handoff" / "install.sh")
        before = tree(self.box.home / ".config/wk-workflow/agent")
        bindir = self.box.tmp / "failing-install"
        bindir.mkdir()
        fake = bindir / "install"
        fake.write_text('#!/bin/sh\ncase "$*" in *agent_runtime/start.py*) exit 73;; esac\nexec /usr/bin/install "$@"\n')
        fake.chmod(0o755)
        self.install(env={"PATH": "%s:%s" % (bindir, self.box.env["PATH"])}, ok=False)
        self.assertEqual(tree(self.box.home / ".config/wk-workflow/agent"), before)
        self.assertEqual(self.entries_help(), [0, 0])
        self.install()
        self.assertEqual(self.entries_help(), [0, 0])
        self.assertEqual(tree(self.box.home / ".config/wk-workflow/agent"), before)

    def test_failed_swap_keeps_the_installed_package(self):
        """moving the staged package into place fails: the installed one stays, also when a retry fails the same way"""
        self.install(ROOT / "scripts" / "handoff" / "install.sh")
        before = tree(self.box.home / ".config/wk-workflow/agent")
        bindir = self.box.tmp / "failing-mv"
        bindir.mkdir()
        fake = bindir / "mv"
        fake.write_text('#!/bin/sh\ncase "$1" in *.agent_runtime.*) echo "staging promotion rejected" >&2; exit 74;; esac\n'
                        'exec /bin/mv "$@"\n')
        fake.chmod(0o755)
        for _ in range(2):
            self.install(env={"PATH": "%s:%s" % (bindir, self.box.env["PATH"])}, ok=False)
            self.assertEqual(self.entries_help(), [0, 0])
            self.assertEqual(tree(self.box.home / ".config/wk-workflow/agent"), before)
        self.install()
        self.assertEqual(self.entries_help(), [0, 0])
        self.assertEqual(tree(self.box.home / ".config/wk-workflow/agent"), before)

    def entries_help(self):
        out = []
        for entry in (".local/bin/agent-start", ".local/bin/handoff-doctor"):
            r = subprocess.run(["python3", str(self.box.home / entry), "--help"], cwd=str(self.box.tmp), env=self.box.env,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8")
            out.append(r.returncode)
        return out


if __name__ == "__main__":
    unittest.main()
