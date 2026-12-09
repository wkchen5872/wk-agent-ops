"""prompts: rendering, skill prefixes, switching a template's tool, and overrides. Expected strings are what the bash
runtime (ho_render, ho_skill_prefix, ho_retool, ho_apply_override) printed for the same input. The override and
retool cases moved from tests/handoff/install.sh keep their names and expected values."""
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
        review = prompts.compose("review", "", "codex", "")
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
            ("render fills the built-in review prompt",
             (review, "add-export", "abc1234", "3", ".agent-handoff/add-export/reviews/r02.md", "pi", "claude-opus-4-7"),
             "$change-impl-review add-export：這是交接迴圈第 3 輪的實作審查，受審版本為 commit abc1234。報告存到 "
             ".agent-handoff/add-export/reviews/；若有上一輪報告，先讀 .agent-handoff/add-export/reviews/r02.md。結束時依 "
             "agent-handoff Skill 以 " + W + " --change add-export --role review 記錄結果：結論 pass 用 "
             "--status done，changes-required 用 --status failure，blocked 用 --status blocked；--report 指向該報告，"
             "--note 用一句話說明結論。實作者由 handoff hook 通知，你不要自己傳訊。這個角色啟動時的工具是 Pi、範本 model 是 claude-opus-4-7" + AUTHOR),
        ):
            with self.subTest(name):
                self.assertEqual(prompts.render(*args), want)

    def test_writer_is_the_runtime_entry(self):
        """{handoff_write} names the runtime's writer and no path under a skill directory"""
        for stage in prompts.STAGE_PROMPTS:
            text = prompts.render(prompts.compose(stage, "", "claude", ""), "add-export", "h", "1", "r")
            with self.subTest(stage):
                self.assertIn(W + " --change add-export", text)
                self.assertNotIn(".agents/skills/", text)
                self.assertNotIn(".claude/skills/", text)

    def test_skill_prefix(self):
        for text, want in (("/skill:x", "/skill:"), ("/x", "/"), ("$x", "$"), ("x", ""), ("", "")):
            with self.subTest("the skill prefix of '%s' is '%s'" % (text, want)):
                self.assertEqual(prompts.skill_prefix(text), want)


class RetoolTest(unittest.TestCase):
    def test_retool(self):
        for name, args, want in (
            ("a session name starting with the old harness follows the new one", ("claude", "codex", "name", "claude - add-export"),
             "codex - add-export"),
            ("a session name not starting with the old harness stays", ("claude", "codex", "name", "Claude Code - x"),
             "Claude Code - x"),
            ("a switch to Pi rewrites the leading and the embedded commit skill call",
             ("claude", "pi", "prompt", "/openspec-apply-change {change} 用 /git-commit-writer 提交"),
             "/skill:openspec-apply-change {change} 用 /skill:git-commit-writer 提交"),
            ("a switch from Pi rewrites both skill calls",
             ("pi", "claude", "prompt", "/skill:change-impl-review {change} 再用 /skill:git-commit-writer"),
             "/change-impl-review {change} 再用 /git-commit-writer"),
            ("a prompt whose prefix is not followed by a skill name keeps its first word", ("claude", "codex", "prompt", "/ x /git-commit-writer"),
             "/ x $git-commit-writer"),
            ("an unknown new harness keeps the leading call, empties embedded calls and keeps the spacing",
             ("claude", "other", "prompt", "/a b  /git-commit-writer c "), "/a b   c "),
            ("a prompt without a leading skill call still switches the embedded one",
             ("codex", "claude", "prompt", "review {change} $git-commit-writer"), "review {change} /git-commit-writer"),
            # Moved from tests/handoff/install.sh (codex-rda-r02/F-01).
            ("a tool switch keeps /tmp and /workspace and switches only the embedded commit skill",
             ("claude", "codex", "prompt", "/openspec-apply-change {change}。請先讀 /tmp 的報告與 /workspace，再用 /git-commit-writer 提交。"),
             "$openspec-apply-change {change}。請先讀 /tmp 的報告與 /workspace，再用 $git-commit-writer 提交。"),
            ("a tool switch keeps a leading absolute path", ("codex", "pi", "prompt", "/tmp/r.md then $git-commit-writer"),
             "/tmp/r.md then /skill:git-commit-writer"),
            ("a tool switch keeps $branch and switches only the embedded commit skill",
             ("codex", "claude", "prompt", "$change-impl-review {change}：比對 $branch 與 $HOME 後，用 $git-commit-writer 提交。"),
             "/change-impl-review {change}：比對 $branch 與 $HOME 後，用 /git-commit-writer 提交。"),
        ):
            with self.subTest(name):
                self.assertEqual(prompts.retool(*args), want)


class ComposeTest(unittest.TestCase):
    def test_compose(self):
        for name, args, start, end in (
            ("a Codex reviewer's built-in prompt starts with $change-impl-review", ("review", "", "codex", ""),
             "$change-impl-review {change}：", "{author}"),
            ("a Pi implementer's built-in prompt switches both skill calls", ("implement", "", "pi", ""),
             "/skill:openspec-apply-change {change}。", "{author}"),
            ("a Claude Code closer keeps the / call", ("finish", "", "claude", ""), "/openspec-commit {change}。", "{author}"),
            ("instructions follow the prompt after one space", ("implement", "", "claude", "Be brief."),
             "/openspec-apply-change {change}", "{author} Be brief."),
            ("a stage prompt's leading skill call follows the role's tool", ("review", "/r {change}", "codex", "x"),
             "$r {change} x", ""),
            ("a stage prompt already in the tool's syntax is kept", ("review", "$r {change}", "codex", ""), "$r {change}", ""),
            ("a stage prompt switches to Pi", ("implement", "$a {change} 用 $git-commit-writer", "pi", ""),
             "/skill:a {change} 用 /skill:git-commit-writer", ""),
            ("a stage prompt starting with an absolute path is kept", ("review", "/tmp/review.md is the report for {change}",
                                                                      "codex", "x"),
             "/tmp/review.md is the report for {change} x", ""),
            ("a stage prompt without a skill call is kept", ("review", "please review {change}", "codex", "x"),
             "please review {change} x", ""),
        ):
            with self.subTest(name):
                got = prompts.compose(*args)
                self.assertTrue(got.startswith(start) and got.endswith(end), got)
        self.assertIn(" $git-commit-writer ", prompts.compose("implement", "", "codex", ""))


class OverrideTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.dir)

    def test_example_overrides(self):
        # Moved from tests/handoff/install.sh (codex-rda-r01/F-01): a tool override rewrites the embedded commit
        # skill call too, keeping both subjects.
        for ov, sp in (("codex:gpt-x:high", "$"), ("pi:openai-codex/gpt-6.2-sol:high:subscription", "/skill:")):
            with self.subTest("an implement override to %s rewrites both skill calls to %s<skill> and keeps the subjects"
                              % (ov.split(":")[0], sp)):
                f = os.path.join(self.dir, "roles.yaml")
                with open(f, "w") as fh:
                    fh.write('implement:\n  harness: "claude"\n  prompt: "%s"\n' % prompts.compose("implement", "", "claude", ""))
                prompts.apply_override(f, "implement", ov)
                op = kvfile.load(f).value("implement.prompt")
                self.assertTrue(op.startswith(sp + "openspec-apply-change "), op)
                self.assertIn(" %sgit-commit-writer " % sp, op)
                self.assertNotIn(" /git-commit-writer ", op)
                self.assertIn("subject=feat({change}): <摘要>", op)
                self.assertIn("subject=fix({change}): address <review-id>", op)

    def test_override_file(self):
        f = os.path.join(self.dir, "roles.yaml")
        with open(f, "w") as fh:
            fh.write('implement:\n  harness: "pi"\n  model: "m"\n  effort: "high"\n  provider: "openai-codex"\n'
                     '  billing: "subscription"\n  name: "pi - {change}"\n  prompt: "/skill:openspec-apply-change {change}"\n')
        tail = '  provider: \n  billing: \n  name: "claude - {change}"\n  prompt: "/openspec-apply-change {change}"\n'
        for ov, want, name in (
            ("claude:opus:max", 'implement:\n  harness: "claude"\n  model: "opus"\n  effort: "max"\n' + tail,
             "an override from Pi to Claude Code clears provider and billing and switches the name and prompt"),
            ("claude:sonnet:low", 'implement:\n  harness: "claude"\n  model: "sonnet"\n  effort: "low"\n' + tail,
             "an override that keeps the harness changes only the model and effort"),
        ):
            with self.subTest(name):
                prompts.apply_override(f, "implement", ov)
                with open(f) as fh:
                    self.assertEqual(fh.read(), want)

    def test_antigravity_review_override(self):
        """a Codex reviewer overridden to Antigravity uses the new name and skill call"""
        path = os.path.join(self.dir, "roles.yaml")
        with open(path, "w") as f:
            f.write('host: herdr-app\nreview:\n  harness: codex\n  model: m\n  effort: e\n'
                    '  name: "codex - review - {change}"\n  prompt: "$change-impl-review {change}"\n')
        prompts.apply_override(path, "review", "agy:gemini-4-neon-high:high")
        template = kvfile.load(path)
        self.assertEqual(template.value("review.name"), "agy - review - {change}")
        self.assertEqual(template.value("review.prompt"), "/change-impl-review {change}")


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
