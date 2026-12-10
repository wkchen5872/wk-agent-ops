"""The project installer refreshes the handoff example files beside the project's own, and relays the installed runtime's
handoff-doctor --config (handoff-config-examples-and-notices D1, D4)."""
import os
import shutil
import subprocess
import unittest

from installcases import ROOT, Sandbox, install

SKILL = os.path.join(ROOT, "template/common/skills/agent-handoff")
EXAMPLES = ("roles.example.yaml", "workflows.example.yaml", "afk-orchestrator.example.md")
OWN = ("roles.yaml", "workflows.yaml", "afk-orchestrator.md")
FAIL = "fail config /x/.agent-handoff/roles.yaml: roles.yaml sets max_rounds, which moved"
WARN = "warn config roles.yaml sets a top-level host, which is no longer used; delete it."
# The runtime's entry point: handoff-doctor prints $FAKE_DOCTOR_OUT and exits $FAKE_DOCTOR_RC, and records its arguments
# and folder.
CLI = """import os


def main(args):
    with open(os.path.join(os.environ["HOME"], "doctor.args"), "w") as f:
        f.write("%s %s\\n" % (os.getcwd(), " ".join(args)))
    if os.environ.get("FAKE_DOCTOR_OUT"):
        print(os.environ["FAKE_DOCTOR_OUT"])
    return int(os.environ.get("FAKE_DOCTOR_RC", "0"))
"""


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


class HandoffConfig(unittest.TestCase):
    def setUp(self):
        self.box = Sandbox()
        self.addCleanup(self.box.close)

    def home(self, config=True):
        """A HOME with a current runtime; config: its doctor.py takes --config. Its cli.py is the fake CLI."""
        home = self.box.mkdtemp("home.")
        runtime = os.path.join(home, ".config/wk-workflow/handoff")
        os.makedirs(os.path.join(runtime, "handoff_runtime/commands"))
        for name in ("handoff-route", "handoff-write"):
            open(os.path.join(runtime, name), "w").close()
        open(os.path.join(runtime, "handoff_runtime/__init__.py"), "w").close()
        with open(os.path.join(runtime, "handoff_runtime/cli.py"), "w") as f:
            f.write(CLI)
        with open(os.path.join(runtime, "handoff_runtime/commands/write.py"), "w") as f:
            f.write('OPTIONS = ("change", "role", "status", "head", "report", "note")\n')
        with open(os.path.join(runtime, "handoff_runtime/commands/doctor.py"), "w") as f:
            f.write('HELP = "handoff-doctor --config"\n' if config else 'HELP = "handoff-doctor [branch]"\n')
        return home

    def run_install(self, target, home, **extra):
        env = dict(os.environ, HOME=home)
        env.pop("WK_AGENT_OPS_SKIP_HANDOFF_ROLE_SEED", None)
        env.update(extra)
        return install(target, env=env)

    def own_files(self, target):
        os.makedirs(os.path.join(target, ".agent-handoff"))
        for name in OWN:
            with open(os.path.join(target, ".agent-handoff", name), "w", encoding="utf-8") as f:
                f.write("# mine: %s\n" % name)

    # D1: the example files

    def test_examples_refreshed(self):
        """the three example files replace earlier copies; the project's own three files are unchanged"""
        target = self.box.new_target()
        self.own_files(target)
        with open(os.path.join(target, ".agent-handoff/roles.example.yaml"), "w") as f:
            f.write("old\n")
        rc, out = self.run_install(target, self.home())
        self.assertEqual(rc, 0, out)
        for name in EXAMPLES:
            self.assertEqual(read(os.path.join(target, ".agent-handoff", name)), read(os.path.join(SKILL, name)), name)
        for name in OWN:
            self.assertEqual(read(os.path.join(target, ".agent-handoff", name)), "# mine: %s\n" % name)

    def test_skip_seed_writes_nothing(self):
        """with WK_AGENT_OPS_SKIP_HANDOFF_ROLE_SEED=1 no .agent-handoff/ directory appears, the check does not run"""
        target = self.box.new_target()
        home = self.home()
        rc, out = self.run_install(target, home, WK_AGENT_OPS_SKIP_HANDOFF_ROLE_SEED="1", FAKE_DOCTOR_RC="1")
        self.assertEqual(rc, 0, out)
        self.assertFalse(os.path.exists(os.path.join(target, ".agent-handoff")))
        self.assertFalse(os.path.exists(os.path.join(home, "doctor.args")), out)

    def test_example_symlink_keeps_its_target(self):
        """r01/F-01: an example path that is a symlink to roles.yaml becomes the example; roles.yaml keeps its bytes"""
        target = self.box.new_target()
        self.own_files(target)
        handoff = os.path.join(target, ".agent-handoff")
        os.symlink("roles.yaml", os.path.join(handoff, "roles.example.yaml"))
        rc, out = self.run_install(target, self.home())
        self.assertEqual(rc, 0, out)
        self.assertEqual(read(os.path.join(handoff, "roles.yaml")), "# mine: roles.yaml\n")
        self.assertFalse(os.path.islink(os.path.join(handoff, "roles.example.yaml")))
        self.assertEqual(read(os.path.join(handoff, "roles.example.yaml")), read(os.path.join(SKILL, "roles.example.yaml")))

    def test_example_path_is_a_directory(self):
        """r01/F-01: an example path that cannot hold the file fails the installation, naming the path"""
        target = self.box.new_target()
        self.own_files(target)
        os.makedirs(os.path.join(target, ".agent-handoff/workflows.example.yaml"))
        rc, out = self.run_install(target, self.home())
        self.assertEqual(rc, 1, out)
        self.assertIn(".agent-handoff/workflows.example.yaml", out)
        self.assertFalse(os.path.exists(os.path.join(target, ".agent-handoff/workflows.example.yaml/workflows.example.yaml")))
        for name in OWN:
            self.assertEqual(read(os.path.join(target, ".agent-handoff", name)), "# mine: %s\n" % name)

    # D4: relaying handoff-doctor --config

    def listed(self, out):
        """The files the installer says to change: the lines naming an example."""
        return [l.strip() for l in out.splitlines() if "(example: " in l]

    def test_only_roles_listed_for_an_undefined_role(self):
        """r01/F-06: a roles.yaml problem whose message names workflows.yaml lists only roles.yaml"""
        target = self.box.new_target()
        line = ("fail config /x/.agent-handoff/roles.yaml: /x/.agent-handoff/workflows.yaml: workflow 'f' stage "
                "'implement': role 'engineer' is not defined in roles.yaml")
        rc, out = self.run_install(target, self.home(), FAKE_DOCTOR_OUT=line, FAKE_DOCTOR_RC="1")
        self.assertEqual(rc, 2, out)
        self.assertIn(line, out)
        listed = self.listed(out)
        self.assertEqual(len(listed), 1, out)
        self.assertIn(".agent-handoff/roles.example.yaml", listed[0])

    def test_files_listed_by_owner(self):
        """r01/F-06: only workflows.yaml, and both files, are listed as their lines start"""
        wf = "fail config /x/.agent-handoff/workflows.yaml: workflow 'f' stage 'implement': missing prompt"
        roles = "fail config /x/.agent-handoff/roles.yaml: roles.yaml sets max_rounds"
        for out_lines, want in (([wf], ["workflows"]), ([wf, roles], ["roles", "workflows"])):
            with self.subTest(want):
                target = self.box.new_target()
                rc, out = self.run_install(target, self.home(), FAKE_DOCTOR_OUT="\n".join(out_lines), FAKE_DOCTOR_RC="1")
                self.assertEqual(rc, 2, out)
                listed = self.listed(out)
                self.assertEqual([n for n in ("roles", "workflows") if any(".agent-handoff/%s.example.yaml" % n in l
                                                                          for l in listed)], want, out)
                self.assertEqual(len(listed), len(want), out)


    def test_fail_exits_2(self):
        """a fail config line: relayed with the file to change and its example, exit 2, everything installed"""
        target = self.box.new_target()
        home = self.home()
        rc, out = self.run_install(target, home, FAKE_DOCTOR_OUT=FAIL + "\n" + WARN, FAKE_DOCTOR_RC="1")
        self.assertEqual(rc, 2, out)
        self.assertIn(FAIL, out)
        self.assertIn(WARN, out)
        self.assertIn(".agent-handoff/roles.example.yaml", out)
        self.assertTrue(os.path.isfile(os.path.join(target, ".claude/skills/agent-handoff/SKILL.md")))
        self.assertTrue(os.path.isfile(os.path.join(target, ".agent-handoff/workflows.example.yaml")))
        self.assertEqual(read(os.path.join(home, "doctor.args")).split(), [os.path.realpath(target), "doctor", "--config"])

    def test_warn_only(self):
        """only warn lines: relayed, exit 0"""
        target = self.box.new_target()
        rc, out = self.run_install(target, self.home(), FAKE_DOCTOR_OUT=WARN)
        self.assertEqual(rc, 0, out)
        self.assertIn(WARN, out)

    def test_ok_quiet(self):
        """ok config: no config line in the output, exit 0"""
        target = self.box.new_target()
        rc, out = self.run_install(target, self.home(), FAKE_DOCTOR_OUT="ok config")
        self.assertEqual(rc, 0, out)
        self.assertNotIn("config", "\n".join(l for l in out.splitlines() if l.startswith(("ok ", "warn ", "fail "))))

    def test_runtime_without_check(self):
        """a runtime without --config: the configuration was not checked, no setting named, exit 0"""
        target = self.box.new_target()
        home = self.home(config=False)
        rc, out = self.run_install(target, home, FAKE_DOCTOR_OUT=FAIL, FAKE_DOCTOR_RC="1")
        self.assertEqual(rc, 0, out)
        self.assertIn("設定檔未檢查", out)
        self.assertIn("scripts/handoff/install.sh", out)
        self.assertNotIn("max_rounds", out)
        self.assertFalse(os.path.exists(os.path.join(home, "doctor.args")), out)

    def test_check_could_not_run(self):
        """the check ends non-zero without a fail config line: its output unchanged, not checked, exit 2"""
        target = self.box.new_target()
        rc, out = self.run_install(target, self.home(), FAKE_DOCTOR_OUT="Traceback: boom", FAKE_DOCTOR_RC="3")
        self.assertEqual(rc, 2, out)
        self.assertIn("Traceback: boom", out)
        self.assertIn("設定檔未檢查", out)
        self.assertIn("handoff-doctor --config", out)


@unittest.skipUnless(shutil.which("jq"), "the runtime installer needs jq")
class RealRuntime(unittest.TestCase):
    """The installer with the runtime of this repository installed into a temporary HOME."""

    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.home = cls.box.mkdtemp("home.")
        subprocess.run(["bash", os.path.join(ROOT, "scripts/handoff/install.sh")], env=dict(os.environ, HOME=cls.home),
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

    @classmethod
    def tearDownClass(cls):
        cls.box.close()

    def run_install(self, target):
        env = dict(os.environ, HOME=self.home)
        env.pop("WK_AGENT_OPS_SKIP_HANDOFF_ROLE_SEED", None)
        return install(target, env=env)

    def test_examples_valid(self):
        """the seeded copies of the examples: no fail or warn line, exit 0"""
        target = self.box.new_target()
        rc, out = self.run_install(target)
        self.assertEqual(rc, 0, out)
        self.assertFalse([l for l in out.splitlines() if l.startswith(("fail config", "warn config"))], out)

    def test_max_rounds(self):
        """roles.yaml with max_rounds: the output names max_rounds and roles.example.yaml, exit 2"""
        target = self.box.new_target()
        os.makedirs(os.path.join(target, ".agent-handoff"))
        with open(os.path.join(target, ".agent-handoff/roles.yaml"), "w", encoding="utf-8") as f:
            f.write("max_rounds: 3\n" + read(os.path.join(SKILL, "roles.example.yaml")))
        rc, out = self.run_install(target)
        self.assertEqual(rc, 2, out)
        self.assertIn("max_rounds", out)
        self.assertIn(".agent-handoff/roles.example.yaml", out)

    def test_stage_without_prompt(self):
        """a stage without a prompt: the fail line names the workflow and the stage, the file is unchanged, exit 2"""
        target = self.box.new_target()
        os.makedirs(os.path.join(target, ".agent-handoff"))
        path = os.path.join(target, ".agent-handoff/workflows.yaml")
        text = read(os.path.join(SKILL, "workflows.example.yaml"))
        start = text.index("\ncoding-review-flow:\n")
        head, tail = text[:start], text[start:]
        i = tail.index("    prompt: ")
        tail = tail[:i] + tail[tail.index("\n", i) + 1:]
        with open(path, "w", encoding="utf-8") as f:
            f.write(head + tail)
        rc, out = self.run_install(target)
        self.assertEqual(rc, 2, out)
        self.assertRegex(out, r"(?m)^fail config .*coding-review-flow.*implement")
        self.assertIn(".agent-handoff/workflows.example.yaml", out)
        self.assertEqual(read(path), head + tail)

    def test_undefined_role(self):
        """r01/F-06: the shipped workflows.yaml with engineer renamed in roles.yaml lists only roles.yaml, exit 2"""
        target = self.box.new_target()
        os.makedirs(os.path.join(target, ".agent-handoff"))
        with open(os.path.join(target, ".agent-handoff/roles.yaml"), "w", encoding="utf-8") as f:
            f.write(read(os.path.join(SKILL, "roles.example.yaml")).replace("\nengineer:\n", "\nbuilder:\n", 1))
        rc, out = self.run_install(target)
        self.assertEqual(rc, 2, out)
        listed = [l for l in out.splitlines() if "(example: " in l]
        self.assertEqual(len(listed), 1, out)
        self.assertIn(".agent-handoff/roles.example.yaml", listed[0])

    def test_top_level_host(self):
        """a top-level host: the output says it is no longer used, roles.yaml unchanged, exit 0"""
        target = self.box.new_target()
        os.makedirs(os.path.join(target, ".agent-handoff"))
        roles = os.path.join(target, ".agent-handoff/roles.yaml")
        text = "host: xirp\n" + read(os.path.join(SKILL, "roles.example.yaml"))
        with open(roles, "w", encoding="utf-8") as f:
            f.write(text)
        rc, out = self.run_install(target)
        self.assertEqual(rc, 0, out)
        self.assertRegex(out, r"(?m)^warn config .*top-level host")
        self.assertEqual(read(roles), text)


if __name__ == "__main__":
    unittest.main()
