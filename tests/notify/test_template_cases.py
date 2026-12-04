"""Template rendering, the event table and the model on template tool lines, moved from the former Bash suite."""

from __future__ import annotations

import re
import shutil
import sys
import unittest

from shellcases import (CODEX_STOP_PAYLOAD, ROOT, SCRIPT_DIR, ShellCase, add_case, codex_model, flag, hook_layout,
                        line, sized)

sys.path.insert(0, str(ROOT))
from notify_runtime import render  # noqa: E402


def render_text(template: str, *pairs: str) -> str:
    """the Bash suite's render_text: render with the given name=value pairs only."""
    return render.render_text(template, dict(pair.split("=", 1) for pair in pairs)).rstrip("\n")


class TemplateTests(ShellCase):
    def test_tpl_01(self):
        """TPL-01: placeholder is replaced"""
        self.assertEqual("📂 fio-pv-twin done", render_text("📂 {project} done", "project=fio-pv-twin"))

    def test_tpl_02(self):
        """TPL-02: values are escaped for Telegram Markdown"""
        self.assertEqual("**Title** a\\_b \\*c\\* \\`d\\` \\[e", render_text("**Title** {message}", "message=a_b *c* `d` [e"))

    def test_tpl_03(self):
        """TPL-03: a line holding only empty placeholders is removed"""
        self.assertEqual("top\nbottom", render_text("top\n{message}\nbottom"))

    def test_tpl_04(self):
        """TPL-03: a line with text around an empty value is kept"""
        self.assertEqual("top\nx  y\nbottom", render_text("top\nx {message} y\nbottom"))

    def test_tpl_05(self):
        """TPL-04: unknown placeholder is left unchanged"""
        self.assertEqual("keep {nope} here", render_text("keep {nope} here"))

    def test_tpl_06(self):
        """TPL-04: a value is not substituted again"""
        self.assertEqual("a {tool} b", render_text("a {message} b", "message={tool}", "tool=Codex"))

    def test_tpl_07(self):
        """TPL-05: shell syntax is delivered literally"""
        marker = self.tmp / "template-executed"
        text = f"$(touch {marker}) `touch {marker}` ${{HOME}}"
        self.assertEqual(text, render_text(text))

    def test_tpl_08(self):
        """TPL-05: template content is never executed"""
        marker = self.tmp / "template-executed"
        render_text(f"$(touch {marker}) `touch {marker}` ${{HOME}}")
        self.assertEqual("false", flag(marker.exists()))


for number, name in enumerate(("completion", "stopped", "question", "action-required", "generic"), 9):
    @add_case(TemplateTests, f"test_tpl_{number:02d}", f"TPL-06: built-in template {name} exists")
    def _(self, name=name):
        self.assertEqual("true", sized(SCRIPT_DIR / "templates" / f"{name}.md"))


class EventTableTests(ShellCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # A copy of the deployed layout whose table can be edited without touching the repo.
        hooks = cls.tmp / "table-layout/hooks"
        hooks.mkdir(parents=True)
        cls.table_hook = hook_layout(hooks, "telegram-notify")
        shutil.copytree(SCRIPT_DIR / "templates", hooks / "templates")
        table = re.sub(r"(?m)^codex-stop\tcompletion\tcompletion", "codex-stop\tcompletion\tgeneric",
                       (SCRIPT_DIR / "events.tsv").read_text())
        (hooks / "events.tsv").write_text(table + "custom-event\tfailure\tcustom\n")
        (hooks / "templates/custom.md").write_text("🧪 custom {project}{title_suffix}\n")

    def table(self, event, env=None):
        return self.hook(event, "Codex", hook=self.table_hook, stdin=CODEX_STOP_PAYLOAD, env=env)

    def test_table_01(self):
        """TABLE-01: repository ships the event table"""
        self.assertEqual("true", sized(SCRIPT_DIR / "events.tsv"))

    def test_table_02(self):
        """TABLE-02: a known event resolves its template through the table"""
        self.assertGrep(self.table("codex-stop"), "AI CLI Event")

    def test_table_03(self):
        """TABLE-02: the table category drives the switch"""
        self.assertEqual("", self.table("codex-stop", {"NOTIFY_COMPLETION": "false"}))

    def test_table_04(self):
        """TABLE-03: a new kind needs only a table row and a template"""
        self.assertGrep(self.table("custom-event"), "🧪 custom codex-project (#a1b2c3d4)")

    def test_table_05(self):
        """TABLE-03: the new kind follows its category switch"""
        self.assertEqual("", self.table("custom-event", {"NOTIFY_FAILURE": "false"}))

    def test_table_06(self):
        """TABLE-04: an event absent from the table keeps the generic message"""
        self.assertGrep(self.table("not-in-table"), "AI CLI Event")


class ModelTemplateTests(ShellCase):
    """Every built-in template with a tool line shows the model after the tool name."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user_home = cls.tmp / "model-user-home"
        (cls.user_home / ".config/ai-notify/templates").mkdir(parents=True)
        (cls.user_home / ".config/ai-notify/templates/completion.md").write_text(
            "🟢 done{title_suffix}\n\n🤖 {tool}{model_family_suffix}\n")

    def test_model_tpl_15(self):
        """MODEL-TPL-02: handoff templates do not show the tool model"""
        text = b"".join(path.read_bytes() for path in sorted((SCRIPT_DIR / "templates").glob("handoff-*.md")))
        self.assertEqual("0", str(sum("model_" in row for row in text.decode().split("\n"))))

    def user_line(self, event, tool, model):
        return line(self.hook(event, tool, stdin=codex_model(model), home=self.user_home, clean=True), 3)

    def test_model_tpl_16(self):
        """MODEL-TPL-03: a user template can drop the version"""
        self.assertEqual("🤖 Claude Code (Opus)", self.user_line("stop", "Claude Code", "claude-opus-5-5"))

    def test_model_tpl_17(self):
        """MODEL-TPL-03: the family label of a GPT model is the model itself"""
        self.assertEqual("🤖 Codex (gpt-6.1-terra)", self.user_line("codex-stop", "Codex", "gpt-6.1-terra"))


for index, name in enumerate(("completion", "question", "stopped", "action-required", "authorization",
                              "authorization-unconfirmed", "generic")):
    @add_case(ModelTemplateTests, f"test_model_tpl_{2 * index + 1:02d}",
              f"MODEL-TPL-01: {name} shows the model on the tool line")
    def _(self, name=name):
        text = (SCRIPT_DIR / "templates" / f"{name}.md").read_text().rstrip("\n")
        self.assertEqual("🤖 Codex (Opus 5.5)", line(render_text(text, "tool=Codex", "model_suffix= (Opus 5.5)"), 3))

    @add_case(ModelTemplateTests, f"test_model_tpl_{2 * index + 2:02d}",
              f"MODEL-TPL-01: {name} without a model keeps the plain tool line")
    def _(self, name=name):
        text = (SCRIPT_DIR / "templates" / f"{name}.md").read_text().rstrip("\n")
        self.assertEqual("🤖 Codex", line(render_text(text, "tool=Codex"), 3))


if __name__ == "__main__":
    unittest.main()
