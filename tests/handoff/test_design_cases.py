import json
from pathlib import Path
import random
import re
import shutil
import subprocess
import unittest

from handoffcases import FAKES, LINK_FAULT, WRITE_ARG, Sandbox, design_with_verify, grep, read
from handoff_runtime import kvfile, workflows

CHANGE = "add-export"
BRANCH = "feature/add-export"
HANDOFF = Path(".agent-handoff/add-export")
ROLES = Path(".agent-handoff/roles.yaml")
LOOP = HANDOFF / "loop.yaml"
AUTHOR = "tA"
REVIEWER = "t1"


class DesignBase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.addClassCleanup(cls.box.close)

    def project(self, name, state):
        directory = self.box.tmp / name
        self.box.design_project(directory)
        self.box.fresh_state(state)
        self.box.author_term(AUTHOR, "claude", directory)
        return directory

    def start(self, directory, *args, env=None):
        return self.box.dstart(directory, *args, env=env, stderr=subprocess.STDOUT)

    def refuses(self, directory, pattern, *args, env=None):
        result = self.start(directory, *args, env=env)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.nothing_written(directory, result.stdout)
        self.assertTrue(grep(result.stdout, pattern), result.stdout)

    def nothing_written(self, directory, message):
        handoff = directory / HANDOFF
        empty = not any(handoff.iterdir()) if handoff.is_dir() else not (handoff.exists() or handoff.is_symlink())
        self.assertTrue(empty, message)
        self.assertEqual(self.box.happ_do("space.new") + self.box.happ_do("tab.new"), "", message)

    def remove_review(self, directory):
        roles = directory / ROLES
        roles.write_text(re.sub(r"^design_review:\n(?:[^\n]+\n)*\n", "", read(roles), count=1, flags=re.M),
                         encoding="utf-8")

    def with_host(self, directory, host):
        roles = directory / ROLES
        roles.write_text(read(roles).replace("design_review:\n", f"design_review:\n  host: {host}\n"),
                         encoding="utf-8")

    def route(self, directory):
        self.box.route_in(directory)

    def review(self, directory, status):
        self.box.wrpt(directory)
        self.box.hw(directory, "--role", "review", "--status", status, "--head", "HEAD",
                    "--report", "r.md")
        self.route(directory)

    def author(self, directory, status, note=""):
        self.box.commit_in(directory, f"a{random.randrange(32768)}")
        extra = ["--note", note] if note else []
        self.box.hw(directory, "--role", "implement", "--status", status, "--head", "HEAD", *extra)
        self.route(directory)

    def sends(self, terminal):
        return grep(self.box.hc_sends(), f"^{terminal}\t")

    def actions(self, directory):
        text = read(directory / HANDOFF / "routing.log")
        return " ".join(re.sub(r".* action=([^ ]*).*", r"\1", line) for line in text.splitlines() if " action=" in line)

    def loop_at(self, name, state, maximum=None):
        directory = self.project(name, state)
        self.start(directory)
        if maximum is not None:
            self.box.lset(directory / HANDOFF / "loop.yaml", "stage_implement.max_round", str(maximum))
        return directory

    def linked(self, name, state):
        main = self.box.tmp / name
        worktree = self.box.tmp / f"{name}-wt"
        self.box.design_project(main)
        self.box.git(main, "switch", "-q", "main")
        self.box.git(main, "worktree", "add", "-q", worktree, BRANCH)
        self.box.fresh_state(state)
        self.box.author_term(AUTHOR, "claude", worktree)
        self.start(worktree)
        return main, worktree

    def archive(self, directory):
        return directory / ".agent-handoff/archive/add-export"

    def cleanup(self, directory, *args):
        return self.box.hclean(directory, CHANGE, *args, stderr=subprocess.STDOUT)

    def removed(self, terminal):
        return terminal in read(self.box.hc() / "removed").splitlines()

    def opened(self):
        return (len(grep(read(self.box.ha() / "spaces"), ".")), self.box.created(),
                read(self.box.hc() / "sends").count("\n"))

    def loop_unchanged(self, result):
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual((self.other / LOOP).read_bytes(), self.other_before, result.stdout)
        self.assertEqual(self.opened(), self.other_opened, result.stdout)
        self.assertEqual(self.box.happ_do("space.close") + self.box.happ_do("tab.close"), "", result.stdout)
        self.assertTrue(grep(result.stdout, "design loop"), result.stdout)

    def assert_patterns(self, text, *patterns, fixed=False):
        for pattern in patterns:
            self.assertTrue(grep(text, pattern, fixed=fixed), f"{pattern!r} missing from:\n{text}")


class DesignStartCases(DesignBase):
    """Starting a design loop, its refusals, reviewer checks and the first review rounds."""

    def test_design_01(self):
        """design start records phase design, the adopted Claude author in its checkout, the design review template and no finish"""
        cls = type(self)
        cls.design = self.project("design", "d1")
        cls.first = self.start(self.design)
        loop = kvfile.load(str(self.design / LOOP))
        expected = {
            "phase": "design",
            "session_implement.session": AUTHOR,
            "session_implement.adopted": "true",
            "session_implement.worktree": str(self.design),
            "template_implement.host": "herdr-app",
            "template_implement.harness": "claude",
            "session_review.worktree": str(self.design),
            "template_review.harness": "codex",
            "template_review.host": "herdr-app",
        }
        self.assertEqual(self.first.returncode, 0, self.first.stdout)
        self.assertEqual({key: loop.value(key) for key in expected}, expected, self.first.stdout)
        recorded = {
            "workflow": "design-review-flow",
            "stage_implement.next": "review",
            "stage_implement.max_round": "3",
            "stage_review.next": "end",
            "stage_review.failure": "implement",
            "stage_review.blocked": "starter",
            "workflow_end": "starter",
            "starter.session": AUTHOR,
            "starter_template.host": "herdr-app",
            "starter_template.harness": "claude",
        }
        self.assertEqual({key: loop.value(key) for key in recorded}, recorded, self.first.stdout)
        self.assertIsNone(loop.get("max_rounds"), self.first.stdout)
        self.assertIsNone(loop.get("stage_finish.next"), self.first.stdout)
        self.assert_patterns(loop.value("template_review.prompt"), "change-design-review")
        self.assertFalse(grep(read(self.design / LOOP), "^finish"), self.first.stdout)
        self.assertFalse((self.box.tmp / "design-add-export").exists(), self.first.stdout)

    def test_design_02(self):
        """01-implement.yaml names HEAD and one reviewer opens in the author's checkout with a design review prompt"""
        opened = self.box.happ_do("space.new")
        head = self.box.git(self.design, "rev-parse", "HEAD")
        delivery = kvfile.load(str(self.design / HANDOFF / "01-implement.yaml"))
        detail = f"{self.first.stdout}\n{opened}"
        self.assertEqual(delivery.value("head"), head, detail)
        self.assertEqual(delivery.value("round"), "1", detail)
        self.assertEqual(self.box.happ_opt(opened, "folder"), str(self.design), detail)
        self.assertEqual(kvfile.load(str(self.design / LOOP)).value("session_review.session"), REVIEWER, detail)
        self.assert_patterns(self.box.happ_opt(opened, "task"), f"{head}.*--role review")
        self.assertTrue(self.box.routed(self.design, "01-implement.yaml"), detail)
        self.assertEqual(self.box.happ_do("tab.new"), "", detail)

    def test_design_02a(self):
        """design start writes 01-implement.yaml at HEAD, with a note, in a checkout with no handoff-write under any
        skill directory"""
        for skills in (".agents/skills", ".claude/skills"):
            self.assertFalse((self.design / skills / "agent-handoff/scripts").exists())
        record = kvfile.load(str(self.design / HANDOFF / "01-implement.yaml"))
        self.assertEqual(record.value("head"), self.box.git(self.design, "rev-parse", "HEAD"))
        self.assertTrue(record.value("note").strip())

    def test_design_03(self):
        """design start outside every host refuses"""
        type(self).refusal = self.project("design-refuse", "d2")
        self.refuses(self.refusal, "author's own session", env={"AUTHOR": ""})

    def test_design_04(self):
        """design start refuses a Pi author and names it"""
        self.box.author_term(AUTHOR, "pi", self.refusal)
        self.refuses(self.refusal, "agent pi")
        self.box.author_term(AUTHOR, "claude", self.refusal)

    def test_design_05(self):
        """design start on main names feature/add-export"""
        self.box.git(self.refusal, "switch", "-q", "main")
        self.refuses(self.refusal, BRANCH)
        self.box.git(self.refusal, "switch", "-q", BRANCH)

    def test_design_06(self):
        """design start with uncommitted artifacts asks to commit them"""
        artifact = self.refusal / "openspec/changes/add-export/design.md"
        artifact.write_text("x\n", encoding="utf-8")
        self.refuses(self.refusal, "commit")
        artifact.unlink()

    def test_design_06a(self):
        """design start refuses a design_review that sets prompt, naming instructions and workflows.yaml"""
        roles = self.refusal / ROLES
        before = read(roles)
        self.box.lset(roles, "design_review.prompt", "$change-design-review {change}")
        try:
            self.refuses(self.refusal, "design_review.prompt.*design_review.instructions.*workflows.yaml")
        finally:
            roles.write_text(before, encoding="utf-8")

    def test_design_06b(self):
        """--design is refused, naming --workflow design-review-flow, and writes nothing"""
        result = self.box.run_entry("start", self.refusal, (CHANGE, "--design"),
                                    {"HC_TERMINAL_ID": AUTHOR}, stderr=subprocess.STDOUT)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.nothing_written(self.refusal, result.stdout)
        self.assert_patterns(result.stdout, "--design.*removed", "--workflow design-review-flow")

    def test_design_06c(self):
        """r02/F-01: a design workflow with two Pi stages in the author's checkout is refused before anything opens"""
        directory = self.project("design-two-pi", "d2pi")
        design_with_verify(directory)
        self.refuses(directory, "Pi roles .*design_review.*verifier.*author's checkout.*harness")

    def test_design_07(self):
        """a starter workflow with --worktree here is refused by name"""
        self.refuses(self.refusal, "--worktree", "--worktree", "here")

    def test_design_08(self):
        """a starter workflow with --set on its start stage is refused by name"""
        self.refuses(self.refusal, "--set implement", "--set", "implement=claude:opus:high")

    def test_design_09(self):
        """--finish is refused by name"""
        self.refuses(self.refusal, "--finish", "--finish", "auto")

    def test_design_10(self):
        """design start without design_review names the section and the example"""
        type(self).roles_before = (self.refusal / ROLES).read_bytes()
        self.remove_review(self.refusal)
        self.refuses(self.refusal, "design_review.*roles.example.yaml")

    def test_design_11(self):
        """a design_review with worktree: new is refused"""
        roles = self.refusal / ROLES
        roles.write_bytes(self.roles_before)
        text = re.sub(r"^design_review:\n(?:[^\n]+\n)*", lambda match: match[0].replace("worktree: shared", "worktree: new"),
                      read(roles), count=1, flags=re.M)
        roles.write_text(text, encoding="utf-8")
        self.refuses(self.refusal, "shared")
        roles.write_bytes(self.roles_before)

    def test_design_12(self):
        """design start without the change at HEAD refuses"""
        directory = self.box.tmp / "design-nochange"
        self.box.new_repo(directory)
        self.box.git(directory, "switch", "-q", "-c", BRANCH)
        (directory / ROLES).parent.mkdir()
        shutil.copy(self.refusal / ROLES, directory / ROLES)
        self.box.seed_workflows(directory)
        self.box.author_term(AUTHOR, "claude", directory)
        self.refuses(directory, "openspec/changes/add-export")

    def test_design_13(self):
        """a failed handoff-write leaves no loop file, keeps what was there and opens nothing"""
        type(self).partial = self.project("design-partial", "d3")
        stray = self.partial / HANDOFF / "99-review.yaml"
        stray.parent.mkdir(parents=True)
        stray.write_text("role: review\n", encoding="utf-8")
        result = self.start(self.partial)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("the loop already holds 99 records", result.stdout)
        self.assertEqual([p.name for p in (self.partial / HANDOFF).iterdir()], [stray.name], result.stdout)
        self.assertEqual(self.box.happ_do("space.new") + self.box.happ_do("tab.new"), "", result.stdout)

    def test_design_14(self):
        """after the fix design start runs again from round 1"""
        (self.partial / HANDOFF / "99-review.yaml").unlink()
        result = self.start(self.partial)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(kvfile.load(str(self.partial / HANDOFF / "01-implement.yaml")).value("round"), "1", result.stdout)
        self.assertFalse((self.partial / HANDOFF / "02-implement.yaml").exists(), result.stdout)

    def test_design_14a(self):
        """a refused record publication names the writer's reason, starts nothing and leaves no loop file"""
        project = self.project("design-publish", "d3p")
        result = self.start(project, env={"PYTHONPATH": LINK_FAULT, "PYTHONDONTWRITEBYTECODE": "1", "HANDOFF_TEST_LINK": "eacces"})
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertRegex(result.stdout, r"handoff-write: .*Permission denied")
        self.assertIn("handoff-write failed; nothing was started", result.stdout)
        self.assertNotIn("loop.yaml", result.stdout)
        self.nothing_written(project, result.stdout)

    def test_design_15(self):
        """a reviewer that cannot open keeps the loop and 01-implement.yaml unprocessed with one attention notice"""
        type(self).open_failure = self.project("design-open", "d4")
        (self.box.ha() / "open-fail").touch()
        result = self.start(self.open_failure)
        detail = f"{result.stdout}\n{self.box.notes()}"
        self.assertTrue((self.open_failure / HANDOFF / "01-implement.yaml").is_file(), detail)
        self.assertTrue((self.open_failure / LOOP).is_file(), detail)
        self.assertFalse(self.box.routed(self.open_failure, "01-implement.yaml"), detail)
        self.assertEqual(self.box.ncount(), 1, detail)
        self.assert_patterns(self.box.kinds(), "attention")

    def test_design_16(self):
        """design start run again refuses, writes no record, and names the retry and --abandon"""
        result = self.start(self.open_failure)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertFalse((self.open_failure / HANDOFF / "02-implement.yaml").exists(), result.stdout)
        self.assert_patterns(result.stdout, "python3 ~/.config/wk-workflow/handoff/handoff-route --foreground",
                             "handoff-cleanup add-export --abandon")

    def test_design_17(self):
        """handoff-route --foreground opens exactly one reviewer for round 1"""
        (self.box.ha() / "open-fail").unlink(missing_ok=True)
        self.box.run_entry("route", self.open_failure, ("--foreground",),
                           {"HANDOFF_NOTIFY": FAKES / "notify.py", "HANDOFF_CREATE_WAIT": "2"},
                           stderr=subprocess.STDOUT)
        detail = f"{self.box.happ_do('space.new')}\n{read(self.open_failure / LOOP)}"
        self.assertEqual(len(grep(read(self.box.ha() / "spaces"), ".")), 1, detail)
        self.assertEqual(kvfile.load(str(self.open_failure / LOOP)).value("session_review.session"), REVIEWER, detail)
        self.assertTrue(self.box.routed(self.open_failure, "01-implement.yaml"), detail)

    def test_design_18(self):
        """a reused reviewer running Claude Code when the tool is Codex is refused naming claude"""
        type(self).reuse = self.project("design-rev", "d5")
        self.box.author_term("tC", "claude", self.reuse)
        self.refuses(self.reuse, "claude", "--session", "review=tC")

    def test_design_19(self):
        """a reused reviewer whose agent is not reported is refused"""
        self.box.author_term("tN", "codex", self.reuse)
        (self.box.hc() / "finished-tN").touch()
        self.refuses(self.reuse, "(none)", "--session", "review=tN")

    def test_design_20(self):
        """the author's own Herdr app terminal is refused as reviewer"""
        self.box.author_term(AUTHOR, "codex", self.reuse)
        self.refuses(self.reuse, "author", "--session", f"review={AUTHOR}")
        self.box.author_term(AUTHOR, "claude", self.reuse)

    def test_design_21(self):
        """a reused reviewer in another worktree is refused naming both directories"""
        elsewhere = self.box.tmp / "elsewhere"
        self.box.author_term("tO", "codex", elsewhere)
        self.refuses(self.reuse, rf"{elsewhere}.*{self.reuse}\|{self.reuse}.*{elsewhere}", "--session", "review=tO")

    def test_design_22(self):
        """the author's own Xirp session is refused as reviewer"""
        directory = self.box.tmp / "design-xirp"
        self.box.design_project(directory)
        self.with_host(directory, "xirp")
        self.box.fresh_state("d6")
        session = {"currentAgent": "codex", "worktreePath": str(directory)}
        (self.box.state / "session.json").write_text(json.dumps(session) + "\n", encoding="utf-8")
        self.refuses(directory, "author", "--session", "review=x-1", env={"AUTHOR": "", "T_CHIRP": "x-1"})

    def test_design_23(self):
        """a reused herdr reviewer whose directory herdr does not report is refused"""
        directory = self.box.tmp / "design-herdr"
        self.box.design_project(directory)
        self.with_host(directory, "herdr")
        self.box.fresh_state("d7")
        self.box.author_term(AUTHOR, "claude", directory)
        (self.box.hs() / "pane-w1:p1").write_text("codex\n", encoding="utf-8")
        self.refuses(directory, "w1:p1", "--session", "review=w1:p1")

    def test_design_24(self):
        """a reused Codex reviewer in the author's checkout gets a round 1 design review message naming commit, reports and handoff-write"""
        self.box.author_term("tR", "codex", self.reuse)
        result = self.start(self.reuse, "--session", "review=tR")
        loop = kvfile.load(str(self.reuse / LOOP))
        sends = "\n".join(self.sends("tR"))
        detail = f"{result.stdout}\n{sends}"
        self.assertEqual(result.returncode, 0, detail)
        self.assertEqual(loop.value("session_review.session"), "tR", detail)
        self.assertEqual(loop.value("session_review.adopted"), "true", detail)
        self.assertEqual(self.box.happ_do("space.new"), "", detail)
        head = self.box.git(self.reuse, "rev-parse", "HEAD")
        self.assert_patterns(sends, "change-design-review", head, "reviews/", "handoff-write")
        self.assertTrue(self.box.routed(self.reuse, "01-implement.yaml"), detail)

    def test_design_25(self):
        """the reused reviewer's record in the author's checkout is routed to the author"""
        self.box.rpt(self.reuse)
        self.box.hw(self.reuse, "--role", "review", "--status", "failure",
                    "--head", "HEAD", "--report", "r.md")
        self.route(self.reuse)
        sends = self.box.hc_sends()
        self.assert_patterns(sends, "^tA\t.*--role implement")
        self.assertTrue(self.box.routed(self.reuse, "02-review.yaml"), sends)

    def test_design_26(self):
        """changes-required gives the author the report's absolute path and both handoff-write commands"""
        type(self).messages = self.loop_at("design-msg", "d8")
        self.review(self.messages, "failure")
        sends = "\n".join(self.sends(AUTHOR))
        self.assert_patterns(sends, str(self.messages / "r.md"), WRITE_ARG, fixed=True)
        self.assert_patterns(sends, "--role implement", "--status blocked")

    def test_design_27(self):
        """the second design review names change-design-review, round 2 and the previous report"""
        self.author(self.messages, "done")
        sends = "\n".join(self.sends(REVIEWER))
        self.assert_patterns(sends, "change-design-review", "第 2 輪")
        self.assert_patterns(sends, str(self.messages / "r.md"), fixed=True)

    def test_design_28(self):
        """a design pass notifies the user with the cleanup and --worktree here commands and the author once"""
        self.review(self.messages, "done")
        actions = self.actions(self.messages)
        notice = self.box.last_notice_line()
        detail = f"{actions}\n{notice}"
        self.assertEqual(actions.split()[-1], "user:design-pass", detail)
        self.assertEqual(len(grep(read(self.box.ha() / "spaces"), ".")), 1, detail)
        kind = json.loads(notice).get("kind") if notice.strip() else ""
        self.assertEqual(kind, "attention", detail)
        self.assert_patterns(notice, "handoff-cleanup add-export --yes", "--worktree here")
        self.assertEqual(len(self.box.hc_sends().splitlines()), 3, detail)
        head = self.box.git(self.messages, "rev-parse", "HEAD")[:7]
        self.assert_patterns(self.sends(AUTHOR)[-1], head, "設計審查通過")

    def test_design_28a(self):
        """routing the passing record again sends the author no second message"""
        before = self.box.hc_sends()
        routed = self.messages / HANDOFF / ".routed"
        routed.write_text(read(routed).replace("04-review.yaml\n", ""), encoding="utf-8")
        self.box.run_entry("route", self.messages, ("--foreground",), {"HANDOFF_NOTIFY": FAKES / "notify.py"},
                           stderr=subprocess.STDOUT)
        self.assertEqual(self.box.hc_sends(), before)

    def test_design_29(self):
        """rounds without blocked: reviews of rounds 1, 2, 3, then the limit stops for the user"""
        directory = self.loop_at("design-r1", "d9")
        self.review(directory, "failure")
        self.author(directory, "done")
        self.review(directory, "failure")
        self.author(directory, "done")
        self.review(directory, "failure")
        reviewer = self.sends(REVIEWER)
        actions = self.actions(directory)
        detail = f"{actions}\n{self.box.hc_sends()}"
        self.assertEqual(len(reviewer), 2, detail)
        self.assertEqual(len(self.sends(AUTHOR)), 3, detail)
        self.assert_patterns(reviewer[1], "第 3 輪")
        self.assert_patterns(actions, "user:round-limit$")
        self.assert_patterns(self.box.last_notice_line(), "handoff-set add-export implement --max-round")
        self.assert_patterns(self.sends(AUTHOR)[-1], "上限")
        type(self).limited = directory

    def test_design_29a(self):
        """handoff-set implement --max-round 5 on a design loop stopped at 3 writes the limit and sends the author the
        repair request once"""
        directory = self.limited
        result = self.box.role_in(directory, CHANGE, "implement", "--max-round", "5", stderr=subprocess.STDOUT)
        detail = f"{result.stdout}\n{self.box.hc_sends()}"
        self.assertEqual(result.returncode, 0, detail)
        self.assertEqual(kvfile.load(str(directory / LOOP)).value("stage_implement.max_round"), "5", detail)
        self.assertEqual(len(self.sends(AUTHOR)), 4, detail)
        self.assert_patterns(self.sends(AUTHOR)[-1], "--role implement", "r.md")
        again = self.box.role_in(directory, CHANGE, "implement", "--max-round", "5", stderr=subprocess.STDOUT)
        self.assertEqual((again.returncode, len(self.sends(AUTHOR))), (0, 4), again.stdout)

    def test_design_29b(self):
        """handoff-set review --max-round on a design loop writes the review stage's limit, as on any loop"""
        result = self.box.role_in(self.limited, CHANGE, "review", "--max-round", "5", stderr=subprocess.STDOUT)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(kvfile.load(str(self.limited / LOOP)).value("stage_review.max_round"), "5")

    def test_design_30(self):
        """a blocked author notifies the user with the note and messages no reviewer"""
        type(self).blocked = self.loop_at("design-r2", "d10")
        self.review(self.blocked, "failure")
        self.author(self.blocked, "blocked", "need a decision")
        notice = self.box.last_notice_line()
        self.assertEqual(len(self.sends(REVIEWER)), 0, notice)
        self.assert_patterns(notice, "need a decision")

    def test_design_31(self):
        """after blocked the author's next record is the review stage's round 2: a stage's round counts its own
        records (design D3)"""
        self.author(self.blocked, "done")
        self.assert_patterns(self.sends(REVIEWER)[-1], "第 2 輪")

    def test_design_32(self):
        """rounds with one blocked: two reviews, then the limit stops for the user"""
        self.review(self.blocked, "failure")
        actions = self.actions(self.blocked)
        self.assertEqual(len(self.sends(REVIEWER)), 1, actions)
        self.assertEqual(len(self.sends(AUTHOR)), 2, actions)
        self.assert_patterns(actions, "user:round-limit$")

class DesignRoundsCases(DesignBase):
    """Round limits, cleanup, other commands on a design loop, doctor and repair messages."""

    def test_stage_name_is_another_stages_role(self):
        """a stage named like another stage's role keeps its own prompt and override: draft -> review -> verify ->
        publish, review and verify on design_review, publish on a role named verify (codex-stages-impl-r02 F-02)"""
        directory = self.box.tmp / "design-name-clash"
        self.box.design_project(directory, 'verify:\n  host: herdr-app\n  harness: codex\n  model: gpt-6.2-sol\n'
                                           '  effort: high\n  name: "codex - verify - {change}"\n')
        wf = directory / ".agent-handoff/workflows.yaml"
        wf.write_text(read(wf) + """
four:
  start: draft
  draft:
    role: starter
    next: review
    max_round: 3
    prompt: "Fix {change}"
  review:
    role: design_review
    next: verify
    prompt: "Review {change}"
  verify:
    role: design_review
    next: publish
    prompt: "Verify {change}"
  publish:
    role: verify
    next: end
    prompt: "Publish {change}"
""", encoding="utf-8")
        self.box.fresh_state("d-clash")
        self.box.author_term(AUTHOR, "claude", directory)
        out = self.box.run_entry("start", directory, (CHANGE, "--workflow", "four", "--set", "publish=claude:opus:high"),
                                 {"HANDOFF_NOTIFY": "/dev/null", "HANDOFF_CREATE_WAIT": "2", "HC_TERMINAL_ID": AUTHOR,
                                  "CHIRP_SESSION_ID": ""}, stderr=subprocess.STDOUT)
        self.assertEqual(out.returncode, 0, out.stdout)
        kv = kvfile.load(str(directory / HANDOFF / "loop.yaml"))
        prompts = {s: kv.value("template_%s.prompt" % s).split(" ")[0] for s in ("review", "verify", "publish")}
        self.assertEqual(prompts, {"review": "Review", "verify": "Verify", "publish": "Publish"})
        self.assertEqual([kv.value("template_%s.harness" % s) for s in ("review", "verify", "publish")],
                         ["codex", "codex", "claude"])
        self.box.wrpt(directory)
        env = {"HANDOFF_NOTIFY": "/dev/null", "HANDOFF_CREATE_WAIT": "2"}
        for stage in ("review", "verify"):
            self.box.hw(directory, "--role", stage, "--status", "done", "--head", "HEAD", "--report", "r.md").check_returncode()
            self.box.run_entry("route", directory, ("--foreground",), env)
        opens = "\n".join(x for x in (self.box.happ_do("space.new"), self.box.happ_do("tab.new")) if x)
        tasks = [t.split(" ")[0] for t in self.box.happ_opt(opens, "task").splitlines() if t[:1].isupper()]
        self.assertEqual(tasks, ["Review", "Verify", "Publish"], opens)
        self.assertTrue(self.box.happ_opt(opens, "argv").splitlines()[-1].startswith('["claude"'), opens)

    def test_two_stages_share_a_role(self):
        """two design stages that name the same role keep their own prompt and override in loop.yaml and in the
        messages they are given (codex-stages-impl-r01/F-02)"""
        directory = self.box.tmp / "design-shared-role"
        self.box.design_project(directory)
        wf = directory / ".agent-handoff/workflows.yaml"
        wf.write_text(read(wf) + """
three:
  start: implement
  implement:
    role: starter
    next: review
    max_round: 3
    prompt: "Fix {change}"
  review:
    role: design_review
    next: verify
    prompt: "Review {change} round {round}"
  verify:
    role: design_review
    next: end
    prompt: "Verify {change} round {round}"
""", encoding="utf-8")
        self.box.fresh_state("d-shared")
        self.box.author_term(AUTHOR, "claude", directory)
        out = self.box.run_entry("start", directory, (CHANGE, "--workflow", "three", "--set", "verify=claude:opus:high"),
                                 {"HANDOFF_NOTIFY": "/dev/null", "HANDOFF_CREATE_WAIT": "2", "HC_TERMINAL_ID": AUTHOR,
                                  "CHIRP_SESSION_ID": ""}, stderr=subprocess.STDOUT)
        self.assertEqual(out.returncode, 0, out.stdout)
        kv = kvfile.load(str(directory / HANDOFF / "loop.yaml"))
        self.assertTrue(kv.value("template_review.prompt").startswith("Review {change}"), kv.value("template_review.prompt"))
        self.assertTrue(kv.value("template_verify.prompt").startswith("Verify {change}"), kv.value("template_verify.prompt"))
        self.assertEqual((kv.value("template_review.harness"), kv.value("template_verify.harness"),
                          kv.value("template_verify.model")), ("codex", "claude", "opus"))
        self.box.wrpt(directory)
        self.box.hw(directory, "--role", "review", "--status", "done", "--head", "HEAD", "--report", "r.md").check_returncode()
        self.box.run_entry("route", directory, ("--foreground",), {"HANDOFF_NOTIFY": "/dev/null", "HANDOFF_CREATE_WAIT": "2"})
        opens = "\n".join(x for x in (self.box.happ_do("space.new"), self.box.happ_do("tab.new")) if x)
        tasks = self.box.happ_opt(opens, "task").splitlines()
        argvs = self.box.happ_opt(opens, "argv").splitlines()
        starts = [t for t in tasks if t.startswith(("Review", "Verify"))]
        self.assertEqual([t.split(" round")[0] for t in starts], ["Review add-export", "Verify add-export"], tasks)
        self.assertTrue(argvs[0].startswith('["codex"') and argvs[-1].startswith('["claude"'), argvs)

    def test_design_review_stage_limit(self):
        """the review stage's own max_round stops the author's next record; raising it hands that record to the
        reviewer once and sends the author nothing (design D9)"""
        directory = self.loop_at("design-review-limit", "d-rl")
        self.box.lset(directory / HANDOFF / "loop.yaml", "stage_review.max_round", "1")
        self.review(directory, "failure")
        self.author(directory, "done")
        # The reviewer was opened with round 1 (not a message); the author's second record was not sent to it.
        self.assertEqual(len(self.sends(REVIEWER)), 0, self.actions(directory))
        self.assertTrue(self.actions(directory).endswith("user:round-limit"), self.actions(directory))
        self.assertIn("handoff-set add-export review --max-round", self.box.last_notice_line())
        authors = len(self.sends(AUTHOR))
        out = self.box.role_in(directory, CHANGE, "review", "--max-round", "2", stderr=subprocess.STDOUT)
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertEqual(len(self.sends(REVIEWER)), 1, out.stdout)
        self.assertIn("第 2 輪", self.sends(REVIEWER)[-1])
        self.assertEqual(len(self.sends(AUTHOR)), authors, out.stdout)
        self.box.role_in(directory, CHANGE, "review", "--max-round", "2", stderr=subprocess.STDOUT)
        self.assertEqual(len(self.sends(REVIEWER)), 1)

    def test_design_33(self):
        """with max_rounds raised to 4 in loop.yaml the same sequence returns round 3 to the author"""
        directory = self.loop_at("design-r3", "d11", 4)
        self.review(directory, "failure")
        self.author(directory, "blocked", "x")
        self.author(directory, "done")
        self.review(directory, "failure")
        self.assertEqual(len(self.sends(AUTHOR)), 2, self.actions(directory))

    def test_design_34(self):
        """a blocked round 3 stops for the user"""
        type(self).fourth = self.loop_at("design-r4", "d12")
        self.review(self.fourth, "failure")
        self.author(self.fourth, "done")
        self.review(self.fourth, "failure")
        self.author(self.fourth, "blocked", "x")
        actions = self.actions(self.fourth)
        self.assertEqual(len(self.sends(REVIEWER)), 1, actions)
        self.assert_patterns(actions, "user:blocked$")

    def test_design_35(self):
        """after the user decides, the reviewer is asked for a third review, naming its round 3"""
        self.author(self.fourth, "done")
        self.assert_patterns(self.sends(REVIEWER)[-1], "第 3 輪")

    def test_design_36(self):
        """a changes-required review of round 4 stops for the user and the author gets only the limit report"""
        self.review(self.fourth, "failure")
        actions = self.actions(self.fourth)
        self.assertEqual(len(self.sends(AUTHOR)), 3, actions)
        self.assert_patterns(actions, "user:round-limit$")

    def test_design_37(self):
        """cleanup refuses a design loop whose newest review is changes-required"""
        cls = type(self)
        cls.clean_main, cls.clean_worktree = self.linked("design-clean", "d13")
        self.review(self.clean_worktree, "failure")
        result = self.cleanup(self.clean_worktree, "--yes")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertFalse(self.archive(self.clean_main).exists(), result.stdout)
        self.assert_patterns(result.stdout, "02-review.yaml")

    def test_design_38(self):
        """cleanup refuses a design loop whose newest review is an earlier record, blocked with pass"""
        self.box.wrpt(self.clean_worktree)
        self.box.hw(self.clean_worktree, "--role", "review", "--status", "blocked",
                    "--head", "HEAD", "--report", "r.md", "--note", "x")
        record = self.clean_worktree / HANDOFF / "03-review.yaml"
        record.write_text(read(record) + "verdict: pass\n")
        result = self.cleanup(self.clean_worktree, "--yes")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertFalse(self.archive(self.clean_main).exists(), result.stdout)
        self.assert_patterns(result.stdout, "03-review.yaml")

    def test_design_39(self):
        """cleanup refuses an unclean author checkout, archives nothing and closes nothing"""
        self.author(self.clean_worktree, "done")
        self.review(self.clean_worktree, "done")
        (self.clean_worktree / "stray.txt").write_text("x\n", encoding="utf-8")
        result = self.cleanup(self.clean_worktree, "--yes")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertFalse(self.archive(self.clean_main).exists(), result.stdout)
        self.assertEqual(self.box.happ_do("space.close") + self.box.happ_do("tab.close"), "", result.stdout)
        removed = self.box.hc() / "removed"
        self.assertFalse(removed.is_file() and removed.stat().st_size, result.stdout)
        self.assert_patterns(result.stdout, str(self.clean_worktree), fixed=True)

    def test_design_40(self):
        """a passed design loop is cleaned up: author worktree and terminal kept, reviewer closed, records in design-01"""
        worktree = self.clean_worktree
        (worktree / "stray.txt").unlink()
        result = self.cleanup(worktree, "--yes")
        archive = self.archive(self.clean_main) / "design-01" / worktree.name
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertTrue(worktree.is_dir(), result.stdout)
        self.assertTrue((self.box.hc() / f"term-{AUTHOR}").is_file(), result.stdout)
        self.assert_patterns(self.box.git(self.clean_main, "worktree", "list"), str(worktree), fixed=True)
        self.assertFalse(self.removed(AUTHOR), result.stdout)
        self.assertTrue(self.removed(REVIEWER), result.stdout)
        for name in ("01-implement.yaml", "05-review.yaml", "worktree/r.md"):
            self.assertTrue((archive / name).is_file(), f"{result.stdout}\n{archive / name}")
        self.assertFalse((worktree / HANDOFF).exists(), result.stdout)

    def test_design_41(self):
        """a second design loop archives to design-02 and leaves design-01 unchanged"""
        archive = self.archive(self.clean_main)
        before = self.box.tmp / "design-01.before"
        shutil.copytree(archive / "design-01", before)
        self.start(self.clean_worktree)
        self.review(self.clean_worktree, "done")
        result = self.cleanup(self.clean_worktree, "--yes")
        second = archive / "design-02" / self.clean_worktree.name
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertTrue((second / "01-implement.yaml").is_file(), result.stdout)
        self.assertTrue((second / "02-review.yaml").is_file(), result.stdout)
        self.assertFalse((second / "05-review.yaml").exists(), result.stdout)
        snapshot = lambda directory: {path.relative_to(directory): None if path.is_dir() else path.read_bytes()
                                      for path in directory.rglob("*")}
        self.assertEqual(snapshot(before), snapshot(archive / "design-01"), result.stdout)

    def test_design_42(self):
        """cleanup keeps a reused reviewer and the author"""
        directory = self.project("design-reuse", "d14")
        self.box.author_term("tR", "codex", directory)
        self.start(directory, "--session", "review=tR")
        self.review(directory, "done")
        result = self.cleanup(directory, "--yes")
        self.assertEqual(result.returncode, 0, result.stdout)
        for terminal in ("tR", AUTHOR):
            self.assertTrue((self.box.hc() / f"term-{terminal}").is_file(), result.stdout)
            self.assertFalse(self.removed(terminal), result.stdout)
        self.assertTrue((self.archive(directory) / "design-01" / directory.name / "01-implement.yaml").is_file(),
                        result.stdout)

    def test_design_43(self):
        """--abandon --yes closes only the reviewer the loop opened and keeps the checkout and branch"""
        main, worktree = self.linked("design-abandon", "d15")
        self.review(worktree, "failure")
        result = self.cleanup(worktree, "--abandon", "--yes")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertTrue(worktree.is_dir(), result.stdout)
        self.assertTrue(self.removed(REVIEWER), result.stdout)
        self.assertFalse(self.removed(AUTHOR), result.stdout)
        branch = self.box.run(["git", "-C", main, "rev-parse", "-q", "--verify", BRANCH], stderr=subprocess.STDOUT)
        self.assertEqual(branch.returncode, 0, result.stdout)

    def test_design_44(self):
        """an implementation start during a design loop refuses and suggests handoff-cleanup"""
        cls = type(self)
        cls.other = self.loop_at("design-other", "d16")
        cls.other_before = (self.other / LOOP).read_bytes()
        cls.other_opened = self.opened()
        result = self.box.start_in(self.other, CHANGE, "--worktree", "here", stderr=subprocess.STDOUT)
        self.loop_unchanged(result)
        self.assert_patterns(result.stdout, "handoff-cleanup add-export")

    def test_design_45(self):
        """handoff-finish refuses a design loop"""
        result = self.box.finish_in(self.other, CHANGE, stderr=subprocess.STDOUT)
        self.loop_unchanged(result)

    def test_design_46(self):
        """handoff-set review codex:gpt-6.2-sol:high refuses a design loop"""
        result = self.box.role_in(self.other, CHANGE, "review", "codex:gpt-6.2-sol:high", stderr=subprocess.STDOUT)
        self.loop_unchanged(result)

    def test_design_47(self):
        """handoff-set review codex:gpt-6.2-sol:high --replace refuses a design loop"""
        result = self.box.role_in(self.other, CHANGE, "review", "codex:gpt-6.2-sol:high", "--replace",
                                  stderr=subprocess.STDOUT)
        self.loop_unchanged(result)

    def test_design_48(self):
        """handoff-set review codex:gpt-6.2-sol:high refuses a design loop"""
        result = self.box.role_in(self.other, CHANGE, "review", "codex:gpt-6.2-sol:high", stderr=subprocess.STDOUT)
        self.loop_unchanged(result)

    def test_design_49(self):
        """handoff-doctor checks design_review when roles.yaml has it"""
        result = self.box.doctor_in(self.other, stderr=subprocess.STDOUT)
        self.assert_patterns(result.stdout, "^ok role design_review")

    def test_design_50(self):
        """handoff-doctor <change> on a design loop checks only the review role"""
        result = self.box.doctor_in(self.other, CHANGE, stderr=subprocess.STDOUT)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assert_patterns(result.stdout, "^ok role review")
        self.assertFalse(grep(result.stdout, r"finish\|implement"), result.stdout)

    def test_design_51(self):
        """handoff-doctor without design_review prints what the check of the default workflow's roles prints"""
        directory = self.box.tmp / "design-noreview"
        self.box.new_project(directory)
        self.box.use_project(directory)
        self.remove_review(directory)
        out = self.box.doctor_in(directory, stderr=subprocess.STDOUT).stdout
        expected = self.box.pf(directory, directory / ROLES, "implement", "review", stderr=subprocess.STDOUT).stdout
        self.assertEqual(out, expected)
        self.assertFalse(grep(read(directory / ROLES), "design_review"))

    def test_design_52(self):
        """in a checkout with a space, the full done command in the repair message writes the author's record with a
        note (r01/F-01)"""
        cls = type(self)
        cls.space = self.loop_at("Author Checkout", "d18")
        self.review(self.space, "failure")
        cls.repair_sends = "\n".join(line.split("\t", 1)[1] for line in self.sends(AUTHOR))
        self.box.commit_in(self.space, "fix")
        pattern = re.escape(WRITE_ARG) + """ --change add-export --role implement --status done --head HEAD --note "[^"]*\""""
        command = "\n".join(grep(self.repair_sends, pattern, only=True))
        self.box.run(["bash", "-c", command], cwd=self.space, stderr=subprocess.DEVNULL)
        self.assertTrue(command, self.repair_sends)
        record = kvfile.load(str(self.space / HANDOFF / "03-implement.yaml"))
        self.assertEqual(record.value("head"), self.box.git(self.space, "rev-parse", "HEAD"), self.repair_sends)
        self.assertTrue(record.value("note").strip(), self.repair_sends)

    def test_design_53(self):
        """the record line's command with --status blocked writes a record with the full note, and the report path is
        absolute (r01/F-01)"""
        pattern = re.escape(WRITE_ARG) + """ --change add-export --role implement --status done --head HEAD --note "[^"]*\""""
        command = "\n".join(grep(self.repair_sends, pattern, only=True)).replace("--status done", "--status blocked")
        command = re.sub(r'--note "[^"]*"', '--note "pick option B or C"', command, count=1)
        self.box.run(["bash", "-c", command], cwd=self.space, stderr=subprocess.DEVNULL)
        self.assertTrue(command, self.repair_sends)
        record = kvfile.load(str(self.space / HANDOFF / "04-implement.yaml"))
        self.assertEqual(record.value("note"), "pick option B or C", self.repair_sends)
        self.assert_patterns(self.repair_sends, str(self.space / "r.md"), fixed=True)

    def test_design_54(self):
        """design cleanup neither lists nor archives Work Items of the kept author checkout (r01/F-02)"""
        main, worktree = self.linked("design-wi", "d19")
        common = Path(self.box.git(main, "rev-parse", "--path-format=absolute", "--git-common-dir"))
        (common / "info").mkdir(exist_ok=True)
        with (common / "info/exclude").open("a", encoding="utf-8") as stream:
            stream.write("/work-items/WI-*/\n")
        item = worktree / "work-items/WI-unrelated/README.md"
        item.parent.mkdir(parents=True)
        item.write_text("x\n", encoding="utf-8")
        self.review(worktree, "done")
        plan = self.cleanup(worktree)
        result = self.cleanup(worktree, "--yes")
        detail = f"{plan.stdout}\n{result.stdout}"
        self.assertEqual(result.returncode, 0, detail)
        self.assertTrue(item.is_file(), detail)
        self.assertEqual(list(self.archive(main).rglob("*work-items*")), [], detail)
        self.assertFalse(grep(plan.stdout, "WI-unrelated"), detail)

    def test_design_55(self):
        """without design_review, --review still names the section and the example (r01/F-03)"""
        directory = self.project("design-ov", "d20")
        self.remove_review(directory)
        self.refuses(directory, "design_review.*roles.example.yaml", "--set", "review=claude:opus:high")

    def test_design_56(self):
        """--review overrides design_review for this loop only; its prompt is the one the stage and role give"""
        directory = self.project("design-ow", "d21")
        before = (directory / ROLES).read_bytes()
        result = self.start(directory, "--set", "review=claude:opus:high")
        loop = kvfile.load(str(directory / LOOP))
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(loop.value("template_review.harness"), "claude", result.stdout)
        self.assertEqual(loop.value("template_review.model"), "opus", result.stdout)
        self.assertEqual((directory / ROLES).read_bytes(), before, result.stdout)
        flow = workflows.load(str(directory)).flows["design-review-flow"]
        want = flow.stages["review"].prompt + " " + kvfile.load(str(directory / ROLES)).value("design_review.instructions")
        self.assertEqual(loop.value("template_review.prompt"), want)

    def test_design_by_branch(self):
        """the full feature branch name starts the design loop of its change"""
        directory = self.project("design-branch", "d-branch")
        result = self.box.dstart(directory, change=BRANCH, stderr=subprocess.STDOUT)
        loop = kvfile.load(str(directory / LOOP))
        self.assertEqual((result.returncode, loop.value("phase"), loop.value("change")), (0, "design", CHANGE), result.stdout)


FLOW = """default: plain

plain:
  start: implement
  implement:
    role: engineer
    next: review
    max_round: 3
    prompt: "Implement {{change}}"
  review:
    role: reviewer
    failure: implement
    next: end
    prompt: "Review {{change}}"

arch-flow:
  start: implement
  implement:
    role: starter
    next: review
    max_round: 5
    prompt: "Revise {{change}} per {{report}}"
  review:
    role: architect
    prompt: "Review the design of {{change}}"
    failure: implement
    blocked: {blocked}
    next: end
"""


class DesignWorkflowCases(unittest.TestCase):
    """design loops from project workflows (move-design-review-to-workflow D1, D4, D6, D8)"""

    project, nothing_written, review, author, sends, actions, route, assert_patterns = (
        DesignBase.project, DesignBase.nothing_written, DesignBase.review, DesignBase.author, DesignBase.sends,
        DesignBase.actions, DesignBase.route, DesignBase.assert_patterns)

    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.addClassCleanup(cls.box.close)

    def flow_project(self, name, state, blocked="user"):
        directory = self.project(name, state)
        roles = directory / ROLES
        text = re.sub(r"^design_review:\n(?:[^\n]+\n)*", "", read(roles), count=1, flags=re.M)
        roles.write_text(text + "\narchitect:\n  harness: claude\n  model: opus\n  effort: high\n  name: \"arch - {change}\"\n"
                         "  instructions: Check the risks.\n", encoding="utf-8")
        (directory / ".agent-handoff/workflows.yaml").write_text(FLOW.format(blocked=blocked), encoding="utf-8")
        return directory

    def start(self, directory, *args, env=None):
        return self.box.run_entry("start", directory, (CHANGE, "--workflow", "arch-flow", *args),
                                  {"HANDOFF_NOTIFY": FAKES / "notify.py", "HANDOFF_CREATE_WAIT": "2",
                                   "HC_TERMINAL_ID": AUTHOR, **(env or {})}, stderr=subprocess.STDOUT)

    def test_project_flow(self):
        """a starter workflow with another review role starts a design loop from that role, without design_review"""
        directory = self.flow_project("wf-arch", "w1")
        result = self.start(directory)
        loop = kvfile.load(str(directory / LOOP))
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual((loop.value("phase"), loop.value("workflow"), loop.value("stage_implement.max_round")),
                         ("design", "arch-flow", "5"), result.stdout)
        self.assertEqual(loop.value("template_review.harness"), "claude", result.stdout)
        self.assert_patterns(loop.value("template_review.prompt"), "^Review the design of {change}", "Check the risks.$")
        self.assertEqual(loop.value("template_review.name"), "arch - {change}", result.stdout)
        type(self).arch = directory

    def test_project_flow_stage_name(self):
        """review.name in a design workflow replaces the role's name in loop.yaml and in the opened session"""
        directory = self.flow_project("wf-name", "w6")
        flow = directory / ".agent-handoff/workflows.yaml"
        flow.write_text(read(flow).replace("    role: architect\n", '    role: architect\n    name: "design - {change}"\n'),
                        encoding="utf-8")
        result = self.start(directory)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(kvfile.load(str(directory / LOOP)).value("template_review.name"), "design - {change}")
        self.assertEqual(self.box.happ_opt(self.box.happ_do("space.new"), "tab"), "design - add-export", result.stdout)

    def test_project_flow_limit(self):
        """with max_round 5 the second changes-required review goes back to the author; blocked user and no end tell
        the author nothing on a pass"""
        directory = self.arch
        self.review(directory, "failure")
        self.author(directory, "done")
        self.review(directory, "failure")
        self.assertEqual(len(self.sends(AUTHOR)), 2, self.actions(directory))
        self.author(directory, "done")
        self.review(directory, "done")
        self.assertEqual(len(self.sends(AUTHOR)), 2, self.actions(directory))
        self.assert_patterns(self.actions(directory), "user:design-pass$")

    def test_project_flow_end_starter(self):
        """end starter with review blocked user: a pass counts as completion and sends the author one message (D6)"""
        directory = self.flow_project("wf-end", "w7")
        flow = directory / ".agent-handoff/workflows.yaml"
        flow.write_text(read(flow).replace("arch-flow:\n  start: implement\n", "arch-flow:\n  start: implement\n"
                                           "  end: starter\n"), encoding="utf-8")
        self.assertEqual(self.start(directory).returncode, 0)
        self.review(directory, "done")
        self.assert_patterns(self.actions(directory), "user:design-pass$")
        self.assertEqual(len(self.sends(AUTHOR)), 1, self.box.hc_sends())

    def test_project_flow_blocked_user(self):
        """a review stopped at the limit with review blocked user sends the author nothing"""
        directory = self.flow_project("wf-user", "w2")
        flow = directory / ".agent-handoff/workflows.yaml"
        flow.write_text(read(flow).replace("max_round: 5", "max_round: 1"), encoding="utf-8")
        self.start(directory)
        self.review(directory, "failure")
        self.assert_patterns(self.actions(directory), "user:round-limit$")
        self.assertEqual(self.sends(AUTHOR), [], self.actions(directory))

    def test_project_flow_blocked_starter_without_starter(self):
        """a design loop with no recorded starter notifies only the user at the limit"""
        directory = self.flow_project("wf-nostarter", "w3", blocked="starter")
        flow = directory / ".agent-handoff/workflows.yaml"
        flow.write_text(read(flow).replace("max_round: 5", "max_round: 1"), encoding="utf-8")
        self.start(directory)
        loop = directory / LOOP
        loop.write_text(re.sub(r"^starter(_template)?:\n(?:  [^\n]+\n)*", "", read(loop), flags=re.M), encoding="utf-8")
        self.review(directory, "failure")
        self.assert_patterns(self.actions(directory), "user:round-limit$")
        self.assertEqual(self.sends(AUTHOR), [], self.actions(directory))

    def test_project_flow_failing_check(self):
        """the start checks run for the review stage's role: a missing tool refuses naming it and writes nothing"""
        directory = self.flow_project("wf-fail", "w4")
        result = self.start(directory, env={"PATH": self.box.path_without("claude")})
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.nothing_written(directory, result.stdout)
        self.assert_patterns(result.stdout, "architect")

    def test_project_file_without_design_flow(self):
        """a project workflows.yaml without design-review-flow gives the unknown-workflow message"""
        directory = self.flow_project("wf-unknown", "w5")
        result = self.box.dstart(directory, stderr=subprocess.STDOUT)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.nothing_written(directory, result.stdout)
        self.assert_patterns(result.stdout, "unknown workflow 'design-review-flow'.*arch-flow")
