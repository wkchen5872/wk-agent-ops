"""git-commit-writer's scripts/trailer: output, errors and the Pi runtime model (one method per named assertion)."""
import os
import subprocess
import unittest

from repocases import TEMPLATE

TRAILER = os.path.join(TEMPLATE, "skills", "git-commit-writer", "scripts", "trailer")
PI_VARS = ("PI_CODING_AGENT", "PI_MODEL", "PI_SUBAGENT_PARENT_SESSION")


def env(**extra):
    e = {k: v for k, v in os.environ.items() if k not in PI_VARS}
    e.update(extra)
    return e


# (name, expected stdout, argv after the script, extra environment)
OUTPUTS = [
    ("Claude Code mapping", "Co-Authored-By: Claude Code <noreply@anthropic.com>\nAI-Assisted-By: Claude Opus 5.5",
     ["--tool", "Claude Code", "--model", "Claude Opus 5.5"], {}),
    ("Codex mapping", "Co-Authored-By: Codex <noreply@openai.com>\nAI-Assisted-By: gpt-6.2-sol",
     ["--tool", "Codex", "--model", "gpt-6.2-sol"], {}),
    ("unmapped tool", "Co-Authored-By: Antigravity\nAI-Assisted-By: Gemini 3",
     ["--tool", "Antigravity", "--model", "Gemini 3"], {}),
    ("case-insensitive mapping", "Co-Authored-By: Claude Code <noreply@anthropic.com>\nAI-Assisted-By: model",
     ["--tool", "cLaUdE cOdE", "--model", "model"], {}),
    ("omitted model", "Co-Authored-By: Pi", ["--tool", "Pi"], {}),
    ("empty model", "Co-Authored-By: Pi", ["--tool", "Pi", "--model", ""], {}),
]
ERRORS = [
    ("omitted tool", ["--model", "model"]),
    ("empty tool", ["--tool", "", "--model", "model"]),
    ("unknown flag", ["--tool", "Codex", "--model", "model", "--unknown"]),
    ("missing flag value", ["--tool", "--model", "model"]),
    ("multiline input", ["--tool", "Codex", "--model", "model\nRefs: #19"]),
]
PI_OUTPUTS = [
    ("Pi runtime model", "Co-Authored-By: Pi\nAI-Assisted-By: model",
     ["--tool", "Pi"], {"PI_CODING_AGENT": "true", "PI_MODEL": "model"}),
    ("Pi subagent runtime model", "Co-Authored-By: Pi\nAI-Assisted-By: model",
     ["--tool", "Pi"], {"PI_CODING_AGENT": "true", "PI_MODEL": "model", "PI_SUBAGENT_PARENT_SESSION": "parent"}),
    ("empty Pi runtime model", "Co-Authored-By: Pi", ["--tool", "Pi"], {"PI_CODING_AGENT": "true", "PI_MODEL": ""}),
    ("Pi model outside Pi", "Co-Authored-By: Codex <noreply@openai.com>", ["--tool", "Codex"], {"PI_MODEL": "stale"}),
    ("unrelated model environment variable", "Co-Authored-By: Codex <noreply@openai.com>",
     ["--tool", "Codex"], {"model": "stale"}),
    ("explicit model takes priority", "Co-Authored-By: Pi\nAI-Assisted-By: explicit",
     ["--tool", "Pi", "--model", "explicit"], {"PI_CODING_AGENT": "true", "PI_MODEL": "runtime"}),
    ("explicit empty model takes priority", "Co-Authored-By: Pi",
     ["--tool", "Pi", "--model", ""], {"PI_CODING_AGENT": "true", "PI_MODEL": "runtime"}),
]


class TrailerTests(unittest.TestCase):
    def check_output(self, expected, args, extra):
        """check_output: succeeds and prints exactly expected plus one newline."""
        done = subprocess.run([TRAILER, *args], env=env(**extra), stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.assertEqual(0, done.returncode, done.stderr)
        self.assertEqual(expected + "\n", done.stdout)

    def check_error(self, args):
        """check_error: fails with stderr and no stdout."""
        done = subprocess.run([TRAILER, *args], env=env(), stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertNotEqual(0, done.returncode)
        self.assertEqual(b"", done.stdout)
        self.assertNotEqual(b"", done.stderr)


def _add(n, name, fn):
    fn.__doc__ = name
    fn.__name__ = "test_%03d" % n
    setattr(TrailerTests, fn.__name__, fn)


_n = 0
for _row in OUTPUTS:
    _n += 1
    _add(_n, _row[0], lambda self, r=_row: self.check_output(r[1], r[2], r[3]))
for _row in ERRORS:
    _n += 1
    _add(_n, _row[0], lambda self, r=_row: self.check_error(r[1]))
for _row in PI_OUTPUTS:
    _n += 1
    _add(_n, _row[0], lambda self, r=_row: self.check_output(r[1], r[2], r[3]))
