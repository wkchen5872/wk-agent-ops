import os
import tempfile
import unittest

import handoffcases as handoffcases
from handoff_runtime import kvfile


class KvFileTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "loop.yaml")

    def tearDown(self):
        self.dir.cleanup()

    def read(self):
        with open(self.path) as f:
            return f.read()

    def test_creates_missing_file(self):
        """kvfile: writing to a missing file creates it with the section and key, and no temporary file is left"""
        kvfile.write_key(self.path, "reviewer.session", "rev-1")
        self.assertEqual(self.read(), "reviewer:\n  session: rev-1\n")
        self.assertEqual(os.listdir(self.dir.name), ["loop.yaml"])

    def test_top_level_comment_with_colon_ends_section(self):
        """kvfile: like kv_set, a top-level line with a colon (even a comment) ends the section a new key goes into"""
        with open(self.path, "w") as f:
            f.write("reviewer:\n  session: rev-1\n# note: x\n")
        kvfile.write_key(self.path, "reviewer.worktree", "/w")
        self.assertEqual(self.read(), "reviewer:\n  session: rev-1\n  worktree: /w\n# note: x\n")

    def test_absent_and_empty(self):
        """kvfile: an unreadable file reads every key as absent; an empty value is "" and absent is None"""
        self.assertIsNone(kvfile.load(self.path).get("change"))
        kv = kvfile.KV('change:\n  x: "1"\n')
        self.assertEqual((kv.get("change"), kv.get("change.x"), kv.get("change.y")), ("", "1", None))


if __name__ == "__main__":
    unittest.main()
