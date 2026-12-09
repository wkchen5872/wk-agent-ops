import json
import platform
import shutil
from pathlib import Path
import subprocess
import sys
import unittest

from handoffcases import FAKES, Sandbox, entry, grep, read

CHANGE = "add-export"
HANDOFF = Path(".agent-handoff")
LOOP = HANDOFF / CHANGE / "loop.yaml"
ROLES = HANDOFF / "roles.yaml"
ROLE_NAMES = ("implement", "review", "finish")
IMPLEMENT_DONE = ("--role", "implement", "--status", "done", "--head", "HEAD")
REVIEW_PASS = ("--role", "review", "--status", "done", "--head", "HEAD", "--report", "r.md")


class DoctorCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.addClassCleanup(cls.box.close)
        cls.project = cls.box.tmp / "doc-p"
        cls.box.new_project(cls.project)
        cls.box.use_project(cls.project)
        cls.box.fresh_state("d1")
        cls.roles = cls.project / ROLES
        cls.ready = cls.box.pf(cls.project, cls.roles, *ROLE_NAMES)

    def assert_output(self, result, success, patterns=(), *, absent=()):
        output = result.stdout
        if success:
            self.assertEqual(result.returncode, 0, output)
        else:
            self.assertNotEqual(result.returncode, 0, output)
        for pattern in patterns:
            self.assertTrue(grep(output, pattern), f"{pattern!r} missing from:\n{output}")
        for pattern in absent:
            self.assertFalse(grep(output, pattern), f"{pattern!r} unexpectedly present in:\n{output}")

    def preflight(self, *, path=None, sections=ROLE_NAMES, env=None):
        return self.box.pf(self.project, path or self.roles, *sections, env=env)

    def doctor(self, cwd, *args, env=None):
        return self.box.doctor_in(cwd, *args, env=env, stderr=subprocess.STDOUT)

    def default_notification(self, name, hook):
        home = self.box.tmp / f"doc-notify-{name}"
        self.box.hook_home(home)
        path = home / ".config/ai-notify/hooks" / hook
        path.parent.mkdir(parents=True)
        path.write_text("#!/usr/bin/env bash\n", encoding="utf-8")
        result = self.box.run_entry("doctor", self.project, env={"HOME": home, "HANDOFF_NOTIFY": None},
                                    stderr=subprocess.STDOUT)
        self.assertEqual(result.returncode, 0, result.stdout)
        return home, result.stdout

    def legacy_field(self, key, value, expected):
        backup = self.box.tmp / "doctor-example.yaml"
        self.box.lset(self.roles, key, value)
        try:
            result = self.doctor(self.project)
            self.assertNotEqual(result.returncode, 0, result.stdout)
            lines = "\n".join(grep(result.stdout, "^fail role finish:"))
            self.assertTrue(grep(lines, expected, fixed=True), result.stdout)
        finally:
            shutil.copy(backup, self.roles)

    def loop_snapshot(self, directory):
        listing = self.box.run(["ls", "-la"], cwd=directory, stderr=subprocess.STDOUT, check=True).stdout
        contents = {file.name: file.read_bytes() for file in directory.glob("[!.]*")}
        return listing, contents

    def old_python(self, command, cwd, args=(), *, env=None, pattern=None, expected_rc=1,
                   stderr_only=False, version_on_base_line=False):
        code = ('import runpy, sys; sys.version_info = (3, 8, 18); '
                'sys.argv = sys.argv[1:]; runpy.run_path(sys.argv[0], run_name="__main__")')
        result = self.box.run(
            [sys.executable, "-I", "-B", "-c", code, entry(command), *args], cwd=cwd,
            env={"PATH": self.box.fake_path, **(env or {})},
            stderr=subprocess.PIPE if stderr_only else subprocess.STDOUT,
        )
        output = result.stderr if stderr_only else result.stdout
        self.assertEqual(result.returncode, expected_rc, output)
        if pattern is not None:
            self.assertTrue(grep(output, pattern), output)
            version_output = "\n".join(grep(output, "^fail base ")) if version_on_base_line else output
            self.assertTrue(grep(version_output, "3.8.18", fixed=True), output)

    def route_options(self, mode):
        if mode == "fg":
            return ("--foreground",), {"HANDOFF_NOTIFY": FAKES / "notify.py", "HANDOFF_CREATE_WAIT": "2"}
        return (), {"HANDOFF_NOTIFY": FAKES / "notify.py", "HANDOFF_CREATE_WAIT": "2", "HANDOFF_ROUTE_WAIT": "1"}

    def route_unwritten(self):
        directory = self.route_repo / HANDOFF / CHANGE
        for name in (".routed", ".notified", "routing.log"):
            self.assertFalse((directory / name).exists(), name)
        self.assertEqual(self.box.created(), "0")
        self.assertEqual(self.box.notes(), "")

    def failed_route_runtime(self, mode):
        state = self.box.tmp / f"failed-runtime-{mode}"
        runtime = state / "handoff_runtime"
        runtime.mkdir(parents=True)
        (runtime / "__init__.py").touch()
        (runtime / "cli.py").write_text("def main(args): return 1\n", encoding="utf-8")
        copied_entry = state / "handoff-route"
        shutil.copy(entry("route"), copied_entry)
        args, env = self.route_options(mode)
        result = self.box.run([copied_entry, *args], cwd=self.route_repo, env=env, stderr=subprocess.STDOUT)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.route_unwritten()

    def test_doctor_01(self):
        """a ready machine has only ok and warn lines, each with its area, and passes"""
        self.assert_output(self.ready, True)
        self.assertFalse(grep(self.ready.stdout, r"^\(ok\|warn\) \(base\|host\|harness\|role\|notify\) ", invert=True),
                         self.ready.stdout)

    def test_doctor_02(self):
        """a Claude model is ok and marked not verified"""
        self.assertTrue(grep(self.ready.stdout, "^ok role implement: .*opus.*not verified"), self.ready.stdout)

    def test_doctor_03(self):
        """Codex hook trust is a warning that points to /hooks"""
        self.assertTrue(grep(self.ready.stdout, "^warn harness .*codex.*/hooks"), self.ready.stdout)

    def test_doctor_04(self):
        """harness lines show the tool version and the host line names Xirp"""
        self.assertTrue(grep(self.ready.stdout, "^ok harness .*codex-cli 0.130.0"), self.ready.stdout)
        self.assertTrue(grep(self.ready.stdout, "^ok host .*xirp"), self.ready.stdout)

    def test_doctor_05(self):
        """a missing codex is a failed harness check naming the review role"""
        result = self.preflight(env={"PF_PATH": self.box.path_without("codex")})
        self.assert_output(result, False, ("^fail harness .*review.*codex",))

    def test_doctor_06(self):
        """an unregistered Xirp project is a failed host check that shows how to register it"""
        result = self.preflight(env={"FAKE_PROJECT_PATH": self.box.tmp / "nowhere"})
        self.assert_output(result, False, ("^fail host .*xirp project add",))

    def test_doctor_07(self):
        """a missing notifier is only a warning"""
        result = self.preflight(env={"PF_NOTIFY": self.box.tmp / "no-notifier.py"})
        self.assert_output(result, True, ("^warn notify ",))

    def test_doctor_08(self):
        """with only telegram-notify.py installed, an ok notify line names it"""
        home, output = self.default_notification("py", "telegram-notify.py")
        path = home / ".config/ai-notify/hooks/telegram-notify.py"
        self.assertTrue(grep(output, f"ok notify notifier {path}", fixed=True, line=True), output)

    def test_doctor_09(self):
        """with only a leftover telegram-notify.sh, the warn notify line says there is no notifier and doctor passes"""
        home, output = self.default_notification("sh", "telegram-notify.sh")
        path = home / ".config/ai-notify/hooks/telegram-notify.py"
        warnings = "\n".join(grep(output, "^warn notify "))
        self.assertTrue(grep(warnings, f"no notifier at {path}", fixed=True), output)
        self.assertTrue(grep(warnings, "will not be delivered"), output)
        self.assertTrue(grep(warnings, "/notify-setup"), output)

    def test_doctor_10(self):
        """a Claude Code Stop hook that is not registered is a failed harness check"""
        home = self.box.tmp / "doc-nohook"
        home.mkdir()
        result = self.preflight(sections=("implement",), env={"HOME": home})
        self.assert_output(result, False, ("^fail harness .*claude.*settings.json",))

    def test_doctor_11(self):
        """a missing template file fails the base check and nothing else is checked"""
        result = self.preflight(path=self.box.tmp / "doc-none.yaml", sections=("implement",))
        self.assert_output(result, False, ("^fail base .*doc-none.yaml",),
                           absent=(r"^\(ok\|fail\) \(host\|harness\|role\)",))

    def test_doctor_12(self):
        """an unknown host fails the role check"""
        roles = self.box.tmp / "doc-tmux" / ".agent-handoff" / "roles.yaml"
        roles.parent.mkdir(parents=True)
        roles.write_text(read(self.roles).replace("\nreviewer:\n", "\nreviewer:\n  host: tmux\n"), encoding="utf-8")
        self.box.seed_workflows(roles.parent.parent)
        result = self.preflight(path=roles)
        self.assert_output(result, False, ("^fail role review.*xirp, herdr, herdr-app",))

    def test_doctor_13(self):
        """handoff-doctor passes all three roles from the example roles.yaml"""
        result = self.doctor(self.project)
        self.assert_output(result, True, tuple(f"^ok role {role}" for role in ROLE_NAMES))

    def test_doctor_14(self):
        """doctor fails the finish role with a legacy delivery"""
        shutil.copy(self.roles, self.box.tmp / "doctor-example.yaml")
        self.legacy_field("closer.delivery", "pr", "finish.delivery")

    def test_doctor_15(self):
        """doctor fails the finish role with a legacy prompt"""
        shutil.copy(self.roles, self.box.tmp / "doctor-example.yaml")
        self.legacy_field("closer.prompt", "$openspec-commit {change} {delivery}", "{delivery}")

    def test_doctor_16(self):
        """handoff-doctor exits non-zero on a failed check"""
        result = self.doctor(self.project, env={"PF_PATH": self.box.path_without("codex")})
        self.assert_output(result, False, ("^fail harness .*review.*codex",))

    def test_doctor_17(self):
        """handoff-doctor <change> checks the roles recorded in that loop's loop.yaml"""
        self.box.start_in(self.project, CHANGE, stderr=subprocess.DEVNULL)
        worktree = self.box.tmp / "doc-p-add-export"
        self.box.commit_in(worktree, "impl")
        self.box.hw(worktree, *IMPLEMENT_DONE)
        loop = worktree / LOOP
        # The original fixture inserts the override before any existing model line.
        loop.write_text(read(loop).replace("review_template:\n", 'review_template:\n  model: "gpt-6.1-terra"\n'),
                        encoding="utf-8")
        cls = type(self)
        cls.inspected_loop = loop.parent
        cls.original_loop = self.loop_snapshot(loop.parent)
        cls.initial_calls = read(self.box.state / "calls").count("\n")
        result = self.doctor(worktree, CHANGE)
        self.assert_output(result, True, (r"^ok role review_template\|^ok role review: .*gpt-6.1-terra",))

    def test_doctor_18(self):
        """handoff-doctor changes no loop file or record and sends nothing to a session"""
        self.assertEqual(self.loop_snapshot(self.inspected_loop), self.original_loop)
        calls = "\n".join(read(self.box.state / "calls").split("\n")[self.initial_calls:])
        self.assertFalse(grep(calls, r"api send\|session message\|session delete"), calls)

    def test_doctor_19(self):
        """handoff-start with a missing reviewer tool prints the failed check and opens nothing"""
        cls = type(self)
        cls.start_repo = self.box.tmp / "doc-start"
        cls.started_loop = self.box.tmp / "doc-start-add-export" / LOOP
        self.box.new_project(self.start_repo)
        self.box.use_project(self.start_repo)
        self.box.fresh_state("d2")
        result = self.box.start_in(self.start_repo, CHANGE, env={"PF_PATH": self.box.path_without("codex")},
                                   stderr=subprocess.STDOUT)
        self.assert_output(result, False, ("handoff-start: fail harness .*review.*codex",))
        self.assertEqual(self.box.created(), "0", result.stdout)
        self.assertFalse((self.box.tmp / "doc-start-add-export").exists(), result.stdout)

    def test_doctor_20(self):
        """handoff-start prints warnings and still opens the implementer"""
        result = self.box.start_in(self.start_repo, CHANGE, stderr=subprocess.STDOUT)
        self.assert_output(result, True, ("handoff-start: warn notify",), absent=("handoff-start: ok ",))
        self.assertEqual(self.box.created(), "1", result.stdout)

    def test_doctor_21(self):
        """handoff-set refuses a role whose tool is missing and keeps loop.yaml"""
        before = read(self.started_loop)
        result = self.box.run_entry("set", self.start_repo, (CHANGE, "review", "claude:sonnet:high"),
                                    {"PATH": self.box.path_without("claude")}, stderr=subprocess.STDOUT)
        self.assert_output(result, False, ("handoff-set: fail harness .*review.*claude",))
        self.assertEqual(read(self.started_loop), before, result.stdout)

    def test_doctor_22(self):
        """handoff-finish with a missing finish tool prints the failed check and opens nothing"""
        cls = type(self)
        cls.finish_repo = self.box.tmp / "doc-finish"
        self.box.new_loop(self.finish_repo)
        self.box.use_project(self.finish_repo)
        self.box.fresh_state("d3")
        self.box.rpt(self.finish_repo)
        self.box.hw(self.finish_repo, *IMPLEMENT_DONE)
        self.box.hw(self.finish_repo, *REVIEW_PASS)
        result = self.box.finish_in(self.finish_repo, CHANGE, env={"PF_PATH": self.box.path_without("codex")},
                                    stderr=subprocess.STDOUT)
        self.assert_output(result, False, ("handoff-finish: fail harness .*finish.*codex",))
        self.assertEqual(self.box.created(), "0", result.stdout)

    def test_doctor_23(self):
        """handoff-doctor refuses an unknown change"""
        result = self.doctor(self.project, "no-such-change")
        self.assert_output(result, False, ("no-such-change",))

    def test_doctor_24(self):
        """with Python 3.9 or later, an ok base line shows the Python version"""
        self.box.use_project(self.project)
        result = self.doctor(self.project)
        self.assert_output(result, True)
        self.assertEqual(len(grep(result.stdout, "^ok base python3 ")), 1, result.stdout)
        self.assertTrue(grep(result.stdout, f"ok base python3 {platform.python_version()}", fixed=True, line=True),
                        result.stdout)

    def test_doctor_28(self):
        """handoff-doctor prints a fail base line naming Python 3.9 or later and with Python 3.8 exits 1 without starting the runtime"""
        self.old_python("doctor", self.project, env={"HANDOFF_NOTIFY": FAKES / "notify.py"},
                           pattern=r"^fail base .*Python 3\.9 or later", version_on_base_line=True)

    def test_doctor_29(self):
        """handoff-pi-trust trusts the handoff worktree when Python is usable"""
        repo = self.box.tmp / "py-trust"
        self.box.new_repo(repo)
        cls = type(self)
        cls.trusted_worktree = self.box.tmp / "py-trust-wt"
        self.box.git(repo, "worktree", "add", "-q", "--detach", self.trusted_worktree)
        loop = self.trusted_worktree / LOOP
        loop.parent.mkdir(parents=True)
        loop.write_text(f"change: add-export\nimplementer:\n  worktree: {self.trusted_worktree}\n", encoding="utf-8")
        cls.trust_home = self.box.tmp / "py-trust-home"
        trust = self.trust_home / ".pi/agent/trust.json"
        trust.parent.mkdir(parents=True)
        trust.write_text(json.dumps({str(repo): True}) + "\n", encoding="utf-8")
        result = self.box.run_entry("pi-trust", self.box.tmp, (self.trusted_worktree,),
                                    {"HOME": self.trust_home, "PATH": self.box.path}, stderr=subprocess.DEVNULL)
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_doctor_33(self):
        """handoff-pi-trust on a handoff worktree it would trust with Python 3.8 exits 1 without starting the runtime"""
        self.old_python("pi-trust", self.box.tmp, (self.trusted_worktree,),
                           env={"HOME": self.trust_home})

    def test_doctor_37(self):
        """handoff-cleanup prints on stderr that it needs Python 3.9 or later and with Python 3.8 exits 1 without starting the runtime"""
        self.old_python("cleanup", self.project, (CHANGE, "--yes"),
                           pattern=r"^handoff-cleanup: Python 3\.9 or later is required", stderr_only=True)

    def test_doctor_41(self):
        """handoff-finish prints the fail base line naming Python 3.9 or later and with Python 3.8 exits 1 without starting the runtime"""
        self.old_python("finish", self.finish_repo, (CHANGE,),
                           pattern=r"^handoff-finish: fail base .*Python 3\.9 or later",
                           env={"HANDOFF_CREATE_WAIT": "2"})
        self.assertEqual(self.box.created(), "0")

    def test_doctor_45(self):
        """handoff-start prints the fail base line naming Python 3.9 or later and with Python 3.8 exits 1 without starting the runtime"""
        type(self).python_start = self.box.tmp / "py-start"
        self.box.new_project(self.python_start)
        self.box.use_project(self.python_start)
        self.box.fresh_state("d5")
        self.old_python("start", self.python_start, (CHANGE,),
                           pattern=r"^handoff-start: fail base .*Python 3\.9 or later",
                           env={"HANDOFF_CREATE_WAIT": "2"})
        self.assertEqual(self.box.created(), "0")
        self.assertFalse((self.box.tmp / "py-start-add-export").exists())
        self.assertEqual(list(self.python_start.rglob("loop.yaml")), [])

    def test_doctor_49(self):
        """handoff-set prints the fail base line naming Python 3.9 or later and with Python 3.8 exits 1 without starting the runtime"""
        type(self).start_loop_before = read(self.started_loop)
        self.old_python("set", self.start_repo, (CHANGE, "review", "claude:sonnet:high"),
                           pattern=r"^handoff-set: fail base .*Python 3\.9 or later",
                           env={"HANDOFF_NOTIFY": FAKES / "notify.py", "HANDOFF_CREATE_WAIT": "2"})
        self.assertEqual(read(self.started_loop), self.start_loop_before)

    def test_doctor_53(self):
        """handoff-route --foreground writes nothing and with Python 3.8 exits 0 without starting the runtime"""
        type(self).route_repo = self.box.tmp / "py-route"
        self.box.new_loop(self.route_repo)
        self.box.use_project(self.route_repo)
        self.box.hw(self.route_repo, *IMPLEMENT_DONE)
        self.box.fresh_state("d6")
        args, env = self.route_options("fg")
        self.old_python("route", self.route_repo, args, env=env, expected_rc=0)
        self.route_unwritten()

    def test_doctor_57(self):
        """handoff-route with HANDOFF_ROUTE_WAIT=1 writes nothing and with Python 3.8 exits 0 without starting the runtime"""
        args, env = self.route_options("wait")
        self.old_python("route", self.route_repo, args, env=env, expected_rc=0)
        self.route_unwritten()

    def test_doctor_58(self):
        """handoff-route (fg) exits 0 and writes nothing when Python answers its version but the runtime fails"""
        self.failed_route_runtime("fg")

    def test_doctor_59(self):
        """handoff-route (wait) exits 0 and writes nothing when Python answers its version but the runtime fails"""
        self.failed_route_runtime("wait")

    def test_doctor_60(self):
        """handoff-route routes the same waiting record when Python is usable"""
        args, env = self.route_options("wait")
        result = self.box.run_entry("route", self.route_repo, args, env, stderr=subprocess.DEVNULL)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.box.created(), "1", result.stdout)
        self.assertTrue(self.box.routed(self.route_repo, "01-implement.yaml"), result.stdout)

    def test_doctor_61(self):
        """doctor refuses default Xirp for an Antigravity role"""
        type(self).agy_project = self.box.tmp / "doc-agy"
        self.box.new_project(self.agy_project)
        self.box.use_project(self.agy_project)
        self.box.fresh_state("doc-agy")
        roles = self.agy_project / ROLES
        self.box.lset(roles, "engineer.harness", "agy")
        self.box.lset(roles, "engineer.model", "gemini-4-neon-high")
        result = self.doctor(self.agy_project)
        self.assert_output(result, False, ("^fail role implement:.*xirp.*herdr.*herdr-app",))

    def test_doctor_62(self):
        """start refuses Antigravity on Xirp before opening anything"""
        result = self.box.start_in(self.agy_project, CHANGE, stderr=subprocess.STDOUT)
        self.assert_output(result, False, ("xirp.*herdr.*herdr-app",))
        self.assertEqual(self.box.created(), "0", result.stdout)
        self.assertFalse((self.box.tmp / "doc-agy-add-export").exists(), result.stdout)

    def test_doctor_63(self):
        """doctor reports how to install the missing Antigravity Stop hook"""
        self.box.lset(self.agy_project / ROLES, "engineer.host", "herdr")
        result = self.doctor(self.agy_project)
        self.assert_output(result, False, ("^fail harness implement:.*hooks.json.*scripts/handoff/install.sh",))

    def test_doctor_64(self):
        """doctor sees the Antigravity version, renamed hook group and herdr integration"""
        hook = self.box.home / ".gemini/config/hooks.json"
        hook.parent.mkdir(parents=True)
        data = {"my-handoff": {"Stop": [{"command": "bash handoff-route"}]}}
        hook.write_text(json.dumps(data) + "\n", encoding="utf-8")
        result = self.doctor(self.agy_project)
        self.assert_output(result, True, ("^ok harness implement: agy 1.5.22",
                                         "^ok harness implement: Antigravity Stop hook registered",
                                         "^ok harness implement: herdr antigravity-cli integration installed"))


class DoctorWorkflowCases(unittest.TestCase):
    """handoff-doctor checks workflows.yaml and the roles of the default workflow (agent-handoff-workflows)"""

    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.addClassCleanup(cls.box.close)
        cls.example = read(Path(__file__).resolve().parents[2] / "template/common/skills/agent-handoff/workflows.example.yaml")

    def project(self, name):
        path = self.box.tmp / f"doc-wf-{name}"
        self.box.new_project(path)
        self.box.use_project(path)
        self.box.fresh_state(f"dwf-{name}")
        return path

    def doctor(self, path):
        return self.box.doctor_in(path, stderr=subprocess.STDOUT)

    def test_unsupported_workflow(self):
        """an unsupported default workflow is a fail line with handoff-start's message"""
        path = self.project("deploy")
        (path / HANDOFF / "workflows.yaml").write_text(
            self.example.replace("  finish:\n", "  deploy:\n    role: finish\n  finish:\n", 1), encoding="utf-8")
        result = self.doctor(path)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        start = self.box.start_in(path, CHANGE, stderr=subprocess.STDOUT)
        message = start.stdout.strip().split("handoff-start: ", 1)[1]
        self.assertIn("deploy", message)
        self.assertIn("fail base " + message, result.stdout)

    def test_refused_starter_workflow(self):
        """a starter workflow that handoff-start refuses is a fail line with the same message"""
        path = self.project("starter")
        text = self.example.replace("    role: design_review\n", "    role: design_review\n    max_round: 2\n")
        (path / HANDOFF / "workflows.yaml").write_text(text, encoding="utf-8")
        result = self.doctor(path)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        start = self.box.start_in(path, CHANGE, stderr=subprocess.STDOUT)
        message = start.stdout.strip().split("handoff-start: ", 1)[1]
        self.assertIn("max_round", message)
        self.assertIn("fail base " + message, result.stdout)

    def test_refused_starter_default(self):
        """a default naming a starter workflow is a fail line with handoff-start's message (design D9)"""
        path = self.project("starter-default")
        text = self.example.replace("default: coding-review-flow", "default: design-review-flow", 1)
        (path / HANDOFF / "workflows.yaml").write_text(text, encoding="utf-8")
        result = self.doctor(path)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        start = self.box.start_in(path, CHANGE, stderr=subprocess.STDOUT)
        self.assertNotEqual(start.returncode, 0, start.stdout)
        message = start.stdout.strip().split("handoff-start: ", 1)[1]
        self.assertIn("design-review-flow", message)
        self.assertIn("--workflow", message)
        self.assertIn("fail base " + message, result.stdout)

    def test_custom_role_names(self):
        """the roles named by the default workflow's stages are the ones checked"""
        path = self.project("custom")
        roles = path / ROLES
        text = read(roles)
        for old, new in (("engineer", "implement"), ("reviewer", "review"), ("closer", "finish")):
            text = text.replace(f"\n{old}:\n", f"\n{new}:\n")
        roles.write_text(text, encoding="utf-8")
        result = self.doctor(path)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("role 'engineer' is not defined in roles.yaml", result.stdout)
        text = self.example
        for old, new in (("engineer", "implement"), ("reviewer", "review"), ("closer", "finish")):
            text = text.replace(f"    role: {old}\n", f"    role: {new}\n")
        (path / HANDOFF / "workflows.yaml").write_text(text, encoding="utf-8")
        result = self.doctor(path)
        self.assertEqual(result.returncode, 0, result.stdout)
        for stage in ("implement", "review", "finish"):
            self.assertTrue(grep(result.stdout, f"^ok role {stage}: "), result.stdout)

    def test_moved_setting(self):
        """roles.yaml still setting max_rounds is a fail line naming its new place"""
        path = self.project("max")
        roles = path / ROLES
        roles.write_text("max_rounds: 10\n" + read(roles), encoding="utf-8")
        result = self.doctor(path)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertTrue(grep(result.stdout, "^fail role roles.yaml sets max_rounds.*max_round of the implement stage"),
                        result.stdout)
