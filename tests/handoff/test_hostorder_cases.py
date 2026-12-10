"""Where each role's session opens (handoff-host-from-session): --host, the workflow's host, the role's host, the host
of the session running the command, in that order; with none of them the command stops."""
import re
import subprocess
import unittest
from pathlib import Path

from handoffcases import SKILL, Sandbox, grep, read
from handoff_runtime import kvfile

CHANGE = "add-export"
ROLES = Path(".agent-handoff/roles.yaml")
WORKFLOWS = Path(".agent-handoff/workflows.yaml")
LOOP = Path(".agent-handoff/add-export/loop.yaml")
XIRP = {"CHIRP_SESSION_ID": "chirp-s"}
HAPP = {"HC_TERMINAL_ID": "tS"}
HERDR = {"HERDR_ENV": "1", "HERDR_PANE_ID": "pS"}
TEMPLATES = ("template_implement", "template_review")


class HostOrderCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.addClassCleanup(cls.box.close)

    def project(self, name, *, reviewer=None):
        """A project with no host in any file; reviewer: a host for the reviewer role only."""
        path = self.box.tmp / name
        self.box.new_project(path, host=None)
        self.box.use_project(path)
        self.box.fresh_state(name)
        if reviewer:
            self.role_host(path, "reviewer", reviewer)
        return path

    @staticmethod
    def role_host(path, role, host):
        roles = path / ROLES
        roles.write_text(read(roles).replace(f"\n{role}:\n", f"\n{role}:\n  host: {host}\n", 1), encoding="utf-8")

    @staticmethod
    def workflow_host(path, host, stage=None):
        """The example workflows with host on coding-review-flow, or on its stage."""
        text = read(SKILL / "workflows.example.yaml")
        if stage:
            text = re.sub(r"(?m)(^coding-review-flow:\n(?:  [^\n]*\n)*?  %s:\n)" % stage, r"\g<1>    host: %s\n" % host,
                          text, count=1)
        else:
            anchor = "\ncoding-review-flow:\n  start: implement\n"
            text = text.replace(anchor, anchor + f"  host: {host}\n", 1)
        (path / WORKFLOWS).write_text(text, encoding="utf-8")

    def start(self, path, *args, env=None):
        return self.box.start_in(path, CHANGE, *args, env=env, stderr=subprocess.STDOUT)

    @staticmethod
    def wt(path):
        return Path(f"{path}-{CHANGE}")

    def loop(self, path):
        return kvfile.load(str(self.wt(path) / LOOP))

    def hosts(self, path):
        kv = self.loop(path)
        return [kv.value(t + ".host") for t in TEMPLATES]

    def started(self, result):
        self.assertEqual(result.returncode, 0, result.stdout)

    def refused(self, path, result, *phrases):
        self.assertNotEqual(result.returncode, 0, result.stdout)
        for phrase in phrases:
            self.assertIn(phrase, result.stdout)
        self.assertEqual(self.box.created(), "0", result.stdout)
        self.assertEqual(self.box.happ_do("tab.new") + self.box.happ_do("space.new"), "", result.stdout)
        self.assertFalse(self.wt(path).exists(), result.stdout)

    # 1.1 the session's host

    def test_session_host(self):
        """with no host in any file every role takes the host of the session running handoff-start"""
        for name, env, host in (("so-xirp", XIRP, "xirp"), ("so-happ", HAPP, "herdr-app"), ("so-herdr", HERDR, "herdr")):
            with self.subTest(host):
                path = self.project(name)
                self.started(self.start(path, env=env))
                self.assertEqual(self.hosts(path), [host] * 2)
                self.assertEqual(self.box.created(), "1" if host == "xirp" else "0")

    def test_plain_terminal_stops(self):
        """outside any host session with no host anywhere the start stops, names --host and writes nothing"""
        path = self.project("so-plain")
        result = self.start(path)
        self.refused(path, result, "--host")

    # 1.2 the top-level host

    def test_top_level_host_ignored(self):
        """a top-level host in roles.yaml is ignored: the roles open on the session's host"""
        path = self.project("top-host")
        roles = path / ROLES
        roles.write_text("host: herdr-app\n" + read(roles), encoding="utf-8")
        self.started(self.start(path, env=XIRP))
        self.assertEqual(self.hosts(path), ["xirp"] * 2)
        self.assertEqual(self.box.happ_do("tab.new") + self.box.happ_do("space.new"), "")
        # r01/F-05: the doctor of the running loop also reports it, without failing on it
        doctor = self.box.doctor_in(path, CHANGE, env=XIRP, stderr=subprocess.STDOUT)
        self.assertTrue(grep(doctor.stdout, "^warn config .*top-level host"), doctor.stdout)
        self.assertFalse(grep(doctor.stdout, "^fail .*top-level host"), doctor.stdout)

    # 2.1 --host

    def test_host_option_over_role(self):
        """--host sets every role, over the role's host; the starter stays the session running the command"""
        path = self.project("opt-role", reviewer="xirp")
        self.started(self.start(path, "--host", "herdr-app", env=XIRP))
        self.assertEqual(self.hosts(path), ["herdr-app"] * 2)
        kv = self.loop(path)
        self.assertEqual((kv.get("host"), kv.value("starter_template.host"), kv.value("starter.session")),
                         (None, "xirp", "chirp-s"))
        self.assertEqual(self.box.created(), "0")

    def test_host_option_unknown(self):
        """an unknown --host value is refused naming the accepted hosts"""
        path = self.project("opt-tmux")
        self.refused(path, self.start(path, "--host", "tmux", env=XIRP), "xirp, herdr, herdr-app")

    def test_host_option_plain_terminal(self):
        """outside any host session --host xirp starts the loop on Xirp"""
        path = self.project("opt-plain")
        self.started(self.start(path, "--host", "xirp"))
        self.assertEqual(self.hosts(path), ["xirp"] * 2)
        self.assertIsNone(self.loop(path).get("host"))

    def test_host_option_task_loop(self):
        """a task loop takes --host"""
        path = self.project("opt-task")
        result = self.box.start_in(path, "--name", "fix-readme", "--prompt", "fix it", "--host", "herdr-app",
                                   env=XIRP, stderr=subprocess.STDOUT)
        self.started(result)
        kv = kvfile.load(str(path / ".agent-handoff/fix-readme/loop.yaml"))
        self.assertEqual([kv.value(t + ".host") for t in TEMPLATES[:2]], ["herdr-app"] * 2)
        self.assertIsNone(kv.get("host"))

    def test_host_option_design_loop(self):
        """a design review loop takes --host for its reviewer; the author stays the starter"""
        path = self.box.tmp / "opt-design"
        self.box.design_project(path)
        self.box.fresh_state("opt-design")
        self.box.author_term("tA", "claude", path)
        result = self.box.dstart(path, "--host", "xirp", stderr=subprocess.STDOUT)
        self.assertEqual(result.returncode, 0, result.stdout)
        kv = kvfile.load(str(path / LOOP))
        self.assertEqual((kv.value("template_review.host"), kv.get("host"), kv.value("starter_template.host")),
                         ("xirp", None, "herdr-app"))

    # 2.2 the workflow's host

    def test_workflow_over_role(self):
        """a workflow's host sets every stage, over the role's host"""
        path = self.project("wf-role", reviewer="xirp")
        self.workflow_host(path, "herdr")
        self.started(self.start(path, env=XIRP))
        self.assertEqual(self.hosts(path), ["herdr"] * 2)
        self.assertIsNone(self.loop(path).get("host"))

    def test_option_over_workflow(self):
        """--host wins over the workflow's host"""
        path = self.project("wf-opt", reviewer="xirp")
        self.workflow_host(path, "herdr")
        self.started(self.start(path, "--host", "herdr-app", env=XIRP))
        self.assertEqual(self.hosts(path), ["herdr-app"] * 2)

    def test_stage_host_refused(self):
        """a host on a stage is refused naming the stage and the key"""
        path = self.project("wf-stage")
        self.workflow_host(path, "herdr", stage="review")
        self.refused(path, self.start(path, env=XIRP), "review", "'host'")

    def test_workflow_host_unknown(self):
        """an unknown workflow host is refused naming the workflow and the value; doctor gives the same message"""
        path = self.project("wf-tmux")
        self.workflow_host(path, "tmux")
        result = self.start(path, env=XIRP)
        self.refused(path, result, "coding-review-flow", "tmux")
        doctor = self.box.doctor_in(path, env=XIRP, stderr=subprocess.STDOUT)
        self.assertNotEqual(doctor.returncode, 0, doctor.stdout)
        message = result.stdout.strip().split("\n")[-1].split("handoff-start: ", 1)[-1]
        self.assertTrue([l for l in doctor.stdout.split("\n") if l.startswith("fail ") and message in l], doctor.stdout)

    def test_dialog_rerun_uses_recorded_host(self):
        """a loop started with --host whose implementer stopped at a dialog resumes from a plain terminal with the
        command it names, on the recorded host and pane (codex-handoff-host-from-session-r02/F-01)"""
        path = self.project("dlg-loop")
        (self.box.hs() / "not-ready").touch()
        first = self.start(path, "--host", "herdr")
        self.assertNotEqual(first.returncode, 0, first.stdout)
        self.assertEqual(self.loop(path).value("session_implement.pending_prompt"), "true", first.stdout)
        (self.box.hs() / "not-ready").unlink()
        result = self.start(path)
        self.started(result)
        self.assertEqual(len(grep(self.box.herdr_calls(), "worktree open")), 1, result.stdout)
        self.assertTrue(grep(self.box.herdr_prompts(), "openspec-apply-change"), result.stdout)

    def test_dialog_rerun_from_other_host(self):
        """a loop waiting at a dialog on herdr resumes from a Xirp session whose Xirp does not know the project: the
        recorded host and pane are used, not the session's (codex-handoff-host-from-session-r02/F-01, round 3)"""
        path = self.project("dlg-other")
        (self.box.hs() / "not-ready").touch()
        first = self.start(path, "--host", "herdr")
        self.assertNotEqual(first.returncode, 0, first.stdout)
        (self.box.hs() / "not-ready").unlink()
        result = self.start(path, env={**XIRP, "FAKE_PROJECT_PATH": str(self.box.tmp / "elsewhere")})
        self.started(result)
        self.assertEqual(len(grep(self.box.herdr_calls(), "worktree open")), 1, result.stdout)
        self.assertTrue(grep(self.box.herdr_prompts(), "openspec-apply-change"), result.stdout)
        self.assertEqual(self.box.created(), "0", result.stdout)
        self.assertEqual(self.loop(path).value("template_implement.host"), "herdr")

    def test_dialog_rerun_task_loop(self):
        """the same for a task loop (codex-handoff-host-from-session-r02/F-01)"""
        path = self.project("dlg-task")
        (self.box.hs() / "not-ready").touch()
        task = ("--name", "fix-readme", "--prompt", "fix it")
        first = self.box.start_in(path, *task, "--host", "herdr", stderr=subprocess.STDOUT)
        self.assertNotEqual(first.returncode, 0, first.stdout)
        (self.box.hs() / "not-ready").unlink()
        result = self.box.start_in(path, *task, stderr=subprocess.STDOUT)
        self.started(result)
        self.assertTrue(grep(self.box.herdr_prompts(), "task.md"), result.stdout)

    def test_unused_design_review_without_host(self):
        """a design_review section with no host does not stop an implementation loop whose roles all have one, and
        doctor still reports it (codex-handoff-host-from-session-r02/F-02)"""
        path = self.project("unused-dr")
        for role in ("engineer", "reviewer", "closer"):
            self.role_host(path, role, "xirp")
        self.started(self.start(path))
        self.assertEqual(self.hosts(path), ["xirp"] * 2)
        doctor = self.doctor(path)
        self.assertNotEqual(doctor.returncode, 0, doctor.stdout)
        self.assertTrue(grep(doctor.stdout, "^fail host .*design_review"), doctor.stdout)

    # 3.1 handoff-set

    def set_review(self, path, env):
        return self.box.role_in(self.wt(path), CHANGE, "review", "claude:opus:high", env=env, stderr=subprocess.STDOUT)

    def test_set_keeps_session_decision(self):
        """a replaced role keeps its stage's host, not the host of the session running handoff-set"""
        path = self.project("set-session")
        self.started(self.start(path, env=XIRP))
        result = self.set_review(path, HAPP)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.loop(path).value("template_review.host"), "xirp")

    def test_set_keeps_forced_host(self):
        """in a loop started with --host the replaced role keeps its stage's host, run from a session on another host
        and with the role's own host in roles.yaml ignored"""
        path = self.project("set-forced", reviewer="herdr")
        self.started(self.start(path, "--host", "herdr-app", env=XIRP))
        result = self.set_review(path, XIRP)
        self.assertEqual(result.returncode, 0, result.stdout)
        kv = self.loop(path)
        self.assertEqual((kv.value("template_review.host"), kv.get("host")), ("herdr-app", None))

    # 3.2 handoff-doctor

    @staticmethod
    def host_lines(out):
        return [l for l in out.split("\n") if re.match(r"(ok|warn|fail) host ", l)]

    def doctor(self, path, *args, env=None):
        return self.box.doctor_in(path, *args, env=env, stderr=subprocess.STDOUT)

    def test_doctor_session_host(self):
        """doctor checks the host the session gives"""
        path = self.project("dr-happ")
        lines = self.host_lines(self.doctor(path, env=HAPP).stdout)
        self.assertTrue(lines and all("xirp" not in l.lower() for l in lines), lines)

    def test_doctor_host_option(self):
        """doctor --host xirp checks Xirp in a Herdr app terminal"""
        path = self.project("dr-opt")
        lines = self.host_lines(self.doctor(path, "--host", "xirp", env=HAPP).stdout)
        self.assertTrue(lines and all("xirp" in l.lower() for l in lines), lines)

    def test_doctor_plain_terminal(self):
        """doctor with no host anywhere outside any host session prints fail host naming --host"""
        path = self.project("dr-plain")
        result = self.doctor(path)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertTrue(grep(result.stdout, "^fail host .*--host"), result.stdout)

    def test_doctor_loop(self):
        """doctor on a loop checks the recorded hosts and refuses --host"""
        path = self.project("dr-loop")
        self.started(self.start(path, env=XIRP))
        lines = self.host_lines(self.doctor(path, CHANGE, env=HAPP).stdout)
        self.assertTrue(lines and all("xirp" in l.lower() for l in lines), lines)
        result = self.doctor(path, CHANGE, "--host", "xirp", env=HAPP)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("--host", result.stdout)

    def test_agy_under_xirp(self):
        """an Antigravity role started from a Xirp session with no host set fails naming herdr and herdr-app"""
        path = self.project("dr-agy")
        roles = path / ROLES
        roles.write_text(re.sub(r"(?m)^reviewer:\n  harness: codex\n  model: [^\n]*\n",
                                "reviewer:\n  harness: agy\n  model: gemini-4-neon-high\n", read(roles), count=1),
                         encoding="utf-8")
        doctor = self.doctor(path, env=XIRP)
        self.assertTrue(grep(doctor.stdout, "^fail .*herdr-app"), doctor.stdout)
        self.assertTrue(grep(doctor.stdout, "^fail .*herdr"), doctor.stdout)
        self.refused(path, self.start(path, env=XIRP))


if __name__ == "__main__":
    unittest.main()
