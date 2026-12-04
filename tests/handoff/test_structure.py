"""The harness layer's boundary: outside harness.py and pi.py, no runtime module names a harness or uses Pi's module.

commands/pi_trust.py is the Pi trigger's own trust check, as handoff-pi-trust was outside the bash check.
"""
import ast
import io
import os
import tokenize
import unittest

import handoffcases as handoffcases
import handoff_runtime

RUNTIME = os.path.dirname(os.path.abspath(handoff_runtime.__file__))
HARNESS_LAYER = {"harness.py", "pi.py", os.path.join("commands", "pi_trust.py")}
NAMES = {"claude", "codex", "pi"}


def hits(path):
    """Each line, outside comments, with a string literal that is exactly a harness name or a use of the name pi."""
    found = []
    with open(path, encoding="utf-8") as f:
        for tok in tokenize.generate_tokens(io.StringIO(f.read()).readline):
            if tok.type == tokenize.STRING:
                try:
                    named = ast.literal_eval(tok.string) in NAMES
                except (ValueError, SyntaxError):
                    named = False
            else:
                named = tok.type == tokenize.NAME and tok.string == "pi"
            if named:
                found.append("%s:%d: %s" % (os.path.relpath(path, RUNTIME), tok.start[0], tok.line.strip()))
    return found


class StructureTest(unittest.TestCase):
    def test_harness_names_stay_in_the_harness_layer(self):
        """no code outside the harness layer compares, cases on a harness name or calls Pi's functions"""
        found = []
        for d, _, files in os.walk(RUNTIME):
            for name in sorted(files):
                path = os.path.join(d, name)
                if name.endswith(".py") and os.path.relpath(path, RUNTIME) not in HARNESS_LAYER:
                    found += hits(path)
        self.assertEqual(found, [])
