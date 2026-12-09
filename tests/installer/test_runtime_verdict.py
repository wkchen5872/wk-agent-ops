"""The project installer warns when the installed handoff runtime's writer still takes --verdict
(agent-handoff-records: The project installer flags a runtime that still takes a verdict)."""
import os
import unittest

from installcases import Sandbox, install

WARNING = "predates the single-status record"
OLD_WRITE = 'OPTIONS = ("change", "role", "status", "head", "verdict", "report", "note")\n'
NEW_WRITE = 'OPTIONS = ("change", "role", "status", "head", "report", "note")\n'


class RuntimeVerdictTests(unittest.TestCase):
    def setUp(self):
        self.box = Sandbox()
        self.addCleanup(self.box.close)

    def run_with_runtime(self, write_py):
        home = self.box.mkdtemp("home.")
        if write_py is not None:
            runtime = os.path.join(home, ".config/wk-workflow/handoff")
            os.makedirs(os.path.join(runtime, "handoff_runtime/commands"))
            for name in ("handoff-route", "handoff-write"):
                open(os.path.join(runtime, name), "w").close()
            with open(os.path.join(runtime, "handoff_runtime/commands/write.py"), "w") as f:
                f.write(write_py)
        return install(self.box.new_target(), env=dict(os.environ, HOME=home))

    def test_old_runtime_warns(self):
        """a writer that still takes --verdict: warning naming the runtime installer, exit 0"""
        rc, out = self.run_with_runtime(OLD_WRITE)
        self.assertEqual(rc, 0, out)
        self.assertIn(WARNING, out)
        self.assertIn("scripts/handoff/install.sh", out)

    def test_new_runtime_quiet(self):
        """a writer without --verdict: no warning"""
        rc, out = self.run_with_runtime(NEW_WRITE)
        self.assertEqual(rc, 0, out)
        self.assertNotIn(WARNING, out)

    def test_no_runtime_quiet(self):
        """no runtime installed: no warning"""
        rc, out = self.run_with_runtime(None)
        self.assertEqual(rc, 0, out)
        self.assertNotIn(WARNING, out)


if __name__ == "__main__":
    unittest.main()
