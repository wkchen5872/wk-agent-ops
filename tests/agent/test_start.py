"""agent-start, black box: a temporary repository, fake agents and hosts on PATH (spec agent-start)."""
import json
import unittest

from agentcases import Sandbox


class StartCase(unittest.TestCase):
    def setUp(self):
        self.box = Sandbox()
        self.addCleanup(self.box.close)

    def start(self, *args, cwd=None, tty=True, env=None):
        return self.box.run(args, cwd or self.repo, tty=tty, env=env)

    def agent(self):
        """The one agent call: (argv with the program first, cwd)."""
        calls = [c for c in self.box.calls() if c["prog"] in ("claude", "codex", "pi", "agy")]
        self.assertEqual(len(calls), 1, calls)
        return [calls[0]["prog"]] + calls[0]["argv"], calls[0]["cwd"]

    def no_agent(self):
        self.assertEqual([c for c in self.box.calls() if c["prog"] in ("claude", "codex", "pi", "agy")], [])

    def branch_of(self, d):
        return self.box.git(d, "branch", "--show-current")

    def branches(self):
        return self.box.git(self.repo, "for-each-ref", "--format=%(refname:short)", "refs/heads/").split("\n")

    def worktree_list(self):
        return self.box.git(self.repo, "worktree", "list", "--porcelain")


class CurrentDirectoryTest(StartCase):
    def setUp(self):
        super().setUp()
        self.repo = self.box.tmp / "plain"
        self.repo.mkdir()

    def test_outside_a_repository(self):
        code, out = self.start("--agent", "codex", "--effort", "medium", "--model", "gpt-6.2-sol")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.agent(), (["codex", "-m", "gpt-6.2-sol", "-c", "model_reasoning_effort=medium"],
                                        str(self.repo)))

    def test_branch_outside_a_repository(self):
        code, out = self.start("fix123", "--agent", "claude")
        self.assertNotEqual(code, 0, out)
        self.no_agent()

    def test_worktree_outside_a_repository(self):
        code, out = self.start("--agent", "claude", "--worktree=scratch")
        self.assertNotEqual(code, 0, out)
        self.no_agent()

    def test_built_in_defaults(self):
        code, out = self.start("--agent", "claude")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.agent()[0], ["claude", "--model", "opus", "--effort", "medium", "--name", "claude - plain"])

    def test_agy_default_follows_effort(self):
        code, out = self.start("--agent", "agy", "--effort", "high")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.agent()[0][1:5], ["--model", "gemini-4-hydrogen-high", "--effort", "high"])

    def test_settings_file(self):
        self.box.settings({"effort": "high", "agents": {"codex": {"model": "gpt-6.1-terra"}}})
        code, out = self.start("--agent", "codex")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.agent()[0], ["codex", "-m", "gpt-6.1-terra", "-c", "model_reasoning_effort=high"])
        self.box.reset()
        code, out = self.start("--agent", "codex", "--effort", "low")
        self.assertEqual(self.agent()[0][-1], "model_reasoning_effort=low")

    def test_pi_without_provider(self):
        code, out = self.start("--agent", "pi")
        self.assertNotEqual(code, 0, out)
        self.assertIn("provider", out)
        self.no_agent()

    def test_unknown_agent(self):
        code, out = self.start("--agent", "gemini")
        self.assertNotEqual(code, 0, out)
        for name in ("claude", "codex", "pi", "agy"):
            self.assertIn(name, out)
        self.no_agent()

    def test_prompt_is_the_last_argument(self):
        for agent in ("claude", "codex", "agy"):
            with self.subTest(agent=agent):
                self.box.reset()
                code, out = self.start("--agent", agent, "--prompt", "run the tests")
                self.assertEqual(code, 0, out)
                self.assertEqual(self.agent()[0][-1], "run the tests")

    def test_host_terminal_still_starts_in_place(self):
        code, out = self.start("--agent", "claude", env={"HC_TERMINAL_ID": "t1"})
        self.assertEqual(code, 0, out)
        self.assertEqual(self.agent()[1], str(self.repo))
        self.assertEqual(self.box.calls("herdr-app"), [])


class SwitchTest(StartCase):
    def setUp(self):
        super().setUp()
        self.repo = self.box.repo(branches=("fix/fix123", "feature/feature12345", "feature/x1", "fix/x1"))

    def test_switch_in_place(self):
        code, out = self.start("fix/fix123", "--agent", "claude")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.branch_of(self.repo), "fix/fix123")
        self.assertEqual(self.agent()[1], str(self.repo))

    def test_prefix_added(self):
        code, out = self.start("feature12345", "--agent", "codex")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.branch_of(self.repo), "feature/feature12345")

    def test_already_on_the_branch(self):
        self.box.git(self.repo, "switch", "-q", "fix/fix123")
        (self.repo / "dirty").write_text("x")
        code, out = self.start("fix123", "--agent", "claude")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.branch_of(self.repo), "fix/fix123")
        self.assertEqual(self.agent()[1], str(self.repo))

    def test_several_match(self):
        code, out = self.start("x1", "--agent", "claude")
        self.assertNotEqual(code, 0, out)
        self.assertIn("feature/x1", out)
        self.assertIn("fix/x1", out)
        self.assertEqual(self.branch_of(self.repo), "main")
        self.no_agent()

    def test_create_full_name(self):
        head = self.box.git(self.repo, "rev-parse", "HEAD")
        code, out = self.start("fix/new1", "--agent", "claude")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.branch_of(self.repo), "fix/new1")
        self.assertEqual(self.box.git(self.repo, "rev-parse", "fix/new1"), head)

    def test_bare_name_missing(self):
        code, out = self.start("new1", "--agent", "claude")
        self.assertNotEqual(code, 0, out)
        self.assertIn("new1", out)
        self.assertNotIn("new1", " ".join(self.branches()))
        self.no_agent()

    def test_tag_with_the_branch_name(self):
        self.box.git(self.repo, "branch", "fix/dupe")
        self.box.git(self.repo, "commit", "-q", "--allow-empty", "-m", "tagged")
        self.box.git(self.repo, "tag", "fix/dupe")
        for name in ("dupe", "fix/dupe"):
            with self.subTest(name=name):
                self.box.git(self.repo, "switch", "-q", "main")
                self.box.reset()
                code, out = self.start(name, "--agent", "claude")
                self.assertEqual(code, 0, out)
                self.assertEqual(self.branch_of(self.repo), "fix/dupe")
                self.assertEqual(self.box.git(self.repo, "rev-parse", "HEAD"),
                                 self.box.git(self.repo, "rev-parse", "refs/heads/fix/dupe"))
        self.box.git(self.repo, "switch", "-q", "main")
        self.box.reset()
        code, out = self.start("dupe", "--agent", "claude", "--worktree")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.branch_of(self.repo.parent / "wk-agent-ops-dupe"), "fix/dupe")

    def test_branch_checked_out_elsewhere(self):
        self.box.git(self.repo, "worktree", "add", "-q", str(self.box.tmp / "other"), "fix/fix123")
        code, out = self.start("fix/fix123", "--agent", "claude")
        self.assertNotEqual(code, 0, out)
        self.assertIn("other", out)
        self.assertEqual(self.branch_of(self.repo), "main")
        self.no_agent()


class WorktreeTest(StartCase):
    def setUp(self):
        super().setUp()
        self.repo = self.box.repo(branches=("fix/fix123", "feature/feature12345"))
        self.src = self.repo.parent

    def test_default_path(self):
        code, out = self.start("fix/fix123", "--agent", "claude", "--worktree")
        self.assertEqual(code, 0, out)
        wt = self.src / "wk-agent-ops-fix123"
        self.assertEqual(self.branch_of(wt), "fix/fix123")
        self.assertEqual(self.agent()[1], str(wt))
        self.assertEqual(self.branch_of(self.repo), "main")

    def test_default_path_from_bare_name(self):
        code, out = self.start("feature12345", "--agent", "codex", "--worktree")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.branch_of(self.src / "wk-agent-ops-feature12345"), "feature/feature12345")

    def test_default_path_from_another_worktree(self):
        self.start("fix/fix123", "--agent", "claude", "--worktree")
        self.box.reset()
        code, out = self.start("feature12345", "--agent", "codex", "--worktree", cwd=self.src / "wk-agent-ops-fix123")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.agent()[1], str(self.src / "wk-agent-ops-feature12345"))

    def test_named_directory(self):
        code, out = self.start("fix123", "--agent", "claude", "--worktree=scratch")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.branch_of(self.src / "scratch"), "fix/fix123")

    def test_path(self):
        path = self.box.tmp / "elsewhere" / "wt"
        code, out = self.start("--worktree=" + str(path), "fix123", "--agent", "claude")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.agent()[1], str(path))

    def test_new_branch_in_worktree(self):
        code, out = self.start("fix/new1", "--agent", "claude", "--worktree")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.branch_of(self.src / "wk-agent-ops-new1"), "fix/new1")

    def test_run_again(self):
        self.start("fix/fix123", "--agent", "claude", "--worktree")
        self.box.reset()
        code, out = self.start("fix/fix123", "--agent", "claude", "--worktree")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.agent()[1], str(self.src / "wk-agent-ops-fix123"))

    def test_path_is_taken(self):
        (self.src / "wk-agent-ops-fix123").mkdir()
        code, out = self.start("fix/fix123", "--agent", "claude", "--worktree")
        self.assertNotEqual(code, 0, out)
        self.assertIn(str(self.src / "wk-agent-ops-fix123"), out)
        self.no_agent()

    def test_branch_in_another_worktree(self):
        self.box.git(self.repo, "worktree", "add", "-q", str(self.src / "other"), "fix/fix123")
        code, out = self.start("fix/fix123", "--agent", "claude", "--worktree")
        self.assertNotEqual(code, 0, out)
        self.assertIn(str(self.src / "other"), out)
        self.no_agent()

    def test_existing_worktree_without_branch(self):
        self.box.git(self.repo, "worktree", "add", "-q", str(self.src / "wk-agent-ops-fix123"), "fix/fix123")
        code, out = self.start("--agent", "codex", "--worktree=wk-agent-ops-fix123")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.agent()[1], str(self.src / "wk-agent-ops-fix123"))
        self.assertEqual(self.branch_of(self.src / "wk-agent-ops-fix123"), "fix/fix123")

    def test_new_detached_worktree(self):
        self.box.git(self.repo, "switch", "-q", "fix/fix123")
        self.box.git(self.repo, "commit", "-q", "--allow-empty", "-m", "on fix")
        code, out = self.start("--agent", "claude", "--worktree=scratch")
        self.assertEqual(code, 0, out)
        scratch = self.src / "scratch"
        self.assertEqual(self.branch_of(scratch), "")
        self.assertEqual(self.box.git(scratch, "rev-parse", "HEAD"), self.box.git(self.repo, "rev-parse", "HEAD"))
        self.assertEqual(self.agent()[1], str(scratch))

    def test_path_with_a_newline_is_reused(self):
        for args in (("fix123",), ()):
            with self.subTest(args=args):
                path = self.box.tmp / ("new\nline" + str(len(args)))
                for _ in range(2):
                    self.box.reset()
                    code, out = self.start(*args, "--agent", "claude", "--worktree=" + str(path))
                    self.assertEqual(code, 0, out)
                    self.assertEqual(self.agent()[1], str(path))
                self.assertEqual(self.branch_of(path), "fix/fix123" if args else "")

    def test_branch_in_a_worktree_with_a_newline(self):
        path = self.box.tmp / "new\nline"
        self.box.git(self.repo, "worktree", "add", "-q", str(path), "fix/fix123")
        code, out = self.start("fix/fix123", "--agent", "claude", "--worktree")
        self.assertNotEqual(code, 0, out)
        self.assertIn(str(path), out)
        self.no_agent()

    def test_git_without_nul_output(self):
        """Git without worktree list -z still finds an existing worktree, with and without a branch"""
        path = self.src / "ordinary"
        self.box.git(self.repo, "worktree", "add", "-q", str(path), "fix/fix123")
        env = {"PATH": self.box.git_without_z()}
        for args in (("fix123", "--worktree=ordinary"), ("--worktree=ordinary",)):
            with self.subTest(args=args):
                self.box.reset()
                code, out = self.start(*args, "--agent", "codex", env=env)
                self.assertEqual(code, 0, out)
                self.assertEqual(self.agent()[1], str(path))
        code, out = self.start("fix123", "--agent", "codex", "--worktree", env=env)
        self.assertNotEqual(code, 0, out)
        self.assertIn(str(path), out)

    def test_worktree_list_fails(self):
        code, out = self.start("fix123", "--agent", "codex", "--worktree", env={"PATH": self.box.git_without_z(broken=True)})
        self.assertNotEqual(code, 0, out)
        self.assertIn("cannot list worktrees", out)
        self.assertFalse((self.src / "wk-agent-ops-fix123").exists())
        self.no_agent()

    def test_path_not_a_worktree(self):
        (self.src / "scratch").mkdir()
        code, out = self.start("--agent", "claude", "--worktree=scratch")
        self.assertNotEqual(code, 0, out)
        self.assertIn(str(self.src / "scratch"), out)
        self.no_agent()

    def test_no_value_and_no_branch(self):
        code, out = self.start("--agent", "claude", "--worktree")
        self.assertNotEqual(code, 0, out)
        self.no_agent()


class HostTest(StartCase):
    def setUp(self):
        super().setUp()
        self.repo = self.box.repo(branches=("fix/fix123",))
        self.wt = self.repo.parent / "wk-agent-ops-fix123"

    def test_herdr_app(self):
        code, out = self.start("fix123", "--agent", "codex", "--worktree", tty=False, env={"HC_TERMINAL_ID": "t1"})
        self.assertEqual(code, 0, out)
        self.assertIn(str(self.wt), out)
        (call,) = self.box.calls("herdr-app")
        args = call["argv"]
        self.assertEqual(args[:2], ["do", "space.new"])
        self.assertEqual(args[args.index("--folder") + 1], str(self.wt))
        self.assertEqual(args[args.index("--argv") + 1],
                         '["codex","-m","gpt-6.2-sol","-c","model_reasoning_effort=medium"]')
        self.assertNotIn("--task", args)
        self.no_agent()

    def test_herdr_app_prompt(self):
        code, out = self.start("fix123", "--agent", "agy", "--worktree", "--prompt", "review the diff", tty=False,
                               env={"HC_TERMINAL_ID": "t1"})
        self.assertEqual(code, 0, out)
        args = self.box.calls("herdr-app")[0]["argv"]
        self.assertEqual(args[args.index("--task") + 1], "review the diff")
        self.assertTrue(args[args.index("--argv") + 1].endswith(',"-i"]'), args)

    def test_forced_from_a_terminal(self):
        code, out = self.start("fix123", "--agent", "codex", "--worktree", "--host", "herdr-app")
        self.assertEqual(code, 0, out)
        self.assertEqual(len(self.box.calls("herdr-app")), 1)
        self.no_agent()

    def test_no_host(self):
        code, out = self.start("fix123", "--agent", "claude", "--worktree", "--prompt", "hi", tty=False)
        self.assertEqual(code, 1, out)
        self.assertIn("cd %s && claude --model opus --effort medium --name 'claude - fix123' hi" % self.wt, out)
        self.assertEqual(self.branch_of(self.wt), "fix/fix123")
        self.no_agent()

    def test_host_fails(self):
        self.box.fail("herdr-app")
        code, out = self.start("fix123", "--agent", "codex", "--worktree", tty=False, env={"HC_TERMINAL_ID": "t1"})
        self.assertNotEqual(code, 0, out)
        self.assertIn("herdr-app is not running", out)
        self.assertTrue(self.wt.is_dir())

    def test_unknown_host(self):
        code, out = self.start("fix123", "--agent", "codex", "--worktree", "--host", "tmux")
        self.assertNotEqual(code, 0, out)
        for host in ("herdr-app", "herdr", "xirp"):
            self.assertIn(host, out)
        self.assertFalse(self.wt.exists())

    def test_herdr(self):
        env = {"HERDR_ENV": "1", "HERDR_PANE_ID": "w0:p0", "CHIRP_SESSION_ID": "s1"}
        code, out = self.start("fix123", "--agent", "claude", "--worktree", "--prompt", "go", tty=False, env=env)
        self.assertEqual(code, 0, out)
        calls = [c["argv"] for c in self.box.calls("herdr")]
        self.assertEqual([c[:2] for c in calls], [["tab", "create"], ["agent", "start"], ["agent", "prompt"]])
        self.assertEqual(calls[0][calls[0].index("--cwd") + 1], str(self.wt))
        start = calls[1]
        self.assertEqual(start[start.index("--kind") + 1], "claude")
        self.assertEqual(start[start.index("--pane") + 1], "w1:p1")
        self.assertEqual(start[start.index("--") + 1:], ["--model", "opus", "--effort", "medium", "--name", "claude - fix123"])
        self.assertEqual(calls[2][2:], ["w1:p1", "go"])
        self.assertEqual(self.box.calls("xirp"), [])

    def test_herdr_session(self):
        env = {"HERDR_ENV": "1", "HERDR_PANE_ID": "w0:p0", "HERDR_SESSION": "work"}
        code, out = self.start("fix123", "--agent", "claude", "--worktree", tty=False, env=env)
        self.assertEqual(code, 0, out)
        calls = [c["argv"] for c in self.box.calls("herdr")]
        self.assertEqual([c[:4] for c in calls], [["--session", "work", "tab", "create"], ["--session", "work", "agent", "start"]])

    def test_xirp(self):
        self.box.xirp_project(self.repo)
        code, out = self.start("fix123", "--agent", "codex", "--worktree", "--prompt", "review the diff", tty=False,
                               env={"CHIRP_SESSION_ID": "s1"})
        self.assertEqual(code, 0, out)
        create = [c["argv"] for c in self.box.calls("xirp") if c["argv"][:3] == ["api", "send", "session:create"]]
        self.assertEqual(len(create), 1, self.box.calls("xirp"))
        body = json.loads(create[0][create[0].index("--json") + 1])
        self.assertEqual((body["goal"], body["placement"], body["agent"]["agentName"], body["projectId"]),
                         ("review the diff", {"kind": "directory", "path": str(self.wt)}, "codex", "pj1"))
        self.assertNotIn("worktreePath", body)
        self.assertEqual(body["agent"]["options"], {"model": "gpt-6.2-sol", "reasoning_effort": "medium"})

    def test_xirp_refuses_before_git(self):
        cases = {"no prompt": ("--agent", "codex"), "blank prompt": ("--agent", "codex", "--prompt", "  "),
                 "agy": ("--agent", "agy", "--prompt", "go")}
        self.box.xirp_project(self.repo)
        for name, args in cases.items():
            with self.subTest(name):
                code, out = self.start("fix/new1", "--worktree", *args, tty=False, env={"CHIRP_SESSION_ID": "s1"})
                self.assertNotEqual(code, 0, out)
                self.assertNotIn("fix/new1", self.branches())
                self.assertFalse((self.repo.parent / "wk-agent-ops-new1").exists())
        self.assertIn("--prompt", self.start("fix123", "--agent", "codex", tty=False, env={"CHIRP_SESSION_ID": "s1"})[1])

    def test_xirp_project_query_fails(self):
        self.box.xirp_project(self.repo)
        self.box.fail("xirp")
        code, out = self.start("fix/new1", "--agent", "codex", "--worktree", "--prompt", "go", tty=False,
                               env={"CHIRP_SESSION_ID": "s1"})
        self.assertNotEqual(code, 0, out)
        self.assertIn("xirp is not running", out)
        self.assertNotIn("fix/new1", self.branches())
        self.assertFalse((self.repo.parent / "wk-agent-ops-new1").exists())
        self.assertEqual([c for c in self.box.calls("xirp") if c["argv"][:2] == ["api", "send"]], [])

    def test_xirp_unregistered_repository(self):
        code, out = self.start("fix/new1", "--agent", "codex", "--worktree", "--prompt", "go", tty=False,
                               env={"CHIRP_SESSION_ID": "s1"})
        self.assertNotEqual(code, 0, out)
        self.assertIn(str(self.repo), out)
        self.assertNotIn("fix/new1", self.branches())
        self.assertEqual([c for c in self.box.calls("xirp") if c["argv"][:2] == ["api", "send"]], [])


if __name__ == "__main__":
    unittest.main()
