"""handoff-doctor --config (handoff-config-examples-and-notices D2, D3): roles.yaml and workflows.yaml checked from their
content alone, one fail config line per file, warn config for a setting no longer used."""
import re
import subprocess
import unittest
from pathlib import Path

from handoffcases import Sandbox, read

ROLES = Path(".agent-handoff/roles.yaml")
WORKFLOWS = Path(".agent-handoff/workflows.yaml")
PLAIN = {"CHIRP_SESSION_ID": None, "HC_TERMINAL_ID": None, "HERDR_ENV": None, "HERDR_PANE_ID": None}
PI = "  harness: pi\n  provider: openai-codex\n  billing: subscription\n  model: gpt-6.2-sol\n  effort: high\n"


class DoctorConfigCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.addClassCleanup(cls.box.close)

    def project(self, name):
        """A project whose two files are the examples, with no host anywhere."""
        path = self.box.tmp / name
        self.box.new_project(path, host=None)
        return path

    @staticmethod
    def edit(path, file, old, new, count=1):
        text = read(path / file)
        assert old in text, old
        (path / file).write_text(text.replace(old, new, count), encoding="utf-8")

    def config(self, path, *args):
        """(exit code, the config lines) of handoff-doctor --config in a plain terminal."""
        r = self.box.doctor_in(path, "--config", *args, env=PLAIN, stderr=subprocess.STDOUT)
        return r.returncode, [l for l in r.stdout.split("\n") if re.match(r"^(ok|warn|fail) config\b", l)], r.stdout

    def test_examples_ok(self):
        """unedited examples: ok config, exit 0"""
        code, lines, out = self.config(self.project("cfg-ok"))
        self.assertEqual((code, lines), (0, ["ok config"]), out)

    def test_first_stage_without_prompt(self):
        """two stages without a prompt: one fail line naming the workflow and the first stage"""
        path = self.project("cfg-prompts")
        text = read(path / WORKFLOWS)
        self.assertLess(text.index("\ncoding-review-flow:\n"), text.index("    prompt: "))
        (path / WORKFLOWS).write_text(re.sub(r"(?m)^    prompt: .*\n", "", text, count=2), encoding="utf-8")
        code, lines, out = self.config(path)
        self.assertEqual(code, 1, out)
        self.assertEqual(len(lines), 1, out)
        self.assertRegex(lines[0], r"^fail config .*coding-review-flow.*implement.*prompt")
        self.assertNotIn("stage 'review'", lines[0])

    def test_both_files(self):
        """max_rounds in roles.yaml and a stage without a prompt: two fail lines, one per file"""
        path = self.project("cfg-both")
        (path / ROLES).write_text("max_rounds: 3\n" + read(path / ROLES), encoding="utf-8")
        text = read(path / WORKFLOWS)
        (path / WORKFLOWS).write_text(re.sub(r"(?m)^    prompt: .*\n", "", text, count=1), encoding="utf-8")
        code, lines, out = self.config(path)
        self.assertEqual(code, 1, out)
        self.assertEqual(len(lines), 2, out)
        self.assertTrue(all(l.startswith("fail config ") for l in lines), out)
        self.assertTrue(any("workflows.yaml" in l and "prompt" in l for l in lines), out)
        self.assertTrue(any("roles.yaml" in l and "max_rounds" in l for l in lines), out)

    def test_named_role_without_model(self):
        """a role a workflow names lacks model: fail naming the role and model"""
        path = self.project("cfg-model")
        self.edit(path, ROLES, "engineer:\n  harness: claude\n  model: opus\n", "engineer:\n  harness: claude\n")
        code, lines, out = self.config(path)
        self.assertEqual(code, 1, out)
        self.assertEqual(len(lines), 1, out)
        self.assertRegex(lines[0], r"^fail config .*engineer.*model")

    def test_unnamed_role_without_model(self):
        """a role no workflow names may lack model"""
        path = self.project("cfg-spare")
        (path / ROLES).write_text(read(path / ROLES) + "spare:\n  harness: claude\n  effort: low\n  name: spare\n",
                                  encoding="utf-8")
        code, lines, out = self.config(path)
        self.assertEqual((code, lines), (0, ["ok config"]), out)

    def test_unnamed_role_with_prompt(self):
        """a role no workflow names may not set prompt"""
        path = self.project("cfg-spare-prompt")
        (path / ROLES).write_text(read(path / ROLES) + "spare:\n  harness: claude\n  prompt: go\n", encoding="utf-8")
        code, lines, out = self.config(path)
        self.assertEqual(code, 1, out)
        self.assertEqual(len(lines), 1, out)
        self.assertRegex(lines[0], r"^fail config .*spare\.prompt")

    def pi_project(self, name):
        path = self.project(name)
        for role in ("engineer", "reviewer"):
            text = read(path / ROLES)
            text = re.sub(r"(?m)^%s:\n(  (?:harness|model|effort): .*\n)+" % role, "%s:\n%s" % (role, PI), text, count=1)
            (path / ROLES).write_text(text, encoding="utf-8")
        return path

    def test_two_pi_stages(self):
        """two Pi stages in one worktree: fail naming the workflow; worktree: new on the later stage clears it"""
        path = self.pi_project("cfg-pi")
        code, lines, out = self.config(path)
        self.assertEqual(code, 1, out)
        self.assertEqual(len(lines), 1, out)
        self.assertRegex(lines[0], r"^fail config .*coding-review-flow.*Pi")
        self.edit(path, WORKFLOWS, "  review:\n    role: reviewer\n", "  review:\n    role: reviewer\n    worktree: new\n",
                  count=-1)
        code, lines, out = self.config(path)
        self.assertEqual((code, lines), (0, ["ok config"]), out)

    def test_design_review_worktree(self):
        """design_review.worktree: shared (the example) passes, new fails naming design_review"""
        path = self.project("cfg-design")
        self.assertIn("design_review:\n  worktree: shared\n", read(path / ROLES))
        self.edit(path, ROLES, "design_review:\n  worktree: shared\n", "design_review:\n  worktree: new\n")
        code, lines, out = self.config(path)
        self.assertEqual(code, 1, out)
        self.assertEqual(len(lines), 1, out)
        self.assertRegex(lines[0], r"^fail config .*design_review")

    def test_top_level_host_warns(self):
        """a top-level host: warn config naming it, exit 0, no ok line; the plain doctor warns too"""
        path = self.project("cfg-host")
        (path / ROLES).write_text("host: xirp\n" + read(path / ROLES), encoding="utf-8")
        code, lines, out = self.config(path)
        self.assertEqual(code, 0, out)
        self.assertEqual(len(lines), 1, out)
        self.assertRegex(lines[0], r"^warn config .*top-level host")
        r = self.box.doctor_in(path, env={"CHIRP_SESSION_ID": "chirp-s"}, stderr=subprocess.STDOUT)
        self.assertRegex(r.stdout, r"(?m)^warn config .*top-level host")
        self.assertNotRegex(r.stdout, r"(?m)^fail .*top-level host")

    def test_with_other_selection(self):
        """--config with a change id or --host: non-zero, the message names --config, no config line"""
        path = self.project("cfg-usage")
        for args in (("add-export", "--config"), ("--config", "--host", "xirp")):
            with self.subTest(args):
                r = self.box.doctor_in(path, *args, env=PLAIN, stderr=subprocess.STDOUT)
                self.assertNotEqual(r.returncode, 0, r.stdout)
                self.assertNotRegex(r.stdout, r"(?m)^(ok|warn|fail) config\b")
                self.assertIn("--config", r.stdout)
                if "--host" in args:
                    self.assertNotIn("change id", r.stdout)


if __name__ == "__main__":
    unittest.main()
