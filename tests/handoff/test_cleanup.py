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
