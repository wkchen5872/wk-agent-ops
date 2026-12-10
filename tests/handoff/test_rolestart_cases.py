"""handoff-start --role, black box (agent-handoff-role-start): one role opened through agent-start's launcher, with the
fake agents and hosts of tests/agent on PATH, in a temporary repository."""
import importlib.util
import json
import unittest
from pathlib import Path

from handoffcases import ROOT, entry

# agent-start's sandbox, loaded by path: tests/agent on sys.path would shadow this directory's test modules.
_spec = importlib.util.spec_from_file_location("agentcases", ROOT / "tests" / "agent" / "agentcases.py")
agentcases = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(agentcases)
Sandbox = agentcases.Sandbox

ROLES = """reviewer:
  host: herdr-app
  harness: codex
  model: gpt-6.2-sol
  effort: high
  name: "codex - review - {change}"
  instructions: "Review only; do not edit."
helper:
  host: herdr-app
  harness: claude
  model: opus
  effort: low
  name: "claude - help"
profiled:
  host: herdr-app
  harness: codex
  model: gpt-6.2-sol
  effort: high
  name: "codex - p"
  profile: handoff-net
pirole:
  host: herdr-app
  harness: pi
  provider: openai-codex
  model: gpt-6.2-sol
  effort: high
  billing: subscription
  name: "pi - p"
  instructions: "Go."
plain:
  harness: claude
  model: opus
  effort: low
  name: "claude - plain"
  instructions: "Go."
"""

# A pi that answers the model list and the credential check ($PI_AUTH: the authType, or fail), else the fake agent.
PI = """#!/bin/sh
case "$1" in
  --list-models) printf 'provider model context max-out thinking images\\nopenai-codex gpt-6.2-sol 400K 128K yes yes\\n' ;;
  auth) [ "$PI_AUTH" = fail ] && exit 1; printf '{"status":"ready","authType":"%%s"}\\n' "${PI_AUTH:-oauth}" ;;
  *) exec "%s" "$@" ;;
esac
"""


class RoleStartCases(unittest.TestCase):
    def setUp(self):
        self.box = Sandbox()
        self.addCleanup(self.box.close)
        self.repo = self.box.repo(branches=("fix/fix-typo", "fix/typo"))
        (self.repo / ".agent-handoff").mkdir()
        (self.repo / ".agent-handoff" / "roles.yaml").write_text(ROLES, encoding="utf-8")
        bindir = self.box.tmp / "pi-bin"
        bindir.mkdir()
        (bindir / "pi").write_text(PI % (ROOT / "tests" / "agent" / "fakes" / "pi"), encoding="utf-8")
        (bindir / "pi").chmod(0o755)
        self.box.env["PATH"] = "%s:%s" % (bindir, self.box.env["PATH"])

    def start(self, *args, env=None):
        return self.box.run(args, self.repo, env=env, entry=entry("start"))

    def opened(self):
        """The one herdr-app call: (agent argv, folder, task)."""
        (call,) = self.box.calls("herdr-app")
        a = call["argv"]
        task = a[a.index("--task") + 1] if "--task" in a else ""
        return json.loads(a[a.index("--argv") + 1]), a[a.index("--folder") + 1], task

    def worktrees(self):
        return self.box.git(self.repo, "worktree", "list", "--porcelain").count("worktree ")

    def refused(self, result, *phrases):
        code, out = result
        self.assertNotEqual(code, 0, out)
        for p in phrases:
            self.assertIn(p, out)
        self.assertEqual(self.box.calls("herdr-app"), [])
        self.assertEqual(self.worktrees(), 1, out)
        return out

    def test_role_with_branch(self):
        """a role with a branch opens its tool, model and effort in that branch's worktree, and records no loop"""
        code, out = self.start("fix-typo", "--role", "reviewer")
        self.assertEqual(code, 0, out)
        argv, folder, task = self.opened()
        self.assertEqual(argv, ["codex", "-m", "gpt-6.2-sol", "-c", "model_reasoning_effort=high"])
        self.assertEqual(self.box.git(folder, "branch", "--show-current"), "fix/fix-typo")
        self.assertNotEqual(folder, str(self.repo))
        self.assertEqual(task, "Review only; do not edit.")
        self.assertFalse((self.repo / ".agent-handoff" / "fix-typo").exists())
        self.assertFalse((Path(folder) / ".agent-handoff").exists())

    def test_role_without_branch(self):
        """without a branch the role opens in the current directory and no branch or worktree changes"""
        code, out = self.start("--role", "helper", "--prompt", "summarise notes/1205.md")
        self.assertEqual(code, 0, out)
        argv, folder, task = self.opened()
        self.assertEqual((argv[:5], folder, task), (["claude", "--model", "opus", "--effort", "low"], str(self.repo),
                                                    "summarise notes/1205.md"))
        self.assertEqual((self.box.git(self.repo, "branch", "--show-current"), self.worktrees()), ("main", 1))

    def test_instructions_then_prompt(self):
        """the first message is the instructions followed by --prompt"""
        code, out = self.start("--role", "reviewer", "--prompt", "check docs/x.md")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.opened()[2], "Review only; do not edit. check docs/x.md")

    def test_unknown_role(self):
        """an unknown role lists the defined roles and opens nothing"""
        out = self.refused(self.start("--role", "nobody", "--prompt", "x"), "nobody")
        self.assertIn("reviewer, helper, profiled, pirole, plain", out)

    def test_nothing_to_send(self):
        """a role without instructions and no --prompt is refused, saying to add one"""
        self.refused(self.start("--role", "helper"), "--prompt", "instructions")

    def test_loop_options_refused(self):
        """--role with a loop option is refused naming both"""
        for opt in (("--workflow", "coding-auto-flow"), ("--set", "implement=claude:opus:high"),
                    ("--set", "review=claude:opus:high"), ("--worktree", "new"), ("--session", "review=s1")):
            with self.subTest(opt[0]):
                self.refused(self.start("fix-typo", "--role", "reviewer", *opt), "--role", opt[0])

    def test_prompt_without_value(self):
        """--prompt with no value, a blank one, or exactly one of handoff-start's option names is refused before any
        branch, worktree or session, for a role with and without instructions"""
        for role in ("reviewer", "helper"):
            for args in (("--prompt",), ("--prompt", ""), ("--prompt", "   "), ("--prompt", "--set"),
                         ("--prompt", "-h"), ("--prompt", "--worktree")):
                with self.subTest(role=role, args=args):
                    self.box.reset()
                    self.refused(self.start("fix/new-one", "--role", role, *args), "--prompt needs")
                    self.assertEqual(self.box.git(self.repo, "branch", "--list", "fix/new-one"), "")

    def test_prompt_starting_with_an_option_name(self):
        """the value after --prompt is always the task text, even when it starts with an option name"""
        for role, want in (("reviewer", "Review only; do not edit. --worktree 的行為請檢查"),
                           ("helper", "--worktree 的行為請檢查")):
            with self.subTest(role):
                self.box.reset()
                code, out = self.start("--role", role, "--prompt", "--worktree 的行為請檢查")
                self.assertEqual(code, 0, out)
                self.assertEqual(self.opened()[2], want)

    def test_prompt_without_role(self):
        """--prompt without --role is refused and starts no loop"""
        self.refused(self.start("add-export", "--prompt", "be quick"), "--prompt needs --role")

    def test_other_prefix_with_role(self):
        """fix/<name> opens with --role, created when missing; the same argument without --role is refused"""
        self.refused(self.start("fix/new-one"), "feature/<change-id>")
        self.assertNotIn("fix/new-one", self.box.git(self.repo, "branch", "--list", "fix/new-one"))
        code, out = self.start("fix/new-one", "--role", "reviewer", "--prompt", "review")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.box.git(self.opened()[1], "branch", "--show-current"), "fix/new-one")

    def test_bare_name_with_role(self):
        """a bare name agent-start resolves to fix/<name> opens there with --role"""
        code, out = self.start("typo", "--role", "reviewer", "--prompt", "review")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.box.git(self.opened()[1], "branch", "--show-current"), "fix/typo")

    def test_profile_refused(self):
        """a role with profile is refused before any worktree or session"""
        self.refused(self.start("fix-typo", "--role", "profiled", "--prompt", "x"), "profile")

    def test_pi_billing_matches(self):
        """a Pi role whose billing matches opens on <provider>/<model>"""
        code, out = self.start("--role", "pirole")
        self.assertEqual(code, 0, out)
        argv = self.opened()[0]
        self.assertEqual(argv[:5], ["pi", "--provider", "openai-codex", "--model", "gpt-6.2-sol"])

    def test_pi_billing_refused(self):
        """a Pi role whose billing does not match, or cannot be checked, is refused before any worktree or session"""
        for auth, phrase in (("api_key", "billing"), ("fail", "credential check")):
            with self.subTest(auth):
                self.refused(self.start("fix-typo", "--role", "pirole", env={"PI_AUTH": auth}), "pirole", phrase)

    def test_role_opens_on_session_host(self):
        """a role with no host opens on the host of the session running the command"""
        code, out = self.start("--role", "plain", env={"HC_TERMINAL_ID": "tS"})
        self.assertEqual(code, 0, out)
        self.assertEqual(self.opened()[1], str(self.repo))

    def test_role_host_over_session(self):
        """the role's own host wins over the session's"""
        code, out = self.start("--role", "reviewer", env={"HERDR_ENV": "1", "HERDR_PANE_ID": "p1"})
        self.assertEqual(code, 0, out)
        self.assertEqual(len(self.box.calls("herdr-app")), 1, out)

    def test_role_host_option(self):
        """--host wins over the role's own host"""
        code, out = self.start("--role", "reviewer", "--host", "herdr", env={"HC_TERMINAL_ID": "tS"})
        self.assertTrue(self.box.calls("herdr"), out)
        self.assertEqual(self.box.calls("herdr-app"), [], out)

    def test_role_without_host_in_plain_terminal(self):
        """a role with no host outside any host session is refused naming --host"""
        self.refused(self.start("--role", "plain"), "--host")

    def test_role_top_level_host_ignored(self):
        """a top-level host in roles.yaml is ignored: the role opens on the session's host"""
        roles = self.repo / ".agent-handoff" / "roles.yaml"
        roles.write_text("host: xirp\n" + ROLES, encoding="utf-8")
        code, out = self.start("--role", "plain", env={"HERDR_ENV": "1", "HERDR_PANE_ID": "p1"})
        self.assertEqual(code, 0, out)
        self.assertTrue(self.box.calls("herdr"), out)
        self.assertEqual(self.box.calls("xirp"), [], out)

if __name__ == "__main__":
    unittest.main()
