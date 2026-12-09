"""prompts: rendering, the record line, a stage's message, switching a template's tool, and overrides."""
import importlib
import os
import shutil
import sys
import tempfile
import unittest

from handoffcases import WRITE_ARG  # (also puts the runtime on sys.path)
from handoff_runtime import kvfile, prompts

AUTHOR = "（啟動資訊，以寫入當下所知的 model 為準）。GitHub 回覆與報告的結尾，依所用 skill 的 trailer 規則寫署名。"
W = WRITE_ARG


class RenderTest(unittest.TestCase):
    def test_render(self):
        for name, args, want in (
            ("render fills every placeholder and the launch line",
             ("p {author} {change} {head} {round} {handoff_write} {report}", "add-export", "abc1234", "2", "rv/r01.md",
              "codex", "gpt-6.1-sol"),
             "p 這個角色啟動時的工具是 Codex、範本 model 是 gpt-6.1-sol" + AUTHOR + " add-export abc1234 2 " + W + " rv/r01.md"),
            ("render without harness and model leaves {author}", ("{author}|{change}", "add-export", "h", "1", "r"),
             "{author}|add-export"),
            ("render names an unknown harness as it is", ("{author}", "c", "h", "1", "r", "other", "m"),
             "這個角色啟動時的工具是 other、範本 model 是 m" + AUTHOR),
            ("render puts the report in last, so a placeholder in its name stays", ("see {report}", "c", "h", "1", "{change}.md"),
             "see {change}.md"),
            ("render fills placeholders in order, so a change naming {head} gets the head", ("{change}/{head}", "x{head}", "abc", "1", "r"),
             "xabc/abc"),
            ("render fills {record}", ("see {record}", "c", "h", "1", "r", None, None, "/w/.agent-handoff/c/02-review.yaml"),
             "see /w/.agent-handoff/c/02-review.yaml"),
            ("render fills {record} with nothing at the start", ("see [{record}]", "c", "h", "1", "r"), "see []"),
        ):
            with self.subTest(name):
                self.assertEqual(prompts.render(*args), want)

    def test_record_line_names_the_writer(self):
        """each stage's record line gives the runtime's writer with --change and --role, and no skill directory"""
        for stage in ("deployment", "log", "smoke-test"):
            line = prompts.record_line(stage, stage == "log", "add-export", "abc1234")
            with self.subTest(stage):
                self.assertIn(W + " --change add-export --role " + stage + " ", line)
                self.assertNotIn(".agents/skills/", line)

    def test_record_line_follows_failure(self):
        """a gate (a stage that sets failure) names failure, --report and the commit handed over; any other stage
        names done and blocked with --head HEAD, whatever its name (design D2)"""
        gate = prompts.record_line("log", True, "add-export", "abc1234")
        for part in ("--status <done|failure|blocked>", "--head abc1234 ", "--report"):
            self.assertIn(part, gate)
        plain = prompts.record_line("review", False, "add-export", "abc1234")
        self.assertIn("--status done --head HEAD ", plain)
        self.assertIn("blocked", plain)
        self.assertNotIn("--report", plain)
        self.assertNotIn("failure", plain)

    def test_message(self):
        """the recorded prompt filled, then the record line, then the launch line for a role; none for the starter"""
        role = prompts.message("Do {change} round {round} {record}", "implement", False, "add-export", "abc", "2", "r",
                               "/x.yaml", "codex", "gpt-6.1-sol")
        self.assertTrue(role.startswith("Do add-export round 2 /x.yaml " + prompts.record_line("implement", False,
                                                                                               "add-export", "abc")), role)
        self.assertTrue(role.endswith(prompts.author("codex", "gpt-6.1-sol")), role)
        starter = prompts.message("Fix {change} {author}", "implement", False, "add-export", "abc", "2", "r", "", "claude")
        self.assertEqual(starter, "Fix add-export  " + prompts.record_line("implement", False, "add-export", "abc"))


class RetoolTest(unittest.TestCase):
    def test_retool(self):
        for name, args, want in (
            ("a session name starting with the old harness follows the new one", ("claude", "codex", "claude - add-export"),
             "codex - add-export"),
            ("a session name not starting with the old harness stays", ("claude", "codex", "Claude Code - x"),
             "Claude Code - x"),
        ):
            with self.subTest(name):
                self.assertEqual(prompts.retool(*args), want)

    def test_compose(self):
        self.assertEqual(prompts.compose("/r {change}", "Be brief."), "/r {change} Be brief.")
        self.assertEqual(prompts.compose("/r {change}", ""), "/r {change}")


class OverrideTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.dir)

    def test_override_file(self):
        f = os.path.join(self.dir, "roles.yaml")
        with open(f, "w") as fh:
            fh.write('implement:\n  harness: "pi"\n  model: "m"\n  effort: "high"\n  provider: "openai-codex"\n'
                     '  billing: "subscription"\n  name: "pi - {change}"\n  prompt: "/skill:openspec-apply-change {change}"\n')
        tail = '  provider: \n  billing: \n  name: "claude - {change}"\n  prompt: "/skill:openspec-apply-change {change}"\n'
        for ov, want, name in (
            ("claude:opus:max", 'implement:\n  harness: "claude"\n  model: "opus"\n  effort: "max"\n' + tail,
             "an override from Pi to Claude Code clears provider and billing and switches the name only"),
            ("claude:sonnet:low", 'implement:\n  harness: "claude"\n  model: "sonnet"\n  effort: "low"\n' + tail,
             "an override that keeps the harness changes only the model and effort"),
        ):
            with self.subTest(name):
                prompts.apply_override(f, "implement", ov)
                with open(f) as fh:
                    self.assertEqual(fh.read(), want)

    def test_antigravity_review_override(self):
        """a Codex reviewer overridden to Antigravity uses the new name and keeps its prompt as written"""
        path = os.path.join(self.dir, "roles.yaml")
        with open(path, "w") as f:
            f.write('host: herdr-app\nreview:\n  harness: codex\n  model: m\n  effort: e\n'
                    '  name: "codex - review - {change}"\n  prompt: "$change-impl-review {change}"\n')
        prompts.apply_override(path, "review", "agy:gemini-4-neon-high:high")
        template = kvfile.load(path)
        self.assertEqual(template.value("review.name"), "agy - review - {change}")
        self.assertEqual(template.value("review.prompt"), "$change-impl-review {change}")


class ImportTest(unittest.TestCase):
    def test_imports(self):
        """prompts imports no proc, git or host"""
        saved = {k: v for k, v in sys.modules.items() if k.startswith("handoff_runtime")}
        try:
            for k in saved:
                del sys.modules[k]
            importlib.import_module("handoff_runtime.prompts")
            loaded = {k for k in sys.modules if k.startswith("handoff_runtime")}
        finally:
            for k in [k for k in sys.modules if k.startswith("handoff_runtime")]:
                del sys.modules[k]
            sys.modules.update(saved)
        self.assertFalse(loaded & {"handoff_runtime.proc", "handoff_runtime.git", "handoff_runtime.hosts"}, sorted(loaded))


if __name__ == "__main__":
    unittest.main()
