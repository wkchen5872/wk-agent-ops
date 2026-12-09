"""handoff-start when the agent's arguments cannot be built (component tests against the fake CLIs, design D11).

Moved from tests/handoff/herdr.sh (codex-extract-handoff-r01/F-02, codex-extract-handoff-r02/F-01); the names are
unchanged. The bash cases cut jq off part-way through decoding the arguments; the Python runtime builds them as a
list, so here unittest.mock makes building them fail in-process, and each case checks that the injection hit once.
"""
import contextlib
import unittest
from unittest import mock

import handoffcases as handoffcases
from handoff_runtime import HandoffError, kvfile
from handoff_runtime.commands import start
from loopfixture import Fixture, run_main

ARGV = '["--model","opus","--effort","high","--name","claude - impl - add-export"]'


class StartArgvFailureTest(unittest.TestCase):
    def setUp(self):
        self.fx = Fixture()
        self.addCleanup(self.fx.close)
        project = self.fx.tmp / "herdr-argv-fail"
        self.fx.herdr_project(project)
        self.fx.fresh_state("h-argv-fail")
        self.v = self.fx.values(Q13=project)
        self.loop = self.v["Q13"] + "-add-export/.agent-handoff/add-export/loop.yaml"

    def start(self, patches=()):
        v = self.v
        env = {"HOME": v["HOME"], "HANDOFF_CREATE_WAIT": "2", "FAKE_XIRP_DIR": v["STATE"], "FAKE_PROJECT_PATH": v["PROJECT"]}
        with self.fx.entry_point(v["Q13"], env), contextlib.ExitStack() as stack:
            for p in patches:
                stack.enter_context(p)
            return run_main("start", start.main, ["add-export"])

    def failed_start(self):
        """Start with argument building failing once; the list holds each call it failed."""
        hits = []

        def fake(t, name, worktree):
            hits.append(name)
            raise HandoffError("cannot decode the agent arguments")

        return self.start([mock.patch("handoff_runtime.hosts.herdr.argv", fake)]) + (hits,)

    def calls(self, text):
        """How many recorded herdr calls contain text (grep -c)."""
        return sum(1 for l in self.fx.read(self.v["STATE"] + "/herdr/calls").splitlines() if text in l)

    def pending(self):
        return kvfile.load(self.loop).value("session_implement.pending_prompt")

    def test_failed_decode_keeps_pane(self):
        """arguments that cannot be decoded in full start no agent and keep the pane for a retry (codex-extract-handoff-r01/F-02)"""
        rc, out, hits = self.failed_start()
        self.assertEqual(hits, ["claude - impl - add-export"])
        self.assertTrue(rc != 0 and self.pending() == "true" and "pane is kept" in out, (rc, self.pending(), out))
        self.assertEqual(self.calls("agent start") + self.calls("agent prompt"), 0)

    def test_retry_after_failed_decode(self):
        """after a failed decode the retry starts the agent once in the same pane with all its arguments (codex-extract-handoff-r02/F-01)"""
        _, _, hits = self.failed_start()
        self.assertEqual(len(hits), 1)
        rc, out = self.start()
        counts = [self.calls(c) for c in ("agent start", "agent prompt", "worktree open")]
        self.assertTrue(rc == 0 and counts == [1, 1, 1], (rc, out, counts))
        self.assertEqual(self.fx.read(self.v["STATE"] + "/herdr/argv-w2:p1").rstrip("\n"), ARGV)
        self.assertNotEqual(self.pending(), "true")
