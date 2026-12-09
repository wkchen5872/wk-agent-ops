"""hosts/*.report: one attempt to message the session that started a loop (add-handoff-blocked-routing design D1),
through each adapter's fake CLI."""
import json
import os
import unittest

import handoffcases  # noqa: F401  (puts handoff_runtime on the path)
from handoff_runtime.hosts import herdr, herdr_app, xirp
from handoff_runtime.hosts.delivery import Status
from loopfixture import Fixture

NO_HOST = {"HC_TERMINAL_ID": "", "HERDR_ENV": "", "HERDR_PANE_ID": "", "CHIRP_SESSION_ID": ""}


class ReportTest(unittest.TestCase):
    def setUp(self):
        self.fx = Fixture()
        self.state = str(self.fx.tmp / "state")
        os.makedirs(self.state + "/hc")
        os.makedirs(self.state + "/herdr")

    def tearDown(self):
        self.fx.close()

    def env(self):
        return self.fx.entry_point(self.fx.tmp, dict(NO_HOST, FAKE_XIRP_DIR=self.state))

    def touch(self, name):
        open(self.state + "/" + name, "w").close()

    def read(self, name):
        p = self.state + "/" + name
        return open(p, encoding="utf-8").read() if os.path.exists(p) else ""

    def term(self, t, prog):
        with open("%s/hc/term-%s" % (self.state, t), "w") as f:
            json.dump({"address": t, "state": "live", "argv": [prog], "turn": 1, "cwd": "/w"}, f)

    def pane(self, p, kind):
        with open("%s/herdr/pane-%s" % (self.state, p), "w") as f:
            f.write(kind + "\n")

    def test_herdr_app(self):
        """Herdr app: an idle or working agent receives; closed, another program, or a shell get nothing; a blocked
        agent gets nothing"""
        self.term("tS", "claude")
        self.term("tC", "codex")
        self.term("tW", "claude")
        self.term("tZ", "claude")
        self.touch("hc/working-tW")
        self.touch("hc/shell-tZ")
        with self.env():
            self.assertIs(herdr_app.report("tS", "claude", "hi there").status, Status.CONFIRMED)
            self.assertIs(herdr_app.report("tW", "claude", "busy").status, Status.CONFIRMED)
            for t in ("tGone", "tC", "tZ"):
                with self.subTest(t):
                    d = herdr_app.report(t, "claude", "x")
                    self.assertIs(d.status, Status.FAILED)
                    self.assertTrue(d.reason)
            self.touch("hc/blocked")
            self.assertIs(herdr_app.report("tS", "claude", "x").status, Status.FAILED)
        self.assertEqual(self.read("hc/sends"), "tS\thi there\ntW\tbusy\n")
        self.assertFalse([f for f in os.listdir(self.fx.tmp) if f.endswith("-unconfirmed.txt")])

    def test_herdr_app_role_message(self):
        """Herdr app role message: a working agent receives; a blocked agent or another program gets nothing"""
        loop = self.fx.tmp / "loop"
        loop.mkdir()
        (loop / "loop.yaml").write_text("template_review:\n  harness: codex\nsession_review:\n  happ_tab: tab1\n")
        self.term("t2", "codex")
        self.term("t3", "claude")
        self.touch("hc/working-t2")
        with self.env():
            self.assertIs(herdr_app.message(str(loop), "review", "t2", "round 2").status, Status.CONFIRMED)
            self.assertIs(herdr_app.message(str(loop), "review", "t3", "x").status, Status.FAILED)
            self.touch("hc/blocked")
            self.assertIs(herdr_app.message(str(loop), "review", "t2", "x").status, Status.FAILED)
        self.assertEqual(self.read("hc/sends"), "t2\tround 2\n")

    def test_herdr_app_failed_query(self):
        """Herdr app: when hc get exits non-zero, neither a role message nor a starter report is sent, even with a
        readable live, working answer (codex-handoff-blocked-routing-impl-r01/F-01)"""
        loop = self.fx.tmp / "loop"
        loop.mkdir()
        (loop / "loop.yaml").write_text("template_review:\n  harness: codex\nsession_review:\n  happ_tab: tab1\n")
        self.term("t2", "codex")
        self.touch("hc/working-t2")
        self.touch("hc/get-exit")
        with self.env():
            self.assertIs(herdr_app.message(str(loop), "review", "t2", "x").status, Status.FAILED)
            self.assertIs(herdr_app.report("t2", "codex", "x").status, Status.FAILED)
        self.assertEqual(self.read("hc/sends"), "")

    def test_herdr(self):
        """herdr: an idle or working agent gets the one attempt; a blocked agent is refused by herdr; a closed pane or
        another program gets nothing"""
        self.pane("w1:p1", "claude")
        self.pane("w1:p2", "codex")
        self.touch("herdr/working-w1:p1")
        with self.env():
            self.assertIs(herdr.report("w1:p1", "claude", "hi", "default").status, Status.CONFIRMED)
            for p in ("w1:p9", "w1:p2"):
                with self.subTest(p):
                    self.assertIs(herdr.report(p, "claude", "x", "default").status, Status.FAILED)
            self.touch("herdr/blocked")
            d = herdr.report("w1:p1", "claude", "again", "default")
        self.assertIs(d.status, Status.FAILED)
        self.assertIn("agent_blocked", d.reason)
        self.assertEqual(self.read("herdr/prompts"), "w1:p1\thi\n")

    def test_xirp(self):
        """Xirp: the agent session gets the one attempt and the CLI's result stands; a missing session or another
        program gets nothing"""
        with self.env():
            self.assertIs(xirp.report("x-1", "claude", "hi").status, Status.CONFIRMED)
            self.assertIs(xirp.report("missing-1", "claude", "x").status, Status.FAILED)
            self.assertIs(xirp.report("x-1", "codex", "x").status, Status.FAILED)
            self.touch("msg-fail")
            self.assertIs(xirp.report("x-1", "claude", "again").status, Status.FAILED)
        self.assertEqual(self.read("messages"), "x-1\thi\n")


if __name__ == "__main__":
    unittest.main()
