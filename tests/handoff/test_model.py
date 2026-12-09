import unittest

import handoffcases as handoffcases
from handoff_runtime import HandoffError, kvfile
from handoff_runtime.model import Loop, Record, Stage, moved_settings_check, session_sec, stage_names, template_sec

LOOP = """change: add-export
workflow: auto-deployment
start: deployment
stage_deployment:
  next: log
  max_round: 3
stage_log:
  next: end
  failure: deployment
session_deployment:
  session: dep-1
  worktree: /w/app
  pending_prompt: true
  herdr_tab: t-1
session_log:
  session:
template_log:
  worktree: new
  harness: codex
  model: gpt-6.1-sol
  effort: high
  name: "codex - log - {change}"
  prompt: "check {change}"
template_deployment:
  harness: claude
  host: xirp
  prompt: "deploy {change}"
"""

RECORD = """role: review
status: done
verdict: changes-required
head: abc123
round: 2
report: .agent-handoff/add-export/reviews/r2.md
agent:
  harness: pi
  provider: openai-codex
"""


class ModelTest(unittest.TestCase):
    def test_stage_sections(self):
        """model: a stage's loop.yaml sections are named after it (design D10)"""
        self.assertEqual((session_sec("smoke-test"), template_sec("smoke-test")), ("session_smoke-test", "template_smoke-test"))
        self.assertEqual(stage_names(kvfile.KV(LOOP)), ["deployment", "log"])

    def test_loop(self):
        """model: a loop.yaml parses into its stages by name, with their sessions and templates; a template's host is
        its own, never the loop's"""
        loop = Loop.from_kv(kvfile.KV(LOOP))
        dep, log = loop.sessions["deployment"], loop.sessions["log"]
        self.assertEqual((loop.change, loop.workflow, loop.start, loop.start_worktree),
                         ("add-export", "auto-deployment", "deployment", "/w/app"))
        self.assertEqual((dep.session, dep.worktree, dep.pending_prompt, dep.keys["herdr_tab"]), ("dep-1", "/w/app", True, "t-1"))
        self.assertEqual((log.session, log.pending_prompt), ("", False))
        t = loop.templates["log"]
        self.assertEqual((t.harness, t.worktree, t.name, t.host), ("codex", "new", "codex - log - {change}", ""))
        self.assertEqual(loop.templates["deployment"].host, "xirp")
        self.assertEqual(loop.stages, {"deployment": Stage(next="log", max_round="3", prompt="deploy {change}"),
                                       "log": Stage(next="end", failure="deployment", prompt="check {change}",
                                                    worktree="new")})

    def test_loop_without_start(self):
        """model: a loop.yaml without start, written by an earlier runtime, has no stages (design D10)"""
        loop = Loop.from_kv(kvfile.KV("change: add-export\nmax_rounds: 3\nimplementer:\n  session: s\n"
                                      "stage_implement:\n  next: review\n"))
        self.assertEqual((loop.start, loop.stages, loop.sessions, loop.start_worktree), ("", {}, {}, ""))

    def test_moved_settings_in_dotted_role(self):
        """a moved setting inside a role whose name holds a dot is still refused (codex-add-handoff-workflows-r01/F-03)"""
        with self.assertRaises(HandoffError) as e:
            moved_settings_check(kvfile.KV("codex.rev:\n  harness: codex\n  worktree: new\n"))
        self.assertIn("codex.rev.worktree", str(e.exception))

    def test_phase_and_adopted(self):
        """model: a loop for a change has no phase and no adopted session; a design loop records both"""
        old = Loop.from_kv(kvfile.KV(LOOP))
        self.assertEqual(old.phase, "")
        self.assertFalse(any(s.adopted for s in old.sessions.values()))
        new = Loop.from_kv(kvfile.KV("change: x\nphase: design\nstart: draft\nstage_draft:\n  next: check\n"
                                     "stage_check:\n  next: end\nsession_draft:\n  session: t1\n  adopted: true\n"))
        self.assertEqual((new.phase, new.sessions["draft"].adopted, new.sessions["check"].adopted), ("design", True, False))

    def test_record(self):
        """model: a handoff record parses with its agent block"""
        rec = Record.from_kv(kvfile.KV(RECORD))
        self.assertEqual((rec.role, rec.status, rec.round, rec.note), ("review", "failure", "2", ""))
        self.assertEqual(rec.agent, {"harness": "pi", "provider": "openai-codex"})
        self.assertFalse(hasattr(rec, "verdict"))

    def test_record_status(self):
        """model: a new record's status is read as written (agent-handoff-records)"""
        for status in ("done", "failure", "blocked"):
            rec = Record.from_kv(kvfile.KV("role: review\nstatus: %s\nhead: abc\nnote: n\n" % status))
            self.assertEqual(rec.status, status)

    def test_record_with_verdict(self):
        """model: a record written with a verdict is read by the fixed mapping (design D2)"""
        cases = [("done", "pass", "done"), ("done", "changes-required", "failure"), ("done", "blocked", "blocked"),
                 ("blocked", "pass", "blocked"), ("blocked", "changes-required", "blocked"), ("done", "maybe", ""),
                 ("done", "", "")]
        for status, verdict, want in cases:
            rec = Record.from_kv(kvfile.KV("role: review\nstatus: %s\nverdict: %s\n" % (status, verdict)))
            self.assertEqual(rec.status, want, (status, verdict))


class HostNamesTest(unittest.TestCase):
    def test_host_names_match_registry(self):
        """the hosts a template may name are the hosts registered in hosts/, in the same order"""
        from handoff_runtime.hosts import HOSTS
        from handoff_runtime.model import HOST_NAMES
        self.assertEqual(tuple(HOSTS), HOST_NAMES)


if __name__ == "__main__":
    unittest.main()
