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

from handoffcases import FAKES
from handoff_runtime import kvfile
from handoff_runtime.commands import route
from loopfixture import IMPLEMENT_DONE, Fixture, run_main

def copy_failing(part):
    """Patch the route's cp to fail for a destination containing part (the fake cp's CP_FAIL_MATCH)."""
    real, hits = route.cp, []

    def fake(src, dst):
        if part in str(dst):
            hits.append(str(dst))
            raise PermissionError(errno.EACCES, "Permission denied", str(dst))
        return real(src, dst)

    @contextlib.contextmanager
    def patch():
        with mock.patch.object(route, "cp", fake):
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
        self.deliver = self.enter_patch("hand_over", return_value=route.Outcome("review:sent", "delivered"))
        self.notify = self.enter_patch("notify")

    def enter_patch(self, name, **kwargs):
        patch = mock.patch.object(route, name, **kwargs)
        self.addCleanup(patch.stop)
        return patch.start()

    def template(self, host, harness="agy", native=""):
        for key, value in {
            "template_implement.host": host, "template_implement.harness": harness,
            "template_implement.model": "configured-model", "session_implement.session": "t1",
            "session_implement.native_session": native,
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

    def test_stop_with_a_background_agent_waits_for_the_next_stop(self):
        """a Claude Code stop routes only once no subagent or workflow is still running"""
        task = {"id": "t", "status": "running", "description": "d"}
        for kinds in (("subagent",), ("workflow",), ("shell", "subagent")):
            self.stop({"background_tasks": [dict(task, type=kind) for kind in kinds]})
        self.assert_unprocessed()
        self.stop({"background_tasks": []})
        self.stop({"background_tasks": []})
        self.deliver.assert_called_once()
        self.assertEqual(self.read(".routed"), "01-implement.yaml\n")

    def test_background_shell_does_not_hold_the_record(self):
        """a dev server may run for the whole session"""
        self.stop({"background_tasks": [{"id": "t", "type": "shell", "status": "running"}]})
        self.deliver.assert_called_once()

    def test_unreadable_background_tasks_do_not_hold_the_record(self):
        for tasks in (None, "subagent", ["subagent"], {"type": "subagent"}):
            with self.subTest(tasks=tasks):
                self.deliver.reset_mock()
                self.stop({"background_tasks": tasks})
                self.deliver.assert_called_once()
                os.remove(os.path.join(self.directory, ".routed"))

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
            fx.pi_review_pass(directory)
        else:
            directory = fx.tmp / "pi-rn"
            fx.new_loop(directory, "new")
            fx.use_project(directory)
            fx.fresh_state("pirn")
            fx.pi_state("rn")
            home = fx.pi_home("rn", directory)
            fx.pi_template(directory, "template_review")
            fx.hw(directory, *IMPLEMENT_DONE).check_returncode()
        return fx.values(home=home, LD=directory)

    def again(self, v, role):
        """The stage that wrote the stopped record writes a new one at the same commit (design D6)."""
        args = IMPLEMENT_DONE if role == "implement" else ("--role", "review", "--status", "done", "--head", "HEAD",
                                                           "--report", "r.md")
        self.fx.hw(v["LD"], *args, env={"PATH": self.fx.fake_path}).check_returncode()

    def stopped(self, v, base, action):
        log = self.fx.read(v["LD"] + "/.agent-handoff/add-export/routing.log")
        self.assertTrue(self.created(v) == "0" and self.kinds(v) == "attention" and self.routed(v, base)
                        and "action=" + action in log, (self.created(v), self.kinds(v), log))

    def test_finish_copy_fails(self):
        """a failed loop.yaml copy into a new finish worktree opens no session, stops for the user and is processed"""
        v = self.pi_loop(finish=True)
        ld = v["LD"]
        patch, hits = copy_failing("-finish/")
        self.croute(v, [patch])
        self.assertEqual(hits, [ld + "-finish/.agent-handoff/add-export/loop.yaml"])
        self.stopped(v, "02-review.yaml", "user:worktree-failed")

    def test_finish_copy_retried(self):
        """after the stop, a new review record completes the finish worktree's loop.yaml and opens one finish session
        that the trust check accepts"""
        v = self.pi_loop(finish=True)
        ld = v["LD"]
        patch, hits = copy_failing("-finish/")
        self.croute(v, [patch])
        self.fx.env.update(FAKE_PI_DIR=v["FAKE_PI_DIR"])
        self.fx.pi_review_pass(ld)
        self.croute(v)
        fl = kvfile.load(ld + "-finish/.agent-handoff/add-export/loop.yaml")
        self.assertEqual(hits, [ld + "-finish/.agent-handoff/add-export/loop.yaml"])
        self.assertTrue(self.created(v) == "1" and fl.value("change") == "add-export"
                        and fl.value("session_implement.worktree") == ld and fl.value("template_finish.harness") == "pi"
                        and fl.value("session_finish.worktree") == ld + "-finish" and self.routed(v, "03-review.yaml")
                        and self.trusted(v, ld + "-finish"), self.created(v))

    def test_review_copy_fails(self):
        """a failed loop.yaml copy into a new review worktree opens no reviewer, stops for the user and is processed"""
        v = self.pi_loop(finish=False)
        patch, hits = copy_failing("-review/")
        self.croute(v, [patch])
        self.assertEqual(hits, [v["LD"] + "-review/.agent-handoff/add-export/loop.yaml"])
        self.stopped(v, "01-implement.yaml", "user:worktree-failed")

    def test_review_copy_retried(self):
        """after the stop, a new implement record copies loop.yaml into the review worktree and opens the reviewer once"""
        v = self.pi_loop(finish=False)
        ld = v["LD"]
        patch, hits = copy_failing("-review/")
        self.croute(v, [patch])
        self.again(v, "implement")
        self.croute(v)
        self.assertEqual(hits, [ld + "-review/.agent-handoff/add-export/loop.yaml"])
        self.assertTrue(self.created(v) == "1" and self.routed(v, "02-implement.yaml")
                        and kvfile.load(ld + "-review/.agent-handoff/add-export/loop.yaml").value("session_review.worktree") == ld + "-review",
                        self.created(v))

    def test_review_pointer_fails(self):
        """a failed write of session_review.worktree into loop.yaml opens no reviewer and stops for the user"""
        v = self.pi_loop(finish=False)
        lf = v["LD"] + "/.agent-handoff/add-export/loop.yaml"
        patch, hits = replace_failing(lf)
        self.croute(v, [patch])
        self.assertEqual(hits, [lf])
        self.stopped(v, "01-implement.yaml", "user:worktree-failed")

    def test_review_pointer_retried(self):
        """after the write succeeds the reviewer opens once in a trusted review worktree"""
        v = self.pi_loop(finish=False)
        ld = v["LD"]
        lf = ld + "/.agent-handoff/add-export/loop.yaml"
        patch, hits = replace_failing(lf)
        self.croute(v, [patch])
        self.again(v, "implement")
        self.croute(v)
        self.assertEqual(hits, [lf])
        self.assertTrue(self.created(v) == "1" and self.routed(v, "02-implement.yaml")
                        and kvfile.load(ld + "-review/.agent-handoff/add-export/loop.yaml").value("session_review.worktree") == ld + "-review"
                        and self.trusted(v, ld + "-review"), self.created(v))


if __name__ == "__main__":
    unittest.main()


class PrevReportTest(unittest.TestCase):
    """commands/route.py prev_report: the newest record of a gate stage (one that sets failure) that has a report
    (generalize-handoff-stages D5)."""

    def loop(self, *records):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        tmp = holder.name
        d = os.path.join(tmp, ".agent-handoff", "add-export")
        os.makedirs(d)
        with open(os.path.join(d, "loop.yaml"), "w") as f:
            f.write("change: add-export\nstart: implement\nstage_implement:\n  next: review\nstage_review:\n  next: end\n"
                    "  failure: implement\nsession_implement:\n  worktree: %s\n" % tmp)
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

    def test_custom_gate(self):
        """the report of a stage without failure is skipped; the newest gate report counts, whatever its name"""
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        d = os.path.join(holder.name, ".agent-handoff", "add-export")
        os.makedirs(d)
        with open(os.path.join(d, "loop.yaml"), "w") as f:
            f.write("change: add-export\nstart: deployment\nstage_deployment:\n  next: log\nstage_log:\n  next: end\n"
                    "  failure: deployment\nsession_deployment:\n  worktree: %s\n" % holder.name)
        for name, report in (("01-deployment.yaml", ""), ("02-log.yaml", "l1.md"), ("03-deployment.yaml", "d2.md")):
            with open(os.path.join(d, name), "w") as f:
                f.write("role: %s\nstatus: done\n%s" % (name[3:-5], "report: %s\n" % report if report else ""))
        self.assertEqual(route.prev_report(d), holder.name + "/l1.md")
