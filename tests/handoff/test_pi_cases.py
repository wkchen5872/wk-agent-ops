import json
import subprocess
import unittest
from pathlib import Path
from types import SimpleNamespace

from handoffcases import FAKES, ROOT, grep, jq_c, read
from handoff_runtime import kvfile
from loopfixture import IMPLEMENT_DONE, PI_ENV, REVIEW_PASS, Fixture

HANDOFF = ".agent-handoff/add-export"
TRUST = ".pi/agent/trust.json"
SETTINGS = ".pi/settings.json"
MODEL = "gpt-6.2-sol"
PROVIDER = "openai-codex"
PI_OVERRIDE = f"pi:{PROVIDER}/{MODEL}:high:subscription"
PI_SETTINGS = {"defaultModel": MODEL, "defaultProvider": PROVIDER, "defaultThinkingLevel": "high"}
PI_TEMPLATE = {"harness": "pi", "provider": PROVIDER, "model": MODEL, "effort": "high", "billing": "subscription"}


def role_block(section, harness, model, effort, **options):
    lines = [f"{section}:", f"  harness: {harness}", f"  model: {model}", f"  effort: {effort}",
             f'  name: "{harness} - {section} - {{change}}"', '  prompt: "do {change} {author}"']
    return "\n".join([*lines, *(f"  {key}: {value}" for key, value in options.items())])


PI_IMPL = role_block("implement", "pi", MODEL, "high", provider=PROVIDER, billing="subscription")
CX_IMPL = role_block("implement", "codex", "gpt-6.1-sol", "high")
CX_REV = role_block("review", "codex", "gpt-6.1-sol", "high", worktree="shared")
CX_FIN = role_block("finish", "codex", "gpt-5.6-terra", "medium", worktree="shared")
PI_REV_SHARED = role_block("review", "pi", MODEL, "high", worktree="shared", provider=PROVIDER, billing="subscription")
PI_REV_NEW = role_block("review", "pi", MODEL, "high", worktree="new", provider=PROVIDER, billing="subscription")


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
        roles.write_text(f"max_rounds: 3\n\n{implement}\n\n{review}\n\n{finish}\n\n", encoding="utf-8")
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
        self.assertTrue(self.box.jt(lambda event: detail in event.get("detail", "")), diagnostic)

    def agent_label(self):
        return json.loads(self.box.jl().splitlines()[-1])["agent"]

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
        """a Pi override renames the session and keeps a prompt that starts with no skill call"""
        loop = self.loop_file(self.state.work)
        self.assertEqual(self.values(loop, "review_template.name", "review_template.prompt"),
                         ("pi - review - {change}", "do {change} {author}"))

    def test_pi_034(self):
        """a Codex override replaces a Pi template without its provider and billing"""
        self.project(PI_IMPL)
        result = self.launch("--impl", "codex:gpt-x:low")
        self.assertEqual(result.returncode, 0, result.stdout)
        agent = self.create()["agent"]
        self.assertEqual(agent["agentName"], "codex", result.stdout)
        self.assertNotIn("provider", agent["options"])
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
