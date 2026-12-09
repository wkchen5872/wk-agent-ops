"""Workflows come only from the project's .agent-handoff/workflows.yaml (move-handoff-task-text-to-config D5)."""
import re
import subprocess
import unittest
from pathlib import Path

from handoffcases import Sandbox, read
from handoff_runtime import kvfile


class WorkflowFile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.addClassCleanup(cls.box.close)

    def project(self, name, workflows=True):
        path = self.box.tmp / name
        self.box.new_project(path)
        if not workflows:
            (path / ".agent-handoff/workflows.yaml").unlink()
        self.box.use_project(path)
        self.box.fresh_state(name)
        return path

    def test_no_workflows_file(self):
        """handoff-start refuses, naming the file and the example, and creates no loop and no session"""
        path = self.project("wf-missing", workflows=False)
        out = self.box.start_in(path, "add-export", stderr=subprocess.STDOUT)
        self.assertNotEqual(out.returncode, 0, out.stdout)
        for part in (".agent-handoff/workflows.yaml", "workflows.example.yaml"):
            self.assertIn(part, out.stdout)
        self.assertFalse(Path(f"{path}-add-export").exists(), out.stdout)
        self.assertFalse((path / ".agent-handoff/add-export").exists(), out.stdout)
        self.assertEqual(self.box.created(), "0", out.stdout)

    def test_doctor_without_file(self):
        """handoff-doctor prints a fail line naming the missing path and the example file"""
        path = self.project("wf-doctor", workflows=False)
        out = self.box.doctor_in(path, stderr=subprocess.STDOUT)
        self.assertNotEqual(out.returncode, 0, out.stdout)
        fails = [line for line in out.stdout.splitlines() if line.startswith("fail ")]
        self.assertTrue(any(".agent-handoff/workflows.yaml" in l and "workflows.example.yaml" in l for l in fails),
                        out.stdout)

    def test_linked_worktree_reads_main(self):
        """from a linked worktree the main worktree's workflows.yaml is read"""
        path = self.project("wf-linked")
        linked = self.box.tmp / "wf-linked-other"
        self.box.git(path, "worktree", "add", "-q", "-b", "other", str(linked))
        text = read(path / ".agent-handoff/workflows.yaml").replace("default: coding-review-flow",
                                                                    "default: coding-auto-flow")
        (path / ".agent-handoff/workflows.yaml").write_text(text, encoding="utf-8")
        out = self.box.start_in(linked, "add-export", stderr=subprocess.STDOUT)
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertIn("coding-auto-flow", out.stdout)

    def test_role_alone_without_file(self):
        """handoff-start --role opens the role without a workflows file"""
        path = self.project("wf-role", workflows=False)
        out = self.box.start_in(path, "--role", "engineer", "--prompt", "look at this", stderr=subprocess.STDOUT)
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertEqual(self.box.created(), "1", out.stdout)

    def same_verdict(self, path):
        """handoff-start refuses and opens nothing; handoff-doctor fails with the same message"""
        out = self.box.start_in(path, "add-export", stderr=subprocess.STDOUT)
        self.assertNotEqual(out.returncode, 0, out.stdout)
        self.assertEqual(self.box.created(), "0", out.stdout)
        doctor = self.box.doctor_in(path, stderr=subprocess.STDOUT)
        self.assertNotEqual(doctor.returncode, 0, doctor.stdout)
        fails = [l.split(" ", 2)[2] for l in doctor.stdout.splitlines() if l.startswith("fail ")]
        self.assertTrue(fails and fails[0] in out.stdout, (doctor.stdout, out.stdout))
        return out.stdout

    def test_stage_without_prompt(self):
        path = self.project("wf-noprompt")
        wf = path / ".agent-handoff/workflows.yaml"
        text = read(wf)
        review = text.index("  review:", text.index("coding-review-flow:"))
        end = text.index("\n  finish:", review)
        wf.write_text(text[:review] + re.sub(r"\n    prompt: [^\n]*", "", text[review:end]) + text[end:], encoding="utf-8")
        msg = self.same_verdict(path)
        for part in ("coding-review-flow", "review", "prompt"):
            self.assertIn(part, msg)

    def test_starter_workflow_refused(self):
        path = self.project("wf-starter")
        wf = path / ".agent-handoff/workflows.yaml"
        wf.write_text(read(wf).replace("    role: design_review\n", "    role: design_review\n    worktree: new\n"),
                      encoding="utf-8")
        msg = self.same_verdict(path)
        self.assertIn("worktree", msg)

    def test_next_cycle_behind_failure(self):
        """a next cycle among stages reached only by failure is refused alike by handoff-start and handoff-doctor,
        naming the workflow and the stage; with that stage's next set to end both accept the file"""
        path = self.project("wf-cycle")
        wf = path / ".agent-handoff/workflows.yaml"
        flow = ("\ncycle:\n  start: a\n  a:\n    role: engineer\n    prompt: \"a\"\n    next: b\n"
                "  b:\n    role: reviewer\n    prompt: \"b\"\n    next: end\n    failure: c\n"
                "  c:\n    role: engineer\n    prompt: \"c\"\n    max_round: 1\n    next: d\n"
                "  d:\n    role: engineer\n    prompt: \"d\"\n    next: d\n")
        base = read(wf)
        wf.write_text(base + flow, encoding="utf-8")
        msg = self.same_verdict(path)
        for part in ("'cycle'", "'d'"):
            self.assertIn(part, msg)
        head, _, tail = flow.rpartition("    next: d\n")
        wf.write_text(base + head + "    next: end\n" + tail, encoding="utf-8")
        doctor = self.box.doctor_in(path, stderr=subprocess.STDOUT)
        self.assertEqual(doctor.returncode, 0, doctor.stdout)

    def test_project_design_workflow(self):
        """a project design workflow opens its reviewer from its own role with its review prompt"""
        path = self.box.tmp / "wf-architect"
        self.box.design_project(path)
        roles = path / ".agent-handoff/roles.yaml"
        roles.write_text(read(roles) + "\narchitect:\n  host: herdr-app\n  harness: codex\n"
                         "  model: gpt-6.2-astra\n  effort: high\n  name: \"codex - architect - {change}\"\n",
                         encoding="utf-8")
        wf = path / ".agent-handoff/workflows.yaml"
        wf.write_text(read(wf) + """
my-design:
  start: implement
  implement:
    role: starter
    next: review
    max_round: 5
    prompt: "Fix {change}"
  review:
    role: architect
    failure: implement
    next: end
    prompt: "Review the design of {change}"
""", encoding="utf-8")
        self.box.fresh_state("wf-architect")
        self.box.author_term("tA", "claude", path)
        out = self.box.run_entry("start", path, ("add-export", "--workflow", "my-design"),
                                 {"HANDOFF_NOTIFY": "/dev/null", "HANDOFF_CREATE_WAIT": "2", "HC_TERMINAL_ID": "tA",
                                  "CHIRP_SESSION_ID": ""}, stderr=subprocess.STDOUT)
        self.assertEqual(out.returncode, 0, out.stdout)
        task = self.box.happ_opt(self.box.happ_do("space.new"), "task")
        self.assertTrue(task.startswith("Review the design of add-export"), task)

    def test_override_keeps_prompt(self):
        """a review override with another tool changes the session name, never the prompt"""
        path = self.project("wf-override")
        wf = path / ".agent-handoff/workflows.yaml"
        text = read(wf)
        wf.write_text(re.sub(r'(?m)^(  review:\n    role: reviewer\n(?:    [^\n]*\n)*?)    prompt: "[^"]*"',
                             r'\g<1>    prompt: "$change-impl-review {change}"', text, count=1), encoding="utf-8")
        out = self.box.start_in(path, "add-export", "--set", "review=claude:opus:high", stderr=subprocess.STDOUT)
        self.assertEqual(out.returncode, 0, out.stdout)
        loop = kvfile.load(str(Path(f"{path}-add-export") / ".agent-handoff/add-export/loop.yaml"))
        self.assertEqual(loop.value("template_review.name"), "claude - review - {change}")
        self.assertTrue(loop.value("template_review.prompt").startswith("$change-impl-review {change}"),
                        loop.value("template_review.prompt"))


if __name__ == "__main__":
    unittest.main()
