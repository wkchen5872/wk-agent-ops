"""handoff-doctor --config (handoff-config-examples-and-notices D2, D3): roles.yaml and workflows.yaml checked from their
content alone, one fail config line per file, warn config for a setting no longer used."""
import os
import re
import subprocess
import unittest
from pathlib import Path

from handoffcases import Sandbox, design_with_verify, read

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

    def test_stage_name_over_role_name(self):
        """r01/F-02: a role without name passes when every stage naming it sets name; with neither it fails"""
        path = self.project("cfg-stage-name")
        self.edit(path, ROLES, '  name: "claude - impl - {change}"\n', "")
        self.edit(path, WORKFLOWS, "    role: engineer\n", "    role: engineer\n    name: compile\n", count=-1)
        code, lines, out = self.config(path)
        self.assertEqual((code, lines), (0, ["ok config"]), out)
        self.edit(path, WORKFLOWS, "    name: compile\n", "", count=1)
        code, lines, out = self.config(path)
        self.assertEqual(code, 1, out)
        self.assertRegex(lines[0], r"^fail config .*engineer.*name")

    def test_pi_stages_in_any_order(self):
        """r01/F-02: the Pi check follows start, not the order the stages are written in"""
        path = self.pi_project("cfg-pi-order")
        flow = ("default: f\n\nf:\n  start: implement\n  review:\n    role: reviewer\n    failure: implement\n"
                "    next: end\n%s    prompt: \"review\"\n  implement:\n    role: engineer\n    next: review\n"
                "    max_round: 3\n    prompt: \"implement\"\n")
        (path / WORKFLOWS).write_text(flow % "    worktree: new\n", encoding="utf-8")
        code, lines, out = self.config(path)
        self.assertEqual((code, lines), (0, ["ok config"]), out)
        (path / WORKFLOWS).write_text(flow % "", encoding="utf-8")
        code, lines, out = self.config(path)
        self.assertEqual(code, 1, out)
        self.assertRegex(lines[0], r"^fail config .*'f'.*Pi")

    def test_design_two_pi(self):
        """r02/F-01: two Pi stages of a design workflow share the author's checkout: fail naming the workflow;
        one Pi stage passes"""
        path = self.project("cfg-design-pi")
        design_with_verify(path, pi_verifier=False)
        code, lines, out = self.config(path)
        self.assertEqual((code, lines), (0, ["ok config"]), out)
        path = self.project("cfg-design-two-pi")
        design_with_verify(path)
        code, lines, out = self.config(path)
        self.assertEqual(code, 1, out)
        self.assertEqual(len(lines), 1, out)
        self.assertRegex(lines[0], r"^fail config .*design-review-flow.*Pi roles review and verify.*harness")

    def test_roles_read_error(self):
        """r01/F-04: a read error after roles.yaml opens fails with the reason, not an undefined role"""
        import builtins
        import contextlib
        import errno
        import io
        from unittest import mock
        from handoff_runtime.commands import doctor
        path = self.project("cfg-read-error")
        roles = str(path / ROLES)
        real_open = builtins.open

        class Broken(io.StringIO):
            def read(self, *args):
                raise OSError(errno.EIO, "Input/output error")

        def fake_open(file, *args, **kwargs):
            return Broken() if str(file) == roles else real_open(file, *args, **kwargs)

        out = io.StringIO()
        with mock.patch("builtins.open", fake_open), contextlib.redirect_stdout(out):
            code = doctor._check_config(str(path))
        self.assertEqual(code, 1, out.getvalue())
        self.assertRegex(out.getvalue(), r"(?m)^fail config .*roles\.yaml: cannot read: Input/output error$")
        self.assertNotIn("not defined", out.getvalue())

    def test_design_review_trigger(self):
        """r01/F-03: design_review.trigger fails like any role's trigger; its worktree: shared still passes"""
        path = self.project("cfg-design-trigger")
        self.edit(path, ROLES, "design_review:\n  worktree: shared\n", "design_review:\n  worktree: shared\n  trigger: ask\n")
        code, lines, out = self.config(path)
        self.assertEqual(code, 1, out)
        self.assertEqual(len(lines), 1, out)
        self.assertRegex(lines[0], r"^fail config .*design_review\.trigger")

    @unittest.skipIf(os.geteuid() == 0, "root reads any file")
    def test_unreadable_roles(self):
        """r01/F-04: an unreadable roles.yaml fails naming the file and the reason, not an undefined role"""
        path = self.project("cfg-unreadable")
        (path / ROLES).chmod(0)
        self.addCleanup((path / ROLES).chmod, 0o644)
        code, lines, out = self.config(path)
        self.assertEqual(code, 1, out)
        self.assertEqual(len(lines), 1, out)
        self.assertRegex(lines[0], r"^fail config .*roles\.yaml: cannot read")
        self.assertNotIn("not defined", lines[0])

    def test_empty_roles(self):
        """r01/F-04: a readable empty roles.yaml reports the role a workflow names"""
        path = self.project("cfg-empty")
        (path / ROLES).write_text("", encoding="utf-8")
        code, lines, out = self.config(path)
        self.assertEqual(code, 1, out)
        self.assertRegex(lines[0], r"^fail config .*not defined")

    def test_fail_lines_start_with_their_file(self):
        """r01/F-06: each fail line starts with the path of the file to change, so the installer can tell them apart"""
        path = self.project("cfg-owner")
        self.edit(path, ROLES, "engineer:\n", "builder:\n")
        code, lines, out = self.config(path)
        self.assertEqual(code, 1, out)
        self.assertEqual(len(lines), 1, out)
        self.assertTrue(lines[0].startswith("fail config %s/.agent-handoff/roles.yaml: " % os.path.realpath(path)), out)
        (path / WORKFLOWS).unlink()
        code, lines, out = self.config(path)
        self.assertTrue(lines[0].startswith("fail config %s/.agent-handoff/workflows.yaml: " % os.path.realpath(path)),
                        out)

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
