import json
from pathlib import Path
import re
import subprocess
import unittest

from handoffcases import FAKES, Sandbox, grep, jq_c, read
from handoff_runtime import kvfile


CHANGE = "add-export"
LOOP = Path(".agent-handoff") / CHANGE
ROLES = Path(".agent-handoff/roles.yaml")
IMPLEMENT = ("--role", "implement", "--status", "done", "--head", "HEAD")
FINISH = ("--role", "finish", "--status", "done", "--head", "HEAD")


class HappCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.addClassCleanup(cls.box.close)

    def new_project(self, name, state):
        project = self.box.tmp / name
        self.box.happ_project(project)
        self.box.fresh_state(state)
        return project

    def preflight(self, env=None):
        return self.box.pf(self.doctor, self.doctor / ROLES, "implement", "review", "finish", env=env)

    def start(self, project, *args, notify=False):
        env = {"HANDOFF_NOTIFY": FAKES / "notify.py"} if notify else None
        return self.box.start_in(project, CHANGE, *args, env=env, stderr=subprocess.STDOUT)

    def review(self, worktree, verdict):
        self.box.hw(worktree, "--role", "review", "--status", "done", "--verdict", verdict, "--head", "HEAD",
                    "--report", "r.md")

    def advance(self, worktree, message):
        self.box.commit_in(worktree, message)
        self.box.hw(worktree, *IMPLEMENT)

    def clean(self, project, *args):
        return self.box.hclean(project, CHANGE, *args, stderr=subprocess.STDOUT)

    def worktree(self, project):
        return Path(f"{project}-{CHANGE}")

    def loop(self, worktree):
        return kvfile.load(str(worktree / LOOP / "loop.yaml"))

    def count(self, command):
        return len(self.box.happ_do(command).splitlines())

    def unconfirmed(self, worktree, role):
        return worktree / LOOP / f"{role}-unconfirmed.txt"

    def notice(self, *, detail=(), next_step=()):
        return self.box.jt(lambda item: item["kind"] == "attention"
                           and all(re.search(pattern, item["detail"]) for pattern in detail)
                           and all(re.search(pattern, item["next"]) for pattern in next_step))

    def fore(self, worktree):
        return self.box.run_entry("route", worktree, ("--foreground",),
                                  {"HANDOFF_NOTIFY": FAKES / "notify.py", "HANDOFF_CREATE_WAIT": "2"})

    def opened(self, name, state):
        project = self.new_project(name, state)
        self.start(project)
        return self.worktree(project)

    def send_count(self):
        return len(self.box.hc_sends().splitlines())

    def log(self, worktree):
        return read(worktree / LOOP / "routing.log")

    def no_delivery(self):
        self.assertEqual(self.send_count(), self.sends, self.box.hc_sends())
        self.assertFalse(self.box.routed(self.shared, "05-implement.yaml"), self.log(self.shared))

    def no_new_tab(self, worktree, pending):
        self.assertEqual(self.count("tab.new"), 1, self.box.happ_do("tab.new"))
        self.assertEqual(self.loop(worktree).value("reviewer.pending_prompt"), pending, self.log(worktree))

    def new_review_worktree(self, project):
        roles = project / ROLES
        text = read(roles).replace("review:\n", "review:\n  worktree: new\n", 1)
        roles.write_text(text.replace("  worktree: shared\n", "", 1), encoding="utf-8")

    def stale_loop(self, name, state, new=False):
        project = self.box.tmp / name
        self.box.happ_project(project)
        self.box.fresh_state(state)
        if new:
            self.new_review_worktree(project)
        self.start(project)
        worktree = self.worktree(project)
        self.advance(worktree, "impl")
        (self.box.hc() / "blocked").touch()
        self.box.route_in(worktree)
        (self.box.hc() / "blocked").unlink()
        (self.box.hc() / "finished-t2").touch()
        self.fore(worktree)
        return project, worktree

    def tab(self, space):
        self.box.run(("herdr-app", "do", "tab.new", "--space", space, "--name", "mine", "--argv", '["zsh"]'),
                     cwd=self.box.tmp, env={"PATH": self.box.fake_path})

    def edit_tabs(self, *, column=None, value=None):
        path = self.box.ha() / "tabs"
        rows = []
        for text in read(path).splitlines():
            row = text.split("\t")
            if row[0] == "tb2":
                if column is None:
                    continue
                row.extend([""] * (column + 1 - len(row)))
                row[column] = value
                text = "\t".join(row)
            rows.append(text + "\n")
        path.write_text("".join(rows), encoding="utf-8")

    def closed(self):
        return read(self.box.ha() / "closed").rstrip("\n")

    def removed(self):
        return read(self.box.hc() / "removed")

    def previews(self, preview):
        return sorted(re.sub(r"^    herdr-app ([a-z]*) ", r"\1.close ", row)
                      for row in grep(preview, "^    herdr-app "))

    def terminal(self, terminal):
        return json.loads(read(self.box.hc() / f"term-{terminal}"))

    def test_happ_01(self):
        """a herdr-app loop checks the Herdr app and herdr-core, shows the core version, and not Xirp or herdr"""
        type(self).doctor = self.new_project("happ-doc", "a1")
        result = self.preflight()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertTrue(grep(result.stdout, "^ok host implement, review, finish: .*Herdr app.*herdr-core 0.1.21"),
                        result.stdout)
        self.assertFalse(grep(result.stdout, r"xirp\|^ok host .*herdr 0.9"), result.stdout)

    def test_happ_02(self):
        """a closed Herdr app fails the host check and asks to open it"""
        (self.box.ha() / "app-closed").touch()
        result = self.preflight()
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertTrue(grep(result.stdout, "^fail host .*Herdr app is not open.*open"), result.stdout)

    def test_happ_03(self):
        """handoff-start refuses while the Herdr app is closed and opens no session on any host"""
        result = self.start(self.doctor)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertFalse(self.worktree(self.doctor).exists(), result.stdout)
        self.assertEqual(self.box.happ_do("space.new") + self.box.happ_do("tab.new"), "", result.stdout)
        self.assertEqual(self.box.created(), "0", result.stdout)
        self.assertTrue(grep(result.stdout, "handoff-start: fail host .*Herdr app"), result.stdout)

    def test_happ_04(self):
        """herdr-core that is not running fails the host check"""
        (self.box.ha() / "app-closed").unlink()
        (self.box.hc() / "core-down").touch()
        result = self.preflight()
        (self.box.hc() / "core-down").unlink()
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertTrue(grep(result.stdout, "^fail host .*herdr-core is not running"), result.stdout)

    def test_happ_05(self):
        """a Herdr app status that exits non-zero fails the host check even with JSON, and start opens nothing (codex-herdr-app-r01/F-03)"""
        marker = self.box.ha() / "status-fail-json"
        marker.touch()
        result = self.preflight()
        start = self.start(self.doctor)
        marker.unlink()
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertNotEqual(start.returncode, 0, start.stdout)
        self.assertFalse(self.worktree(self.doctor).exists(), start.stdout)
        self.assertEqual(self.box.happ_do("space.new") + self.box.happ_do("tab.new"), "", start.stdout)
        self.assertTrue(grep(result.stdout, "^fail host .*Herdr app is not open"), result.stdout)

    def test_happ_06(self):
        """a missing herdr-app command fails the host check and names it"""
        result = self.preflight({"PF_PATH": self.box.path_without("herdr-app")})
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertTrue(grep(result.stdout, "^fail host .*herdr-app command was not found"), result.stdout)

    def test_happ_07(self):
        """a missing hc command fails the host check and names it"""
        result = self.preflight({"PF_PATH": self.box.path_without("hc")})
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertTrue(grep(result.stdout, "^fail host .*hc command .*not found"), result.stdout)

    def test_happ_08(self):
        """host: herdr-app is recorded for every role and no herdr TUI or Xirp command is used"""
        project = self.new_project("happ-value", "a2")
        result = self.start(project)
        type(self).shared = self.worktree(project)
        self.assertEqual(result.returncode, 0, result.stdout)
        roles = self.loop(self.shared)
        self.assertEqual([roles.value(f"{role}_template.host") for role in ("implement", "review", "finish")],
                         ["herdr-app"] * 3, read(self.shared / LOOP / "loop.yaml"))
        self.assertEqual(read(self.box.hs() / "calls"), "", result.stdout)
        self.assertEqual(self.box.created(), "0", result.stdout)

    def test_happ_09(self):
        """the implementer opens a space named after the change, with Claude's argv, the prompt as its task and no focus"""
        call = self.box.happ_do("space.new")
        options = ("name", "folder", "tab", "focus", "argv")
        self.assertEqual([self.box.happ_opt(call, key) for key in options],
                         [CHANGE, str(self.shared), "claude - impl - add-export", "false",
                          '["claude","--model","opus","--effort","high","--name","claude - impl - add-export"]'], call)
        self.assertTrue(grep(self.box.happ_opt(call, "task"), "openspec-apply-change add-export"), call)

    def test_happ_10(self):
        """loop.yaml records the terminal, space, tab and the space the loop opened"""
        loop = self.loop(self.shared)
        self.assertEqual([loop.value(key) for key in ("implementer.session", "implementer.happ_space",
                                                      "implementer.happ_tab", "herdr_app.spaces")],
                         ["t1", "sp1", "tb1", "sp1"], read(self.shared / LOOP / "loop.yaml"))
        self.assertNotEqual(loop.value("implementer.pending_prompt"), "true")
        self.assertFalse(self.unconfirmed(self.shared, "implementer").exists())

    def test_happ_11(self):
        """a shared reviewer opens as a tab in the loop's space with Codex's argv"""
        self.box.wrpt(self.shared)
        self.advance(self.shared, "impl")
        self.box.route_in(self.shared)
        call = self.box.happ_do("tab.new")
        self.assertEqual([self.box.happ_opt(call, key) for key in ("space", "name", "focus", "argv")],
                         ["sp1", "codex - review - add-export", "false",
                          '["codex","-m","gpt-6.1-sol","-c","model_reasoning_effort=high"]'], call)
        loop = self.loop(self.shared)
        self.assertEqual(loop.value("reviewer.session"), "t2", self.log(self.shared))
        self.assertEqual(loop.value("herdr_app.spaces"), "sp1", self.log(self.shared))
        self.assertEqual(self.count("space.new"), 1, call)
        self.assertTrue(grep(self.box.happ_opt(call, "task"), "change-impl-review add-export"), call)
        self.assertTrue(self.box.routed(self.shared, "01-implement.yaml"), self.log(self.shared))

    def test_happ_12(self):
        """changes-required is sent to the implementer's idle terminal and the record is processed"""
        self.review(self.shared, "changes-required")
        self.box.route_in(self.shared)
        self.assertTrue(grep(self.box.hc_sends(), "^t1\t.*changes-required"), self.box.hc_sends())
        self.assertTrue(self.box.routed(self.shared, "02-review.yaml"), self.log(self.shared))

    def test_happ_13(self):
        """without HC_TERMINAL_ID the routing log names the session as before, with the herdr-app role's template model"""
        log = self.log(self.shared)
        self.assertTrue(grep(log, "02-review.yaml action=implementer:messaged:t1 session=chirp-1 "
                                  "model=gpt-6.1-sol(template)"), log)

    def test_happ_14(self):
        """with HC_TERMINAL_ID the routing log names herdr-app:<terminal>, never an inherited Xirp ID"""
        self.advance(self.shared, "two")
        self.box.route_in(self.shared, stdin='{"session_id":"native-1"}',
                          env={"HC_TERMINAL_ID": "t1", "CHIRP_SESSION_ID": "chirp-inherited"})
        log = self.log(self.shared)
        self.assertTrue(grep(log, "03-implement.yaml action=reviewer:messaged:t2 session=herdr-app:t1 "
                                  "native=native-1 model=opus(template)"), log)
        self.assertNotIn("chirp-inherited", log)
        self.assertTrue(grep(self.box.hc_sends(), "^t2\t.*第 2 輪"), self.box.hc_sends())

    def test_happ_15(self):
        """a reviewer at a permission dialog gets no text, one notice naming its space and tab, and the record stays unprocessed"""
        self.advance(self.shared, "three")
        (self.box.hc() / "blocked").touch()
        sends, notices = self.send_count(), self.box.ncount()
        self.box.route_in(self.shared)
        self.box.route_in(self.shared)
        self.assertEqual(self.send_count(), sends, self.box.hc_sends())
        self.assertEqual(self.box.ncount(), notices + 1, self.box.jl())
        self.assertFalse(self.box.routed(self.shared, "04-implement.yaml"), self.log(self.shared))
        self.assertNotIn("--force", read(self.box.hc() / "calls"))
        self.assertTrue(self.notice(detail=("permission", "add-export", "codex - review - add-export")), self.box.jl())

    def test_happ_16(self):
        """after the dialog is answered a foreground retry sends the round once"""
        (self.box.hc() / "blocked").unlink()
        self.fore(self.shared)
        self.assertEqual(len(grep(self.box.hc_sends(), "^t2\t.*第 3 輪")), 1, self.box.hc_sends())
        self.assertTrue(self.box.routed(self.shared, "04-implement.yaml"), self.log(self.shared))

    def test_happ_17(self):
        """a reviewer terminal that has finished gets no text and the delivery fails"""
        self.advance(self.shared, "four")
        (self.box.hc() / "finished-t2").touch()
        type(self).sends = self.send_count()
        self.box.route_in(self.shared)
        self.no_delivery()
        self.assertTrue(grep(self.log(self.shared), "05-implement.yaml action=reviewer:send-failed:t2"), self.log(self.shared))

    def test_happ_18(self):
        """a reviewer terminal that now runs a shell gets no text, even with the agent's stale idle status (codex-herdr-app-r01/F-02)"""
        (self.box.hc() / "finished-t2").unlink()
        (self.box.hc() / "shell-t2").touch()
        self.box.route_in(self.shared)
        self.no_delivery()

    def test_happ_19(self):
        """a reviewer that reports no status gets no text, since idle cannot be confirmed (codex-herdr-app-r01/F-02)"""
        (self.box.hc() / "shell-t2").unlink()
        marker = self.box.hc() / "no-status"
        marker.touch()
        self.box.route_in(self.shared)
        marker.unlink()
        self.no_delivery()

    def test_happ_20(self):
        """a send that did not start a turn is kept in an unconfirmed file and not sent again"""
        marker = self.box.hc() / "send-unstarted"
        marker.touch()
        sends = self.send_count()
        self.fore(self.shared)
        self.box.route_in(self.shared)
        marker.unlink()
        self.assertEqual(self.send_count(), sends + 1, self.box.hc_sends())
        self.assertTrue(self.box.routed(self.shared, "05-implement.yaml"), self.log(self.shared))
        self.assertIn("第 4 輪", read(self.unconfirmed(self.shared, "reviewer")))

    def test_happ_21(self):
        """a first prompt with no started turn is kept unconfirmed with one notice and not resent"""
        worktree = self.opened("happ-nostart", "a3")
        self.advance(worktree, "impl")
        (self.box.hc() / "no-start").touch()
        notices = self.box.ncount()
        self.box.route_in(worktree)
        self.box.route_in(worktree)
        self.assertEqual(self.count("tab.new"), 1, self.log(worktree))
        self.assertEqual(self.box.ncount(), notices + 1, self.box.jl())
        self.assertEqual(self.loop(worktree).value("reviewer.session"), "t2", self.log(worktree))
        self.assertIn("change-impl-review add-export", read(self.unconfirmed(worktree, "reviewer")))
        self.assertTrue(self.box.routed(worktree, "01-implement.yaml"), self.log(worktree))
        self.assertTrue(self.notice(), self.box.jl())

    def test_happ_22(self):
        """an implementer first prompt handoff-start cannot confirm gets one attention notice and is not resent (codex-herdr-app-r01/F-04)"""
        project = self.new_project("happ-nostart-impl", "a3b")
        (self.box.hc() / "no-start").touch()
        result = self.start(project, notify=True)
        self.start(project, notify=True)
        self.assertTrue(self.unconfirmed(self.worktree(project), "implementer").is_file(), result.stdout)
        self.assertEqual(self.box.ncount(), 1, self.box.jl())
        self.assertEqual(self.count("space.new"), 1, result.stdout)
        self.assertEqual(read(self.box.hc() / "sends"), "", result.stdout)
        self.assertTrue(self.notice(detail=("implementer", "t1"), next_step=("implementer-unconfirmed.txt",)), self.box.jl())

    def test_happ_23(self):
        """a handoff-start retry after the dialog whose prompt is still not observed keeps the terminal and notifies once (codex-herdr-app-r02, r01/F-04)"""
        project = self.new_project("happ-nostart-retry", "a3c")
        worktree = self.worktree(project)
        (self.box.hc() / "blocked").touch()
        (self.box.hc() / "no-start").touch()
        first = self.start(project, notify=True)
        notices = self.box.ncount()
        pending = self.loop(worktree).value("implementer.pending_prompt")
        (self.box.hc() / "blocked").unlink()
        second = self.start(project, notify=True)
        self.assertNotEqual(first.returncode, 0, first.stdout)
        self.assertEqual(pending, "true", first.stdout)
        self.assertEqual(notices, 0, first.stdout)
        self.assertEqual(second.returncode, 0, second.stdout)
        self.assertEqual(self.box.ncount(), 1, self.box.jl())
        self.assertTrue(self.unconfirmed(worktree, "implementer").is_file(), second.stdout)
        self.assertEqual(self.loop(worktree).value("implementer.session"), "t1", second.stdout)
        self.assertEqual(self.count("space.new"), 1, second.stdout)
        self.assertEqual(self.box.happ_do("tab.new"), "", second.stdout)
        self.assertEqual(read(self.box.hc() / "sends"), "", second.stdout)
        self.assertTrue(self.notice(next_step=("implementer-unconfirmed.txt",)), self.box.jl())

    def test_happ_24(self):
        """a reviewer whose first prompt waits on a dialog keeps its tab and gets one notice naming its space and tab"""
        type(self).dialog = self.opened("happ-dialog", "a4")
        self.advance(self.dialog, "impl")
        (self.box.hc() / "blocked").touch()
        self.box.route_in(self.dialog)
        self.box.route_in(self.dialog)
        self.assertEqual(self.box.ncount(), 1, self.box.jl())
        loop = self.loop(self.dialog)
        self.assertEqual(loop.value("reviewer.session"), "t2", self.log(self.dialog))
        self.assertEqual(loop.value("reviewer.pending_prompt"), "true", self.log(self.dialog))
        self.assertFalse(self.box.routed(self.dialog, "01-implement.yaml"), self.log(self.dialog))
        self.assertTrue(self.notice(detail=("add-export", "codex - review - add-export"),
                                    next_step=("handoff-route --foreground",)), self.box.jl())

    def test_happ_25(self):
        """a waiting reviewer whose terminal hc cannot report on keeps its tab and no second one opens (codex-herdr-app-r01/F-05)"""
        (self.box.hc() / "blocked").unlink()
        marker = self.box.hc() / "get-unavailable"
        marker.touch()
        self.fore(self.dialog)
        marker.unlink()
        self.no_new_tab(self.dialog, "true")
        self.assertEqual(self.loop(self.dialog).value("reviewer.session"), "t2", self.log(self.dialog))
        self.assertFalse(self.box.routed(self.dialog, "01-implement.yaml"), self.log(self.dialog))

    def test_happ_26(self):
        """after the dialog a retry takes the handed prompt as delivered without opening or sending again"""
        self.fore(self.dialog)
        self.no_new_tab(self.dialog, "")
        self.assertEqual(read(self.box.hc() / "sends"), "", self.log(self.dialog))
        self.assertTrue(self.box.routed(self.dialog, "01-implement.yaml"), self.log(self.dialog))

    def test_happ_27(self):
        """a reviewer with worktree new opens a space of its own"""
        project = self.new_project("happ-new", "a5")
        self.new_review_worktree(project)
        self.start(project)
        worktree = self.worktree(project)
        self.advance(worktree, "impl")
        self.box.route_in(worktree)
        call = self.box.happ_do("space.new").splitlines()[-1]
        self.assertEqual([self.box.happ_opt(call, key) for key in ("name", "folder", "tab")],
                         ["add-export review", f"{worktree}-review", "codex - review - add-export"], call)
        self.assertEqual(self.box.happ_do("tab.new"), "", call)
        self.assertEqual(self.loop(worktree).value("herdr_app.spaces"), "sp1 sp2", call)

    def test_happ_28(self):
        """with the implementer on Xirp and the reviewer on the Herdr app, each message goes through its receiver's CLI"""
        project = self.box.tmp / "happ-mixed"
        self.box.new_loop(project)
        self.box.use_project(project)
        self.box.fresh_state("a6")
        self.box.rpt(project)
        self.box.lset(project / LOOP / "loop.yaml", "review_template.host", "herdr-app")
        self.box.hw(project, *IMPLEMENT)
        self.box.route_in(project)
        self.review(project, "changes-required")
        self.box.route_in(project)
        self.advance(project, "two")
        self.box.route_in(project)
        self.assertEqual(self.box.created(), "0", self.box.msgs())
        self.assertEqual(self.loop(project).value("reviewer.session"), "t1", self.box.hc_sends())
        self.assertTrue(grep(self.box.msgs(), "^impl-1\t.*changes-required"), self.box.msgs())
        self.assertTrue(grep(self.box.hc_sends(), "^t1\t.*第 2 輪"), self.box.hc_sends())
        self.assertEqual(self.box.happ_opt(self.box.happ_do("space.new"), "name"), CHANGE)

    def test_happ_29(self):
        """the cleanup preview lists the Herdr app space the loop opened, once, and closes nothing"""
        type(self).clean_project = self.box.tmp / "happ-clean"
        worktree, loop = self.box.happ_loop(self.clean_project, "a7")
        type(self).clean_worktree, type(self).clean_loop = worktree, loop
        self.review(worktree, "pass")
        self.box.hw(worktree, *FINISH)
        result = self.clean(self.clean_project)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.closed(), "", result.stdout)
        self.assertIn("herdr-app space sp1", result.stdout)
        self.assertEqual(len(grep(result.stdout, "herdr-app ")), 1, result.stdout)

    def test_happ_30(self):
        """cleanup with the Herdr app closed fails, asks to open it and removes no worktree"""
        (self.box.ha() / "app-closed").touch()
        result = self.clean(self.clean_project, "--yes")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertTrue(self.clean_worktree.is_dir(), result.stdout)
        self.assertTrue(self.clean_loop.is_file(), result.stdout)
        self.assertEqual(self.closed(), "", result.stdout)
        self.assertIn("Herdr app", result.stdout)

    def test_happ_31(self):
        """cleanup closes the loop's space before removing the worktree, removes its terminals and keeps the branch"""
        (self.box.ha() / "app-closed").unlink()
        result = self.clean(self.clean_project, "--yes")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.closed(), "space.close sp1 exists=yes", result.stdout)
        self.assertFalse(self.clean_worktree.exists(), result.stdout)
        self.box.git(self.clean_project, "show-ref", "-q", "--verify", "refs/heads/feature/add-export")
        self.assertEqual(sorted(self.removed().splitlines()), ["t1", "t2"], result.stdout)
        self.assertIn('"--confirmed","true"', self.box.happ_do("space.close"))

    def test_happ_32(self):
        """a role in a space the loop did not open has only its tab closed"""
        project = self.box.tmp / "happ-other"
        _, loop = self.box.happ_loop(project, "a8")
        with (self.box.ha() / "spaces").open("a", encoding="utf-8") as spaces:
            spaces.write(f"spU\tmine\t{self.box.tmp}\n")
        self.edit_tabs(column=1, value="spU")
        self.box.lset(loop, "reviewer.happ_space", "spU")
        result = self.clean(project, "--abandon", "--yes")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(sorted(self.closed().splitlines()), ["space.close sp1 exists=yes", "tab.close tb2 exists=yes"],
                         result.stdout)
        self.assertTrue(grep(read(self.box.ha() / "spaces"), "^spU\t"), result.stdout)

    def test_happ_33(self):
        """cleanup after a reviewer was reopened closes the loop's space with the old tab and removes the old terminal (codex-herdr-app-r02/F-01)"""
        project, worktree = self.stale_loop("happ-stale", "a12")
        session = self.loop(worktree).value("reviewer.session")
        result = self.clean(project, "--abandon", "--yes")
        self.assertEqual(session, "t3", result.stdout)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.closed(), "space.close sp1 exists=yes", result.stdout)
        self.assertEqual(sorted(self.removed().splitlines()), ["t1", "t2", "t3"], result.stdout)
        self.assertFalse(worktree.exists(), result.stdout)

    def test_happ_34(self):
        """an old reviewer terminal the app no longer shows is still removed from herdr-core (codex-herdr-app-r02/F-01)"""
        project, worktree = self.stale_loop("happ-stale2", "a13")
        self.edit_tabs()
        result = self.clean(project, "--abandon", "--yes")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertFalse((self.box.hc() / "term-t2").is_file(), result.stdout)
        self.assertFalse(worktree.exists(), result.stdout)
        self.assertIn("t2", self.removed().splitlines(), result.stdout)

    def test_happ_35(self):
        """with a user tab in the loop's space, the reopened reviewer's old tab is listed and closed too, and the user's tab stays (codex-herdr-app-r02/F-01)"""
        project, _ = self.stale_loop("happ-stale3", "a14")
        self.tab("sp1")
        preview = self.clean(project, "--abandon")
        result = self.clean(project, "--abandon", "--yes")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(sorted(self.closed().splitlines()),
                         ["tab.close tb1 exists=yes", "tab.close tb2 exists=yes", "tab.close tb3 exists=yes"], result.stdout)
        self.assertEqual(self.terminal("t4").get("state"), "live", result.stdout)
        self.assertIn("herdr-app tab tb2", preview.stdout)
        self.assertIn("t2", self.removed().splitlines(), result.stdout)

    def test_happ_36(self):
        """an old reviewer tab in another space with a user tab is previewed and closed alone (codex-herdr-app-r03/F-01)"""
        project, worktree = self.stale_loop("happ-stale4", "a15", new=True)
        session = self.loop(worktree).value("reviewer.session")
        self.tab("sp2")
        preview = self.clean(project, "--abandon")
        result = self.clean(project, "--abandon", "--yes")
        want = ["space.close sp1", "space.close sp3", "tab.close tb2"]
        self.assertEqual(session, "t3", result.stdout)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(sorted(line.split(" exists=", 1)[0] for line in self.closed().splitlines()), want, result.stdout)
        self.assertEqual(self.previews(preview.stdout), want, preview.stdout)
        self.assertEqual(self.terminal("t4").get("state"), "live", result.stdout)
        self.assertTrue(grep(read(self.box.ha() / "spaces"), "^sp2\t"), result.stdout)
        self.assertIn("t2", self.removed().splitlines(), result.stdout)

    def test_happ_37(self):
        """an old reviewer space holding only loop resources is previewed and closed, leaving no space behind (codex-herdr-app-r03/F-01)"""
        project, _ = self.stale_loop("happ-stale5", "a16", new=True)
        preview = self.clean(project, "--abandon")
        result = self.clean(project, "--abandon", "--yes")
        want = ["space.close sp1", "space.close sp2", "space.close sp3"]
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(sorted(line.split(" exists=", 1)[0] for line in self.closed().splitlines()), want, result.stdout)
        self.assertEqual(self.previews(preview.stdout), want, preview.stdout)
        self.assertEqual(read(self.box.ha() / "spaces"), "", result.stdout)

    def test_happ_38(self):
        """a space holding a tab the user added keeps that tab: only the loop's tabs close (codex-herdr-app-r01/F-01)"""
        project = self.box.tmp / "happ-user"
        worktree, _ = self.box.happ_loop(project, "a10")
        self.tab("sp1")
        preview = self.clean(project, "--abandon")
        result = self.clean(project, "--abandon", "--yes")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(sorted(self.closed().splitlines()), ["tab.close tb1 exists=yes", "tab.close tb2 exists=yes"],
                         result.stdout)
        self.assertEqual(self.terminal("t3").get("state"), "live", result.stdout)
        self.assertTrue(grep(read(self.box.ha() / "spaces"), "^sp1\t"), result.stdout)
        self.assertIn("herdr-app tab tb1", preview.stdout)
        self.assertNotIn("herdr-app space", preview.stdout)
        self.assertFalse(worktree.exists(), result.stdout)

    def test_happ_39(self):
        """a loop tab that also holds a terminal the loop did not open is not closed and the worktree is kept (codex-herdr-app-r01/F-01)"""
        project = self.box.tmp / "happ-user2"
        worktree, _ = self.box.happ_loop(project, "a11")
        self.edit_tabs(column=4, value="t99")
        result = self.clean(project, "--abandon", "--yes")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertTrue(worktree.is_dir(), result.stdout)
        self.assertNotIn("tb2", self.closed())
        self.assertIn("t99", result.stdout)

    def test_happ_40(self):
        """an existing Herdr app terminal running the review harness can be reused as the reviewer"""
        type(self).reuse = self.new_project("happ-reuse", "a9")
        (self.box.hc() / "term-t9").write_text(jq_c({"address": "t9", "state": "live", "argv": ["codex"], "turn": 3,
                                                   "labels": {"where": "mine / review"}}) + "\n", encoding="utf-8")
        result = self.start(self.reuse, "--reviewer-session", "t9")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.loop(self.worktree(self.reuse)).value("reviewer.session"), "t9", result.stdout)

    def test_happ_41(self):
        """cleanup never closes or removes a reused terminal"""
        self.clean(self.reuse, "--abandon", "--yes")
        self.assertTrue((self.box.hc() / "term-t9").is_file(), self.closed())
        self.assertNotIn("t9", self.closed())

    def test_happ_42(self):
        """a reviewer terminal that does not exist is refused"""
        result = self.start(self.reuse, "--reviewer-session", "t404")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("t404", result.stdout)

    def test_happ_43(self):
        """Herdr app starts Antigravity with trust for this worktree only and -i for the appended task"""
        project = self.new_project("happ-agy", "agy")
        roles = project / ROLES
        hooks = self.box.home / ".gemini/config/hooks.json"
        hooks.parent.mkdir(parents=True)
        hooks.write_text('{"my-handoff":{"Stop":[{"command":"bash handoff-route"}]}}\n', encoding="utf-8")
        for key, value in (("harness", "agy"), ("model", "gemini-4-neon-high"), ("effort", "high")):
            self.box.lset(roles, f"implement.{key}", value)
        result = self.start(project, "--review", "agy:gemini-4-neon-high:high")
        type(self).agy_worktree = self.worktree(project)
        type(self).agy_argv = jq_c(["agy", "--model", "gemini-4-neon-high", "--effort", "high", "--settings",
                                   jq_c({"trustedWorkspaces": [str(self.agy_worktree)]}), "-i"])
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.box.happ_opt(self.box.happ_do("space.new"), "argv"), self.agy_argv, result.stdout)

    def test_happ_44(self):
        """Herdr app opens the Antigravity reviewer and passes its slash skill prompt"""
        self.box.wrpt(self.agy_worktree)
        self.advance(self.agy_worktree, "impl")
        self.box.route_in(self.agy_worktree, env={"HC_TERMINAL_ID": "t1"})
        call = self.box.happ_do("tab.new")
        self.assertEqual(self.box.happ_opt(call, "argv"), self.agy_argv, call)
        self.assertTrue(grep(self.box.happ_opt(call, "task"), "^/change-impl-review add-export"), call)
        self.assertTrue(self.box.routed(self.agy_worktree, "01-implement.yaml"), self.log(self.agy_worktree))

    def test_happ_45(self):
        """the existing Antigravity reviewer passes the foreground check and receives the next round via hc send"""
        self.review(self.agy_worktree, "changes-required")
        self.box.route_in(self.agy_worktree, env={"HC_TERMINAL_ID": "t2"})
        self.advance(self.agy_worktree, "repaired")
        self.box.route_in(self.agy_worktree, env={"HC_TERMINAL_ID": "t1"})
        self.assertTrue(grep(self.box.hc_sends(), "^t2\t.*第 2 輪.*change-impl-review"), self.box.hc_sends())
        self.assertTrue(self.box.routed(self.agy_worktree, "03-implement.yaml"), self.log(self.agy_worktree))
