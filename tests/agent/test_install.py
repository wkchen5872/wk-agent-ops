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

    def install(self):
        r = subprocess.run(["bash", str(INSTALL)], env=self.box.env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stdout)
        return tree(self.box.home)

    def test_twice_is_the_same(self):
        first = self.install()
        (self.box.home / ".config/wk-workflow/agent/agent_runtime/stale.py").write_text("x = 1\n")
        self.assertEqual(self.install(), first)
        self.assertIn(".local/bin/agent-start", [p for p, _ in first])

    def test_installed_entry_starts_the_agent(self):
        self.install()
        plain = self.box.tmp / "plain"
        plain.mkdir()
        code, out = self.box.run(["--agent", "claude"], plain, tty=True, entry=self.box.home / ".local/bin/agent-start")
        self.assertEqual(code, 0, out)
        (call,) = self.box.calls("claude")
        self.assertEqual(call["cwd"], str(plain))


if __name__ == "__main__":
    unittest.main()
