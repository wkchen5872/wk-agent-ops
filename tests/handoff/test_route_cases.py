import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
import unittest
from pathlib import Path

from handoffcases import FAKES, WRITE_ARG, Sandbox, entry, grep, read
from handoff_runtime import kvfile

HANDOFF = ".agent-handoff/add-export"
IMPLEMENT = ("--role", "implement", "--status", "done", "--head", "HEAD")
REVIEW_ROLE = ("--role", "review", "--head", "HEAD")
REVIEW = (*REVIEW_ROLE, "--status", "done")
PASS = (*REVIEW, "--report", "r.md")
CHANGES = (*REVIEW_ROLE, "--status", "failure", "--report", "r.md")


class RouteCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.addClassCleanup(cls.box.close)

    def loop(self, name, state, mode="shared", trigger="ask", rounds=3, *, use=True):
        path = self.box.tmp / name
        self.box.new_loop(path, mode, trigger, rounds)
        if use:
            self.box.use_project(path)
        self.box.fresh_state(state)
        return path

    def yaml(self, path):
        return path / HANDOFF / "loop.yaml"

    def log(self, path):
        return read(path / HANDOFF / "routing.log")

    def config(self, path, key):
        return kvfile.load(str(self.yaml(path))).get(key)

    def session(self, n=1):
        return json.loads(read(self.box.state / f"create-{n}.json"))

    def impl(self, path, message):
        self.box.commit_in(path, message)
        head = self.box.git(path, "rev-parse", "HEAD")
        self.box.hw(path, *IMPLEMENT)
        self.box.route_in(path)
        return head

    def review(self, path, status, report):
        self.box.hw(path, *REVIEW_ROLE, "--status", status, "--report", report)
        self.box.route_in(path)

    def pending_pass(self, path):
        self.box.rpt(path)
        self.box.hw(path, *IMPLEMENT)
        self.box.hw(path, *PASS)

    def blocked(self, state):
        path = self.loop(f"route-finish-blocked-{state}", f"r11-{state}")
        self.box.hw(path, "--role", "finish", "--status", "blocked", "--head", "HEAD",
                    "--note", "step 5: doc-updater stopped")
        if state == "dirty":
            (path / "partial-docs.md").write_text("partial docs\n")
        self.box.route_in(path)
        next_steps = ("尚未封存", "handoff-finish add-export", "已封存", "handoff-cleanup add-export --abandon")
        def matches(notice):
            detail, next_step = notice.get("detail"), notice.get("next")
            return (notice.get("kind") == "attention"
                    and isinstance(detail, str) and "step 5: doc-updater stopped" in detail
                    and isinstance(next_step, str) and all(step in next_step for step in next_steps))
        self.assertTrue(self.box.jt(matches), self.box.notes())

    def legacy(self, field):
        path = self.loop(f"route-legacy-{field}", f"r-legacy-{field}", trigger="auto")
        loop = self.yaml(path)
        self.box.lset(loop, "finish_template.worktree", "new")
        if field == "prompt":
            expected = "{delivery}"
            self.box.lset(loop, "finish_template.prompt", "$openspec-commit {change} {delivery}")
        else:
            expected = "finish.delivery"
            self.box.lset(loop, expected, "local")
        missing_host = field == "delivery-with-missing-host"
        if missing_host:
            self.box.lset(loop, "finish_template.host", "herdr")
        self.pending_pass(path)
        before = read(loop)
        if missing_host:
            out = self.box.run_entry("route", path, env={"PATH": self.box.path_without("herdr"),
                                                         "HANDOFF_NOTIFY": FAKES / "notify.py",
                                                         "HANDOFF_ROUTE_WAIT": "1"})
        else:
            out = self.box.route_in(path)
        self.assertEqual((out.returncode, self.box.created(), self.box.msgs(), Path(f"{path}-finish").is_dir(), read(loop)),
                         (0, "0", "", False, before), self.box.notes())
        self.assertIn("02-review.yaml action=user:finish-refused", self.log(path))
        self.assertTrue(self.box.jt(lambda n: n.get("kind") == "attention"
                                    and isinstance(detail := n.get("detail"), str) and expected in detail),
                        self.box.notes())

    def payload(self, payload, index, source):
        name = f"{index}-{source}"
        path = self.loop(f"route-payload-{name}", f"rp{name}")
        self.box.hw(path, *IMPLEMENT)
        env = {"CLAUDE_PROJECT_DIR": path if source == "env" else None}
        cwd = self.other if source == "env" else path
        self.routed_only(path, self.box.route_in(cwd, stdin=payload, env=env))

    def routed_only(self, path, result):
        self.assertEqual((result.returncode, self.box.created()), (0, "1"), result.stdout)
        self.assertTrue(self.box.routed(path, "01-implement.yaml"))
        self.assertFalse((self.other / HANDOFF / ".routed").exists())

    def timed_hook(self, path, payload, maximum, **env):
        started = time.monotonic()
        out = self.box.run_entry("route", path, stdin=payload,
                                 env={"HANDOFF_NOTIFY": FAKES / "notify.py", **env}, stderr=subprocess.STDOUT)
        elapsed = int(time.monotonic() - started)
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertLessEqual(elapsed, maximum, f"exit {out.returncode} after {elapsed}s\n{out.stdout}")

    def reported_round(self, path, filename, content, message="two"):
        report = path / HANDOFF / "reviews" / filename
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(content)
        self.review(path, "failure", str(report.relative_to(path)))
        return report, self.impl(path, message)

    def replace_reviewer(self, path, *args, umask=None):
        previous = os.umask(umask) if umask is not None else None
        try:
            return self.box.role_in(path, "add-export", "review", "claude:opus:high", *args,
                                    "--replace", stderr=subprocess.STDOUT)
        finally:
            if previous is not None:
                os.umask(previous)

    def route_umask(self, path):
        previous = os.umask(0o022)
        try:
            self.box.route_in(path)
        finally:
            os.umask(previous)

    def limit(self, suffix, maximum, rounds):
        path = self.loop(f"limit-{suffix}", f"limit-{suffix}", rounds=maximum)
        self.box.rpt(path)
        for _ in range(rounds):
            self.box.hw(path, *IMPLEMENT)
            self.box.hw(path, *CHANGES)
        self.box.route_in(path)
        return path

    def repaired(self, path):
        self.assertEqual(len(grep(self.box.msgs(), "^impl-1\t")), 1, self.box.msgs())
        self.assertNotIn("round-limit", self.log(path))

    def limited(self, path):
        self.assertEqual(self.box.msgs(), "")
        self.assertIn("action=user:round-limit", self.log(path))

    def invalid_limit(self, maximum):
        suffix = re.sub(r"[^a-z0-9]", "_", maximum)
        path = self.limit(f"bad-{suffix}", maximum, 1)
        self.assertEqual(self.box.msgs(), "", self.log(path))
        self.assertEqual(len(grep(self.log(path), "action=user:invalid-max-rounds", fixed=True)), 1, self.log(path))
        self.assertTrue(self.box.routed(path, "02-review.yaml"))
        self.assertIn(f"stage_implement.max_round「{maximum}」", self.box.notes())

    def test_route_01(self):
        """no record: nothing is sent"""
        type(self).shared = self.loop("route-a", "r1")
        self.box.route_in(self.shared)
        self.assertEqual((self.box.created(), self.box.msgs(), self.box.notes()), ("0", "", ""))

    def test_route_02(self):
        """record without loop.yaml: nothing is sent"""
        path = self.box.tmp / "route-noloop"
        self.box.new_repo(path)
        self.box.hw(path, *IMPLEMENT)
        self.box.route_in(path)
        self.assertEqual((self.box.created(), self.box.msgs()), ("0", ""))

    def test_route_03(self):
        """first implement handoff opens the reviewer in the shared worktree and records it"""
        type(self).first_head = self.impl(self.shared, "one")
        data = self.session()
        agent = data.get("agent", {})
        options = agent.get("options", {})
        self.assertEqual((self.box.created(), data["placement"]["path"], data.get("customName"),
                          agent.get("agentName"), options.get("model"), options.get("reasoning_effort"),
                          self.config(self.shared, "reviewer.session"), self.config(self.shared, "reviewer.worktree")),
                         ("1", str(self.shared), "codex - review - add-export", "codex", "gpt-6.1-sol", "high",
                          "sess-1", str(self.shared)))

    def test_route_04(self):
        """reviewer prompt names the handed-over commit and round"""
        self.assertTrue(grep(self.session()["goal"], f"commit {self.first_head} round 1"))

    def test_route_05(self):
        """reviewer prompt names its launch tool and template model, not handoff-author"""
        goal = self.session()["goal"]
        self.assertIn("啟動時的工具是 Codex、範本 model 是 gpt-6.1-sol", goal)
        self.assertIn("以寫入當下所知的 model 為準", goal)
        self.assertFalse(grep(goal, "{author}"))
        self.assertFalse(grep(goal, "handoff-author|SESSION-ID|## Author|author_file", extended=True))

    def test_route_06(self):
        """the implement record keeps its fields"""
        record = read(self.shared / HANDOFF / "01-implement.yaml")
        self.assertEqual(re.findall(r"^([a-z_]*):", record, re.M), "change round role status head note at".split())

    def test_route_07(self):
        """the routing log keeps its action, session and model fields"""
        self.assertTrue(grep(self.log(self.shared), r"action=reviewer:opened:sess-1 session=[^ ]+ .*model=", extended=True))

    def test_route_08(self):
        """routing log records the action and the session's model"""
        self.assertTrue(grep(self.log(self.shared), r"action=reviewer:opened:sess-1 .*model="))

    def test_route_09(self):
        """outside herdr the routing log names the Xirp session"""
        self.assertTrue(grep(self.log(self.shared), "action=reviewer:opened:sess-1 session=chirp-1 "))

    def test_route_10(self):
        """the same record is routed only once"""
        self.box.route_in(self.shared)
        self.assertEqual(self.box.created(), "1")

    def test_route_11(self):
        """inside a herdr pane the routing log does not name an inherited Xirp session"""
        path = self.loop("route-herdr-env", "r12")
        self.box.hw(path, *IMPLEMENT)
        self.box.route_in(path, env={"HERDR_ENV": "1", "T_SID": "chirp-inherited"})
        self.assertEqual(self.box.created(), "1")
        self.assertIn("action=reviewer:opened", self.log(path))
        self.assertNotIn("chirp-inherited", self.log(path))

    def test_route_12(self):
        """changes-required asks the implementer with the absolute report path and no report content"""
        report = self.shared / "report-r1.md"
        report.write_text("SECRET-FINDING detail\n")
        with (self.shared / ".git/info/exclude").open("a") as exclude:
            exclude.write("/report-*.md\n")
        self.review(self.shared, "failure", report.name)
        msgs = self.box.msgs()
        self.assertTrue(grep(msgs, "^impl-1\t") and grep(msgs, str(report)) and grep(msgs, self.first_head)
                        and not grep(msgs, "SECRET-FINDING"), msgs)

    def test_route_13(self):
        """later implement handoffs message the same reviewer"""
        head = self.impl(self.shared, "two")
        self.assertEqual(self.box.created(), "1")
        self.assertTrue(grep(self.box.msgs(), f"^sess-1\t.*{head}"), self.box.msgs())

    def test_route_15(self):
        """a blocked review only notifies the user"""
        before = self.box.msgs()
        self.box.hw(self.shared, "--role", "review", "--status", "blocked", "--head", "HEAD",
                    "--report", "report-r1.md", "--note", "reply timed out")
        self.box.route_in(self.shared)
        self.assertEqual(len(self.box.msgs().split("\n")), len(before.split("\n")))
        self.assertIn("reply timed out", self.box.notes())

    def test_route_16(self):
        """handoff notices use the handoff event without an environment override"""
        self.assertTrue(grep(self.box.notes(), "^event=handoff action_required=unset "))
        self.assertNotIn("action_required=true", self.box.notes())

    def test_route_17(self):
        """round limit stops automatic repair and notifies the user"""
        path = self.loop("route-limit", "r2", rounds=2)
        self.box.rpt(path)
        for _ in range(2):
            self.box.hw(path, *IMPLEMENT)
            self.box.hw(path, *CHANGES)
        self.box.route_in(path)
        self.assertEqual(self.box.msgs(), "")
        self.assertIn("2 輪上限", self.box.notes())

    def test_route_18(self):
        """pass in a coding-review-flow loop completes it: the user gets the finish and cleanup commands"""
        path = self.loop("route-pass", "r3")
        self.pending_pass(path)
        self.box.route_in(path)
        self.assertEqual(self.box.created(), "0")
        self.assertIn("handoff-finish add-export", self.box.notes())
        self.assertIn("handoff-cleanup add-export", self.box.notes())
        self.assertIn("action=user:pass-end", self.log(path))

    def test_route_19(self):
        """pass in a coding-auto-flow loop opens the finish session"""
        type(self).auto = self.loop("route-auto", "r4", trigger="auto")
        self.pending_pass(self.auto)
        self.box.route_in(self.auto)
        data = self.session()
        self.assertEqual((self.box.created(), data.get("customName"), data["agent"]["options"].get("model"),
                          self.config(self.auto, "finish.session")),
                         ("1", "codex - finish - add-export", "gpt-5.6-terra", "sess-1"))

    def test_route_old_loop_auto(self):
        """a loop.yaml started before workflows with finish.trigger auto still opens the finish session"""
        path = self.loop("route-old-auto", "r4o")
        loop = self.yaml(path)
        text = re.sub(r"^workflow: .*\n|^stage_\w+:\n(  .*\n)*", "", read(loop), flags=re.M)
        loop.write_text(text.replace("change: add-export\n", "change: add-export\nmax_rounds: 3\n")
                        , encoding="utf-8")
        self.box.lset(loop, "finish.trigger", "auto")
        self.assertIsNone(kvfile.load(str(loop)).get("workflow"))
        self.pending_pass(path)
        self.box.route_in(path)
        self.assertEqual((self.box.created(), self.config(path, "finish.session")), ("1", "sess-1"), self.log(path))

    def test_route_20(self):
        """a finish record only notifies the user"""
        self.box.hw(self.auto, "--role", "finish", "--status", "done", "--head", "HEAD")
        before = self.box.created()
        self.box.route_in(self.auto)
        self.assertEqual(self.box.created(), before)
        self.assertIn("收尾結束", self.box.notes())

    def test_route_21(self):
        """a blocked finish notice in a clean worktree gives the reason and both next steps"""
        self.blocked("clean")

    def test_route_22(self):
        """a blocked finish notice in a dirty worktree gives the reason and both next steps"""
        self.blocked("dirty")

    def test_route_23(self):
        """auto finish refuses a legacy delivery and records the stop while the hook exits 0"""
        self.legacy("delivery")

    def test_route_24(self):
        """auto finish refuses a legacy prompt and records the stop while the hook exits 0"""
        self.legacy("prompt")

    def test_route_25(self):
        """auto finish refuses a legacy delivery-with-missing-host and records the stop while the hook exits 0"""
        self.legacy("delivery-with-missing-host")

    def test_route_26(self):
        """auto finish from a separate review worktree refuses the legacy key in the implementer loop without changing either copy"""
        path = self.loop("route-legacy-implementer", "r-legacy-implementer", "new", "auto")
        review = Path(f"{path}-review")
        impl_loop, review_loop = self.yaml(path), self.yaml(review)
        self.box.lset(impl_loop, "finish_template.worktree", "new")
        self.box.hw(path, *IMPLEMENT)
        self.box.route_in(path)
        self.box.wrpt(review)
        self.box.hw(review, *PASS)
        self.box.lset(impl_loop, "finish.delivery", "local")
        before = read(impl_loop), read(review_loop)
        out = self.box.route_in(review)
        self.assertEqual((out.returncode, self.box.created(), self.box.msgs(), Path(f"{path}-finish").is_dir(),
                          self.box.git(path, "branch", "--show-current")), (0, "1", "", False, "feature/add-export"))
        self.assertEqual((read(impl_loop), read(review_loop)), before)
        self.assertIsNone(self.config(review, "finish.delivery"))
        self.assertIn("02-review.yaml action=user:finish-refused", self.log(review))
        self.assertTrue(self.box.jt(lambda n: n.get("kind") == "attention"
                                    and isinstance(detail := n.get("detail"), str)
                                    and str(impl_loop) in detail and "finish.delivery" in detail), self.box.notes())

    def test_route_27(self):
        """auto finish refuses an unclean pass"""
        path = self.loop("route-stale-auto", "r5", trigger="auto")
        self.pending_pass(path)
        (path / "dirty.txt").write_text("x\n")
        self.box.git(path, "add", "dirty.txt")
        self.box.route_in(path)
        self.assertEqual(self.box.created(), "0")
        self.assertIn("add-export", self.box.notes())

    def test_route_28(self):
        """uncommitted changes stop the handoff"""
        path = self.loop("route-unclean", "r6")
        self.box.hw(path, *IMPLEMENT)
        (path / "wip.txt").write_text("wip\n")
        self.box.route_in(path)
        self.assertEqual(self.box.created(), "0")
        self.assertIn("未提交", self.box.notes())

    def test_route_29(self):
        """a moved HEAD stops the handoff"""
        path = self.loop("route-head", "r7")
        self.box.hw(path, *IMPLEMENT)
        self.box.commit_in(path, "moved")
        self.box.route_in(path)
        self.assertEqual(self.box.created(), "0")
        self.assertIn("HEAD", self.box.notes())

    def test_route_30(self):
        """without xirp the hook does nothing and exits 0"""
        path = self.loop("route-noxirp", "r8", use=False)
        self.box.hw(path, *IMPLEMENT)
        out = self.box.run_entry("route", path, ("--foreground",),
                                 {"PATH": self.box.path_without("xirp"), "HANDOFF_NOTIFY": FAKES / "notify.py"})
        self.assertEqual((out.returncode, self.box.created(), self.box.notes()), (0, "0", ""))
        self.assertFalse((path / HANDOFF / ".routed").exists())

    def test_route_31(self):
        """new review worktree is created at the head and both loop copies list it"""
        cls = type(self)
        cls.wa = self.loop("route-sep", "r9", "new")
        cls.wb = Path(f"{self.wa}-review")
        head = self.impl(self.wa, "first")
        self.assertTrue(self.wb.is_dir() and self.yaml(self.wb).is_file())
        self.assertEqual(self.box.git(self.wb, "rev-parse", "HEAD"), head)
        self.assertNotEqual(self.config(self.shared, "reviewer.worktree"), "x")
        self.assertEqual(self.session()["placement"]["path"], str(self.wb))
        for path in (self.wa, self.wb):
            self.assertEqual(self.config(path, "reviewer.worktree"), str(self.wb))
            self.assertEqual(self.config(path, "reviewer.session"), "sess-1")

    def test_route_32(self):
        """review in B is numbered 02 and the implementer gets B's absolute report path"""
        report = self.wb / "reviews/r1.md"
        report.parent.mkdir()
        report.write_text("finding\n")
        common = Path(self.box.git(self.wb, "rev-parse", "--path-format=absolute", "--git-common-dir"))
        (common / "info").mkdir(exist_ok=True)
        with (common / "info/exclude").open("a") as stream:
            stream.write("/reviews/\n")
        self.review(self.wb, "failure", "reviews/r1.md")
        self.assertTrue((self.wb / HANDOFF / "02-review.yaml").is_file())
        self.assertTrue(grep(self.box.msgs(), f"^impl-1\t.*{report}"))

    def test_route_33(self):
        """round 2 moves B to the new head before messaging the reviewer"""
        type(self).round_two = self.impl(self.wa, "second")
        self.assertTrue((self.wa / HANDOFF / "03-implement.yaml").is_file())
        self.assertEqual(self.box.git(self.wb, "rev-parse", "HEAD"), self.round_two)
        self.assertTrue(grep(self.box.msgs(), f"^sess-1\t.*{self.round_two}"))

    def test_route_34(self):
        """pass in B is numbered 04 and notifies the user"""
        self.review(self.wb, "done", "reviews/r1.md")
        self.assertTrue((self.wb / HANDOFF / "04-review.yaml").is_file())
        self.assertIn("handoff-finish add-export", self.box.notes())

    def test_route_35(self):
        """an unclean review worktree is not moved and the reviewer is not messaged"""
        self.box.commit_in(self.wa, "third")
        self.box.hw(self.wa, *IMPLEMENT)
        (self.wb / "leftover.txt").write_text("leftover\n")
        before = len(self.box.msgs().splitlines())
        self.box.route_in(self.wa)
        self.assertEqual(self.box.git(self.wb, "rev-parse", "HEAD"), self.round_two)
        self.assertEqual(len(self.box.msgs().splitlines()), before)
        self.assertIn("審查 worktree", self.box.notes())

    def test_route_36(self):
        """hook mode returns at once and routes in the background"""
        path = self.loop("route-bg", "r10")
        self.box.hw(path, *IMPLEMENT)
        self.timed_hook(path, '{"hook_event_name":"Stop"}', 1, HANDOFF_CREATE_WAIT="2")
        for _ in range(10):
            if read(path / HANDOFF / ".routed"):
                break
            time.sleep(0.5)
        self.assertEqual(self.box.created(), "1")

    def test_route_37(self):
        """with an empty payload the hook routes CLAUDE_PROJECT_DIR before the working directory"""
        type(self).other = self.box.tmp / "route-payload-other"
        self.box.new_loop(self.other)
        self.box.hw(self.other, *IMPLEMENT)
        self.payload("", 1, "env")

    def test_route_38(self):
        """with an empty payload and no CLAUDE_PROJECT_DIR the hook routes the working directory"""
        self.payload("", 1, "pwd")

    def test_route_39(self):
        """with not json { the hook routes CLAUDE_PROJECT_DIR before the working directory"""
        self.payload("not json {", 2, "env")

    def test_route_40(self):
        """with not json { and no CLAUDE_PROJECT_DIR the hook routes the working directory"""
        self.payload("not json {", 2, "pwd")

    def test_route_41(self):
        """with {"hook_event_name":"Stop"} the hook routes CLAUDE_PROJECT_DIR before the working directory"""
        self.payload('{"hook_event_name":"Stop"}', 3, "env")

    def test_route_42(self):
        """with {"hook_event_name":"Stop"} and no CLAUDE_PROJECT_DIR the hook routes the working directory"""
        self.payload('{"hook_event_name":"Stop"}', 3, "pwd")

    def test_route_43(self):
        """with {"cwd":""} the hook routes CLAUDE_PROJECT_DIR before the working directory"""
        self.payload('{"cwd":""}', 4, "env")

    def test_route_44(self):
        """with {"cwd":""} and no CLAUDE_PROJECT_DIR the hook routes the working directory"""
        self.payload('{"cwd":""}', 4, "pwd")

    def test_route_45(self):
        """with {"cwd":null} the hook routes CLAUDE_PROJECT_DIR before the working directory"""
        self.payload('{"cwd":null}', 5, "env")

    def test_route_46(self):
        """with {"cwd":null} and no CLAUDE_PROJECT_DIR the hook routes the working directory"""
        self.payload('{"cwd":null}', 5, "pwd")

    def test_route_47(self):
        """with {"cwd":false} the hook routes CLAUDE_PROJECT_DIR before the working directory"""
        self.payload('{"cwd":false}', 6, "env")

    def test_route_48(self):
        """with {"cwd":false} and no CLAUDE_PROJECT_DIR the hook routes the working directory"""
        self.payload('{"cwd":false}', 6, "pwd")

    def test_route_49(self):
        """a valid cwd in the payload is routed before CLAUDE_PROJECT_DIR and the working directory"""
        path = self.loop("route-payload-cwd", "rp-cwd")
        self.box.hw(path, *IMPLEMENT)
        self.routed_only(path, self.box.route_in(self.other, stdin=json.dumps({"cwd": str(path), "session_id": "native-1"}),
                                                env={"CLAUDE_PROJECT_DIR": self.other}))

    def test_background_route_delivers_payload_after_hook_exits(self):
        path = self.loop("route-background", "r-background")
        self.box.hw(path, *IMPLEMENT)
        gate = self.box.tmp / "allow-background-git"
        shim = self.box.tmp / "gated-git"
        git = shlex.quote(shutil.which("git"))
        gate_arg = shlex.quote(str(gate))
        self.box._executable(
            shim / "git",
            f'#!/usr/bin/env bash\n'
            f'for ((i=0; i<200; i++)); do\n'
            f'  if [[ -f {gate_arg} ]]; then exec {git} "$@"; fi\n'
            f'  sleep 0.05\n'
            f'done\nexit 1\n',
        )
        # Force routing to use the payload, with a field larger than a typical pipe buffer.
        payload = json.dumps({"padding": "x" * (128 * 1024), "cwd": str(path), "session_id": "native-1"})
        try:
            self.timed_hook(self.box.tmp, payload, 4, PATH=f"{shim}:{self.box.fake_path}",
                            CLAUDE_PROJECT_DIR=None, HANDOFF_CREATE_WAIT="2")
            self.assertFalse((path / HANDOFF / ".routed").exists())
        finally:
            gate.touch()
        deadline = time.monotonic() + 10
        while not self.box.routed(path, "01-implement.yaml") and time.monotonic() < deadline:
            time.sleep(0.05)
        self.assertTrue(self.box.routed(path, "01-implement.yaml"), self.log(path))
        self.assertEqual(self.box.created(), "1")

    def test_foreground_without_payload_routes_actual_working_directory(self):
        path = self.loop("route-actual-cwd", "r-actual-cwd")
        self.box.hw(path, *IMPLEMENT)
        result = self.box.run(
            [sys.executable, entry("route"), "--foreground"], cwd=path,
            env={"PATH": self.box.fake_path, "PWD": self.box.tmp, "HANDOFF_NOTIFY": FAKES / "notify.py"},
            stderr=subprocess.STDOUT,
        )
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertTrue(self.box.routed(path, "01-implement.yaml"), self.log(path))

    def test_foreground_routes_working_directory_not_project_env(self):
        """a manual run routes the worktree it is run in, whatever CLAUDE_PROJECT_DIR names"""
        path = self.loop("route-fg-env", "r-fg-env")
        self.box.hw(path, *IMPLEMENT)
        result = self.box.run_entry("route", path, ("--foreground",), stderr=subprocess.STDOUT,
                                    env={"HANDOFF_NOTIFY": FAKES / "notify.py", "CLAUDE_PROJECT_DIR": self.box.tmp})
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertTrue(self.box.routed(path, "01-implement.yaml"), self.log(path))

    def test_foreground_does_not_wait_for_stdin(self):
        """a manual run finishes while its stdin is a pipe that never closes"""
        path = self.loop("route-fg-stdin", "r-fg-stdin")
        self.box.hw(path, *IMPLEMENT)
        env = {**self.box.env, "PATH": self.box.fake_path, "HANDOFF_NOTIFY": str(FAKES / "notify.py")}
        proc = subprocess.Popen([sys.executable, str(entry("route")), "--foreground"], cwd=path, env=env,
                                stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            self.assertEqual(proc.wait(timeout=30), 0)
        finally:
            proc.kill()
            proc.stdin.close()
            proc.wait()
        self.assertTrue(self.box.routed(path, "01-implement.yaml"), self.log(path))

    def test_route_50(self):
        """with a slow git, a hook call that captures its output returns within 2 seconds"""
        shim = self.box.tmp / "slowgit"
        git = shlex.quote(shutil.which("git"))
        self.box._executable(shim / "git", f'#!/usr/bin/env bash\nsleep 5\nexec {git} "$@"\n')
        path = self.loop("route-slow-git", "r-slowgit")
        self.box.hw(path, *IMPLEMENT)
        self.timed_hook(path, json.dumps({"cwd": str(path)}), 2,
                        PATH=f"{shim}:{self.box.fake_path}", HANDOFF_CREATE_WAIT="2")

    def test_route_52(self):
        """round 2 to the open reviewer names the report directory of round 1, the writer and the round 1 report's absolute path"""
        cls = type(self)
        cls.rr = self.loop("route-reports", "r13")
        self.impl(self.rr, "one")
        first = self.session()["goal"]
        report, head = self.reported_round(self.rr, "r1.md", "R1-FINDING\n")
        cls.second_message = grep(self.box.msgs(), "^sess-1\t")[-1]
        self.assertIn(".agent-handoff/add-export/reviews/", first)
        for part in ("第 2 輪", head, str(report.parent) + "/", str(report),
                     WRITE_ARG, "交接迴圈"):
            self.assertIn(part, self.second_message)

    def test_route_53(self):
        """the reviewer message copies no report content and does not mention a PR"""
        self.assertNotIn("R1-FINDING", self.second_message)
        self.assertNotIn("PR", self.second_message)

    def test_route_54(self):
        """the reviewer message names change-impl-review"""
        self.assertIn("change-impl-review", self.second_message)
        self.assertFalse(grep(self.second_message, "(^|[^-])change-review", extended=True))

    def test_route_55(self):
        """a reviewer replaced with another tool opens from the template with round 3, its commit and the round 2 report in another worktree"""
        report, head = self.reported_round(self.rr, "r2.md", "r2\n", "three")
        out = self.replace_reviewer(self.rr, "--worktree", "new")
        data = self.session(2)
        self.assertEqual((out.returncode, data["placement"]["path"], data["agent"].get("agentName")),
                         (0, f"{self.rr}-review", "claude"), out.stdout)
        goal = data["goal"]
        self.assertIn(f"commit {head} round 3", goal)
        self.assertIn(f"previous {report}", goal)
        self.assertTrue(os.access(report, os.R_OK))
        self.assertNotIn("PR", goal)

    def test_route_56(self):
        """when the previous report no longer exists the prompt says it is unavailable"""
        path = self.loop("route-report-gone", "r14")
        self.impl(path, "one")
        report, _ = self.reported_round(path, "r1.md", "r1\n")
        report.unlink()
        out = self.replace_reviewer(path)
        goal = self.session(2)["goal"]
        self.assertEqual(out.returncode, 0, out.stdout)
        for part in ("round 2", str(report), "無法取得"):
            self.assertIn(part, goal)

    def test_route_57(self):
        """the open reviewer gets a report path with literal placeholders verbatim"""
        type(self).literal = self.loop("route-literal", "r15")
        self.impl(self.literal, "one")
        type(self).literal_report, _ = self.reported_round(self.literal, "round {delivery} {handoff_write}.md", "r1\n")
        self.assertIn(str(self.literal_report), grep(self.box.msgs(), "^sess-1\t")[-1])

    def test_route_58(self):
        """a replaced reviewer gets the same path verbatim from the template"""
        out = self.replace_reviewer(self.literal, "--worktree", "new")
        self.assertIn(f"previous {self.literal_report} ", self.session(2)["goal"], out.stdout)

    def test_route_59(self):
        """an unreadable previous report is named unreadable and the round is reviewed as a first round"""
        type(self).unreadable = self.loop("route-unreadable", "r16")
        self.impl(self.unreadable, "one")
        report = self.unreadable / HANDOFF / "reviews/r1.md"
        type(self).unreadable_report = report
        report.parent.mkdir()
        report.write_text("r1\n")
        self.review(self.unreadable, "failure", str(report.relative_to(self.unreadable)))
        report.chmod(0)
        self.addClassCleanup(report.chmod, 0o644)
        self.impl(self.unreadable, "two")
        message = grep(self.box.msgs(), "^sess-1\t")[-1]
        self.assertIn("無法讀取", message)
        self.assertIn("首輪", message)

    def test_route_60(self):
        """a replaced reviewer is told the previous report is unreadable"""
        out = self.replace_reviewer(self.unreadable)
        self.unreadable_report.chmod(0o644)
        self.assertIn("無法讀取", self.session(2)["goal"], out.stdout)

    def test_route_61(self):
        """a review worktree copy keeps the 0600 mode when the reviewer cannot be opened, and the record stays unprocessed"""
        cls = type(self)
        cls.mode = self.loop("route-mode", "r17", "new")
        cls.mode_copy = self.yaml(Path(f"{self.mode}-review"))
        self.yaml(self.mode).chmod(0o600)
        self.box.commit_in(self.mode, "one")
        self.box.hw(self.mode, *IMPLEMENT)
        (self.box.state / "create-fail").touch()
        self.route_umask(self.mode)
        self.assertEqual((self.box.mode_of(self.mode_copy), self.box.created()), ("600", "0"))
        self.assertFalse(self.box.routed(self.mode, "01-implement.yaml"))
        self.assertIn("01-implement.yaml action=reviewer:open-failed", self.log(self.mode))
        self.assertTrue(self.box.jt(lambda n: "python3 ~/.config/wk-workflow/handoff/handoff-route --foreground" in n.get("next", "")),
                        self.box.notes())

    def test_route_62(self):
        """the retry opens the reviewer and the copy is still 0600"""
        (self.box.state / "create-fail").unlink()
        self.route_umask(self.mode)
        self.assertEqual((self.box.mode_of(self.mode_copy), self.box.created()), ("600", "1"))
        self.assertTrue(self.box.routed(self.mode, "01-implement.yaml"))

    def test_route_63(self):
        """handoff-set rewrites both loop.yaml copies and both stay 0600"""
        out = self.replace_reviewer(self.mode, umask=0o022)
        self.assertEqual((out.returncode, self.box.mode_of(self.yaml(self.mode)), self.box.mode_of(self.mode_copy),
                          self.config(self.mode, "review_template.harness")), (0, "600", "600", "claude"), out.stdout)

    def test_route_64(self):
        """max_rounds 3: round 2 goes back to the implementer"""
        self.repaired(self.limit("3-2", 3, 2))

    def test_route_65(self):
        """max_rounds 3: round 3 stops with no message to the implementer"""
        self.limited(self.limit("3-3", 3, 3))

    def test_route_66(self):
        """max_rounds with two spaces before 2 stops at round 2"""
        self.limited(self.limit("sp-2", " 2", 2))

    def test_route_67(self):
        """max_rounds with two spaces before 2: round 1 goes back to the implementer"""
        self.repaired(self.limit("sp-1", " 2", 1))

    def test_route_68(self):
        """max_rounds 2 with a trailing space stops at round 2"""
        self.limited(self.limit("tr-2", "2 ", 2))

    def test_route_69(self):
        """max_rounds 010 (octal 8): round 7 goes back to the implementer"""
        self.repaired(self.limit("oct-7", "010", 7))

    def test_route_70(self):
        """max_rounds 010 (octal 8): round 8 stops with no message to the implementer"""
        self.limited(self.limit("oct-8", "010", 8))

    def test_route_71(self):
        """max_rounds 1+1 is reported invalid: no message to the implementer, the stop is recorded once"""
        self.invalid_limit("1+1")

    def test_route_72(self):
        """max_rounds 2#10 is reported invalid: no message to the implementer, the stop is recorded once"""
        self.invalid_limit("2#10")

    def test_route_73(self):
        """max_rounds abc is reported invalid: no message to the implementer, the stop is recorded once"""
        self.invalid_limit("abc")

    def test_route_74(self):
        """a review loop.yaml symlinked to the implementer's leaves it whole and 0600, opens no reviewer and leaves the record unprocessed"""
        cls = type(self)
        cls.same = self.loop("route-samefile", "r18", "new")
        loop = self.yaml(self.same)
        cls.same_copy = self.yaml(Path(f"{self.same}-review"))
        loop.chmod(0o600)
        self.box.commit_in(self.same, "one")
        self.box.hw(self.same, *IMPLEMENT)
        failure = self.box.state / "create-fail"
        failure.touch()
        self.box.route_in(self.same)
        failure.unlink()
        self.same_copy.unlink()
        self.same_copy.symlink_to(loop)
        before = read(loop)
        self.route_umask(self.same)
        self.assertTrue(before)
        self.assertEqual((read(loop), self.box.mode_of(loop), self.box.created()), (before, "600", "0"))
        self.assertFalse(self.box.routed(self.same, "01-implement.yaml"), self.log(self.same))

    def test_route_75(self):
        """after the symlink is replaced with a file the rerun opens the reviewer"""
        self.same_copy.unlink()
        shutil.copy(self.yaml(self.same), self.same_copy)
        self.box.route_in(self.same)
        self.assertEqual(self.box.created(), "1")
        self.assertTrue(self.box.routed(self.same, "01-implement.yaml"))

    def test_route_76(self):
        """routing never calls gh"""
        self.assertFalse((self.box.tmp / "state-r1/gh-called").exists())
        self.assertFalse((self.box.tmp / "state-r9/gh-called").exists())
        self.assertEqual(list(self.box.tmp.glob("state-*/gh-called")), [])
