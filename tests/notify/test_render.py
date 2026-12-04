"""Template rendering: escaping, one substitution pass, empty placeholder lines, template choice."""
import os
import sys
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2] / "scripts" / "notify"
sys.path.insert(0, str(ROOT))
from notify_runtime import render  # noqa: E402


class RenderTests(unittest.TestCase):
    def test_values_are_escaped_for_telegram_markdown(self):
        self.assertEqual("**Title** a\\_b \\*c\\* \\`d\\` \\[e",
                         render.render_text("**Title** {message}", {"message": "a_b *c* `d` [e"}))

    def test_one_pass(self):
        self.assertEqual("a {tool} b", render.render_text("a {message} b", {"message": "{tool}", "tool": "Codex"}))
        self.assertEqual("keep {nope} here", render.render_text("keep {nope} here", {}))
        self.assertEqual("{Codex", render.render_text("{{tool}", {"tool": "Codex"}))

    def test_empty_placeholder_lines(self):
        self.assertEqual("top\nbottom", render.render_text("top\n{message}\nbottom", {}))
        self.assertEqual("top\nx  y\nbottom", render.render_text("top\nx {message} y\nbottom", {}))
        self.assertEqual("top\n{nope}", render.render_text("top\n{nope}", {}))
        self.assertEqual("top", render.render_text("top\n {title_suffix}{reason} \n", {}))

    def test_template_choice(self):
        with tempfile.TemporaryDirectory() as folder:
            builtin, user = Path(folder, "builtin"), Path(folder, "user")
            builtin.mkdir()
            user.mkdir()
            for name in ("completion", "stopped", "question"):
                (builtin / f"{name}.md").write_text(f"built-in {name}\n")
            (user / "completion.md").write_text("mine {project}\n")
            (user / "stopped.md").write_text("")
            (user / "question.md").write_text("unreadable\n")
            os.chmod(user / "question.md", 0)
            values = {"project": "p_1"}
            self.assertEqual("mine p\\_1", render.render("completion", builtin, user, values))
            self.assertEqual("built-in stopped", render.render("stopped", builtin, user, values))
            if os.geteuid() != 0:
                self.assertEqual("built-in question", render.render("question", builtin, user, values))
            self.assertIsNone(render.render("missing", builtin, user, values))
            self.assertIsNone(render.render("../completion", builtin, user, values))
            os.chmod(user / "question.md", 0o600)


if __name__ == "__main__":
    unittest.main()
