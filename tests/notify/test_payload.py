"""Payload fields read as `jq -r '.a // .b // empty'` printed them (jq 1.8 output)."""
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "notify"))
from notify_runtime import payload  # noqa: E402


def field(text):
    return payload.field(payload.load(text), "a", "b")


class FieldTests(unittest.TestCase):
    def test_matches_jq(self):
        cases = {
            '{"a":"x"}': "x",
            '{"a":"","b":"y"}': "",
            '{"a":null,"b":"y"}': "y",
            '{"a":false,"b":"y"}': "y",
            '{"a":42}': "42",
            '{"a":-1.5}': "-1.5",
            '{"a":true}': "true",
            '{"a":{"k":[1,"é"]}}': '{\n  "k": [\n    1,\n    "é"\n  ]\n}',
            '{"a":[]}': "[]",
            '{}': "",
            '[1]': "",
            '"s"': "",
            'null': "",
            'bad': "",
            '': "",
            '{"a":"x\\n\\n"}': "x",
            '{"b":"only-b"}': "only-b",
        }
        for text, expected in cases.items():
            with self.subTest(payload=text):
                self.assertEqual(expected, field(text))

    def test_query_error_empties_the_whole_alternative(self):
        # jq: `.workspacePaths[0] // .workspace.project_dir` errors when workspacePaths is a string.
        workspace = (("workspacePaths", 0), ("workspace", "project_dir"), ("workspace", "current_dir"))
        self.assertEqual("", payload.first(payload.load('{"workspacePaths":"s","workspace":{"project_dir":"/p"}}'),
                                           *workspace))
        self.assertEqual("/p", payload.first(payload.load('{"workspace":{"project_dir":"/p"}}'), *workspace))
        self.assertEqual("/w", payload.first(payload.load('{"workspacePaths":["/w"]}'), *workspace))
        self.assertEqual("", payload.first(payload.load('{"workspacePaths":[]}'), *workspace))


if __name__ == "__main__":
    unittest.main()
