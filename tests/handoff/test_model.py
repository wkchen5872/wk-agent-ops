import unittest

import handoffcases as handoffcases
from handoff_runtime import HandoffError, kvfile
from handoff_runtime.model import Loop, Record, Role, Stage, legacy_delivery_check, moved_settings_check

LOOP = """change: add-export
max_rounds: 3
host: herdr
implementer:
  session: impl-1
  worktree: /w/impl
  pending_prompt: true
  herdr_tab: t-1
reviewer:
  session:
finish:
  trigger: ask
review_template:
  worktree: new
  harness: codex
  model: gpt-6.1-sol
  effort: high
  name: "codex - review - {change}"
  prompt: "$change-impl-review {change}"
finish_template:
  harness: claude
  host: xirp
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
    def test_role_sections(self):
        """model: each role names its loop.yaml section and template section"""
        self.assertEqual([(r.value, r.loop_key, r.template_section) for r in Role], [
            ("implement", "implementer", "implement_template"),
            ("review", "reviewer", "review_template"),
            ("finish", "finish", "finish_template")])

    def test_loop(self):
        """model: a loop.yaml parses into role states and templates, a template's host falling back to the file's"""
        loop = Loop.from_kv(kvfile.KV(LOOP))
        impl, rev = loop.roles[Role.IMPLEMENT], loop.roles[Role.REVIEW]
        self.assertEqual((loop.change, loop.workflow), ("add-export", ""))
        self.assertEqual((impl.session, impl.worktree, impl.pending_prompt, impl.keys["herdr_tab"]), ("impl-1", "/w/impl", True, "t-1"))
        self.assertEqual((rev.session, rev.pending_prompt), ("", False))
        review = loop.templates[Role.REVIEW]
        self.assertEqual((review.harness, review.worktree, review.name, review.host), ("codex", "new", "codex - review - {change}", "herdr"))
        self.assertEqual(loop.templates[Role.FINISH].host, "xirp")

    def test_workflow_stages(self):
        """model: a loop.yaml with a workflow records its name and each stage's next, failure and max_round"""
        loop = Loop.from_kv(kvfile.KV("change: add-export\nworkflow: coding-review-flow\n"
                                      "stage_implement:\n  next: review\n  max_round: 5\n"
                                      "stage_review:\n  next: end\n  failure: implement\n  max_round: 7\n"
                                      "stage_finish:\n  next: end\n"))
        self.assertEqual(loop.workflow, "coding-review-flow")
        self.assertEqual(loop.stages, {"implement": Stage(next="review", max_round="5"),
                                       "review": Stage(next="end", failure="implement", max_round="7"),
                                       "finish": Stage(next="end")})

    def test_old_loop_stages(self):
        """model: a loop.yaml without a workflow reads as the equivalent stages (design D5)"""
        def stages(text):
            return Loop.from_kv(kvfile.KV("change: add-export\n" + text)).stages
        self.assertEqual(stages(""), {"implement": Stage(next="review", max_round="3"),
                                      "review": Stage(next="end", failure="implement"),
                                      "finish": Stage(next="end")})
        auto = stages("max_rounds: 10\nfinish:\n  trigger: auto\n")
        self.assertEqual((auto["implement"].max_round, auto["review"].next), ("10", "finish"))
        self.assertEqual(stages("finish:\n  trigger: ask\n")["review"].next, "end")
        self.assertEqual(stages("max_rounds:\n")["implement"].max_round, "")

    def test_moved_settings_in_dotted_role(self):
        """a moved setting inside a role whose name holds a dot is still refused (codex-add-handoff-workflows-r01/F-03)"""
        with self.assertRaises(HandoffError) as e:
            moved_settings_check(kvfile.KV("codex.rev:\n  harness: codex\n  worktree: new\n"))
        self.assertIn("codex.rev.worktree", str(e.exception))

    def test_phase_and_adopted(self):
        """model: an older loop.yaml is an implementation loop with no adopted role; a design loop records both"""
        old = Loop.from_kv(kvfile.KV(LOOP))
        self.assertEqual(old.phase, "implement")
        self.assertFalse(any(s.adopted for s in old.roles.values()))
        new = Loop.from_kv(kvfile.KV("change: x\nphase: design\nimplementer:\n  session: t1\n  adopted: true\n"))
        self.assertEqual((new.phase, new.roles[Role.IMPLEMENT].adopted, new.roles[Role.REVIEW].adopted), ("design", True, False))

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

    def test_legacy_delivery_in_loop(self):
        """model: a loop.yaml still using {delivery} is refused, naming the file"""
        kv = kvfile.KV('finish_template:\n  prompt: "ship via {delivery}"\n', "/r/.agent-handoff/x/loop.yaml")
        with self.assertRaises(HandoffError) as e:
            legacy_delivery_check(kv)
        self.assertEqual(str(e.exception),
                         "finish.delivery was removed. In /r/.agent-handoff/x/loop.yaml, delete the delivery key under "
                         "finish or finish_template, remove {delivery} from finish_template.name and finish_template.prompt, "
                         "and delete any 交付方式 sentence that used it. See roles.example.yaml.")
        legacy_delivery_check(kvfile.KV(LOOP))


class HostNamesTest(unittest.TestCase):
    def test_host_names_match_registry(self):
        """the hosts a template may name are the hosts registered in hosts/, in the same order"""
        from handoff_runtime.hosts import HOSTS
        from handoff_runtime.model import HOST_NAMES
        self.assertEqual(tuple(HOSTS), HOST_NAMES)


if __name__ == "__main__":
    unittest.main()
