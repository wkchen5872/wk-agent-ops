"""loop.yaml copies keep their 0600 source's mode from creation under umask 022, as cp kept it
(codex-handoff-python-impl-r01/F-01): the cases whose later write fails, which no fixture on PATH can reach.
"""
import os
import tempfile
import unittest
from unittest import mock

import handoffcases as handoffcases
from handoff_runtime import cp, kvfile
from handoff_runtime.commands import finish, role


class CpSameFileTest(unittest.TestCase):
    """cp refuses a destination that is the source itself, as cp does ("are identical"), and changes neither
    (codex-handoff-python-impl-r02/F-04)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.src = self.tmp.name + "/loop.yaml"
        with open(self.src, "w") as f:
            f.write("change: add-export\n")
        os.chmod(self.src, 0o600)

    def tearDown(self):
        self.tmp.cleanup()

    def refused(self, dst):
        with self.assertRaises(OSError) as e:
            cp(self.src, dst)
        self.assertIn("identical", str(e.exception))
        with open(self.src) as f:
            self.assertEqual((f.read(), mode(self.src)), ("change: add-export\n", 0o600))

    def test_same_path(self):
        self.refused(self.src)

    def test_hard_link(self):
        os.link(self.src, self.tmp.name + "/hard")
        self.refused(self.tmp.name + "/hard")

    def test_symlink(self):
        os.symlink(self.src, self.tmp.name + "/link")
        self.refused(self.tmp.name + "/link")
        self.assertTrue(os.path.islink(self.tmp.name + "/link"))


def mode(path):
    return os.stat(path).st_mode & 0o7777


class CopyModeTest(unittest.TestCase):
    def setUp(self):
        self.umask = os.umask(0o022)
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        self.loop = self.dir + "/loop.yaml"
        with open(self.loop, "w") as f:
            f.write("change: add-export\nfinish:\n  worktree:\n")
        os.chmod(self.loop, 0o600)

    def tearDown(self):
        os.umask(self.umask)
        self.tmp.cleanup()

    def test_finish_copy_when_the_write_fails(self):
        """the finish worktree's loop.yaml copy is 0600 when writing finish.worktree into it fails"""
        wt = self.dir + "/wt"
        os.mkdir(wt)
        with mock.patch.object(kvfile, "write_key", side_effect=OSError(28, "No space left on device")):
            ok = finish.finish_record(self.dir, wt, "add-export")
        copy = wt + "/.agent-handoff/add-export/loop.yaml"
        self.assertFalse(ok)
        self.assertEqual(oct(mode(copy)), oct(0o600))
        with open(copy) as a, open(self.loop) as b:
            self.assertEqual(a.read(), b.read())

    def test_role_temp_copy_from_creation(self):
        """a role replacement's temporary copy is 0600 when created, and a failed edit leaves loop.yaml as it was"""
        tmp, seen = self.loop + ".new.1", []

        def edit(t):
            seen.append(mode(t))
            raise OSError(28, "No space left on device")
        with open(self.loop) as f:
            before = f.read()
        with self.assertRaises(OSError):
            role._replace_from(self.loop, self.loop, tmp, edit, "cp")
        with open(self.loop) as f:
            self.assertEqual((seen, f.read(), os.path.exists(tmp), mode(self.loop)), ([0o600], before, False, 0o600))

    def test_role_replacement_keeps_the_mode(self):
        """loop.yaml replaced from the 0600 scratch copy stays 0600"""
        scratch = self.dir + "/scratch"
        with open(scratch, "w") as f:
            f.write("change: add-export\n")
        os.chmod(scratch, 0o600)
        role._replace_from(scratch, self.loop, self.loop + ".new.1", lambda t: None)
        self.assertEqual(oct(mode(self.loop)), oct(0o600))
