import json
import os
import re
import shutil
import subprocess
import unittest
from pathlib import Path
from types import SimpleNamespace

from handoffcases import FAKES, ROOT, Sandbox, grep, jq_c, read, role_hosts
from handoff_runtime import kvfile, workflows
from loopfixture import IMPLEMENT_DONE, PI_ENV, REVIEW_PASS, Fixture

HANDOFF = ".agent-handoff/add-export"
TRUST = ".pi/agent/trust.json"
SETTINGS = ".pi/settings.json"
MODEL = "gpt-6.2-sol"
PROVIDER = "openai-codex"
PI_OVERRIDE = f"pi:{PROVIDER}/{MODEL}:high:subscription"
PI_SETTINGS = {"defaultModel": MODEL, "defaultProvider": PROVIDER, "defaultThinkingLevel": "high"}
PI_TEMPLATE = {"harness": "pi", "provider": PROVIDER, "model": MODEL, "effort": "high", "billing": "subscription"}


# The built-in workflows' role for each stage.
ROLE_OF = {"implement": "engineer", "review": "reviewer", "finish": "closer"}


def role_block(section, harness, model, effort, **options):
    """The roles.yaml block of the role the built-in workflows give stage section."""
    lines = [f"{ROLE_OF[section]}:", f"  harness: {harness}", f"  model: {model}", f"  effort: {effort}",
             f'  name: "{harness} - {section} - {{change}}"', '  instructions: "do {change} {author}"']
    return "\n".join([*lines, *(f"  {key}: {value}" for key, value in options.items())])


PI_IMPL = role_block("implement", "pi", MODEL, "high", provider=PROVIDER, billing="subscription")
CX_IMPL = role_block("implement", "codex", "gpt-6.1-sol", "high")
CX_REV = role_block("review", "codex", "gpt-6.1-sol", "high", worktree="shared")
CX_FIN = role_block("finish", "codex", "gpt-5.6-terra", "medium", worktree="shared")
PI_REV_SHARED = role_block("review", "pi", MODEL, "high", worktree="shared", provider=PROVIDER, billing="subscription")
PI_REV_NEW = role_block("review", "pi", MODEL, "high", worktree="new", provider=PROVIDER, billing="subscription")


class PiTriggerCases(unittest.TestCase):
    def test_executes_trust_and_route_entries_with_python3(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js with TypeScript support is required for the fake Pi trigger")
        box = Sandbox()
        self.addCleanup(box.close)
        node_args = [node, "--experimental-strip-types"]
        probe = box.run([*node_args, "-e", ""], stderr=subprocess.STDOUT)
        if probe.returncode:
            self.skipTest("Node.js does not support stripping TypeScript types")
        script = """
import { pathToFileURL } from "node:url";
const { default: register } = await import(pathToFileURL(process.argv[1]));
const events = {};
const calls = [];
register({
  on: (event, handler) => { events[event] = handler; },
  exec: async (program, args) => { calls.push([program, args]); return { code: 0 }; },
});
const cwd = process.argv[2];
const trust = await events.project_trust({ cwd });
await events.agent_settled({}, { cwd, sessionManager: { getSessionId: () => "pi-1" } });
console.log(JSON.stringify({ trust, calls }));
"""
        result = box.run(
            [*node_args, "--input-type=module", "-e", script, ROOT / "scripts/handoff/pi/wk-handoff.ts", box.tmp],
            env={"PI_SUBAGENT_PARENT_SESSION": None}, stderr=subprocess.PIPE, check=True,
        )
        data = json.loads(result.stdout)
        self.assertEqual(data["trust"], {"trusted": "yes"})
        self.assertEqual(len(data["calls"]), 2)
        directory = box.home / ".config/wk-workflow/handoff"
        trust, route = data["calls"]
        with self.subTest(entry="handoff-pi-trust"):
            self.assertEqual(trust, ["python3", [str(directory / "handoff-pi-trust"), str(box.tmp)]])
        with self.subTest(entry="handoff-route"):
            program, args = route
            self.assertEqual(program, "bash")
            self.assertEqual(args[:3], ["-c", 'printf "%s" "$1" | python3 "$2"', "wk-handoff"])
            self.assertEqual(json.loads(args[3]), {"hook_event_name": "Stop", "cwd": str(box.tmp), "session_id": "pi-1"})
            self.assertEqual(args[4:], [str(directory / "handoff-route")])


class PiCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.box = Fixture()
        cls.addClassCleanup(cls.box.close)
        cls.box.pi_state("base")
        cls.state = SimpleNamespace(project_number=0, loop_number=0)

    def project(self, implement=CX_IMPL, review=CX_REV, finish=CX_FIN):
        s = self.state
        s.project_number += 1
        n = s.project_number
        s.project = self.box.tmp / f"pi-p{n}"
        s.work = Path(f"{s.project}-add-export")
        self.box.new_project(s.project)
        self.box.use_project(s.project)
        self.box.fresh_state(f"pip{n}")
        roles = s.project / ".agent-handoff/roles.yaml"
        # A role block's worktree is a setting of its workflow stage.
        blocks = []
        for block in (implement, review, finish):
            m = re.search(r"^  worktree: (.*)\n?", block, flags=re.M)
            if m:
                block = block[:m.start()] + block[m.end():]
                stage = {role: stage for stage, role in ROLE_OF.items()}[block.split(":", 1)[0]]
                self.box.stage_set(s.project, stage, "worktree", m.group(1))
            blocks.append(block.rstrip("\n"))
        roles.write_text(role_hosts("\n\n".join(blocks) + "\n\n", "xirp"), encoding="utf-8")
        s.home = self.box.pi_home(f"p{n}", s.project)

    def launch(self, *args, stderr=subprocess.STDOUT):
        s = self.state
        return self.box.start_in(s.project, "add-export", *args, env={"HOME": s.home}, stderr=stderr)

    def refused(self, result, pattern=None, *, fixed=False):
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.box.created(), "0", result.stdout)
        self.assertFalse(self.state.work.is_dir(), result.stdout)
        if pattern is not None:
            self.assertTrue(grep(result.stdout, pattern, fixed=fixed), result.stdout)

    def create(self, number=1):
        return json.loads(read(self.box.state / f"create-{number}.json"))

    def loop_file(self, directory):
        return directory / HANDOFF / "loop.yaml"

    def values(self, path, *keys):
        kv = kvfile.load(str(path))
        return tuple(kv.value(key) for key in keys)

    def new_trust_worktree(self, suffix, listed=None):
        main = self.state.trust_repo
        work = Path(f"{main}-{suffix}")
        self.box.git(main, "worktree", "add", "-q", "--detach", work)
        self.write_trust_loop(work, listed or work)
        return work

    def write_trust_loop(self, directory, listed):
        loop = self.loop_file(directory)
        loop.parent.mkdir(parents=True)
        loop.write_text(f"change: add-export\nimplementer:\n  worktree: {listed}\n", encoding="utf-8")

    def trust_status(self, home, directory):
        return self.box.run_entry("pi-trust", self.box.tmp, (directory,), {"HOME": home},
                                  stderr=subprocess.DEVNULL).returncode

    @property
    def credentials(self):
        return Path(self.box.env["FAKE_PI_DIR"])

    def auth(self, provider, auth_type):
        value = {"status": "ready", "provider": provider, "authType": auth_type, "token": "tok-SECRET-1"}
        (self.credentials / f"auth-{provider}.json").write_text(json.dumps(value) + "\n", encoding="utf-8")

    def pi_write(self, directory, args=IMPLEMENT_DONE, **overrides):
        return self.box.hw(directory, *args, env={"PATH": self.box.fake_path, **PI_ENV, **overrides})

    def records(self, directory):
        return sorted((directory / HANDOFF).glob("[0-9][0-9]-implement.yaml"))

    def pi_loop(self, section, prefix, *, mode="shared"):
        s = self.state
        s.loop_number += 1
        suffix = f"{prefix}{s.loop_number}"
        s.loop_repo = directory = self.box.tmp / f"pi-{suffix}"
        self.box.new_loop(directory, mode)
        self.box.use_project(directory)
        self.box.fresh_state(f"pi{suffix}")
        self.box.pi_state(suffix)
        s.home = self.box.pi_home(suffix, directory)
        self.box.pi_template(directory, section)
        return directory

    def implementation_loop(self):
        directory = self.pi_loop("implement_template", "l")
        loop = self.loop_file(directory)
        self.box.lset(loop, "implement_template.name", "pi-impl")
        self.box.lset(loop, "implement_template.prompt", "x")
        return directory

    def proute(self, directory):
        return self.box.route_in(directory, env={"HOME": self.state.home})

    def mismatch(self, directory, detail):
        self.proute(directory)
        first = self.box.ncount()
        self.proute(directory)
        diagnostic = self.box.jl()
        self.assertEqual(self.box.kinds(), "attention", diagnostic)
        self.assertEqual(self.box.created(), "0", diagnostic)
        self.assertEqual(self.box.msgs(), "", diagnostic)
        self.assertEqual(self.box.ncount(), first, diagnostic)
        self.assertTrue(self.box.routed(directory, "01-implement.yaml"), diagnostic)
        self.assertTrue(self.box.jt(lambda event: isinstance(got := event.get("detail"), str) and detail in got),
                        diagnostic)

    def agent_label(self):
        line = self.box.last_notice_line()
        return json.loads(line).get("agent") if line.strip() else ""

    def reviewer_loop(self):
        directory = self.pi_loop("review_template", "r")
        self.box.hw(directory, *IMPLEMENT_DONE)
        return directory

    def exclude(self, directory, path):
        exclude = Path(self.box.git(directory, "rev-parse", "--path-format=absolute", "--git-path", "info/exclude"))
        exclude.parent.mkdir(parents=True, exist_ok=True)
        with exclude.open("a", encoding="utf-8") as stream:
            stream.write(f"/{path}\n")

    def settings(self, directory, text):
        settings = directory / SETTINGS
        settings.parent.mkdir(parents=True, exist_ok=True)
        settings.write_text(text + "\n", encoding="utf-8")
        return settings

    def finish(self, directory):
        return self.box.finish_in(directory, "add-export", env={"HOME": self.state.home}, stderr=subprocess.STDOUT)

    def runtime_install(self, home):
        return self.box.run(["bash", ROOT / "scripts/handoff/install.sh"],
                            env={"HOME": home}, stderr=subprocess.STDOUT)

    def passing_loop(self, *, new_finish=False, write=True, **identity):
        directory = self.pi_loop("review_template", "pf")
        self.box.rpt(directory)
        self.box.hw(directory, *IMPLEMENT_DONE)
        if new_finish:
            self.box.pi_template(directory, "finish_template")
            self.box.lset(self.loop_file(directory), "finish_template.worktree", "new")
        if write:
            self.pi_write(directory, REVIEW_PASS, **identity)
        return directory

    def run_here(self, implement):
        self.project(implement)
        self.box.git(self.state.project, "switch", "-q", "feature/add-export")
        return self.state.project

    def clean(self, directory, *args, pi_home=True):
        env = {"HOME": self.state.home} if pi_home else None
        return self.box.hclean(directory, "add-export", *args, env=env, stderr=subprocess.STDOUT)

    def review_template(self, path, *keys):
        return self.values(self.loop_file(path), *(f"review_template.{key}" for key in keys))

    def role(self, role, *args, **env):
        s = self.state
        return self.box.role_in(s.work, "add-export", role, *args, env={"HOME": s.home, **env},
                                stderr=subprocess.STDOUT)

    def open_reviewer(self, *, review=CX_REV, finish=CX_FIN, tracked_pi=False, skipped_pi=False):
        self.project(review=review, finish=finish)
        self.launch()
        work = self.state.work
        if tracked_pi:
            self.settings(work, '{"defaultModel":"mine"}')
            self.box.git(work, "add", "-f", SETTINGS)
            self.box.git(work, "commit", "-qm", "own pi settings")
            if skipped_pi:
                self.box.git(work, "update-index", "--skip-worktree", SETTINGS)
                (work / SETTINGS).unlink()
                (work / ".pi").rmdir()
        self.box.commit_in(work, "impl")
        self.box.hw(work, *IMPLEMENT_DONE)
        self.proute(work)
        return work

    def changes_record(self, directory):
        self.box.wrpt(directory)
        self.box.hw(directory, "--role", "review", "--status", "failure",
                    "--head", "HEAD", "--report", "r.md")

    def refused_role(self, result, before, pattern=None, *, fixed=False):
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(read(self.loop_file(self.state.work)), before, result.stdout)
        if pattern is not None:
            self.assertTrue(grep(result.stdout, pattern, fixed=fixed), result.stdout)

    def fake_xirp_error(self, *markers):
        for marker in markers:
            (self.box.state / marker).touch()

    def clear_xirp_error(self, *markers):
        for marker in markers:
            (self.box.state / marker).unlink(missing_ok=True)

    def foreground(self, work):
        self.box.run_entry("route", work, ("--foreground",),
                           {"HOME": self.state.home, "HANDOFF_NOTIFY": FAKES / "notify.py",
                            "HANDOFF_CREATE_WAIT": "2", "CLAUDE_PROJECT_DIR": work}, stderr=subprocess.DEVNULL)

    def design_roles(self, model):
        roles = f"""design_review:
  host: xirp
  worktree: shared
  harness: pi
  provider: openai-codex
  model: {model}
  effort: high
  billing: subscription
  name: "pi - design-review - {{change}}"
"""
        (self.state.design_project / ".agent-handoff/roles.yaml").write_text(roles, encoding="utf-8")

    def design_start(self):
        return self.box.dstart(self.state.design_work, env={"HOME": self.state.home}, stderr=subprocess.STDOUT)

    def design_pass(self):
        work = self.state.design_work
        self.box.wrpt(work)
        self.box.hw(work, *REVIEW_PASS)

    def test_pi_001(self):
        """a Pi template without billing is refused and names billing"""
        self.project(role_block("implement", "pi", MODEL, "high", provider=PROVIDER))
        self.refused(self.launch(), "billing", fixed=True)

    def test_pi_002(self):
        """an unknown billing value is refused and names subscription and api"""
        self.project(role_block("implement", "pi", MODEL, "high", provider=PROVIDER, billing="free"))
        self.refused(self.launch(), "subscription or api", fixed=True)

    def test_pi_003(self):
        """an effort that is not a Pi thinking level is refused"""
        self.project(role_block("implement", "pi", MODEL, "ultra", provider=PROVIDER, billing="subscription"))
        self.refused(self.launch(), "off, minimal, low, medium, high, xhigh, max", fixed=True)

    def test_pi_004(self):
        """a Codex template that sets billing is refused"""
        self.project(review=role_block("review", "codex", "gpt-6.1-sol", "high", worktree="shared", billing="api"))
        self.refused(self.launch(), "billing", fixed=True)

    def test_pi_005(self):
        """a gemini harness is refused and names claude, codex, pi and agy"""
        self.project(role_block("implement", "gemini", "gemini-3", "high"))
        self.refused(self.launch(), "claude, codex, pi, agy", fixed=True)

    def test_pi_006(self):
        """a Pi model with a provider/ prefix is refused"""
        self.project(role_block("implement", "pi", f"{PROVIDER}/{MODEL}", "high", provider=PROVIDER, billing="subscription"))
        self.refused(self.launch(), "provider/", fixed=True)

    def test_pi_007(self):
        """a listed handoff worktree of a trusted repository is trusted, from any subdirectory"""
        s = self.state
        s.trust_repo = self.box.tmp / "pi-trust"
        self.box.new_repo(s.trust_repo)
        s.trust_work = self.new_trust_worktree("ok")
        (s.trust_work / "sub").mkdir()
        self.write_trust_loop(s.trust_repo, s.trust_repo)
        s.no_loop = Path(f"{s.trust_repo}-none")
        self.box.git(s.trust_repo, "worktree", "add", "-q", "--detach", s.no_loop)
        s.tracked = self.new_trust_worktree("tracked")
        self.box.git(s.tracked, "add", "-f", ".agent-handoff")
        self.box.git(s.tracked, "commit", "-qm", "tracked")
        s.other = self.new_trust_worktree("other", s.trust_work)
        s.trusted_home = self.box.pi_home("trusted", s.trust_repo)
        s.trust_before = read(s.trusted_home / TRUST)
        self.assertEqual(self.trust_status(s.trusted_home, s.trust_work), 0)
        self.assertEqual(self.trust_status(s.trusted_home, s.trust_work / "sub"), 0)

    def test_pi_008(self):
        """the main worktree is left to Pi"""
        s = self.state
        self.assertNotEqual(self.trust_status(s.trusted_home, s.trust_repo), 0)

    def test_pi_009(self):
        """a worktree without loop.yaml is left to Pi"""
        s = self.state
        self.assertNotEqual(self.trust_status(s.trusted_home, s.no_loop), 0)

    def test_pi_010(self):
        """a tracked loop.yaml does not grant trust"""
        s = self.state
        self.assertNotEqual(self.trust_status(s.trusted_home, s.tracked), 0)

    def test_pi_011(self):
        """a loop.yaml that does not list this worktree does not grant trust"""
        s = self.state
        self.assertNotEqual(self.trust_status(s.trusted_home, s.other), 0)

    def test_pi_012(self):
        """an untrusted repository's worktree is left to Pi"""
        self.assertNotEqual(self.trust_status(self.box.pi_home("none"), self.state.trust_work), 0)

    def test_pi_013(self):
        """a trusted parent of the main worktree counts"""
        s = self.state
        s.parent_home = self.box.pi_home("parent", s.trust_repo.parent)
        self.assertEqual(self.trust_status(s.parent_home, s.trust_work), 0)

    def test_pi_014(self):
        """the nearest saved decision wins"""
        s = self.state
        (s.parent_home / TRUST).write_text(json.dumps({str(s.trust_repo.parent): True, str(s.trust_repo): False}) + "\n",
                                          encoding="utf-8")
        self.assertNotEqual(self.trust_status(s.parent_home, s.trust_work), 0)

    def test_pi_015(self):
        """the trust check never edits trust.json"""
        self.assertEqual(read(self.state.trusted_home / TRUST), self.state.trust_before)

    def test_pi_016(self):
        """a finish role whose billing does not match stops before any worktree or session"""
        self.project(finish=role_block("finish", "pi", MODEL, "high", worktree="new", provider=PROVIDER, billing="api"))
        self.refused(self.launch(), "finish")
        self.assertFalse(grep(self.box.git(self.state.project, "worktree", "list"), "add-export"))

    def test_pi_017(self):
        """two Pi roles in the implementer worktree are refused, naming both"""
        self.project(PI_IMPL, PI_REV_SHARED)
        self.state.shared_refusal = self.launch()
        self.refused(self.state.shared_refusal, "implement and review", fixed=True)

    def test_pi_018(self):
        """the refusal tells the user to give the Pi role worktree: new"""
        self.assertTrue(grep(self.state.shared_refusal.stdout, "worktree: new"), self.state.shared_refusal.stdout)

    def test_pi_019(self):
        """a second Pi role with worktree: new starts"""
        self.project(PI_IMPL, PI_REV_NEW)
        result = self.launch()
        self.assertEqual((result.returncode, self.box.created()), (0, "1"), result.stdout)

    def test_pi_020(self):
        """a Pi role without the installed trigger is refused"""
        self.project(PI_IMPL)
        (self.state.home / ".pi/agent/extensions/wk-handoff.ts").unlink()
        self.refused(self.launch(), "install.sh")

    def test_pi_021(self):
        """a Pi role in an untrusted repository is refused with the /trust step"""
        self.project(PI_IMPL)
        (self.state.home / TRUST).write_text("{}\n", encoding="utf-8")
        self.refused(self.launch(), "/trust")

    def test_pi_022(self):
        """a Pi implementer is opened through Xirp with model, provider and thinking"""
        self.project(PI_IMPL)
        result = self.launch()
        self.assertEqual((result.returncode, self.box.created()), (0, "1"), result.stdout)
        agent = self.create()["agent"]
        self.assertEqual(agent["agentName"], "pi", result.stdout)
        self.assertEqual(agent["options"], {"model": MODEL, "provider": PROVIDER, "thinking": "high"})

    def test_pi_023(self):
        """the implementer worktree gets the Pi settings and stays clean"""
        work = self.state.work
        self.assertEqual(jq_c(json.loads(read(work / SETTINGS))), jq_c(PI_SETTINGS))
        self.assertEqual(self.box.git(work, "status", "--porcelain"), "")

    def test_pi_024(self):
        """loop.yaml records the implement template's harness, provider, model, effort and billing"""
        keys = tuple(f"implement_template.{key}" for key in PI_TEMPLATE)
        self.assertEqual(self.values(self.loop_file(self.state.work), *keys), tuple(PI_TEMPLATE.values()))

    def test_pi_025(self):
        """a Pi role's prompt names Pi and its template model, not handoff-author"""
        goal = self.create()["goal"]
        self.assertIn("啟動時的工具是 Pi、範本 model 是 gpt-6.2-sol", goal)
        self.assertFalse(grep(goal, "handoff-author|SESSION-ID|## Author", extended=True), goal)

    def test_pi_026(self):
        """a branch that tracks .pi/settings.json is refused before a worktree is created"""
        self.project(PI_IMPL)
        project = self.state.project
        self.box.git(project, "switch", "-q", "feature/add-export")
        self.settings(project, '{"defaultModel":"x"}')
        self.box.git(project, "add", ".pi")
        self.box.git(project, "commit", "-qm", "pi")
        self.box.git(project, "switch", "-q", "main")
        self.refused(self.launch(), "settings.json")

    def test_pi_026_task_loop(self):
        """a task loop checks its own checkout, not the feature branch of the same name (codex-handoff-task-loop-impl-r01/F-04)"""
        self.project(PI_IMPL)
        project = self.state.project
        self.box.git(project, "switch", "-q", "feature/add-export")
        self.settings(project, '{"defaultModel":"x"}')
        self.box.git(project, "add", ".pi")
        self.box.git(project, "commit", "-qm", "pi")
        self.box.git(project, "switch", "-q", "main")
        result = self.box.start_in(project, "--name", "add-export", "--prompt", "tidy", "--workflow", "coding-review-flow",
                                   env={"HOME": self.state.home},
                                   stderr=subprocess.STDOUT)
        self.assertEqual((result.returncode, self.box.created()), (0, "1"), result.stdout)

    def test_pi_027(self):
        """a matching Anthropic subscription starts with the warning on stderr"""
        self.auth("anthropic", "oauth")
        try:
            self.project(role_block("implement", "pi", "claude-opus-4-7", "high", provider="anthropic",
                                    billing="subscription"))
            result = self.launch(stderr=subprocess.PIPE)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("extra usage", result.stderr)
        finally:
            self.auth("anthropic", "api_key")

    def test_pi_028(self):
        """handoff-start opens nothing when the credential check fails (codex-pi-handoff-r03/F-04)"""
        self.project(PI_IMPL)
        control = self.credentials / "auth-rc"
        control.write_text("9\n", encoding="utf-8")
        try:
            self.refused(self.launch())
        finally:
            control.unlink()

    def test_pi_029(self):
        """handoff-start opens nothing when the credential answer cannot be parsed (codex-pi-handoff-r04/F-02)"""
        self.project(PI_IMPL)
        control = self.credentials / "auth-tail"
        control.write_text('{"status":', encoding="utf-8")
        try:
            self.refused(self.launch())
        finally:
            control.unlink()

    def test_pi_030(self):
        """a refused second start writes no Pi settings or exclude rule (codex-pi-handoff-r04/F-01)"""
        self.project()
        project = self.state.project
        self.box.git(project, "switch", "-q", "feature/add-export")
        self.launch("--worktree", "here")
        loop = self.loop_file(project)
        exclude = self.box.git(project, "rev-parse", "--path-format=absolute", "--git-path", "info/exclude")
        before = (read(loop), read(exclude))
        result = self.launch("--worktree", "here", "--impl", PI_OVERRIDE)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.box.created(), "1", result.stdout)
        self.assertFalse((project / SETTINGS).exists())
        self.assertEqual((read(loop), read(exclude)), before)
        self.assertIn("loop already exists", result.stdout)

    def test_pi_031(self):
        """a Pi override without billing shows the expected form"""
        self.project()
        result = self.launch("--review", f"pi:{PROVIDER}/{MODEL}:high")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.box.created(), "0", result.stdout)
        self.assertIn("pi:<provider>/<model>:<effort>:<billing>", result.stdout)

    def test_pi_032(self):
        """a Pi override is recorded in loop.yaml and roles.yaml is unchanged"""
        s = self.state
        roles = s.project / ".agent-handoff/roles.yaml"
        before = read(roles)
        result = self.launch("--review", PI_OVERRIDE)
        self.assertEqual(result.returncode, 0, result.stdout)
        keys = tuple(f"review_template.{key}" for key in PI_TEMPLATE)
        self.assertEqual(self.values(self.loop_file(s.work), *keys), tuple(PI_TEMPLATE.values()))
        self.assertEqual(read(roles), before)

    def test_pi_033(self):
        """a Pi override renames the session and keeps the review prompt as the stage and role give it"""
        loop = self.loop_file(self.state.work)
        name, prompt = self.values(loop, "review_template.name", "review_template.prompt")
        self.assertEqual(name, "pi - review - {change}")
        stage = workflows.load(str(self.state.project)).flows["coding-review-flow"].stages["review"].prompt
        self.assertEqual(prompt, stage + " do {change} {author}")

    def test_pi_034(self):
        """a Codex override replaces a Pi template without its provider and billing"""
        self.project(PI_IMPL)
        result = self.launch("--impl", "codex:gpt-x:low")
        self.assertEqual(result.returncode, 0, result.stdout)
        agent = self.create()["agent"]
        self.assertEqual(agent["agentName"], "codex", result.stdout)
        options = agent.get("options")
        if options is not None:
            self.assertIsInstance(options, dict)
            self.assertNotIn("provider", options)
        self.assertFalse((self.state.work / SETTINGS).exists())

    def test_pi_035(self):
        """a Pi override is verified like a template"""
        self.project(PI_IMPL)
        result = self.launch("--impl", f"pi:{PROVIDER}/{MODEL}:high:api")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.box.created(), "0", result.stdout)
        self.assertIn("implement", result.stdout)

    def test_pi_036(self):
        """a Pi model its provider does not list fails the role check, naming role, provider and model"""
        self.project(review=role_block("review", "pi", "nope-1", "high", worktree="new",
                                       provider=PROVIDER, billing="subscription"))
        s = self.state
        result = self.box.pf(s.project, s.project / ".agent-handoff/roles.yaml", "implement", "review", "finish",
                             env={"HOME": s.home})
        self.assertNotEqual(result.returncode, 0, result.stdout)
        failed_review = "\n".join(grep(result.stdout, "^fail role review"))
        self.assertIn("nope-1", failed_review, result.stdout)
        self.assertIn(PROVIDER, failed_review, result.stdout)

    def test_pi_037(self):
        """a ready Pi role passes with its verified model and Pi version"""
        self.project(review=PI_REV_NEW)
        s = self.state
        result = self.box.pf(s.project, s.project / ".agent-handoff/roles.yaml", "implement", "review", "finish",
                             env={"HOME": s.home})
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertTrue(grep(result.stdout, "^ok role review: .*openai-codex/gpt-6.2-sol"), result.stdout)
        self.assertTrue(grep(result.stdout, "^ok harness .*pi 0.80.0"), result.stdout)

    def test_pi_038(self):
        """a record written in Pi carries the session's agent identity"""
        s = self.state
        s.writer_repo = self.box.tmp / "pi-write"
        self.box.new_repo(s.writer_repo)
        self.pi_write(s.writer_repo)
        record = s.writer_repo / HANDOFF / "01-implement.yaml"
        keys = tuple(f"agent.{key}" for key in (*PI_TEMPLATE, "session")) + ("role",)
        self.assertEqual(self.values(record, *keys), (*PI_TEMPLATE.values(), "pi-sess-1", "implement"), read(record))

    def test_pi_039(self):
        """a failed credential check writes billing unknown and still writes the record"""
        repo = self.state.writer_repo
        (self.credentials / f"auth-{PROVIDER}.json").unlink()
        self.pi_write(repo)
        self.assertEqual(self.values(repo / HANDOFF / "02-implement.yaml", "agent.billing"), ("unknown",))

    def test_pi_040(self):
        """a failing credential check writes billing unknown even when it prints ready (codex-pi-handoff-r03/F-04)"""
        repo = self.state.writer_repo
        self.auth(PROVIDER, "oauth")
        control = self.credentials / "auth-rc"
        control.write_text("9\n", encoding="utf-8")
        try:
            self.pi_write(repo)
        finally:
            control.unlink()
        self.state.last_record = self.records(repo)[-1]
        self.assertEqual(self.values(self.state.last_record, "agent.billing"), ("unknown",))

    def test_pi_041(self):
        """an unparsable credential answer writes billing unknown (codex-pi-handoff-r04/F-02)"""
        repo = self.state.writer_repo
        control = self.credentials / "auth-tail"
        control.write_text('{"status":', encoding="utf-8")
        try:
            self.pi_write(repo)
        finally:
            control.unlink()
        record = self.records(repo)[-1]
        self.assertNotEqual(record, self.state.last_record)
        self.assertEqual(self.values(record, "agent.billing"), ("unknown",))
        self.state.last_record = record

    def test_pi_042(self):
        """a record written outside Pi has no agent section"""
        repo = self.state.writer_repo
        self.box.hw(repo, *IMPLEMENT_DONE, env={"PATH": self.box.fake_path, **dict.fromkeys(PI_ENV)})
        record = self.records(repo)[-1]
        self.assertNotEqual(record, self.state.last_record)
        self.assertFalse(grep(read(record), "^agent:"))

    def test_pi_043(self):
        """handoff-write takes no agent arguments"""
        result = self.pi_write(self.state.writer_repo, (*IMPLEMENT_DONE, "--provider", "openai"))
        self.assertNotEqual(result.returncode, 0, result.stdout)

    def test_pi_044(self):
        """a record on another provider stops with one notice and is processed"""
        directory = self.implementation_loop()
        self.pi_write(directory, PI_PROVIDER="openai")
        self.mismatch(directory, "provider")

    def test_pi_045(self):
        """a record on another model stops with one notice naming the model"""
        directory = self.implementation_loop()
        self.pi_write(directory, PI_MODEL="gpt-6.1-terra")
        self.mismatch(directory, "gpt-6.1-terra")

    def test_pi_046(self):
        """a record at another effort stops with one notice naming the effort"""
        directory = self.implementation_loop()
        self.pi_write(directory, PI_REASONING_LEVEL="medium")
        self.mismatch(directory, "effort")

    def test_pi_047(self):
        """a record with another billing stops with one notice naming the billing"""
        directory = self.implementation_loop()
        self.auth(PROVIDER, "api_key")
        self.pi_write(directory)
        self.mismatch(directory, "billing")

    def test_pi_048(self):
        """a Pi role's record without an agent section stops with one notice"""
        directory = self.implementation_loop()
        self.box.hw(directory, *IMPLEMENT_DONE)
        self.mismatch(directory, "agent")

    def test_pi_049(self):
        """a record with an unknown value stops with one notice showing unknown"""
        directory = self.implementation_loop()
        (self.credentials / f"auth-{PROVIDER}.json").unlink()
        self.pi_write(directory)
        self.mismatch(directory, "unknown")

    def test_pi_050(self):
        """a record without a Pi session ID stops with one notice (codex-pi-handoff-r03/F-03)"""
        directory = self.implementation_loop()
        self.pi_write(directory, PI_SESSION_ID=None)
        self.mismatch(directory, "session")

    def test_pi_051(self):
        """a matching Pi record is routed as usual"""
        directory = self.implementation_loop()
        self.pi_write(directory)
        self.proute(directory)
        self.assertEqual((self.box.created(), self.box.kinds()), ("1", "implement"), self.box.jl())
        self.assertTrue(self.box.routed(directory, "01-implement.yaml"), self.box.jl())

    def test_pi_052(self):
        """the notice shows Pi's provider, model, effort and subscription from the record"""
        self.assertEqual(self.agent_label(), "Pi / openai-codex/gpt-6.2-sol / high / 訂閱", self.box.jl())

    def test_pi_053(self):
        """an API record is labelled API"""
        directory = self.implementation_loop()
        loop = self.loop_file(directory)
        self.box.lset(loop, "implement_template.provider", "openai")
        self.box.lset(loop, "implement_template.billing", "api")
        self.pi_write(directory, PI_PROVIDER="openai")
        self.proute(directory)
        self.assertEqual(self.agent_label(), "Pi / openai/gpt-6.2-sol / high / API", self.box.jl())

    def test_pi_054(self):
        """the mismatch notice shows unknown billing"""
        directory = self.implementation_loop()
        (self.credentials / f"auth-{PROVIDER}.json").unlink()
        self.pi_write(directory)
        self.proute(directory)
        self.assertEqual(self.agent_label(), "Pi / openai-codex/gpt-6.2-sol / high / unknown", self.box.jl())

    def test_pi_055(self):
        """a manual foreground retry still shows the Pi agent from the record"""
        directory = self.implementation_loop()
        self.pi_write(directory)
        failure = self.box.state / "msg-fail"
        failure.touch()
        loop = self.loop_file(directory)
        self.box.lset(loop, "reviewer.session", "sess-r")
        self.box.lset(loop, "reviewer.worktree", directory)
        self.proute(directory)
        failure.unlink()
        self.box.run_entry("route", directory, ("--foreground",),
                           {"HOME": self.state.home, "HANDOFF_NOTIFY": FAKES / "notify.py", "HANDOFF_CREATE_WAIT": "2"})
        self.assertEqual(self.box.kinds(), "attention implement", self.box.jl())
        self.assertEqual(self.agent_label(), "Pi / openai-codex/gpt-6.2-sol / high / 訂閱", self.box.jl())

    def test_pi_056(self):
        """the notifier's dry run titles a Pi handoff with provider and billing"""
        home = self.box.tmp / "pi-home-notify"
        code = ("import sys; sys.path.insert(0, sys.argv[1]); "
                "from notify_runtime.deploy import deploy_notify_files; deploy_notify_files()")
        self.box.run(["python3", "-I", "-B", "-c", code, ROOT / "scripts/notify"],
                     env={"HOME": home}, stderr=subprocess.DEVNULL)
        self.runtime_install(home)
        directory = self.implementation_loop()
        self.pi_write(directory)
        result = self.box.run([home / ".config/wk-workflow/handoff/handoff-route", "--foreground"],
                              cwd=directory, env={"HOME": home, "PATH": self.box.fake_path, "HANDOFF_NOTIFY": None,
                                                  "TELEGRAM_DRY_RUN": "true", "HANDOFF_CREATE_WAIT": "2",
                                                  "CHIRP_SESSION_ID": "chirp-1"}, stderr=subprocess.DEVNULL)
        self.assertIn("Agent Handoff (Pi / openai-codex/gpt-6.2-sol / high / 訂閱)", result.stdout)

    def test_pi_057(self):
        """a Pi reviewer whose billing no longer matches is not opened, one notice names it, and the record waits"""
        directory = self.reviewer_loop()
        self.auth(PROVIDER, "api_key")
        self.proute(directory)
        self.assertEqual((self.box.created(), self.box.kinds()), ("0", "attention"), self.box.jl())
        self.assertFalse(self.box.routed(directory, "01-implement.yaml"))
        self.assertIn("reviewer:open-failed", read(directory / HANDOFF / "routing.log"))
        self.assertTrue(self.box.jt(lambda event: bool(grep(event.get("detail", ""), "billing"))), self.box.jl())

    def test_pi_058(self):
        """after the fix the hook opens the Pi reviewer with its settings and sends no second attention"""
        directory = self.state.loop_repo
        self.auth(PROVIDER, "oauth")
        self.proute(directory)
        self.assertEqual((self.box.created(), self.box.kinds()), ("1", "attention implement"), self.box.jl())
        self.assertTrue(self.box.routed(directory, "01-implement.yaml"))
        agent = self.create()["agent"]
        self.assertEqual((agent["agentName"], agent["options"]["provider"]), ("pi", PROVIDER))
        self.assertEqual(json.loads(read(directory / SETTINGS))["defaultProvider"], PROVIDER)
        self.assertEqual(self.box.git(directory, "status", "--porcelain"), "")

    def test_pi_059(self):
        """a review worktree with other Pi settings is not opened and the file is kept"""
        directory = self.reviewer_loop()
        self.exclude(directory, SETTINGS)
        settings = self.settings(directory, '{"defaultModel":"mine"}')
        self.proute(directory)
        self.assertEqual((self.box.created(), self.box.kinds()), ("0", "attention"), self.box.jl())
        self.assertEqual(read(settings).rstrip("\n"), '{"defaultModel":"mine"}')
        self.assertFalse(self.box.routed(directory, "01-implement.yaml"))

    def test_pi_060(self):
        """handoff-finish refuses a Pi finish role that fails verification"""
        directory = self.pi_loop("finish_template", "f")
        self.box.rpt(directory)
        self.box.hw(directory, *IMPLEMENT_DONE)
        self.box.hw(directory, *REVIEW_PASS)
        self.auth(PROVIDER, "api_key")
        result = self.finish(directory)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.box.created(), "0", result.stdout)
        self.assertIn("billing", result.stdout)

    def test_pi_061(self):
        """handoff-finish refuses a passing Pi review that differs from its template"""
        directory = self.passing_loop(PI_MODEL="gpt-6.1-terra")
        result = self.finish(directory)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.box.created(), "0", result.stdout)
        self.assertIn("gpt-6.1-terra", result.stdout)

    def test_pi_062(self):
        """handoff-finish accepts a matching passing Pi review"""
        directory = self.passing_loop()
        result = self.finish(directory)
        self.assertEqual((result.returncode, self.box.created()), (0, "1"), result.stdout)

    def test_pi_063(self):
        """a finish retry ignores a passing Pi review that differs from its template"""
        directory = self.passing_loop(PI_MODEL="gpt-6.1-terra")
        self.box.hw(directory, "--role", "finish", "--status", "blocked", "--head", "HEAD", "--note", "stopped")
        result = self.finish(directory)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.box.created(), "0", result.stdout)
        self.assertEqual(self.box.msgs(), "", result.stdout)
        self.assertIn("passing review", result.stdout)

    def test_pi_064(self):
        """a new finish worktree's loop.yaml lists it, so the Pi trigger trusts it"""
        s = self.state
        s.finish_repo = directory = self.passing_loop(new_finish=True)
        s.finish_work = work = Path(f"{directory}-finish")
        self.finish(directory)
        self.assertEqual(self.box.created(), "1")
        self.assertEqual(self.values(self.loop_file(work), "finish.worktree"), (str(work),))
        self.assertEqual(self.trust_status(s.home, work), 0)

    def test_pi_065(self):
        """reopening finish in the prepared worktree restores its loop.yaml entry"""
        s = self.state
        self.box.lset(self.loop_file(s.finish_work), "finish.worktree", "")
        self.box.lset(self.loop_file(s.finish_repo), "finish.session", "missing-f")
        self.finish(s.finish_repo)
        self.assertEqual(self.box.created(), "2")
        self.assertEqual(self.values(self.loop_file(s.finish_work), "finish.worktree"), (str(s.finish_work),))

    def test_pi_066(self):
        """a hand-made worktree with the finish worktree's name is left alone and nothing opens"""
        directory = self.passing_loop(new_finish=True)
        work = Path(f"{directory}-finish")
        self.box.git(directory, "checkout", "-q", "--detach", "HEAD")
        self.box.git(directory, "worktree", "add", "-q", work, "feature/add-export")
        result = self.finish(directory)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.box.created(), "0", result.stdout)
        self.assertFalse((work / SETTINGS).exists())
        self.assertFalse((work / ".agent-handoff").exists())
        self.assertEqual(self.values(self.loop_file(directory), "finish.worktree"), ("",))

    def test_pi_067(self):
        """a Pi reviewer on herdr gets its settings file and runs Pi on the template's provider, model and thinking"""
        directory = self.pi_loop("review_template", "h", mode="new")
        self.box.lset(self.loop_file(directory), "review_template.host", "herdr")
        self.box.hw(directory, *IMPLEMENT_DONE)
        self.proute(directory)
        calls = self.box.herdr_calls()
        self.assertEqual(self.box.created(), "0", calls)
        self.assertEqual(json.loads(read(Path(f"{directory}-review") / SETTINGS))["defaultModel"], MODEL, calls)
        self.assertTrue(self.box.routed(directory, "01-implement.yaml"), calls)
        starts = "\n".join(grep(calls, "agent start"))
        self.assertTrue(grep(starts, "--kind pi --pane w2:p1 -- --provider openai-codex --model gpt-6.2-sol --thinking high$",
                             extended=True), calls)

    def test_pi_068(self):
        """the cleanup preview names the Pi settings it will remove"""
        self.box.pi_state("cleanup")
        project = self.run_here(PI_IMPL)
        self.state.cleanup_start = self.launch("--worktree", "here")
        preview = self.clean(project, "--abandon")
        self.assertIn(str(project / SETTINGS), preview.stdout)
        self.assertTrue((project / SETTINGS).is_file(), preview.stdout)

    def test_pi_069(self):
        """cleanup removes the Pi settings the loop wrote in the main worktree"""
        project = self.state.project
        self.assertTrue((project / SETTINGS).is_file(), self.state.cleanup_start.stdout)
        result = self.clean(project, "--abandon", "--yes")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertFalse((project / SETTINGS).exists(), result.stdout)

    def test_pi_070(self):
        """cleanup keeps Pi settings it did not write"""
        project = self.run_here(PI_IMPL)
        self.launch("--worktree", "here")
        settings = self.settings(project, '{"defaultModel":"mine"}')
        self.clean(project, "--abandon", "--yes")
        self.assertEqual(read(settings).rstrip("\n"), '{"defaultModel":"mine"}')

    def test_pi_071(self):
        """cleanup keeps identical Pi settings that existed before the loop (codex-pi-handoff-r03/F-01)"""
        project = self.run_here(PI_IMPL)
        self.exclude(project, SETTINGS)
        settings = self.settings(project, jq_c(PI_SETTINGS))
        snapshot = settings.read_bytes()
        self.launch("--worktree", "here")
        self.clean(project, "--abandon", "--yes")
        self.assertEqual(settings.read_bytes(), snapshot)

    def test_pi_072(self):
        """cleanup of a loop without Pi roles leaves .pi alone"""
        project = self.run_here(CX_IMPL)
        self.exclude(project, SETTINGS)
        settings = self.settings(project, jq_c(PI_SETTINGS))
        self.launch("--worktree", "here")
        self.clean(project, "--abandon", "--yes")
        self.assertTrue(settings.is_file())

    def test_pi_073(self):
        """the installer puts exactly one Pi trigger in Pi's extensions and installs the trust check"""
        s = self.state
        s.installed_home = home = self.box.tmp / "pi-install-home"
        home.mkdir()
        s.install_output = self.runtime_install(home).stdout
        self.runtime_install(home)
        extensions = home / ".pi/agent/extensions"
        self.assertEqual(sorted(path.name for path in extensions.iterdir() if not path.name.startswith(".")), ["wk-handoff.ts"])
        self.assertEqual((extensions / "wk-handoff.ts").read_bytes(), (ROOT / "scripts/handoff/pi/wk-handoff.ts").read_bytes())
        trust = home / ".config/wk-workflow/handoff/handoff-pi-trust"
        self.assertTrue(trust.is_file() and os.access(trust, os.X_OK))

    def test_pi_074(self):
        """the installer tells the user about /reload and /trust"""
        self.assertIn("/reload", self.state.install_output)
        self.assertIn("/trust", self.state.install_output)

    def test_pi_075(self):
        """Claude Code and Codex keep one Stop hook each"""
        for relative in (".claude/settings.json", ".codex/hooks.json"):
            path = self.state.installed_home / relative
            stops = (json.loads(read(path)).get("hooks") or {}).get("Stop") or []
            commands = (hook["command"] for stop in stops for hook in stop.get("hooks") or [])
            self.assertEqual(sum(bool(grep(command, "handoff-route")) for command in commands), 1, path)

    def test_pi_076(self):
        """handoff-set changes a review role that has not opened, and roles.yaml is unchanged"""
        self.project()
        self.launch()
        s = self.state
        roles = s.project / ".agent-handoff/roles.yaml"
        before = read(roles)
        result = self.role("review", "pi:openai/gpt-6.2-sol:high:api")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.review_template(s.work, "harness", "provider", "model", "effort", "billing", "name"),
                         ("pi", "openai", MODEL, "high", "api", "pi - review - {change}"), result.stdout)
        self.assertEqual(read(roles), before, result.stdout)

    def test_pi_077(self):
        """the hook opens the reviewer from the changed role"""
        work = self.state.work
        self.box.commit_in(work, "impl")
        self.box.hw(work, *IMPLEMENT_DONE)
        self.proute(work)
        created = self.create(2)
        self.assertEqual((created["agent"]["agentName"], created["customName"]), ("pi", "pi - review - add-export"), created)

    def test_pi_078(self):
        """handoff-set refuses a role whose session is open and names it"""
        loop = self.loop_file(self.state.work)
        before = read(loop)
        result = self.role("review", "codex:gpt-6.2-sol:high")
        self.refused_role(result, before, self.values(loop, "reviewer.session")[0])
        self.assertIn("--replace", result.stdout)

    def test_pi_079(self):
        """handoff-set refuses a Pi role that fails verification and keeps loop.yaml"""
        self.project()
        self.launch()
        self.state.unopened = before = read(self.loop_file(self.state.work))
        result = self.role("review", "pi:openai/not-a-model:high:api")
        self.refused_role(result, before, "not-a-model")

    def test_pi_080(self):
        """handoff-set refuses a malformed override and shows the form"""
        result = self.role("review", "pi:openai/gpt-6.2-sol:high")
        self.refused_role(result, self.state.unopened, "pi:<provider>/<model>:<effort>:<billing>", fixed=True)

    def test_pi_081(self):
        """handoff-set changes a finish role that has not opened"""
        result = self.role("finish", "claude:sonnet:high")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.values(self.loop_file(self.state.work), "finish_template.harness", "finish_template.name"),
                         ("claude", "claude - finish - {change}"), result.stdout)

    def test_pi_082(self):
        """handoff-set refuses a second Pi role in the implementer worktree"""
        self.project(PI_IMPL)
        self.launch()
        before = read(self.loop_file(self.state.work))
        result = self.role("review", "pi:openai/gpt-6.2-sol:high:api")
        self.refused_role(result, before, "one Pi role")

    def test_pi_083(self):
        """handoff-set refuses to change an open implementer without --replace"""
        work = self.open_reviewer()
        self.state.open_before = before = read(self.loop_file(work))
        result = self.role("implement", "claude:opus:high")
        self.refused_role(result, before, "--replace", fixed=True)
        self.assertEqual(self.box.deleted(), "", result.stdout)

    def test_pi_084(self):
        """handoff-set refuses --worktree shared"""
        result = self.role("review", "codex:gpt-6.2-sol:high", "--worktree", "shared", "--replace")
        self.refused_role(result, self.state.open_before, "only --worktree new", fixed=True)
        self.assertEqual(self.box.deleted(), "", result.stdout)

    def test_pi_085(self):
        """a replacement that fails its checks deletes nothing and keeps loop.yaml"""
        result = self.role("review", "pi:openai/not-a-model:medium:api", "--worktree", "new", "--replace")
        self.refused_role(result, self.state.open_before, "not-a-model")
        self.assertEqual((self.box.deleted(), self.box.created()), ("", "2"), result.stdout)

    def test_pi_086(self):
        """a replacement whose old session cannot be deleted keeps loop.yaml"""
        self.fake_xirp_error("delete-fail")
        try:
            result = self.role("review", "pi:openai/gpt-6.2-sol:medium:api", "--worktree", "new", "--replace")
        finally:
            self.clear_xirp_error("delete-fail")
        self.refused_role(result, self.state.open_before, "sess-2")
        self.assertEqual(self.box.created(), "2", result.stdout)

    def test_pi_087(self):
        """the README example replaces an open reviewer and hands the waiting round to the new Pi reviewer"""
        s = self.state
        readme = read(ROOT / "docs/agent-handoff/README.md")
        example = grep(readme, "^ *handoff-set add-export review .*--replace", extended=True)
        self.assertTrue(example, readme)
        args = example[0].strip().split()[2:]
        roles = s.project / ".agent-handoff/roles.yaml"
        before = read(roles)
        result = self.role(*args)
        self.assertEqual((result.returncode, self.box.deleted(), self.box.created()), (0, "sess-2", "3"), result.stdout)
        self.assertEqual(self.values(self.loop_file(s.work), "reviewer.session", "review_template.harness",
                                     "review_template.worktree", "reviewer.worktree"),
                         ("sess-3", "pi", "new", f"{s.work}-review"), result.stdout)
        self.assertTrue(Path(f"{s.work}-review").is_dir(), result.stdout)
        self.assertEqual(read(roles), before)
        calls = read(self.box.state / "calls")
        changes = grep(calls, r"session delete sess-2\|api send")
        self.assertIn("session delete sess-2", next(iter(changes[-2:]), ""), calls)
        created = self.create(3)
        self.assertEqual((created["agent"]["agentName"], created.get("placement")),
                         ("pi", {"kind": "directory", "path": f"{s.work}-review"}), created)
        self.assertTrue(grep(created["goal"], "add-export"), created)
        self.assertTrue(grep(read(s.work / HANDOFF / "routing.log"), "implement.yaml action=reviewer:opened:sess-3"),
                        result.stdout)

    def test_pi_088(self):
        """a hand-off that fails after a replacement leaves the record unprocessed with one attention notice"""
        work = self.open_reviewer()
        count = self.box.ncount()
        self.fake_xirp_error("create-fail")
        try:
            result = self.role("review", "pi:openai/gpt-6.2-sol:medium:api", "--worktree", "new", "--replace")
        finally:
            self.clear_xirp_error("create-fail")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.box.deleted(), "sess-2", result.stdout)
        self.assertEqual(self.values(self.loop_file(work), "reviewer.session"), ("",), result.stdout)
        self.assertEqual(self.box.ncount() - count, 1, result.stdout)
        self.assertFalse(self.box.routed(work, "01-implement.yaml"), result.stdout)
        self.assertTrue(self.box.jt(lambda event: event.get("kind") == "attention"), self.box.jl())
        self.assertIn("handoff-route --foreground", result.stdout)

    def test_pi_089(self):
        """a reviewer replaced while the implementer works is deleted and nothing opens"""
        work = self.open_reviewer()
        self.changes_record(work)
        result = self.role("review", "pi:openai/gpt-6.2-sol:medium:api", "--replace")
        self.assertEqual((result.returncode, self.box.deleted(), self.box.created()), (0, "sess-2", "2"), result.stdout)
        self.assertEqual(self.values(self.loop_file(work), "reviewer.session", "review_template.harness",
                                     "review_template.model"), ("", "pi", MODEL), result.stdout)

    def test_pi_090(self):
        """a Pi reviewer next to a shared Pi finish role is refused without --worktree new"""
        self.project(finish=role_block("finish", "pi", MODEL, "high", worktree="shared",
                                       provider=PROVIDER, billing="subscription"))
        self.launch()
        before = read(self.loop_file(self.state.work))
        result = self.role("review", "pi:openai/gpt-6.2-sol:medium:api")
        self.refused_role(result, before, "one Pi role")

    def test_pi_091(self):
        """with --worktree new the Pi reviewer passes the one-Pi-role check"""
        result = self.role("review", "--worktree", "new", "pi:openai/gpt-6.2-sol:medium:api")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.review_template(self.state.work, "harness", "worktree"), ("pi", "new"), result.stdout)

    def test_pi_092(self):
        """--worktree new alone changes only the role's worktree"""
        result = self.role("finish", "--worktree", "new")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.values(self.loop_file(self.state.work), "finish_template.worktree", "finish_template.harness",
                                     "finish_template.model", "finish_template.provider"),
                         ("new", "pi", MODEL, PROVIDER), result.stdout)

    def test_pi_093(self):
        """a replacement whose old session Xirp neither deletes nor confirms gone keeps loop.yaml (codex-role-review-r01/F-01)"""
        work = self.open_reviewer()
        before = read(self.loop_file(work))
        markers = ("get-fail", "delete-fail", "list-fail")
        self.fake_xirp_error(*markers)
        try:
            result = self.role("review", "pi:openai/gpt-6.2-sol:medium:api", "--worktree", "new", "--replace")
        finally:
            self.clear_xirp_error(*markers)
        self.refused_role(result, before, "sess-2")
        self.assertEqual(self.box.created(), "2", result.stdout)

    def test_pi_094(self):
        """a failed Xirp lookup does not skip deleting the old session (codex-role-review-r01/F-01)"""
        work = self.open_reviewer()
        self.changes_record(work)
        self.fake_xirp_error("get-fail")
        try:
            result = self.role("review", "codex:gpt-6.2-sol:high", "--replace")
        finally:
            self.clear_xirp_error("get-fail")
        self.assertEqual((result.returncode, self.box.deleted()), (0, "sess-2"), result.stdout)
        self.assertEqual(self.values(self.loop_file(work), "reviewer.session"), ("",), result.stdout)

    def test_pi_095(self):
        """a replacement goes ahead when Xirp no longer lists the old session (codex-role-review-r01/F-01)"""
        work = self.open_reviewer()
        self.changes_record(work)
        self.box.lset(self.loop_file(work), "reviewer.session", "missing-9")
        result = self.role("review", "codex:gpt-6.2-sol:high", "--replace")
        self.assertEqual((result.returncode, self.box.deleted()), (0, ""), result.stdout)
        self.assertEqual(self.values(self.loop_file(work), "reviewer.session"), ("",), result.stdout)

    def test_pi_096(self):
        """the hand-off routes the record's own worktree when CLAUDE_PROJECT_DIR names another (codex-role-review-r01/F-03)"""
        work = self.open_reviewer()
        elsewhere = self.box.tmp / "pi-elsewhere"
        self.box.new_repo(elsewhere)
        result = self.role("review", "pi:openai/gpt-6.2-sol:medium:api", "--worktree", "new", "--replace",
                           CLAUDE_PROJECT_DIR=elsewhere)
        self.assertEqual((result.returncode, self.box.created()), (0, "3"), result.stdout)
        self.assertEqual(self.values(self.loop_file(work), "reviewer.session"), ("sess-3",), result.stdout)

    def test_pi_097(self):
        """a record that never reached the old reviewer is not handed to the new one (codex-role-review-r01/F-03)"""
        work = self.open_reviewer()
        self.box.commit_in(work, "impl2")
        dirty = work / "dirty.txt"
        dirty.write_text("x\n", encoding="utf-8")
        self.box.hw(work, *IMPLEMENT_DONE)
        self.proute(work)
        dirty.unlink()
        result = self.role("review", "codex:gpt-6.2-sol:high", "--replace")
        self.assertEqual((result.returncode, self.box.created()), (0, "2"), result.stdout)
        self.assertEqual(self.values(self.loop_file(work), "reviewer.session"), ("",), result.stdout)
        self.assertTrue(self.box.routed(work, "02-implement.yaml"), result.stdout)

    def test_pi_098(self):
        """a hand-off stopped by an unclean review worktree is retried after the worktree is cleaned (codex-role-review-r01/F-03)"""
        work = self.open_reviewer()
        review = Path(f"{work}-review")
        self.box.git(work, "worktree", "add", "-q", "--detach", review, "HEAD")
        stray = review / "stray.txt"
        stray.write_text("x\n", encoding="utf-8")
        result = self.role("review", "pi:openai/gpt-6.2-sol:medium:api", "--worktree", "new", "--replace")
        stray.unlink()
        self.foreground(work)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.values(self.loop_file(work), "reviewer.session"), ("sess-3",), result.stdout)
        self.assertIn("handoff-route --foreground", result.stdout)

    def test_pi_099(self):
        """a loop.yaml write that fails after the deletion exits non-zero and names the rerun (codex-role-review-r01/F-04)"""
        work = self.open_reviewer()
        directory = work / HANDOFF
        directory.chmod(0o555)
        try:
            result = self.role("review", "pi:openai/gpt-6.2-sol:medium:api", "--worktree", "new", "--replace")
        finally:
            directory.chmod(0o755)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual((self.box.deleted(), self.box.created()), ("sess-2", "2"), result.stdout)
        self.assertIn("--replace", result.stdout)

    def test_pi_100(self):
        """rerunning the replacement after a failed write hands the round to the new reviewer (codex-role-review-r01/F-04)"""
        result = self.role("review", "pi:openai/gpt-6.2-sol:medium:api", "--worktree", "new", "--replace")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.values(self.loop_file(self.state.work), "reviewer.session"), ("sess-3",), result.stdout)

    def test_pi_101(self):
        """a failed write to another loop.yaml copy keeps the old session recorded for a rerun (codex-role-review-r01/F-04)"""
        work = self.open_reviewer(review=role_block("review", "codex", "gpt-6.1-sol", "high", worktree="new"))
        directory = Path(f"{work}-review") / HANDOFF
        directory.chmod(0o555)
        try:
            result = self.role("review", "codex:gpt-6.2-sol:high", "--replace")
        finally:
            directory.chmod(0o755)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.box.created(), "2", result.stdout)
        self.assertEqual(self.values(self.loop_file(work), "reviewer.session"), ("sess-2",), result.stdout)
        self.assertIn("--replace", result.stdout)

    def test_pi_102(self):
        """a Pi reviewer replaced in the same worktree rewrites the settings the loop wrote (codex-role-review-r01/F-06)"""
        work = self.open_reviewer(review=PI_REV_SHARED)
        result = self.role("review", "pi:openai-codex/gpt-6.2-sol:medium:subscription", "--replace")
        self.assertEqual((result.returncode, self.box.created()), (0, "3"), result.stdout)
        self.assertEqual(self.values(self.loop_file(work), "reviewer.session"), ("sess-3",), result.stdout)
        self.assertEqual(json.loads(read(work / SETTINGS))["defaultThinkingLevel"], "medium", result.stdout)

    def test_pi_103(self):
        """Pi settings the loop did not write refuse the replacement before the old session is deleted (codex-role-review-r01/F-06)"""
        work = self.open_reviewer()
        self.exclude(work, SETTINGS)
        self.settings(work, '{"defaultModel":"mine"}')
        before = read(self.loop_file(work))
        result = self.role("review", "pi:openai/gpt-6.2-sol:medium:api", "--replace")
        self.refused_role(result, before, "settings.json")
        self.assertEqual(self.box.deleted(), "", result.stdout)

    def test_pi_104(self):
        """a Codex pass recorded before the reviewer became Pi still lets the loop finish (codex-role-review-r01/F-07)"""
        work = self.open_reviewer()
        self.box.wrpt(work)
        self.box.hw(work, *REVIEW_PASS)
        self.proute(work)
        result = self.role("review", "pi:openai/gpt-6.2-sol:high:api", "--replace")
        finished = self.finish(work)
        self.assertEqual((result.returncode, finished.returncode, self.box.created()), (0, 0, "3"),
                         (result.stdout, finished.stdout))
        self.assertEqual(self.values(self.loop_file(work), "finish.session"), ("sess-3",), finished.stdout)

    def test_pi_105(self):
        """a blocked finish is retried after a further reviewer change (codex-role-review-r01/F-07)"""
        work = self.state.work
        self.box.hw(work, "--role", "finish", "--status", "blocked", "--head", "HEAD", "--note", "quota")
        result = self.role("review", "pi:openai/gpt-api-only:high:api")
        finished = self.finish(work)
        self.assertEqual((result.returncode, finished.returncode), (0, 0), (result.stdout, finished.stdout))
        self.assertTrue(grep(self.box.msgs(), "^sess-3"), self.box.msgs())

    def test_pi_106(self):
        """an unreadable Xirp session list does not prove the old session gone (codex-role-review-r02/F-01)"""
        work = self.open_reviewer()
        before = read(self.loop_file(work))
        markers = ("delete-fail", "list-null")
        self.fake_xirp_error(*markers)
        try:
            result = self.role("review", "codex:gpt-6.2-sol:high", "--replace")
        finally:
            self.clear_xirp_error(*markers)
        self.refused_role(result, before)
        self.assertEqual(self.box.created(), "2", result.stdout)

    def test_pi_107(self):
        """Pi settings tracked in the commit a new worktree will check out refuse the replacement first (codex-role-review-r02/F-06)"""
        work = self.open_reviewer(tracked_pi=True)
        before = read(self.loop_file(work))
        result = self.role("review", "pi:openai/gpt-6.2-sol:medium:api", "--worktree", "new", "--replace")
        self.refused_role(result, before, "tracked")
        self.assertEqual(self.box.deleted(), "", result.stdout)
        self.assertFalse(Path(f"{work}-review").is_dir(), result.stdout)

    def test_pi_108(self):
        """a Xirp list followed by unparsable output does not prove the old session gone (codex-role-review-r03/F-01)"""
        work = self.open_reviewer()
        before = read(self.loop_file(work))
        markers = ("delete-fail", "list-truncated")
        self.fake_xirp_error(*markers)
        try:
            result = self.role("review", "codex:gpt-6.2-sol:high", "--replace")
        finally:
            self.clear_xirp_error(*markers)
        self.refused_role(result, before)
        self.assertEqual(self.box.created(), "2", result.stdout)

    def test_pi_109(self):
        """a hand-off whose result could not be logged is never sent again (codex-role-review-r03/F-03)"""
        work = self.open_reviewer()
        log = work / HANDOFF / "routing.log"
        log.chmod(0o444)
        try:
            result = self.role("review", "codex:gpt-6.2-sol:high", "--replace")
        finally:
            log.chmod(0o644)
        self.foreground(work)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.box.created(), "3", result.stdout)
        self.assertEqual(self.values(self.loop_file(work), "reviewer.session"), ("sess-3",), result.stdout)
        self.assertFalse(grep(self.box.msgs(), "^sess-3"), self.box.msgs())
        self.assertTrue(self.box.routed(work, "01-implement.yaml"), result.stdout)
        self.assertIn("sess-3", result.stdout)

    def test_pi_110(self):
        """Pi settings the shared worktree's index tracks, even when not checked out, refuse the replacement first (codex-role-review-r03/F-06)"""
        work = self.open_reviewer(tracked_pi=True, skipped_pi=True)
        before = read(self.loop_file(work))
        result = self.role("review", "pi:openai/gpt-6.2-sol:medium:api", "--replace")
        self.refused_role(result, before, "tracked")
        self.assertEqual(self.box.deleted(), "", result.stdout)

    def test_pi_111(self):
        """a blocked finish in its own worktree is checked at that worktree's commit, not the implementer's (codex-role-review-r03/F-06)"""
        work = self.open_reviewer(finish=role_block("finish", "codex", "gpt-5.6-terra", "medium", worktree="new"),
                                  tracked_pi=True)
        self.box.wrpt(work)
        self.box.hw(work, *REVIEW_PASS)
        self.proute(work)
        self.finish(work)
        finish = Path(f"{work}-finish")
        loop = self.loop_file(work)
        old = self.values(loop, "finish.session")[0]
        self.box.git(finish, "rm", "-q", SETTINGS)
        self.box.git(finish, "commit", "-qm", "drop pi settings")
        self.box.hw(finish, "--role", "finish", "--status", "blocked", "--head", "HEAD", "--note", "quota")
        result = self.role("finish", "pi:openai/gpt-6.2-sol:high:api", "--replace")
        new = self.values(loop, "finish.session")[0]
        self.assertTrue(old, result.stdout)
        self.assertEqual((result.returncode, self.box.deleted()), (0, old), result.stdout)
        self.assertTrue(new, result.stdout)
        self.assertNotEqual(new, old, result.stdout)

    def test_pi_112(self):
        """with no round waiting, an earlier review's commit is not checked as the next checkout (codex-role-review-r03/F-06)"""
        work = self.open_reviewer(review=role_block("review", "codex", "gpt-6.1-sol", "high", worktree="new"),
                                  tracked_pi=True)
        self.changes_record(Path(f"{work}-review"))
        self.box.git(work, "rm", "-q", SETTINGS)
        self.box.git(work, "commit", "-qm", "drop pi settings")
        result = self.role("review", "pi:openai/gpt-6.2-sol:medium:api", "--replace")
        self.assertEqual((result.returncode, self.box.deleted(), self.box.created()), (0, "sess-2", "2"), result.stdout)
        self.assertEqual(self.review_template(work, "harness"), ("pi",), result.stdout)

    def test_pi_113(self):
        """a Pi implementer on the Herdr app starts with provider, model and thinking, and its worktree gets the Pi settings"""
        self.project(PI_IMPL)
        s = self.state
        roles = s.project / ".agent-handoff/roles.yaml"
        roles.write_text(role_hosts(read(roles), "herdr-app"), encoding="utf-8")
        result = self.launch()
        call = self.box.happ_do("space.new")
        self.assertEqual((result.returncode, self.box.created()), (0, "0"), (result.stdout, call))
        self.assertEqual(self.box.happ_opt(call, "argv"),
                         '["pi","--provider","openai-codex","--model","gpt-6.2-sol","--thinking","high"]', call)
        self.assertEqual(jq_c(json.loads(read(s.work / SETTINGS))), jq_c(PI_SETTINGS), result.stdout)

    def test_pi_114(self):
        """a Pi design reviewer opens in the linked author checkout with its settings"""
        s = self.state
        s.design_project = project = self.box.tmp / "pi-design"
        s.design_work = work = Path(f"{project}-wt")
        self.box.design_project(project)
        self.box.git(project, "switch", "-q", "main")
        self.box.git(project, "worktree", "add", "-q", work, "feature/add-export")
        self.design_roles(MODEL)
        self.box.fresh_state("pid1")
        self.box.pi_state("pid1")
        s.home = self.box.pi_home("pid1", project)
        self.box.author_term("tA", "claude", work)
        result = self.design_start()
        self.assertEqual((result.returncode, self.box.created()), (0, "1"), result.stdout)
        self.assertEqual(json.loads(read(work / SETTINGS))["defaultModel"], MODEL, result.stdout)

    def test_pi_115(self):
        """design cleanup removes the Pi settings the loop wrote and keeps the checkout"""
        work = self.state.design_work
        self.design_pass()
        result = self.clean(work, "--yes", pi_home=False)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertFalse((work / SETTINGS).exists(), result.stdout)
        self.assertTrue(work.is_dir(), result.stdout)
        self.assertTrue(grep(self.box.deleted(), "sess-1", line=True), result.stdout)

    def test_pi_116(self):
        """a second design loop with another Pi model opens with its own settings"""
        self.design_roles("gpt-6.1-terra")
        result = self.design_start()
        self.assertEqual((result.returncode, self.box.created()), (0, "2"), result.stdout)
        self.assertEqual(json.loads(read(self.state.design_work / SETTINGS))["defaultModel"], "gpt-6.1-terra", result.stdout)

    def test_pi_117(self):
        """the second design cleanup removes its Pi settings too"""
        work = self.state.design_work
        self.design_pass()
        self.clean(work, "--yes", pi_home=False)
        self.assertFalse((work / SETTINGS).exists())

    def test_pi_118(self):
        """design cleanup keeps Pi settings the user changed"""
        work = self.state.design_work
        self.design_start()
        settings = self.settings(work, '{"defaultModel":"changed"}')
        self.design_pass()
        result = self.clean(work, "--yes", pi_home=False)
        self.assertEqual(read(settings).rstrip("\n"), '{"defaultModel":"changed"}', result.stdout)

    def test_pi_119(self):
        """Pi settings that existed before the loop are kept and the reviewer is not opened"""
        work = self.state.design_work
        self.design_start()
        opened = self.box.created()
        result = self.clean(work, "--abandon", "--yes", pi_home=False)
        self.assertEqual(opened, "3", result.stdout)
        self.assertEqual(read(work / SETTINGS).rstrip("\n"), '{"defaultModel":"changed"}', result.stdout)

    def test_pi_120(self):
        """a Pi design reviewer whose model is not listed is refused naming the role, writing nothing"""
        work = self.state.design_work
        self.design_roles("not-a-model")
        (work / SETTINGS).unlink(missing_ok=True)
        result = self.design_start()
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.box.created(), "3", result.stdout)
        loop = work / HANDOFF
        self.assertTrue(not loop.exists() or (loop.is_dir() and not any(loop.iterdir())), result.stdout)
        self.assertIn("design_review", result.stdout)
