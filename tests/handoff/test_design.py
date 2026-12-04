"""commands/design.py: who the author of a design loop is (design D3), and which reused reviewer it accepts (D4).
The hosts answer through the fake CLIs, replaying the fields the real CLIs report (Xirp: currentAgent and worktreePath;
hc get: foreground and cwd; herdr: agent get and pane get)."""
import json
import os
import unittest

import handoffcases as handoffcases
from handoff_runtime import HandoffError
from handoff_runtime.commands import design
from handoff_runtime.hosts import herdr, herdr_app, xirp
from loopfixture import Fixture

NO_HOST = {"HC_TERMINAL_ID": "", "HERDR_ENV": "", "HERDR_PANE_ID": "", "CHIRP_SESSION_ID": ""}


class AuthorTest(unittest.TestCase):
    def setUp(self):
        self.fx = Fixture()
        self.state = str(self.fx.tmp / "state")
        os.makedirs(self.state + "/hc")
        os.makedirs(self.state + "/herdr")

    def tearDown(self):
        self.fx.close()

    def env(self, **kw):
        e = dict(NO_HOST, FAKE_XIRP_DIR=self.state)
        e.update(kw)
        return self.fx.entry_point(self.fx.tmp, e)

    def xirp_session(self, **fields):
        with open(self.state + "/session.json", "w") as f:
            json.dump(fields, f)

    def term(self, t, prog, cwd="/w/author"):
        with open("%s/hc/term-%s" % (self.state, t), "w") as f:
            json.dump({"address": t, "state": "live", "argv": [prog], "turn": 1, "cwd": cwd}, f)

    def test_xirp_codex(self):
        """design author: a Xirp session whose currentAgent is codex is a Codex author"""
        self.xirp_session(currentAgent="codex", worktreePath="/w/author")
        with self.env(CHIRP_SESSION_ID="x-1"):
            a = design.author()
        self.assertEqual((a.host, a.session, a.harness), ("xirp", "x-1", "codex"))

    def test_xirp_refusals(self):
        """design author: a Xirp session that cannot be queried, reports no agent, or runs pi is refused naming what it reported"""
        for name, setup, want in (("query fails", lambda: open(self.state + "/get-fail", "w").close(), "(none)"),
                                  ("no currentAgent", lambda: self.xirp_session(worktreePath="/w"), "(none)"),
                                  ("pi", lambda: self.xirp_session(currentAgent="pi"), "pi")):
            with self.subTest("design author: Xirp " + name + " is refused"):
                for f in ("get-fail", "session.json"):
                    if os.path.exists(self.state + "/" + f):
                        os.remove(self.state + "/" + f)
                setup()
                with self.env(CHIRP_SESSION_ID="x-1"), self.assertRaises(HandoffError) as cm:
                    design.author()
                self.assertIn(want, str(cm.exception))

    def test_herdr_app_first(self):
        """design author: a Herdr app terminal comes before an inherited CHIRP_SESSION_ID"""
        self.term("t9", "claude")
        self.xirp_session(currentAgent="codex")
        with self.env(HC_TERMINAL_ID="t9", CHIRP_SESSION_ID="x-1"):
            a = design.author()
        self.assertEqual((a.host, a.session, a.harness), ("herdr-app", "t9", "claude"))

    def test_herdr_needs_pane(self):
        """design author: HERDR_ENV=1 without a pane is not herdr"""
        self.xirp_session(currentAgent="codex")
        with self.env(HERDR_ENV="1", CHIRP_SESSION_ID="x-1"):
            self.assertEqual(design.author().host, "xirp")
        with self.env(HERDR_ENV="1"), self.assertRaises(HandoffError):
            design.author()

    def test_herdr_pane(self):
        """design author: a herdr pane reports its agent and native session"""
        with open(self.state + "/herdr/pane-w1:p1", "w") as f:
            f.write("codex\n")
        with self.env(HERDR_ENV="1", HERDR_PANE_ID="w1:p1", CHIRP_SESSION_ID="x-1"):
            a = design.author()
        self.assertEqual((a.host, a.session, a.harness, a.native), ("herdr", "w1:p1", "codex", "native-w1:p1"))

    def test_no_host(self):
        """design author: outside every host the command refuses"""
        with self.env(), self.assertRaises(HandoffError):
            design.author()

    def test_cwd_of(self):
        """hosts: cwd_of reads hc get's cwd, Xirp's worktreePath and herdr's pane cwd, None when not reported"""
        self.term("t2", "codex", cwd="/w/other")
        self.xirp_session(currentAgent="codex", worktreePath="/w/author")
        with self.env():
            self.assertEqual(herdr_app.cwd_of("t2"), "/w/other")
            self.assertIsNone(herdr_app.cwd_of("t404"))
            self.assertEqual(xirp.cwd_of("x-1"), "/w/author")
            self.assertIsNone(herdr.cwd_of("w9:p9"))
        os.remove(self.state + "/session.json")
        self.xirp_session(currentAgent="codex")
        with self.env():
            self.assertIsNone(xirp.cwd_of("x-1"))


if __name__ == "__main__":
    unittest.main()
