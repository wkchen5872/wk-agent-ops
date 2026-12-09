"""handoff-cleanup when archiving fails (component test against the fake CLIs)."""
import os
import unittest
from unittest import mock

import handoffcases as handoffcases
from handoff_runtime.commands import cleanup
from loopfixture import Fixture, run_main


class ArchiveFailureTest(unittest.TestCase):
    def test_mkdir_fails(self):
        """an archive directory that cannot be created is named as mkdir names it, then nothing is removed"""
        fx = Fixture()
        self.addCleanup(fx.close)
        d = str(fx.tmp / "p")
        fx.new_loop(d)
        fx.fresh_state("c1")
        to = d + "/.agent-handoff/archive/add-export/p"
        real, hits = os.makedirs, []

        def makedirs(path, *a, **k):
            if path == to:
                hits.append(path)
                raise PermissionError(13, "Permission denied", path)
            return real(path, *a, **k)

        with fx.entry_point(d, {}), mock.patch("os.makedirs", makedirs):
            rc, out = run_main("cleanup", cleanup.main, ["add-export", "--abandon", "--yes"])
        self.assertEqual(hits, [to])
        self.assertEqual(rc, 1)
        self.assertIn("mkdir: %s: Permission denied\nhandoff-cleanup: could not archive %s/.agent-handoff/add-export; "
                      "nothing was removed\n" % (to, d), out)
        self.assertTrue(os.path.isfile(d + "/.agent-handoff/add-export/loop.yaml"))

    def test_report_copy_fails(self):
        """a report outside the loop directory that cannot be archived stops cleanup, keeping the loop and the task
        it holds (codex-status-impl-r01/F-01)"""
        fx = Fixture()
        self.addCleanup(fx.close)
        d = str(fx.tmp / "p")
        fx.new_loop(d)
        fx.fresh_state("c2")
        with open(d + "/notes.md", "w") as f:
            f.write("evidence\n")
        with open(d + "/.git/info/exclude", "a") as f:
            f.write("/notes.md\n")
        loop = d + "/.agent-handoff/add-export"
        with open(loop + "/01-implement.yaml", "w") as f:
            f.write("change: add-export\nround: 1\nrole: implement\nstatus: done\nhead: x\nreport: notes.md\nnote: n\n")
        real, hits = cleanup.shutil.copy, []

        def copy(src, dst, *a, **k):
            if src.endswith("/notes.md"):
                hits.append(dst)
                raise PermissionError(13, "Permission denied", dst)
            return real(src, dst, *a, **k)

        with fx.entry_point(d, {}), mock.patch.object(cleanup.shutil, "copy", copy):
            rc, out = run_main("cleanup", cleanup.main, ["add-export", "--abandon", "--yes"])
        self.assertEqual(len(hits), 1, out)
        self.assertEqual(rc, 1, out)
        self.assertIn("could not archive %s/notes.md; nothing was removed" % d, out)
        self.assertTrue(os.path.isfile(loop + "/01-implement.yaml"))
        self.assertEqual(open(d + "/notes.md").read(), "evidence\n")
