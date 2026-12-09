"""The project installer creates .agent-handoff/workflows.yaml from the example when it is missing, and warns about a
workflows file with stages that set no prompt and about a runtime that still defines built-in workflows
(move-handoff-task-text-to-config D10)."""
import os
import unittest

from installcases import ROOT, Sandbox, install

EXAMPLE = os.path.join(ROOT, "template/common/skills/agent-handoff/workflows.example.yaml")
OLD_FLOW = """default: f

f:
  start: implement
  implement:
    role: engineer
    next: review
    max_round: 3
  review:
    role: reviewer
    failure: implement
    next: end
"""


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


class WorkflowsSeed(unittest.TestCase):
    def setUp(self):
        self.box = Sandbox()
        self.addCleanup(self.box.close)
        self.home = self.box.mkdtemp("home.")

    def env(self, **extra):
        env = dict(os.environ, HOME=self.home)
        env.pop("WK_AGENT_OPS_SKIP_HANDOFF_ROLE_SEED", None)
        env.update(extra)
        return env

    def target_with(self, text):
        target = self.box.new_target()
        os.makedirs(os.path.join(target, ".agent-handoff"))
        with open(os.path.join(target, ".agent-handoff/workflows.yaml"), "w", encoding="utf-8") as f:
            f.write(text)
        return target

    def test_new_repository(self):
        """the file is created with the example's content, and reported"""
        target = self.box.new_target()
        rc, out = install(target, env=self.env())
        self.assertEqual(rc, 0, out)
        self.assertEqual(read(os.path.join(target, ".agent-handoff/workflows.yaml")), read(EXAMPLE))
        self.assertIn(".agent-handoff/workflows.yaml", out)

    def test_existing_file_kept(self):
        target = self.target_with("default: mine\n# edited\n")
        rc, out = install(target, env=self.env())
        self.assertEqual(rc, 0, out)
        self.assertEqual(read(os.path.join(target, ".agent-handoff/workflows.yaml")), "default: mine\n# edited\n")

    def test_skip_seed(self):
        target = self.box.new_target()
        rc, out = install(target, env=self.env(WK_AGENT_OPS_SKIP_HANDOFF_ROLE_SEED="1"))
        self.assertEqual(rc, 0, out)
        self.assertFalse(os.path.exists(os.path.join(target, ".agent-handoff/workflows.yaml")))

    def test_stage_without_prompt_warns(self):
        """more role lines than prompt lines: a warning naming the file and handoff-doctor; the file is unchanged"""
        target = self.target_with(OLD_FLOW)
        rc, out = install(target, env=self.env())
        self.assertEqual(rc, 0, out)
        self.assertEqual(read(os.path.join(target, ".agent-handoff/workflows.yaml")), OLD_FLOW)
        warning = [line for line in out.splitlines() if "workflows.yaml" in line and "⚠️" in line]
        self.assertTrue(warning, out)
        self.assertIn("handoff-doctor", out)

    def test_complete_file_quiet(self):
        """the example's copy, or a file whose stages all set prompt, gives no such warning"""
        target = self.box.new_target()
        rc, out = install(target, env=self.env())
        self.assertEqual(rc, 0, out)
        self.assertFalse([line for line in out.splitlines() if "workflows.yaml" in line and "⚠️" in line], out)


class RuntimeBuiltin(unittest.TestCase):
    """A runtime whose workflows.py still has BUILTIN predates task text in the workflows file."""

    def setUp(self):
        self.box = Sandbox()
        self.addCleanup(self.box.close)

    def run_with(self, workflows_py):
        home = self.box.mkdtemp("home.")
        runtime = os.path.join(home, ".config/wk-workflow/handoff")
        os.makedirs(os.path.join(runtime, "handoff_runtime/commands"))
        for name in ("handoff-route", "handoff-write"):
            open(os.path.join(runtime, name), "w").close()
        with open(os.path.join(runtime, "handoff_runtime/commands/write.py"), "w") as f:
            f.write('OPTIONS = ("change", "role", "status", "head", "report", "note")\n')
        with open(os.path.join(runtime, "handoff_runtime/workflows.py"), "w") as f:
            f.write(workflows_py)
        target = self.box.new_target()
        rc, out = install(target, env=dict(os.environ, HOME=home))
        return rc, out, runtime

    def test_old_runtime_warns(self):
        rc, out, runtime = self.run_with('BUILTIN = """default: coding-review-flow\n"""\n')
        self.assertEqual(rc, 0, out)
        warning = [line for line in out.splitlines() if "workflows.py" in line or "built-in workflows" in line]
        self.assertTrue(warning, out)
        self.assertIn("scripts/handoff/install.sh", out)

    def test_new_runtime_quiet(self):
        rc, out, _ = self.run_with('EXAMPLE = ".agents/skills/agent-handoff/workflows.example.yaml"\n')
        self.assertEqual(rc, 0, out)
        self.assertNotIn("built-in workflows", out)


if __name__ == "__main__":
    unittest.main()
