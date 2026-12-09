"""handoff-route when a write fails (component tests against the fake CLIs, design D11). Each pair was a bash case in
tests/handoff/pi.sh (codex-pi-handoff-r06/F-01, r07/F-01) that made the write fail with a fake cp or mv on PATH, followed
by the retry; here unittest.mock fails the same write in-process, each case checks that the injection hit that write,
and the assertions are the original ones. The names are unchanged.
"""
import contextlib
import errno
import fnmatch
import io
import json
import os
import subprocess
import tempfile
import unittest
from unittest import mock

from handoffcases import FAKES, WRITE_ARG
from handoff_runtime import kvfile
from handoff_runtime.commands import finish, route
from loopfixture import IMPLEMENT_DONE, Fixture, run_main

def copy_failing(part):
    """Patch the route's and the finish's cp to fail for a destination containing part (the fake cp's CP_FAIL_MATCH)."""
    real, hits = route.cp, []

    def fake(src, dst):
        if part in str(dst):
            hits.append(str(dst))
            raise PermissionError(errno.EACCES, "Permission denied", str(dst))
        return real(src, dst)

    @contextlib.contextmanager
    def patch():
        with mock.patch.object(route, "cp", fake), mock.patch.object(finish, "cp", fake):
            yield

    return patch(), hits


def replace_failing(target):
    """Patch os.replace to fail for exactly this destination (the fake mv's MV_FAIL_TARGET)."""
    real, hits = os.replace, []

    def fake(src, dst, *args, **kwargs):
        if fnmatch.fnmatchcase(str(dst), target.replace("[", "[[]")):
            hits.append(str(dst))
            raise PermissionError(errno.EACCES, "Permission denied", str(dst))
        return real(src, dst, *args, **kwargs)

    return mock.patch("os.replace", fake), hits


class StopPayloadTest(unittest.TestCase):
    def setUp(self):
        self.fx = Fixture()
        self.addCleanup(self.fx.close)
        self.root = str(self.fx.tmp / "loop")
        self.fx.new_loop(self.root)
        self.fx.commit_in(self.root, "impl")
        self.fx.hw(self.root, *IMPLEMENT_DONE).check_returncode()
        self.directory = self.root + "/.agent-handoff/add-export"
        self.loop_path = self.directory + "/loop.yaml"
        self.deliver = self.enter_patch("to_reviewer", return_value=route.Outcome("review:sent", "delivered"))
        self.notify = self.enter_patch("notify")

    def enter_patch(self, name, **kwargs):
        patch = mock.patch.object(route, name, **kwargs)
        self.addCleanup(patch.stop)
        return patch.start()

    def template(self, host, harness="agy", native=""):
        for key, value in {
            "implement_template.host": host, "implement_template.harness": harness,
            "implement_template.model": "configured-model", "implementer.session": "t1",
            "implementer.native_session": native,
        }.items():
            kvfile.write_key(self.loop_path, key, value)

    def stop(self, payload, env=None, manual=False):
        data = json.dumps(dict(cwd=self.root, **payload)).encode()
        with self.fx.entry_point(self.root if manual else self.fx.tmp, dict({"HERDR_ENV": "", "HERDR_PANE_ID": "", "CHIRP_SESSION_ID": ""}, **(env or {}))):
            with mock.patch.object(route.sys, "stdin", mock.Mock(buffer=io.BytesIO(data))):
                self.assertEqual(route.main(["--foreground"] if manual else []), 0)

    def read(self, name):
        return self.fx.read(os.path.join(self.directory, name))

    def assert_unprocessed(self):
        self.deliver.assert_not_called()
        self.notify.assert_not_called()
        for name in (".routed", ".notified", "routing.log"):
            self.assertFalse(os.path.exists(os.path.join(self.directory, name)), name)

    def test_non_idle_stop_is_ignored_before_reading_records(self):
        """only JSON true is fully idle when the field is present"""
        with mock.patch.object(route.worktree, "newest_in", wraps=route.worktree.newest_in) as newest:
            for value in (False, None, 1, "true"):
                self.stop({"fullyIdle": value})
            newest.assert_not_called()
        self.assert_unprocessed()
        self.stop({"fullyIdle": True})
        self.stop({"fullyIdle": True})
        self.deliver.assert_called_once()
        self.assertEqual(self.read(".routed"), "01-implement.yaml\n")

    def test_only_the_author_routes_the_first_stop(self):
        """an idle peer in the same worktree cannot route the Antigravity author's record"""
        for host, author, peer in (
            ("herdr", {"HERDR_ENV": "1", "HERDR_PANE_ID": "t1"}, {"HERDR_ENV": "1", "HERDR_PANE_ID": "t2"}),
            ("herdr-app", {"HC_TERMINAL_ID": "t1"}, {"HC_TERMINAL_ID": "t2"}),
        ):
            with self.subTest("only the author routes in %s" % host):
                self.template(host)
                payload = {"fullyIdle": True, "conversationId": "c-1", "modelName": "actual-model"}
                self.stop(dict(payload, fullyIdle=False), author)
                self.stop(dict(payload, conversationId="c-2", modelName="peer-model"), peer)
                self.stop(payload)
                self.assert_unprocessed()
                self.stop(payload, author)
                self.stop(payload, author)
                self.deliver.assert_called_once()
                self.assertEqual(self.read(".routed"), "01-implement.yaml\n")
                self.assertIn("session=%s:t1 native=c-1 model=actual-model\n" % host, self.read("routing.log"))
                self.assertEqual(self.notify.call_args.args[0]["session_id"], "c-1")
                for name in (".routed", "routing.log"):
                    os.remove(os.path.join(self.directory, name))
                self.deliver.reset_mock()
                self.notify.reset_mock()

    def test_pane_requires_the_recorded_conversation(self):
        """a recorded native session must match even when the author's pane matches"""
        self.template("herdr", native="c-1")
        pane = {"HERDR_ENV": "1", "HERDR_PANE_ID": "t1"}
        self.stop({"fullyIdle": True, "conversationId": "c-2"}, pane)
        self.stop({"fullyIdle": True, "session_id": "c-1"}, pane)
        self.stop({"fullyIdle": True, "conversationId": "c-1"}, {"HERDR_PANE_ID": "t1"})
        self.assert_unprocessed()
        self.stop({"fullyIdle": True, "conversationId": "c-1", "session_id": "existing-native"}, pane)
        self.deliver.assert_called_once()
        self.assertIn("native=existing-native model=configured-model(template)", self.read("routing.log"))

    def test_retry_ignores_stop_attribution(self):
        """a peer Stop can retry a failed delivery without attributing it to the peer"""
        self.template("herdr-app")
        self.deliver.side_effect = [route.Outcome("review:failed", "retry"), route.Outcome("review:sent", "delivered")]
        self.stop({"fullyIdle": True, "conversationId": "c-1", "modelName": "author-model"}, {"HC_TERMINAL_ID": "t1"})
        self.assertEqual(self.read(".notified"), "01-implement.yaml\n")
        self.assertEqual(self.read(".routed"), "")
        self.stop({"fullyIdle": True, "conversationId": "c-2", "modelName": "peer-model"}, {"HC_TERMINAL_ID": "t2"})
        self.assertEqual(self.read(".routed"), "01-implement.yaml\n")
        self.assertIn("session=unknown trigger=herdr-app:t2 model=configured-model(template)", self.read("routing.log"))
        self.assertNotIn("peer-model", self.read("routing.log"))
        self.assertEqual(self.notify.call_args.args[0]["session_id"], "")

    def test_foreground_ignores_stop_attribution(self):
        """a foreground run can route without the author or its recorded conversation"""
        self.template("herdr", native="c-1")
        self.stop({"fullyIdle": True, "conversationId": "c-2", "modelName": "peer-model"}, manual=True)
        self.deliver.assert_called_once()
        self.assertIn("session=unknown model=configured-model(template)", self.read("routing.log"))
        self.assertNotIn("peer-model", self.read("routing.log"))
        self.assertEqual(self.notify.call_args.args[0]["session_id"], "")

    def test_claude_stop_still_routes_from_another_pane(self):
        """normal Claude Stop input still routes and uses the herdr template model"""
        self.template("herdr", harness="claude")
        self.stop({"session_id": "claude-session"}, {"HERDR_ENV": "1", "HERDR_PANE_ID": "t2"})
        self.deliver.assert_called_once()
        self.assertIn("session=herdr:t2 native=claude-session model=configured-model(template)", self.read("routing.log"))


class RouteWriteFailureTest(unittest.TestCase):
    def setUp(self):
        self.fx = Fixture()
        self.addCleanup(self.fx.close)

    def croute(self, v, patches=()):
        """croute of pi.sh: the hook run synchronously in the loop's worktree as the Xirp session chirp-1."""
        env = {"HOME": v["HOME"], "HANDOFF_CREATE_WAIT": "2", "HANDOFF_NOTIFY": str(FAKES / "notify.py"), "CHIRP_SESSION_ID": "chirp-1",
               "FAKE_XIRP_DIR": v["STATE"], "FAKE_PROJECT_PATH": v["PROJECT"], "FAKE_PI_DIR": v["FAKE_PI_DIR"]}
        with self.fx.entry_point(v["LD"], env), contextlib.ExitStack() as stack:
            for p in patches:
                stack.enter_context(p)
            return run_main("route", lambda args: route.run(v["LD"], False, route.Stop()) or 0, [])

    def created(self, v):
        return self.fx.read(v["STATE"] + "/count").strip() or "0"

    def kinds(self, v):
        return " ".join(json.loads(l).get("kind", "") for l in self.fx.read(v["STATE"] + "/handoff.jsonl").splitlines() if l)

    def routed(self, v, base):
        return base in self.fx.read(v["LD"] + "/.agent-handoff/add-export/.routed").splitlines()

    def trusted(self, v, wt):
        result = self.fx.run_entry("pi-trust", v["LD"], (wt,), {"HOME": v["HOME"]}, stderr=subprocess.DEVNULL)
        return result.returncode == 0

    def pi_loop(self, *, finish):
        fx = self.fx
        if finish:
            directory, home = fx.pi_finish_loop()
            fx.lset(directory / ".agent-handoff/add-export/loop.yaml", "stage_review.next", "finish")
            fx.pi_review_pass(directory)
        else:
            directory = fx.tmp / "pi-rn"
            fx.new_loop(directory, "new")
            fx.use_project(directory)
            fx.fresh_state("pirn")
            fx.pi_state("rn")
            home = fx.pi_home("rn", directory)
            fx.pi_template(directory, "review_template")
            fx.hw(directory, *IMPLEMENT_DONE).check_returncode()
        return fx.values(home=home, LD=directory)

    def test_finish_copy_fails(self):
        """a failed loop.yaml copy into a new finish worktree opens no session and leaves the review unprocessed"""
        v = self.pi_loop(finish=True)
        ld = v["LD"]
        patch, hits = copy_failing("-finish/")
        self.croute(v, [patch])
        self.assertEqual(hits, [ld + "-finish/.agent-handoff/add-export/loop.yaml"])
        self.assertTrue(self.created(v) == "0" and self.kinds(v) == "attention" and not self.routed(v, "02-review.yaml")
                        and "finish:open-failed" in self.fx.read(ld + "/.agent-handoff/add-export/routing.log"),
                        (self.created(v), self.kinds(v)))

    def test_finish_copy_retried(self):
        """the retry completes the finish worktree's loop.yaml, opens one finish session and the trust check passes"""
        v = self.pi_loop(finish=True)
        ld = v["LD"]
        patch, hits = copy_failing("-finish/")
        self.croute(v, [patch])
        self.croute(v)
        fl = kvfile.load(ld + "-finish/.agent-handoff/add-export/loop.yaml")
        self.assertEqual(hits, [ld + "-finish/.agent-handoff/add-export/loop.yaml"])
        self.assertTrue(self.created(v) == "1" and fl.value("change") == "add-export" and fl.value("implementer.worktree") == ld
                        and fl.value("finish_template.harness") == "pi" and fl.value("finish.worktree") == ld + "-finish"
                        and self.routed(v, "02-review.yaml") and self.trusted(v, ld + "-finish"), self.created(v))

    def test_review_copy_fails(self):
        """a failed loop.yaml copy into a new review worktree opens no reviewer and leaves the record unprocessed"""
        v = self.pi_loop(finish=False)
        patch, hits = copy_failing("-review/")
        self.croute(v, [patch])
        self.assertEqual(hits, [v["LD"] + "-review/.agent-handoff/add-export/loop.yaml"])
        self.assertTrue(self.created(v) == "0" and self.kinds(v) == "attention" and not self.routed(v, "01-implement.yaml"),
                        (self.created(v), self.kinds(v)))

    def test_review_copy_retried(self):
        """the retry copies loop.yaml into the review worktree and opens the reviewer once"""
        v = self.pi_loop(finish=False)
        ld = v["LD"]
        patch, hits = copy_failing("-review/")
        self.croute(v, [patch])
        self.croute(v)
        self.assertEqual(hits, [ld + "-review/.agent-handoff/add-export/loop.yaml"])
        self.assertTrue(self.created(v) == "1" and self.routed(v, "01-implement.yaml")
                        and kvfile.load(ld + "-review/.agent-handoff/add-export/loop.yaml").value("reviewer.worktree") == ld + "-review",
                        self.created(v))

    def test_finish_pointer_fails(self):
        """a failed write of finish.worktree into loop.yaml opens no finish session and leaves the review unprocessed"""
        v = self.pi_loop(finish=True)
        lf = v["LD"] + "/.agent-handoff/add-export/loop.yaml"
        patch, hits = replace_failing(lf)
        self.croute(v, [patch])
        self.assertEqual(hits, [lf])
        self.assertTrue(self.created(v) == "0" and self.kinds(v) == "attention" and not self.routed(v, "02-review.yaml"),
                        (self.created(v), self.kinds(v)))

    def test_finish_pointer_retried(self):
        """after the write succeeds the prepared finish worktree is reused, trusted and opened once"""
        v = self.pi_loop(finish=True)
        ld = v["LD"]
        lf = ld + "/.agent-handoff/add-export/loop.yaml"
        patch, hits = replace_failing(lf)
        self.croute(v, [patch])
        self.croute(v)
        self.assertEqual(hits, [lf])
        self.assertTrue(self.created(v) == "1" and kvfile.load(lf).value("finish.worktree") == ld + "-finish"
                        and kvfile.load(ld + "-finish/.agent-handoff/add-export/loop.yaml").value("finish.worktree") == ld + "-finish"
                        and self.routed(v, "02-review.yaml") and self.trusted(v, ld + "-finish"), self.created(v))

    def test_review_pointer_fails(self):
        """a failed write of reviewer.worktree into loop.yaml opens no reviewer and leaves the record unprocessed"""
        v = self.pi_loop(finish=False)
        lf = v["LD"] + "/.agent-handoff/add-export/loop.yaml"
        patch, hits = replace_failing(lf)
        self.croute(v, [patch])
        self.assertEqual(hits, [lf])
        self.assertTrue(self.created(v) == "0" and self.kinds(v) == "attention" and not self.routed(v, "01-implement.yaml"),
                        (self.created(v), self.kinds(v)))

    def test_review_pointer_retried(self):
        """after the write succeeds the reviewer opens once in a trusted review worktree"""
        v = self.pi_loop(finish=False)
        ld = v["LD"]
        lf = ld + "/.agent-handoff/add-export/loop.yaml"
        patch, hits = replace_failing(lf)
        self.croute(v, [patch])
        self.croute(v)
        self.assertEqual(hits, [lf])
        self.assertTrue(self.created(v) == "1" and self.routed(v, "01-implement.yaml")
                        and kvfile.load(ld + "-review/.agent-handoff/add-export/loop.yaml").value("reviewer.worktree") == ld + "-review"
                        and self.trusted(v, ld + "-review"), self.created(v))


if __name__ == "__main__":
    unittest.main()


class DesignTextTest(unittest.TestCase):
    """commands/route.py: what a design loop's reviewer and author are told (design D6); fields only, not wording."""

    def test_review_text(self):
        """design review request names change-design-review, change, round, commit, reports, handoff-write and the previous report"""
        first = route._review_text("design", "add-export", "3", "abc123", "/w/a", "")
        later = route._review_text("design", "add-export", "3", "abc123", "/w/a", "/w/a/r1.md")
        for t in (first, later):
            for want in ("change-design-review", "add-export", "3", "abc123", "/w/a/.agent-handoff/add-export/reviews/",
                         "handoff-write"):
                self.assertIn(want, t)
        self.assertNotIn("change-impl-review", first)
        self.assertIn("/w/a/r1.md", later)

    def test_repair_text(self):
        """design repair request names the report's absolute path and both full handoff-write commands"""
        t = route._repair_text("design", "add-export", "2", "abc123", "/w/a", ".agent-handoff/add-export/reviews/r.md")
        for want in ("/w/a/.agent-handoff/add-export/reviews/r.md", "abc123", WRITE_ARG,
                     "--change add-export --role implement --status done --head HEAD", "--status blocked", "--note"):
            self.assertIn(want, t)

    def test_implement_text_unchanged(self):
        """an implementation loop's messages come from the same functions as before the design phase"""
        self.assertIn("change-impl-review", route._review_text("implement", "add-export", "2", "abc", "/w/a", ""))
        self.assertIn("/w/a/r.md", route._repair_text("implement", "add-export", "2", "abc", "/w/a", "r.md"))


class PrevReportTest(unittest.TestCase):
    """commands/route.py prev_report: the newest review record that has a report (unify-handoff-record-status D5)."""

    def loop(self, *records):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        tmp = holder.name
        d = os.path.join(tmp, ".agent-handoff", "add-export")
        os.makedirs(d)
        with open(os.path.join(d, "loop.yaml"), "w") as f:
            f.write("change: add-export\nimplementer:\n  worktree: %s\n" % tmp)
        for name, report in records:
            with open(os.path.join(d, name), "w") as f:
                f.write("role: %s\nstatus: done\n%s" % (name[3:-5], "report: %s\n" % report if report else ""))
        return tmp, d

    def test_skips_review_without_report(self):
        """a newer review without a report: the older review's report is the previous one"""
        tmp, d = self.loop(("02-review.yaml", "r1.md"), ("03-implement.yaml", ""), ("04-review.yaml", ""))
        self.assertEqual(route.prev_report(d), tmp + "/r1.md")

    def test_no_review_report(self):
        """no review recorded a report: no previous report"""
        _, d = self.loop(("01-implement.yaml", ""), ("02-review.yaml", ""))
        self.assertIsNone(route.prev_report(d))
        self.assertEqual(route.prev_text(d), "")

    def test_implement_report_not_previous(self):
        """an implement record's report is not the previous review report"""
        _, d = self.loop(("01-implement.yaml", "impl.md"), ("02-review.yaml", ""), ("03-implement.yaml", "impl.md"))
        self.assertIsNone(route.prev_report(d))
