import shlex
import shutil
import subprocess
import unittest

from handoffcases import ROOT, SKILL, Sandbox, entry, grep, kvfile, read

EXAMPLE = SKILL / "roles.example.yaml"
RUNTIME = ".config/wk-workflow/handoff"
ROLE_FILE = ".agent-handoff/roles.yaml"
AFK_EXAMPLE = SKILL / "afk-orchestrator.example.md"
AFK_FILE = ".agent-handoff/afk-orchestrator.md"
LOOP_FILE = ".agent-handoff/add-export/loop.yaml"


class InstallCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.addClassCleanup(cls.box.close)
        cls.target = cls.repo("install-target")
        (cls.target / ".gitignore").write_text("node_modules/\n")
        cls.install(cls.target)
        cls.install(cls.target)

    @classmethod
    def repo(cls, name):
        path = cls.box.tmp / name
        cls.box.run(["git", "init", "-q", "-b", "main", path], check=True)
        return path

    @classmethod
    def install(cls, target, home=None, **env):
        return cls.box.run(["bash", ROOT / "scripts/skills/install.sh", "--target", target],
                           env={"HOME": home or cls.box.home, **env}, stderr=subprocess.STDOUT)

    def expect(self, result, *present, absent=()):
        self.assertEqual(result.returncode, 0, result.stdout)
        for text in present:
            self.assertTrue(grep(result.stdout, text, fixed=True), result.stdout)
        for text in absent:
            self.assertFalse(grep(result.stdout, text, fixed=True), result.stdout)

    def runtime(self, name, *, legacy=None, route=None, writer=True):
        home = self.box.tmp / name
        runtime = home / RUNTIME
        runtime.mkdir(parents=True)
        if legacy is not None:
            (runtime / "lib").mkdir()
            (runtime / "lib/handoff.sh").write_text(legacy)
        else:
            shutil.copy(entry("route").with_name("handoff-shim"), runtime / "handoff-route")
            if writer:
                shutil.copy(entry("route").with_name("handoff-shim"), runtime / "handoff-write")
            shutil.copytree(entry("route").with_name("handoff_runtime"), runtime / "handoff_runtime")
            shutil.copytree(ROOT / "scripts/agent/agent_runtime", home / ".config/wk-workflow/agent/agent_runtime")
            if route is not None:
                (runtime / "handoff-route").write_text(route)
        return home

    def loop(self, worktree):
        path = worktree / LOOP_FILE
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("change: add-export\n")

    def git_shim(self, name, body):
        directory = self.box.tmp / name
        git = shlex.quote(shutil.which("git"))
        self.box._executable(directory / "git", f'#!/usr/bin/env bash\n{body}\nexec {git} "$@"\n')
        return f"{directory}:{self.box.path}"

    def install_with_flaky_listing(self, suffix, reject_z):
        directory = self.box.tmp / f"si-flaky-{suffix}"
        body = r"""if [[ " $* " == *" worktree list "* ]]; then
  fmt=nl; [[ " $* " == *" -z "* ]] && fmt=z
  [[ "$fmt" == z && "@reject@" == 1 ]] && { echo "error: unknown switch z" >&2; exit 129; }
  n=$(( $(cat "@dir@/count.$fmt" 2>/dev/null || echo 0) + 1 )); echo "$n" > "@dir@/count.$fmt"
  (( n > 1 )) && { echo "fatal: listing failed" >&2; exit 128; }
fi"""
        path = self.git_shim(directory.name, body.replace("@reject@", str(reject_z)).replace("@dir@", str(directory)))
        return self.install(self.target, self.current, PATH=path)

    def get(self, key):
        return kvfile.load(str(EXAMPLE)).get(key)

    def test_install_01(self):
        """adds /.agent-handoff/ to .gitignore exactly once"""
        self.assertEqual(len(grep(read(self.target / ".gitignore"), "/.agent-handoff/", line=True)), 1)

    def test_install_02(self):
        """keeps existing ignore rules"""
        self.assertTrue(grep(read(self.target / ".gitignore"), "node_modules/", line=True))

    def test_install_03(self):
        """handoff files are ignored by effect"""
        for path in (".agent-handoff/roles.yaml", ".agent-handoff/add-export/01-implement.yaml"):
            self.assertEqual(self.box.run(["git", "-C", self.target, "check-ignore", "-q", path]).returncode, 0, path)

    def test_install_04(self):
        """seeds roles.yaml from the example when missing"""
        roles = self.target / ROLE_FILE
        self.assertTrue(roles.is_file())
        self.assertEqual(roles.read_bytes(), EXAMPLE.read_bytes())

    def test_install_05(self):
        """never overwrites an existing roles.yaml"""
        roles = self.target / ROLE_FILE
        with roles.open("a") as stream:
            stream.write("# my edits\n")
        edited = read(roles).rstrip("\n")
        self.install(self.target)
        self.assertTrue(edited)
        self.assertEqual(read(roles).rstrip("\n"), edited)

    def test_install_afk_seed(self):
        """seeds afk-orchestrator.md from the example when missing, beside an existing roles.yaml too"""
        target = self.repo("install-afk-seed")
        (target / ".agent-handoff").mkdir()
        (target / ROLE_FILE).write_text("# mine\n")
        self.expect(self.install(target))
        self.assertEqual((target / AFK_FILE).read_bytes(), AFK_EXAMPLE.read_bytes())
        self.assertEqual(read(target / ROLE_FILE), "# mine\n")
        self.assertEqual(self.box.run(["git", "-C", target, "check-ignore", "-q", AFK_FILE]).returncode, 0)

    def test_install_afk_keep(self):
        """never overwrites an existing afk-orchestrator.md"""
        target = self.repo("install-afk-keep")
        (target / ".agent-handoff").mkdir()
        (target / AFK_FILE).write_text("my rules\n")
        self.expect(self.install(target))
        self.assertEqual(read(target / AFK_FILE), "my rules\n")

    def test_install_afk_role(self):
        """the example defines afk_orchestrator, whose instructions name the seeded file"""
        self.assertEqual(self.get("afk_orchestrator.harness"), "claude")
        self.assertIn(AFK_FILE, self.get("afk_orchestrator.instructions"))

    def test_install_06(self):
        """installs no script under the .agents/ and .claude/ agent-handoff skills"""
        for parent in (".agents", ".claude"):
            self.assertTrue((self.target / parent / "skills/agent-handoff/SKILL.md").is_file())
            self.assertFalse((self.target / parent / "skills/agent-handoff/scripts").exists())

    def test_install_07(self):
        """reports a negation that un-ignores handoff files and leaves it unchanged"""
        target = self.repo("install-conflict")
        ignore = target / ".gitignore"
        ignore.write_text("/.agent-handoff/**\n!/.agent-handoff/roles.yaml\n")
        out = self.install(target).stdout
        self.assertTrue(grep(out, "agent-handoff") and grep(out, "not ignored", ignore_case=True), out)
        self.assertEqual(read(ignore).splitlines()[:2], ["/.agent-handoff/**", "!/.agent-handoff/roles.yaml"])
        self.assertEqual(len(grep(read(ignore), "agent-handoff")), 2)

    def test_install_08(self):
        """first install with an old runtime warns and exits 0"""
        type(self).old = self.runtime("si-home-old", legacy="ho_author() { echo handoff-author; }\n")
        self.expect(self.install(self.repo("si-fresh"), self.old), "handoff runtime", "scripts/handoff/install.sh")

    def test_install_09(self):
        """reinstall with an old runtime warns and exits 0"""
        self.expect(self.install(self.target, self.old), "handoff runtime")

    def test_install_10(self):
        """a current runtime and no loop give no warning"""
        type(self).author = self.target / ".agents/skills/agent-handoff/scripts/handoff-author"
        self.author.parent.mkdir(exist_ok=True)
        self.author.write_text("#!/bin/sh\n")
        type(self).current = self.runtime("si-home-new")
        self.expect(self.install(self.target, self.current), absent=("handoff runtime", "loop is in progress"))

    def test_install_11(self):
        """an installed handoff-author copy is not deleted"""
        self.assertTrue(self.author.is_file())

    def test_install_12(self):
        """a runtime whose review message names change-review warns"""
        home = self.runtime("si-home-oldroute", route='msg="請以 change-review 審查 commit"\n')
        self.expect(self.install(self.target, home), "handoff runtime", "change-impl-review")

    def test_install_13(self):
        """a runtime whose review message names change-impl-review gives no warning"""
        home = self.runtime("si-home-newroute")
        shutil.copy(entry("route"), home / RUNTIME / "handoff-route")
        self.expect(self.install(self.target, home), absent=("handoff runtime",))

    def test_install_14(self):
        """no installed runtime gives no runtime warning"""
        type(self).none = self.box.tmp / "si-home-none"
        self.none.mkdir()
        self.expect(self.install(self.target, self.none), absent=("handoff runtime",))

    def test_install_14a(self):
        """a runtime with handoff-route and no handoff-write warns, names the runtime installer and exits 0"""
        home = self.runtime("si-home-nowriter", writer=False)
        self.expect(self.install(self.target, home), "has no handoff-write", "scripts/handoff/install.sh")

    def test_install_14b(self):
        """a runtime with both handoff-route and handoff-write gives no writer warning"""
        self.expect(self.install(self.target, self.current), absent=("has no handoff-write",))

    def test_install_14c(self):
        """no installed runtime gives no writer warning"""
        self.expect(self.install(self.target, self.none), absent=("has no handoff-write",))

    def test_install_15(self):
        """a loop in the target warns and names its worktree"""
        self.loop(self.target)
        self.expect(self.install(self.target, self.current), "loop is in progress", str(self.target))

    def test_install_16(self):
        """a loop only in a linked worktree warns from the main worktree and names it"""
        shutil.rmtree((self.target / LOOP_FILE).parent)
        text = type(self)
        text.linked = self.box.tmp / "si-linked"
        self.box.git(self.target, "-c", "user.name=Handoff Test", "-c", "user.email=test@example.com",
                     "commit", "-q", "--allow-empty", "-m", "init")
        self.box.git(self.target, "worktree", "add", "-q", "-b", "feature/add-export", self.linked)
        self.loop(self.linked)
        out = self.install(self.target, self.current)
        self.expect(out, "loop is in progress")
        self.assertTrue(grep(out.stdout, str(self.linked), fixed=True)
                        or grep(out.stdout, str(self.linked.resolve()), fixed=True), out.stdout)

    def test_install_17(self):
        """a loop in a worktree whose path has a newline still warns and names the change"""
        type(self).newline = self.box.tmp / "si-linked\nnl"
        self.box.git(self.target, "worktree", "move", self.linked, self.newline)
        out = self.install(self.target, self.current)
        self.assertTrue((self.newline / LOOP_FILE).is_file())
        self.expect(out, "loop is in progress", "change add-export")

    def test_install_18(self):
        """an older Git without worktree list -z still warns and states the scan limit"""
        path = self.git_shim("si-oldgit", 'for a in "$@"; do [[ "$a" == -z && " $* " == *" worktree list "* ]] && { echo "error: unknown switch z" >&2; exit 129; }; done')
        self.loop(self.target)
        self.expect(self.install(self.target, self.current, PATH=path),
                    "loop is in progress", "change add-export", "newline are not checked")

    def test_install_19(self):
        """a failed worktree scan is reported and the install still completes"""
        path = self.git_shim("si-nogitwt", '[[ " $* " == *" worktree list "* ]] && { echo "fatal: broken" >&2; exit 128; }')
        self.expect(self.install(self.target, self.current, PATH=path), "were not checked")

    def test_install_20(self):
        """the NUL listing that is read is the one checked (a later listing failure cannot hide the loop)"""
        self.expect(self.install_with_flaky_listing("z", 0), "change add-export")

    def test_install_21(self):
        """on an older Git the line listing that is read is the one checked"""
        self.expect(self.install_with_flaky_listing("nl", 1), "change add-export", "newline are not checked")

    def test_install_22(self):
        """a failed NUL listing is not trusted; the line listing is used instead"""
        path = self.git_shim("si-zfail", r"""[[ " $* " == *" worktree list "* && " $* " == *" -z "* ]] && { printf "worktree /partial\0"; exit 128; }""")
        self.expect(self.install(self.target, self.current, PATH=path), "change add-export")

    def test_install_23(self):
        """an unusable temporary directory reports the loop check as skipped and the install still completes"""
        shutil.rmtree((self.target / LOOP_FILE).parent)
        self.box.git(self.target, "worktree", "remove", "--force", self.newline)
        target = self.repo("si-notmp")
        self.loop(target)
        shim = self.box.tmp / "si-nomktemp"
        self.box._executable(shim / "mktemp", '#!/usr/bin/env bash\necho "mktemp: mkstemp failed: No such file or directory" >&2\nexit 1\n')
        self.expect(self.install(target, self.current, TMPDIR=self.box.tmp / "does-not-exist",
                                 PATH=f"{shim}:{self.box.path}"), "were not checked", "Done. Installed profiles")

    def test_install_24(self):
        """fixture: roles.yaml names github-pr update"""
        type(self).roles_repo = self.repo("si-roles")
        roles = self.roles_repo / ROLE_FILE
        roles.parent.mkdir()
        shutil.copy(EXAMPLE, roles)
        self.box.lset(roles, "closer.instructions", '"github-pr update"')
        self.assertTrue(grep(read(roles), "github-pr update"))

    def test_install_25(self):
        """roles.yaml naming github-pr warns with the new name, is left byte-identical, and the install exits 0"""
        roles = self.roles_repo / ROLE_FILE
        before = roles.read_bytes()
        out = self.install(self.roles_repo, self.current)
        self.expect(out)
        self.assertTrue(grep("\n".join(grep(out.stdout, ".agent-handoff/roles.yaml", fixed=True)), "repo-pr", fixed=True), out.stdout)
        self.assertEqual(roles.read_bytes(), before)

    def test_install_26(self):
        """roles.yaml with the new names gives no warning"""
        roles = self.roles_repo / ROLE_FILE
        shutil.copy(EXAMPLE, roles)
        before = roles.read_bytes()
        self.expect(self.install(self.roles_repo, self.current), absent=(".agent-handoff/roles.yaml names",))
        self.assertEqual(roles.read_bytes(), before)

    def test_install_27(self):
        """no roles.yaml gives no warning"""
        type(self).empty_repo = self.repo("si-noroles")
        self.expect(self.install(self.empty_repo, self.current), absent=(".agent-handoff/roles.yaml names",))

    def test_install_28(self):
        """fixture: runtime names github-pr but not handoff-author"""
        type(self).old_name = self.runtime("si-home-oldname", legacy='finish_prompt="github-pr update"\n')
        text = read(self.old_name / RUNTIME / "lib/handoff.sh")
        self.assertTrue(grep(text, "github-pr update") and not grep(text, "handoff-author"), text)

    def test_install_29(self):
        """a runtime still naming github-pr warns and names the upgrade command"""
        self.expect(self.install(self.empty_repo, self.old_name), "handoff runtime", "github-pr", "scripts/handoff/install.sh")

    def test_install_30(self):
        """a current runtime gives no runtime warning"""
        self.expect(self.install(self.empty_repo, self.current), absent=("handoff runtime",))

    def test_install_31(self):
        """no installed runtime still gives no runtime warning"""
        self.expect(self.install(self.empty_repo, self.none), absent=("handoff runtime",))

    def test_install_32(self):
        """upgrading the runtime and then the skills gives no warning, renders the new prompt and installs the agents"""
        home = self.runtime("si-home-upgrade", legacy="ho_author() { echo handoff-author; }\n")
        target = self.repo("si-upgrade")
        agent = target / ".claude/agents/github-pr-agent.md"
        agent.parent.mkdir(parents=True)
        agent.write_text("---\nname: github-pr-agent\n---\nauthor_file=<old>\n")
        self.box.run(["bash", entry("route").with_name("install.sh")], env={"HOME": home}, stderr=subprocess.STDOUT)
        out = self.install(target, home)
        self.expect(out, absent=("handoff runtime", "loop is in progress"))
        code = ('import sys; sys.path[:0] = [sys.argv[1], sys.argv[2]]; from handoff_runtime import prompts; '
                'print(prompts.render("p {author}", "c", "h", "1", "r", "codex", "gpt-6.1-sol"))')
        rendered = self.box.run(["python3", "-I", "-B", "-c", code, home / RUNTIME, home / ".config/wk-workflow/agent"],
                                stderr=subprocess.DEVNULL).stdout
        self.assertTrue(grep(rendered, "啟動時的工具是 Codex、範本 model 是 gpt-6.1-sol", fixed=True)
                        and not grep(rendered, "handoff-author"), rendered)
        for role in ("repo-pr-agent", "repo-issue-agent"):
            for dirname, ext in ((".claude", "md"), (".codex", "toml")):
                installed = target / dirname / "agents" / f"{role}.{ext}"
                self.assertTrue(installed.is_file() and not grep(read(installed), "author_file"), out.stdout)

    def test_install_33(self):
        """example templates set none of the settings that moved to workflows.yaml"""
        self.assertTrue(EXAMPLE.is_file())
        keys = ("review.worktree", "finish.worktree", "finish.trigger", "max_rounds")
        self.assertEqual([self.get(key) for key in keys], [None, None, None, None])

    def test_install_34(self):
        """every role template sets harness, model, effort and name, and none sets prompt"""
        missing = [f"{role}.{key}" for role in ("engineer", "reviewer", "closer")
                   for key in ("harness", "model", "effort", "name")
                   if self.get(f"{role}.{key}") is None]
        self.assertFalse(missing, missing)
        present = [f"{role}.prompt" for role in ("engineer", "reviewer", "closer", "design_review")
                   if self.get(f"{role}.prompt") is not None]
        self.assertFalse(present, present)
