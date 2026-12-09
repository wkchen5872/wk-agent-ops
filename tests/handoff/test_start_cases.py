import json
import subprocess
import unittest
from pathlib import Path

from handoffcases import SKILL, WRITE_ARG, Sandbox, grep, read, role_hosts
from handoff_runtime import kvfile

ROLES = ".agent-handoff/roles.yaml"
WORKFLOWS = ".agent-handoff/workflows.yaml"
LOOP = ".agent-handoff/add-export/loop.yaml"
IMPLEMENT = ("--role", "implement", "--status", "done", "--head", "HEAD")


class StartCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.addClassCleanup(cls.box.close)
        cls.main = cls.box.tmp / "start-p"
        cls.box.new_project(cls.main)
        cls.box.use_project(cls.main)
        cls.box.fresh_state("s1")
        cls.worktree = cls.wt(cls.main)

    @staticmethod
    def wt(project):
        return Path(f"{project}-add-export")

    def project(self, suffix, state, *, use=True):
        path = self.box.tmp / f"start-{suffix}"
        self.box.new_project(path)
        if use:
            self.box.use_project(path)
        self.box.fresh_state(state)
        return path

    def start(self, project, *args, change="add-export", env=None):
        return self.box.start_in(project, change, *args, env=env, stderr=subprocess.STDOUT)

    def created(self, number=1):
        return json.loads(read(self.box.state / f"create-{number}.json"))

    def config(self, directory, key):
        return kvfile.load(str(directory / LOOP)).value(key)

    def reject(self, result, count="0", *phrases):
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.box.created(), count, result.stdout)
        for phrase in phrases:
            self.assertTrue(grep(result.stdout, phrase), result.stdout)

    def write_branch_change(self, path, subject):
        proposal = path / "openspec/changes/add-export/proposal.md"
        proposal.parent.mkdir(parents=True)
        proposal.write_text("p\n")
        self.box.git(path, "add", "openspec")
        self.box.git(path, "commit", "-qm", subject)
        roles = path / ROLES
        roles.parent.mkdir()
        roles.write_text(role_hosts(read(SKILL / "roles.example.yaml"), "xirp"), encoding="utf-8")

    def legacy(self, field):
        path = self.project(f"legacy-{field}", f"s-legacy-{field}")
        roles = path / ROLES
        key = f"closer.{field}"
        expected = "finish.delivery" if field == "delivery" else "{delivery}"
        value = "local" if field == "delivery" else kvfile.load(str(roles)).value(key) + " {delivery}"
        self.box.lset(roles, key, value)
        result = self.start(path)
        self.reject(result)
        self.assertIn(expected, result.stdout)
        self.assertFalse(self.wt(path).is_dir())

    def workflows(self, path, text):
        (path / WORKFLOWS).write_text(text, encoding="utf-8")

    def route_record(self, path):
        self.box.commit_in(path, "one")
        head = self.box.git(path, "rev-parse", "HEAD")
        self.box.hw(path, *IMPLEMENT)
        self.box.route_in(path)
        return head

    def host_roles(self, path, host, session=None):
        roles = path / ROLES
        text = read(roles).replace("\nreviewer:\n", f"\nreviewer:\n  host: {host}\n")
        if session is not None:
            text += f"herdr_session: {session}\n"
        roles.write_text(text)

    def test_start_01(self):
        """missing roles.yaml stops before opening anything"""
        path = self.project("noroles", "s0", use=False)
        (path / ROLES).unlink()
        self.reject(self.start(path), "0", "roles.yaml")

    def test_start_02(self):
        """unknown change stops without a worktree or session"""
        self.reject(self.start(self.main, change="no-such-change"))
        self.assertFalse(Path(f"{self.main}-no-such-change").is_dir())

    def test_start_03(self):
        """missing feature branch stops"""
        (self.main / "openspec/changes/no-branch").mkdir()
        self.reject(self.start(self.main, change="no-branch"), "0", "feature/no-branch")

    def test_start_04(self):
        """a change committed only on its feature branch can be started"""
        path = self.box.tmp / "start-branch-only"
        self.box.new_repo(path)
        self.box.git(path, "switch", "-q", "-c", "feature/add-export")
        self.write_branch_change(path, "plan")
        self.box.git(path, "switch", "-q", "main")
        self.box.use_project(path)
        self.box.fresh_state("s1b")
        out = self.start(path)
        self.assertEqual((out.returncode, self.box.created()), (0, "1"), out.stdout)
        self.assertTrue((self.wt(path) / "openspec/changes/add-export").is_dir(), out.stdout)

    def test_start_05(self):
        """a change missing from its feature branch is refused"""
        path = self.box.tmp / "start-main-only"
        self.box.new_repo(path)
        self.box.git(path, "branch", "feature/add-export")
        self.write_branch_change(path, "change-on-main")
        self.box.use_project(path)
        self.box.fresh_state("s1c")
        self.reject(self.start(path), "0", "feature/add-export")
        self.assertFalse(self.wt(path).is_dir())

    def test_start_06(self):
        """default opens the implementer in a new worktree and keeps the main worktree on main"""
        self.box.use_project(self.main)
        self.box.fresh_state("s1")
        out = self.start(self.main)
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertTrue(self.worktree.is_dir(), out.stdout)
        self.assertEqual(self.box.git(self.worktree, "branch", "--show-current"), "feature/add-export")
        self.assertEqual(self.box.git(self.main, "branch", "--show-current"), "main")

    def test_start_07(self):
        """only the implementer is opened, with explicit model, effort and pinned name"""
        data = self.created()
        agent = data["agent"]
        opts = agent["options"]
        self.assertEqual((self.box.created(), data["placement"]["path"], data.get("customName"),
                         agent.get("agentName"), opts.get("model"), opts.get("effort")),
                         ("1", str(self.worktree), "claude - impl - add-export", "claude", "opus", "high"))

    def test_start_08(self):
        """implementer prompt is the built-in implement prompt followed by the engineer's instructions"""
        goal = self.created()["goal"]
        self.assertTrue(goal.startswith("/openspec-apply-change add-export。"), goal)
        self.assertTrue(goal.endswith(" " + kvfile.load(str(SKILL / "roles.example.yaml")).value("engineer.instructions")), goal)
        self.assertTrue(WRITE_ARG in goal)

    def test_start_09(self):
        """implementer prompt names its launch tool and template model and points to the skill's trailer rules"""
        goal = self.created()["goal"]
        self.assertIn("啟動時的工具是 Claude Code、範本 model 是 opus", goal)
        self.assertIn("依所用 skill 的 trailer 規則", goal)
        self.assertFalse(grep(goal, "handoff-author|SESSION-ID|## Author|author_file", extended=True), goal)

    def test_start_10(self):
        """loop.yaml records the implementer, the default workflow's stages and the templates"""
        self.assertTrue((self.worktree / LOOP).is_file())
        expected = {"change": "add-export", "workflow": "coding-review-flow", "stage_implement.next": "review",
                    "stage_implement.max_round": "3", "stage_review.next": "end", "stage_review.failure": "implement",
                    "stage_finish.next": "end", "implementer.session": "sess-1",
                    "implementer.worktree": str(self.worktree), "reviewer.session": "",
                    "review_template.model": "gpt-6.2-sol", "finish_template.harness": "codex",
                    "review_template.worktree": "shared", "finish_template.worktree": "shared"}
        self.assertEqual({key: self.config(self.worktree, key) for key in expected}, expected)
        kv = kvfile.load(str(self.worktree / LOOP))
        self.assertEqual([kv.get(k) for k in ("max_rounds", "finish.trigger", "stage_review.max_round")], [None] * 3)

    def test_start_11(self):
        """a new loop has no finish.delivery key"""
        self.assertIsNone(kvfile.load(str(self.worktree / LOOP)).get("finish.delivery"))

    def test_start_12(self):
        """branch already in another worktree stops and names it"""
        self.reject(self.start(self.main), "1", str(self.worktree))

    def test_start_13(self):
        """--worktree here uses the current checkout on the feature branch"""
        path = self.project("here", "s2")
        self.box.git(path, "switch", "-q", "feature/add-export")
        out = self.start(path, "--worktree", "here")
        self.assertEqual((out.returncode, self.config(path, "implementer.worktree")), (0, str(path)), out.stdout)
        self.assertFalse(grep(self.box.git(path, "worktree", "list"), "-add-export"))

    def test_start_14(self):
        """--worktree here refuses a checkout on another branch"""
        path = self.project("here-main", "s3")
        self.reject(self.start(path, "--worktree", "here"))

    def test_start_15(self):
        """template without model is refused"""
        path = self.project("nomodel", "s4")
        roles = path / ROLES
        roles.write_text("\n".join(grep(read(roles).rstrip("\n"), "^  model: opus$", invert=True)) + "\n")
        self.reject(self.start(path), "0", "model")

    def test_start_16(self):
        """unknown worktree mode on the review stage is refused and allowed values named"""
        path = self.project("badmode", "s5")
        self.workflows(path, read(SKILL / "workflows.example.yaml").replace(
            "    role: reviewer\n", "    role: reviewer\n    worktree: separate\n", 1))
        self.reject(self.start(path), "0", "shared", "new")
        self.assertFalse(self.wt(path).is_dir())

    def test_start_17(self):
        """start refuses a legacy finish delivery before opening a session or worktree"""
        self.legacy("delivery")

    def test_start_18(self):
        """start refuses a legacy finish prompt before opening a session or worktree"""
        self.legacy("prompt")

    def test_start_19(self):
        """start refuses a legacy finish name before opening a session or worktree"""
        self.legacy("name")

    def test_start_20(self):
        """a profile on a Claude template is refused"""
        path = self.project("claude-profile", "s5p")
        roles = path / ROLES
        roles.write_text(read(roles).replace("\nengineer:\n", "\nengineer:\n  profile: handoff-net\n"))
        self.reject(self.start(path), "0", "profile")

    def test_start_21(self):
        """a finish profile is copied into loop.yaml"""
        path = self.project("finish-profile", "s5q")
        roles = path / ROLES
        roles.write_text(read(roles).replace("\ncloser:\n", "\ncloser:\n  profile: handoff-net\n"))
        out = self.start(path)
        self.assertEqual((out.returncode, self.config(self.wt(path), "finish_template.profile")), (0, "handoff-net"), out.stdout)

    def test_start_22(self):
        """per-loop overrides are recorded in loop.yaml and roles.yaml is unchanged"""
        path = self.project("override", "s6")
        type(self).override_worktree = self.wt(path)
        before = read(path / ROLES)
        out = self.start(path, "--impl", "codex:gpt-x:low", "--review", "claude:sonnet:max", "--workflow", "coding-auto-flow")
        agent = self.created()["agent"]
        opts = agent["options"]
        self.assertEqual((out.returncode, agent.get("agentName"), opts.get("model"), opts.get("reasoning_effort")),
                         (0, "codex", "gpt-x", "low"), out.stdout)
        keys = ("review_template.harness", "review_template.model", "review_template.effort", "workflow", "stage_review.next")
        self.assertEqual([self.config(self.override_worktree, key) for key in keys],
                         ["claude", "sonnet", "max", "coding-auto-flow", "finish"])
        self.assertEqual(read(path / ROLES), before, out.stdout)

    def test_start_23(self):
        """an override that changes the tool rewrites the skill call and session name"""
        path = self.override_worktree
        data = self.created()
        self.assertTrue(self.config(path, "review_template.prompt").startswith("/change-impl-review {change}"))
        self.assertEqual(self.config(path, "review_template.name"), "claude - review - {change}")
        self.assertEqual(data.get("customName"), "codex - impl - add-export")
        self.assertTrue(data["goal"].startswith("$openspec-apply-change add-export"))

    def test_start_24(self):
        """a Codex implement override opens with $git-commit-writer and the change's subject"""
        goal = self.created()["goal"]
        self.assertIsInstance(goal, str)
        self.assertIn(" $git-commit-writer ", goal)
        self.assertNotIn(" /git-commit-writer ", goal)
        self.assertIn("subject=feat(add-export): <摘要>", goal)

    def test_start_25(self):
        """an override that keeps the tool keeps the prompt and session name"""
        path = self.project("same-tool", "s6s")
        self.start(path, "--review", "codex:gpt-6.1-terra:high")
        worktree = self.wt(path)
        self.assertEqual(self.config(worktree, "review_template.model"), "gpt-6.1-terra")
        self.assertTrue(self.config(worktree, "review_template.prompt").startswith("$change-impl-review {change}"))
        self.assertEqual(self.config(worktree, "review_template.name"), "codex - review - {change}")

    def test_start_26(self):
        """an existing reviewer session is recorded and not reopened"""
        path = self.project("reuse", "s7")
        type(self).reuse = self.wt(path)
        out = self.start(path, "--reviewer-session", "rev-9")
        self.assertEqual((out.returncode, self.config(self.reuse, "reviewer.session"), self.box.created()),
                         (0, "rev-9", "1"), out.stdout)

    def test_start_27(self):
        """a reused reviewer's round 1 message names the loop round, the report directory and the handoff writer"""
        self.route_record(self.reuse)
        message = "\n".join(grep(self.box.msgs(), "^rev-9\t"))
        for part in ("第 1 輪", f"{self.reuse}/.agent-handoff/add-export/reviews/",
                     WRITE_ARG, "交接迴圈"):
            self.assertIn(part, message)
        self.assertNotIn("PR", message)

    def test_start_28(self):
        """a Claude Code reviewer with the built-in review prompt opens with /change-impl-review, the report directory and --report"""
        path = self.project("claude-review", "s7c")
        roles = path / ROLES
        text = read(roles)
        start = text.index("\nreviewer:\n")
        stop = text.index("\n\n", start + 1)
        section = text[start:stop].replace("harness: codex", "harness: claude").replace("model: gpt-6.2-sol", "model: opus")
        section = section.replace('name: "codex - review', 'name: "claude - review')
        roles.write_text(text[:start] + section + text[stop:])
        self.start(path)
        self.route_record(self.wt(path))
        data = self.created(2)
        goal = data["goal"]
        self.assertTrue(goal.startswith("/change-impl-review add-export"), goal)
        self.assertIn(".agent-handoff/add-export/reviews/", goal)
        self.assertIn("--report", goal)
        self.assertEqual(data["agent"].get("agentName"), "claude", goal)

    def test_start_29(self):
        """the example review template opens round 1 with the report directory, writer, --report and the handed-over commit"""
        path = self.project("example-review", "s7e")
        self.start(path)
        head = self.route_record(self.wt(path))
        goal = self.created(2)["goal"]
        for part in (".agent-handoff/add-export/reviews/",
                     WRITE_ARG + " --change add-export --role review",
                     "--report", f"commit {head}", "$change-impl-review add-export"):
            self.assertIn(part, goal)

    def test_start_30(self):
        """an unknown reviewer session is refused"""
        path = self.project("reuse-missing", "s8")
        self.reject(self.start(path, "--reviewer-session", "missing-1"))

    def test_start_31(self):
        """roles that each set host: xirp all record host xirp"""
        for role in ("implement", "review", "finish"):
            self.assertEqual(self.config(self.worktree, f"{role}_template.host"), "xirp")

    def test_start_32(self):
        """a role that sets host: herdr records it, and the implementer still opens through Xirp"""
        path = self.project("host-review", "s9")
        type(self).mixed_host = self.wt(path)
        self.host_roles(path, "herdr", "work")
        out = self.start(path)
        self.assertEqual((out.returncode, self.box.created()), (0, "1"), out.stdout)
        keys = ("implement_template.host", "review_template.host", "implementer.session")
        self.assertEqual([self.config(self.mixed_host, key) for key in keys], ["xirp", "herdr", "sess-1"], out.stdout)
        self.assertNotIn("agent start", self.box.herdr_calls(), out.stdout)

    def test_start_33(self):
        """outside herdr the herdr role uses herdr_session from roles.yaml"""
        self.assertEqual(self.config(self.mixed_host, "reviewer.herdr_session"), "work")

    def test_start_34(self):
        """inside a herdr pane the herdr role uses the pane's session"""
        path = self.project("host-pane", "s10")
        self.host_roles(path, "herdr", "work")
        self.start(path, env={"HERDR_ENV": "1", "HERDR_SESSION": "dev"})
        self.assertEqual(self.config(self.wt(path), "reviewer.herdr_session"), "dev")

    def test_start_35(self):
        """without herdr_session the herdr role uses the default session"""
        path = self.project("host-default", "s11")
        self.host_roles(path, "herdr")
        self.start(path)
        self.assertEqual(self.config(self.wt(path), "reviewer.herdr_session"), "default")

    def test_start_36(self):
        """an unknown host is refused, naming the role and the accepted hosts, and nothing opens"""
        path = self.project("host-tmux", "s12")
        self.host_roles(path, "tmux")
        self.reject(self.start(path), "0", "review", "xirp, herdr, herdr-app")
        self.assertFalse(self.wt(path).is_dir())
        calls = self.box.herdr_calls()
        self.assertFalse(calls and grep(calls, r"status\|integration\|version", invert=True), calls)

    def test_start_37(self):
        """the full feature branch name starts the same loop as the change id"""
        path = self.project("branch-arg", "s13")
        out = self.start(path, change="feature/add-export")
        self.assertEqual((out.returncode, self.box.created()), (0, "1"), out.stdout)
        self.assertEqual(self.box.git(self.wt(path), "branch", "--show-current"), "feature/add-export")
        self.assertEqual(self.config(self.wt(path), "change"), "add-export")

    def test_start_38(self):
        """another branch prefix or a nested name is refused before anything is created"""
        path = self.project("branch-bad", "s14")
        for arg in ("fix/add-export", "feature/a/b", "feature/"):
            with self.subTest(arg=arg):
                self.reject(self.start(path, change=arg))
                self.assertFalse(self.wt(path).is_dir())
                self.assertFalse((path / ".agent-handoff/add-export").exists())
        self.assertIn("feature/<change-id>", self.start(path, change="fix/add-export").stdout)

    def test_start_39(self):
        """finish, role and doctor take feature/<change-id> as the change id and refuse other prefixes"""
        calls = {"finish": (self.box.finish_in, ()), "role": (self.box.role_in, ("review", "--worktree", "new")),
                 "doctor": (self.box.doctor_in, ())}
        for name, (run, rest) in calls.items():
            with self.subTest(command=name):
                found = run(self.main, "feature/no-loop", *rest, stderr=subprocess.STDOUT)
                self.assertNotEqual(found.returncode, 0, found.stdout)
                self.assertIn("no loop for 'no-loop'", found.stdout)
                refused = run(self.main, "fix/no-loop", *rest, stderr=subprocess.STDOUT)
                self.assertNotEqual(refused.returncode, 0, refused.stdout)
                self.assertIn("feature/<change-id>", refused.stdout)


class WorkflowStartCases(unittest.TestCase):
    """handoff-start --workflow (agent-handoff-workflows)"""

    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.addClassCleanup(cls.box.close)
        cls.example = read(SKILL / "workflows.example.yaml")

    project, start, reject, config, workflows = (StartCases.project, StartCases.start, StartCases.reject,
                                                 StartCases.config, StartCases.workflows)
    wt = staticmethod(StartCases.wt)

    def created(self, number=1):
        return json.loads(read(self.box.state / f"create-{number}.json"))

    def test_default_from_file(self):
        """the file's default workflow is recorded when --workflow is not given"""
        path = self.project("wf-default", "w1")
        self.workflows(path, self.example.replace("default: coding-review-flow", "default: coding-auto-flow"))
        out = self.start(path)
        self.assertEqual((out.returncode, self.config(self.wt(path), "workflow"),
                          self.config(self.wt(path), "stage_review.next")), (0, "coding-auto-flow", "finish"), out.stdout)

    def test_named_workflow(self):
        """--workflow selects a built-in workflow"""
        path = self.project("wf-named", "w2")
        out = self.start(path, "--workflow", "coding-auto-flow")
        self.assertEqual((out.returncode, self.config(self.wt(path), "workflow")), (0, "coding-auto-flow"), out.stdout)

    def test_unknown_workflow(self):
        """an unknown workflow lists the defined ones and opens nothing"""
        path = self.project("wf-unknown", "w3")
        out = self.start(path, "--workflow", "nightly")
        self.reject(out, "0", "nightly", "coding-review-flow, coding-auto-flow")
        self.assertFalse(self.wt(path).is_dir())

    def test_file_replaces_builtin(self):
        """with a project file, a built-in workflow it does not define is unknown"""
        path = self.project("wf-replace", "w4")
        self.workflows(path, self.example.split("\ncoding-auto-flow:")[0])
        self.reject(self.start(path, "--workflow", "coding-auto-flow"), "0", "coding-auto-flow")
        self.assertFalse(self.wt(path).is_dir())

    def test_without_finish_stage(self):
        """a loop from a workflow without finish: no finish template, doctor checks only the recorded roles, the pass
        notice gives only the cleanup command, and handoff-finish and handoff-set finish refuse it"""
        path = self.project("wf-two", "w8")
        self.workflows(path, self.example.split("\ncoding-auto-flow:")[0].split("  finish:\n")[0])
        out = self.start(path)
        wt = self.wt(path)
        self.assertEqual(out.returncode, 0, out.stdout)
        loop = read(wt / LOOP)
        self.assertNotIn("finish_template", loop)
        self.assertNotIn("stage_finish", loop)
        doctor = self.box.doctor_in(wt, "add-export", stderr=subprocess.STDOUT)
        self.assertEqual(doctor.returncode, 0, doctor.stdout)
        self.assertNotIn("finish", doctor.stdout)
        self.box.wrpt(wt)
        self.box.commit_in(wt, "impl")
        self.box.hw(wt, "--role", "implement", "--status", "done", "--head", "HEAD").check_returncode()
        self.box.route_in(wt)
        self.box.hw(wt, "--role", "review", "--status", "done", "--verdict", "pass", "--head", "HEAD",
                    "--report", "r.md").check_returncode()
        self.box.route_in(wt)
        notice = json.loads(self.box.last_notice_line())
        self.assertIn("handoff-cleanup add-export --yes", notice["next"])
        self.assertNotIn("handoff-finish", notice["next"])
        for result in (self.box.finish_in(wt, "add-export", stderr=subprocess.STDOUT),
                       self.box.role_in(wt, "add-export", "finish", "codex:gpt-6.2-sol:high", stderr=subprocess.STDOUT)):
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn("no finish stage", result.stdout)

    def test_unsupported_workflow(self):
        """a stage the engine does not support is refused before anything opens"""
        path = self.project("wf-deploy", "w5")
        self.workflows(path, self.example.replace("  finish:\n", "  deploy:\n    role: finish\n  finish:\n", 1))
        self.reject(self.start(path), "0", "deploy", "implement, review, and finish")
        self.assertFalse(self.wt(path).is_dir())

    def test_finish_option_removed(self):
        """--finish is refused, naming --workflow coding-auto-flow"""
        path = self.project("wf-finish", "w6")
        self.reject(self.start(path, "--finish", "auto"), "0", "--finish", "--workflow coding-auto-flow")
        self.assertFalse(self.wt(path).is_dir())

    def test_design_option_removed(self):
        """--design is refused, naming --workflow design-review-flow"""
        path = self.project("wf-design", "w7")
        self.reject(self.start(path, "--design"), "0", "--design", "--workflow design-review-flow")
        self.assertFalse(self.wt(path).is_dir())

    def test_moved_settings_refused(self):
        """roles.yaml still setting max_rounds, a trigger or a role worktree is refused with the new place"""
        cases = [("max_rounds", "max_rounds: 10\n", ("max_rounds", "max_round", "implement stage")),
                 ("trigger", None, ("closer.trigger", "--workflow coding-auto-flow")),
                 ("worktree", None, ("reviewer.worktree", "review or finish stage", "workflows.yaml"))]
        for name, top, phrases in cases:
            with self.subTest(name):
                path = self.project(f"wf-moved-{name}", f"w8{name}")
                roles = path / ROLES
                text = read(roles)
                if top:
                    text = top + text
                elif name == "trigger":
                    text = text.replace("\ncloser:\n", "\ncloser:\n  trigger: auto\n")
                else:
                    text = text.replace("\nreviewer:\n", "\nreviewer:\n  worktree: new\n")
                roles.write_text(text)
                self.reject(self.start(path), "0", *phrases)
                self.assertFalse(self.wt(path).is_dir())

    def test_custom_role_and_stage_name(self):
        """a stage names a custom role, and a stage name overrides the role's session name"""
        path = self.project("wf-custom", "w9")
        roles = path / ROLES
        roles.write_text(read(roles).replace("\nengineer:\n", "\nbuilder:\n").replace('"claude - impl - {change}"',
                                                                                           '"claude - eng - {change}"'))
        self.workflows(path, self.example.replace("    role: engineer\n", "    role: builder\n", 1).replace(
            "    role: reviewer\n", '    role: reviewer\n    name: "codex - check - {change}"\n    worktree: new\n', 1))
        out = self.start(path)
        self.assertEqual((out.returncode, self.created().get("customName")), (0, "claude - eng - add-export"), out.stdout)
        keys = ("implement_template.name", "review_template.name", "review_template.worktree")
        self.assertEqual([self.config(self.wt(path), k) for k in keys],
                         ["claude - eng - {change}", "codex - check - {change}", "new"])

    def test_dotted_role_name(self):
        """a role section named with a dot opens with its whole template (codex-add-handoff-workflows-r01/F-03)"""
        path = self.project("wf-dotted", "w11")
        roles = path / ROLES
        roles.write_text(read(roles).replace("\nengineer:\n", "\nclaude.impl:\n"))
        self.workflows(path, self.example.replace("    role: engineer\n", "    role: claude.impl\n", 1))
        out = self.start(path)
        self.assertEqual((out.returncode, self.config(self.wt(path), "implement_template.model")), (0, "opus"), out.stdout)

    def test_stage_name_keeps_delivery_check(self):
        """a stage name override does not hide {delivery} in the finish role's name (codex-add-handoff-workflows-r01/F-04)"""
        path = self.project("wf-delivery", "w12")
        roles = path / ROLES
        roles.write_text(read(roles).replace('"codex - finish - {change}"', '"codex - finish - {change} {delivery}"'))
        self.workflows(path, self.example.replace("    role: closer\n", '    role: closer\n    name: "c - f - {change}"\n'))
        self.reject(self.start(path), "0", "{delivery} from closer.name")
        self.assertFalse(self.wt(path).is_dir())
        doctor = self.box.doctor_in(path, stderr=subprocess.STDOUT)
        self.assertNotEqual(doctor.returncode, 0, doctor.stdout)
        self.assertTrue(grep(doctor.stdout, "^fail role finish: finish.delivery was removed"), doctor.stdout)

    def test_role_prompt_refused(self):
        """a role that still sets prompt is refused before anything opens, and doctor fails with the same message"""
        path = self.project("wf-prompt", "w13")
        self.box.lset(path / ROLES, "reviewer.prompt", '"$change-impl-review {change}"')
        out = self.start(path)
        self.reject(out, "0", "reviewer.prompt", "reviewer.instructions", "workflows.yaml")
        self.assertFalse(self.wt(path).is_dir())
        message = out.stdout.strip().split("handoff-start: ", 1)[1]
        doctor = self.box.doctor_in(path, stderr=subprocess.STDOUT)
        self.assertNotEqual(doctor.returncode, 0, doctor.stdout)
        self.assertIn("fail role " + message, doctor.stdout)

    def test_missing_role(self):
        """a stage naming a role roles.yaml does not define is refused, naming the stage and the role"""
        path = self.project("wf-norole", "w10")
        self.workflows(path, self.example.replace("    role: closer\n", "    role: builder\n", 1))
        self.reject(self.start(path), "0", "finish", "builder")
