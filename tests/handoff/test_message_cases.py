"""Every round's message is the stage's prompt, the role's instructions and the record line the runtime adds
(move-handoff-task-text-to-config D1-D3, D7, D11). The tests give their own short prompts and compare no task wording."""
import json
import re
import subprocess
import unittest
from pathlib import Path

from handoffcases import FAKES, WRITE_ARG, Sandbox, grep, read
from handoff_runtime import kvfile

HANDOFF = Path(".agent-handoff/add-export")
IMPLEMENT = ("--role", "implement", "--status", "done", "--head", "HEAD")
FAILURE = ("--role", "review", "--status", "failure", "--head", "HEAD", "--report", "r.md")

ROLES = """engineer:
  host: xirp
  harness: claude
  model: opus
  effort: high
  name: "claude - impl - {change}"
  instructions: "Use my-impl."

reviewer:
  host: xirp
  harness: codex
  model: gpt-6.2-sol
  effort: high
  name: "codex - review - {change}"
  instructions: "Use my-review."

closer:
  host: xirp
  harness: codex
  model: gpt-6.1-terra
  effort: medium
  name: "codex - finish - {change}"
  instructions: "Use my-finish."

design_review:
  host: herdr-app
  worktree: shared
  harness: codex
  model: gpt-6.2-astra
  effort: high
  name: "codex - design-review - {change}"
  instructions: "Use my-design-review."
"""

IMPLEMENT_PROMPT = "Implement {change} round {round} record [{record}] report [{report}] by {author}"
REVIEW_PROMPT = "Review {change} round {round} at {head} previous [{report}] record [{record}]"
FINISH_PROMPT = "Finish {change}, see {record}"

FLOW = """default: f

f:
  start: implement
  end: starter
  implement:
    role: engineer
    next: review
    max_round: 3
    prompt: "%s"
  review:
    role: reviewer
    failure: implement
    next: finish
    prompt: "%s"
  finish:
    role: closer
    next: end
    prompt: "%s"

t:
  start: implement
  end: starter
  implement:
    role: engineer
    next: review
    max_round: 3
    prompt: "round {round} task .agent-handoff/{change}/task.md"
  review:
    role: reviewer
    failure: implement
    next: end
    prompt: "round {round} review {change} at {head}"
""" % (IMPLEMENT_PROMPT, REVIEW_PROMPT, FINISH_PROMPT)
DESIGN_FLOW = FLOW + """
d:
  start: implement
  end: starter
  implement:
    role: starter
    next: review
    max_round: 3
    prompt: "Revise {change} round {round} per {report}, record {record}"
  review:
    role: design_review
    failure: implement
    blocked: starter
    next: end
    prompt: "Design {change} round {round} at {head}"
"""


def command(text, stage):
    """The writer command of the record line in a message, for the stage."""
    m = re.search(r"`(%s --change [^`]*--role %s [^`]*)`" % (re.escape(WRITE_ARG), stage), text)
    return m.group(1) if m else ""


def fill(cmd, status, note="written from the message", report="r.md"):
    """The record line's command with only the status, the note and a review's report filled in."""
    cmd = re.sub(r"--status (<[^>]*>|done)", "--status " + status, cmd)
    cmd = re.sub(r"--report <[^>]*>", "--report " + report, cmd)
    return re.sub(r'--note "[^"]*"', '--note "%s"' % note, cmd)


def project(box, name, state, flow=FLOW):
    path = box.tmp / name
    box.new_project(path)
    (path / ".agent-handoff/roles.yaml").write_text(ROLES, encoding="utf-8")
    (path / ".agent-handoff/workflows.yaml").write_text(flow, encoding="utf-8")
    box.use_project(path)
    box.fresh_state(state)
    return path


def goal(box, n):
    return json.loads(read(box.state / f"create-{n}.json"))["goal"]


def last_message(box, session):
    lines = grep(box.msgs(), "^%s\t" % session)
    return lines[-1].split("\t", 1)[1] if lines else ""


class ChangeLoop(unittest.TestCase):
    """A coding loop of three stages, every record written from the command its message gives."""

    @classmethod
    def setUpClass(cls):
        box = cls.box = Sandbox()
        cls.addClassCleanup(box.close)
        p = project(box, "msg", "msg")
        box.start_in(p, "add-export", stderr=subprocess.STDOUT, check=True)
        wt = cls.wt = Path(f"{p}-add-export")
        cls.dir = wt / HANDOFF
        box.wrpt(wt)
        cls.goal1 = goal(box, 1)
        box.commit_in(wt, "impl1")
        cls.head1 = box.git(wt, "rev-parse", "HEAD")
        cls.run_cmd(fill(command(cls.goal1, "implement"), "done"))
        box.route_in(wt)
        cls.goal2 = goal(box, 2)
        # The review writes its record while the checkout's HEAD is elsewhere.
        box.commit_in(wt, "moved")
        cls.run_cmd(fill(command(cls.goal2, "review"), "failure"))
        box.git(wt, "reset", "-q", "--hard", cls.head1)
        box.route_in(wt)
        cls.msg3 = last_message(box, "sess-1")
        box.commit_in(wt, "impl2")
        cls.head2 = box.git(wt, "rev-parse", "HEAD")
        cls.run_cmd(fill(command(cls.msg3, "implement"), "done"))
        box.route_in(wt)
        cls.msg4 = last_message(box, "sess-2")
        cls.run_cmd(fill(command(cls.msg4, "review"), "done"))
        box.route_in(wt)
        cls.goal5 = goal(box, 3)
        cls.run_cmd(fill(command(cls.goal5, "finish"), "done"))

    @classmethod
    def run_cmd(cls, cmd):
        cls.box.run(["bash", "-c", cmd], cwd=cls.wt, stderr=subprocess.STDOUT)

    def record(self, name):
        return kvfile.load(str(self.dir / name))

    def test_record_empty_at_start(self):
        """{record} is empty when the loop starts"""
        self.assertTrue(self.goal1.startswith("Implement add-export round 1 record [] "), self.goal1)

    def test_instructions_then_record_line(self):
        """the implementer's message is the prompt, then the role's instructions, then the record line"""
        text = self.goal1
        self.assertLess(text.index("Implement add-export"), text.index("Use my-impl."), text)
        self.assertLess(text.index("Use my-impl."), text.index(WRITE_ARG), text)
        self.assertIn("--change add-export --role implement", text)

    def test_review_opened_with_record(self):
        """the reviewer opened for round 1 gets the absolute path of 01-implement.yaml"""
        want = "Review add-export round 1 at %s previous [] record [%s] " % (self.head1, self.dir / "01-implement.yaml")
        self.assertTrue(self.goal2.startswith(want), self.goal2)
        self.assertIn("Use my-review.", self.goal2)

    def test_records_written_from_messages(self):
        """every stage's record line command, with only status, note and report filled in, writes its record"""
        for name, role in (("01-implement.yaml", "implement"), ("02-review.yaml", "review"),
                           ("03-implement.yaml", "implement"), ("04-review.yaml", "review"),
                           ("05-finish.yaml", "finish")):
            with self.subTest(name):
                self.assertEqual(self.record(name).value("role"), role, name)

    def test_review_head_is_handed_over_commit(self):
        """the review record's head is the commit handed over, though HEAD had moved when it was written"""
        self.assertEqual(self.record("02-review.yaml").value("head"), self.head1)

    def test_implement_head_is_checkout_head(self):
        self.assertEqual(self.record("03-implement.yaml").value("head"), self.head2)

    def test_record_line_of_review(self):
        """the review's record line names the three statuses, --report, --note and --head with the full commit"""
        line = command(self.goal2, "review")
        for part in ("done", "failure", "blocked", "--report", "--note", "--head " + self.head1):
            self.assertIn(part, self.goal2[self.goal2.index(WRITE_ARG):], part)
        self.assertIn("--head " + self.head1, line)

    def test_repair_message(self):
        """the open implementer gets the stage's message for round 2, with the review's record and report"""
        want = "Implement add-export round 2 record [%s] report [%s] by " % (self.dir / "02-review.yaml", self.wt / "r.md")
        self.assertTrue(self.msg3.startswith(want), self.msg3)
        self.assertIn("Use my-impl.", self.msg3)

    def test_second_review(self):
        """round 2 goes to the open reviewer with the new commit and round 1's report; the beginnings differ only in
        round and commit"""
        self.assertTrue(self.msg4.startswith("Review add-export round 2 at %s previous [%s] record [%s] "
                                             % (self.head2, self.wt / "r.md", self.dir / "03-implement.yaml")), self.msg4)

        def start(text, n, head):
            return text.split(" previous", 1)[0].replace("round %d" % n, "round N").replace(head, "H")
        self.assertEqual(start(self.goal2, 1, self.head1), start(self.msg4, 2, self.head2))

    def test_finish_opened_with_record(self):
        """the finish session gets the passing review's record, its instructions and the finish record line"""
        self.assertTrue(self.goal5.startswith("Finish add-export, see %s " % (self.dir / "04-review.yaml")), self.goal5)
        self.assertIn("Use my-finish.", self.goal5)
        self.assertIn("--role finish", self.goal5)


class Replacement(unittest.TestCase):
    """The same changes-required record handed to the open implementer and to replacements (D3)."""

    @classmethod
    def setUpClass(cls):
        box = cls.box = Sandbox()
        cls.addClassCleanup(box.close)
        p = project(box, "rep", "rep")
        box.start_in(p, "add-export", stderr=subprocess.STDOUT, check=True)
        wt = Path(f"{p}-add-export")
        box.wrpt(wt)
        box.commit_in(wt, "impl1")
        box.hw(wt, *IMPLEMENT).check_returncode()
        box.route_in(wt)
        box.hw(wt, *FAILURE).check_returncode()
        box.route_in(wt)
        cls.open = last_message(box, "sess-1")
        box.role_in(wt, "add-export", "implement", "claude:opus:high", "--replace", stderr=subprocess.STDOUT,
                    check=True)
        cls.same = goal(box, 3)
        box.role_in(wt, "add-export", "implement", "codex:gpt-6.2-sol:high", "--replace", stderr=subprocess.STDOUT,
                    check=True)
        cls.other = goal(box, 4)

    def test_open_implementer_round(self):
        self.assertTrue(self.open.startswith("Implement add-export round 2 "), self.open)

    def test_same_tool_same_text(self):
        """a replacement with the same tool and model is given the text the open implementer was sent"""
        self.assertEqual(self.same, self.open)

    def test_other_tool(self):
        """a replacement running Codex differs only in its launch information"""
        self.assertIn("Codex", self.other)
        self.assertIn("gpt-6.2-sol", self.other)
        self.assertNotIn("Claude Code", self.other)

        def strip(text):
            return re.sub(r"這個角色啟動時的工具是[^。]*。", "", text)
        self.assertEqual(strip(self.other), strip(self.open))


class TaskLoop(unittest.TestCase):
    """A task loop's rounds use the task workflow's stage messages."""

    @classmethod
    def setUpClass(cls):
        box = cls.box = Sandbox()
        cls.addClassCleanup(box.close)
        p = cls.p = box.tmp / "task"
        box.new_repo(p)
        (p / ".agent-handoff").mkdir()
        (p / ".agent-handoff/roles.yaml").write_text(ROLES, encoding="utf-8")
        (p / ".agent-handoff/workflows.yaml").write_text(FLOW, encoding="utf-8")
        box.use_project(p)
        box.fresh_state("task")
        box.start_in(p, "--name", "fix-readme", "--prompt", "tidy", "--workflow", "t", stderr=subprocess.STDOUT,
                     check=True)
        cls.first = goal(box, 1)
        box.commit_in(p, "impl1")
        cls.write(p, *IMPLEMENT)
        box.route_in(p)
        rel = ".agent-handoff/fix-readme/reviews/r1.md"
        (p / rel).parent.mkdir(parents=True)
        (p / rel).write_text("r\n", encoding="utf-8")
        cls.write(p, "--role", "review", "--status", "failure", "--head", "HEAD", "--report", rel)
        box.route_in(p)
        cls.repair = last_message(box, "sess-1")
        box.commit_in(p, "impl2")
        cls.head2 = box.git(p, "rev-parse", "HEAD")
        cls.write(p, *IMPLEMENT)
        box.route_in(p)
        cls.review2 = last_message(box, "sess-2")

    @classmethod
    def write(cls, p, *args):
        cls.box.run_write(p, ("--change", "fix-readme", *args, "--note", "n"), stderr=subprocess.STDOUT).check_returncode()

    def test_first_message(self):
        self.assertTrue(self.first.startswith("round 1 task .agent-handoff/fix-readme/task.md "), self.first)
        self.assertIn("--change fix-readme --role implement", self.first)

    def test_repair_round(self):
        self.assertTrue(self.repair.startswith("round 2 task .agent-handoff/fix-readme/task.md "), self.repair)

    def test_review_round(self):
        self.assertTrue(self.review2.startswith("round 2 review fix-readme at %s " % self.head2), self.review2)


class DesignLoop(unittest.TestCase):
    """A design loop's reviewer and author are given the workflow's stage messages (D7, D11)."""

    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.addClassCleanup(cls.box.close)

    def loop(self, name):
        box = self.box
        d = box.tmp / name
        box.design_project(d)
        (d / ".agent-handoff/roles.yaml").write_text(ROLES, encoding="utf-8")
        (d / ".agent-handoff/workflows.yaml").write_text(DESIGN_FLOW, encoding="utf-8")
        box.fresh_state(name)
        box.author_term("tA", "claude", d)
        result = box.run_entry("start", d, ("add-export", "--workflow", "d"),
                               {"HANDOFF_NOTIFY": str(FAKES / "notify.py"),
                                "HANDOFF_CREATE_WAIT": "2", "HC_TERMINAL_ID": "tA", "CHIRP_SESSION_ID": ""},
                               stderr=subprocess.STDOUT)
        self.assertEqual(result.returncode, 0, result.stdout)
        box.wrpt(d)
        return d

    def sends(self, terminal):
        return [line.split("\t", 1)[1] for line in grep(self.box.hc_sends(), "^%s\t" % terminal)]

    def failure(self, d):
        self.box.hw(d, "--role", "review", "--status", "failure", "--head", "HEAD", "--report", "r.md").check_returncode()
        self.box.route_in(d)

    def test_reviewer_and_author_messages(self):
        """the reviewer gets the review stage's prompt and its instructions; after a failure the author gets the
        implement stage's prompt for round 2 and the implement record line, without instructions or launch information,
        and can write its record from it in a checkout whose path holds a space"""
        d = self.loop("design msg")
        reviewer = self.box.happ_opt(self.box.happ_do("space.new"), "task").splitlines()
        head = self.box.git(d, "rev-parse", "HEAD")
        self.assertTrue(reviewer and reviewer[0].startswith("Design add-export round 1 at %s " % head), reviewer)
        self.assertIn("Use my-design-review.", reviewer[0])
        self.assertIn("--role review", reviewer[0])
        self.failure(d)
        author = self.sends("tA")
        self.assertEqual(len(author), 1, author)
        want = "Revise add-export round 2 per %s, record %s " % (d / "r.md", d / HANDOFF / "02-review.yaml")
        self.assertTrue(author[0].startswith(want), author[0])
        self.assertNotIn("這個角色啟動時", author[0])
        self.assertNotIn("Use my-", author[0])
        self.box.commit_in(d, "fix")
        self.box.run(["bash", "-c", fill(command(author[0], "implement"), "done")], cwd=d, stderr=subprocess.STDOUT)
        self.assertEqual(kvfile.load(str(d / HANDOFF / "03-implement.yaml")).value("head"),
                         self.box.git(d, "rev-parse", "HEAD"))

    def no_prompt_loop(self, name, blocked):
        d = self.loop(name)
        loop = d / HANDOFF / "loop.yaml"
        # As a loop started before stages recorded their prompts: no implement_template.prompt.
        kept, section = [], ""
        for line in read(loop).splitlines(keepends=True):
            if not line.startswith(" "):
                section = line.split(":", 1)[0]
            if not (section == "implement_template" and line.startswith("  prompt:")):
                kept.append(line)
        loop.write_text("".join(kept), encoding="utf-8")
        self.box.lset(loop, "stage_review.blocked", blocked)
        before = self.box.ncount()
        self.failure(d)
        return d, before

    def test_no_stage_prompt_reports_to_starter(self):
        """a design loop whose loop.yaml holds no implement prompt stops: one notice naming the implement stage, one
        report to the starter without a writer command, the record processed; routing again sends nothing"""
        d, before = self.no_prompt_loop("design-old", "starter")
        self.assertEqual(self.box.ncount() - before, 1, self.box.notes())
        self.assertIn("user:no-stage-prompt", read(d / HANDOFF / "routing.log"))
        self.assertIn("implement", self.box.notes().splitlines()[-1])
        author = self.sends("tA")
        self.assertEqual(len(author), 1, author)
        self.assertNotIn(WRITE_ARG, author[0])
        self.assertTrue(self.box.routed(d, "02-review.yaml"))
        self.box.route_in(d)
        self.assertEqual((self.box.ncount() - before, len(self.sends("tA"))), (1, 1))

    def test_no_stage_prompt_user(self):
        """with blocked: user the author gets nothing"""
        d, before = self.no_prompt_loop("design-old-user", "user")
        self.assertEqual(self.box.ncount() - before, 1, self.box.notes())
        self.assertEqual(self.sends("tA"), [])
        self.box.route_in(d)
        self.assertEqual((self.box.ncount() - before, self.sends("tA")), (1, []))


class FinishRetry(unittest.TestCase):
    """handoff-finish retries a blocked finish with the finish stage's message, its record the blocked one (D1)."""

    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.addClassCleanup(cls.box.close)
        cls.open_wt, cls.open_text, cls.again = cls.blocked("retry-open", gone=False)
        cls.gone_wt, cls.gone_text, _ = cls.blocked("retry-gone", gone=True)

    @classmethod
    def blocked(cls, name, gone):
        """A loop whose finish recorded blocked, then one more commit; the text the retry sent, the blocked record's
        head, and whether a second run sent anything."""
        box = cls.box
        p = project(box, name, name, FLOW.replace(FINISH_PROMPT, FINISH_PROMPT + " from {head}"))
        box.start_in(p, "add-export", stderr=subprocess.STDOUT, check=True)
        wt = Path(f"{p}-add-export")
        box.wrpt(wt)
        box.commit_in(wt, "impl")
        box.hw(wt, *IMPLEMENT).check_returncode()
        box.route_in(wt)
        box.hw(wt, "--role", "review", "--status", "done", "--head", "HEAD", "--report", "r.md").check_returncode()
        box.route_in(wt)
        box.commit_in(wt, "before-archive")
        box.hw(wt, "--role", "finish", "--status", "blocked", "--head", "HEAD", "--note", "spec sync failed")
        blocked_head = box.git(wt, "rev-parse", "HEAD")
        # The user fixes the cause with a commit of their own before retrying.
        box.commit_in(wt, "after-blocked")
        if gone:
            box.lset(wt / HANDOFF / "loop.yaml", "finish.session", "missing-7")
        before = box.created()
        box.finish_in(wt, "add-export", stderr=subprocess.STDOUT, check=True)
        text = goal(box, int(box.created())) if gone else last_message(box, "sess-3")
        sent = (box.created(), box.msgs())
        box.finish_in(wt, "add-export", stderr=subprocess.STDOUT)
        assert gone or before == box.created()
        cls.heads = getattr(cls, "heads", {})
        cls.heads[name] = blocked_head
        return wt, text, sent != (box.created(), box.msgs())

    def test_open_session(self):
        """the open finish session is sent the prompt with the blocked record, the instructions, the record line"""
        text = self.open_text
        self.assertTrue(text.startswith("Finish add-export, see %s from %s " % (self.open_wt / HANDOFF / "03-finish.yaml",
                                                                            self.heads["retry-open"])), text)
        self.assertLess(text.index("Use my-finish."), text.index("--role finish"), text)
        self.assertNotIn("openspec-commit", text)

    def test_session_gone(self):
        """a new finish session opens with the same text, its {head} the blocked record's head"""
        def same(text, wt, head):
            return text.replace(str(wt), "<wt>").replace(head, "<head>")
        self.assertIn("from %s " % self.heads["retry-gone"], self.gone_text)
        self.assertEqual(same(self.gone_text, self.gone_wt, self.heads["retry-gone"]),
                         same(self.open_text, self.open_wt, self.heads["retry-open"]))

    def test_record_line_records_head(self):
        """the record line still has the finish write the checkout's HEAD"""
        for text in (self.open_text, self.gone_text):
            self.assertIn("--role finish --status <done|blocked> --head HEAD ", command(text, "finish") + " ")

    def test_run_twice(self):
        self.assertFalse(self.again)


class LegacyLoop(unittest.TestCase):
    """A loop started before this change keeps its recorded role prompts and routes on (D11)."""

    def test_recorded_prompt_and_record_line(self):
        box = Sandbox()
        self.addCleanup(box.close)
        p = box.tmp / "legacy"
        box.new_loop(p)
        box.use_project(p)
        box.fresh_state("legacy")
        loop = p / HANDOFF / "loop.yaml"
        box.lset(loop, "implement_template.prompt", '"old implement task {change}"')
        box.rpt(p)
        box.commit_in(p, "impl")
        box.hw(p, *IMPLEMENT).check_returncode()
        box.route_in(p)
        box.hw(p, *FAILURE).check_returncode()
        box.route_in(p)
        text = last_message(box, "impl-1")
        self.assertTrue(text.startswith("old implement task add-export "), text)
        self.assertIn("--change add-export --role implement", text)


if __name__ == "__main__":
    unittest.main()
