"""workflows: the named workflows of a loop, read only from <main>/.agent-handoff/workflows.yaml
(agent-handoff-workflows)."""
import os
import re
import tempfile
import unittest

import handoffcases as handoffcases
from handoff_runtime import HandoffError, workflows
from handoff_runtime.kvfile import KV

ROLES_TEXT = ("implement:\n  harness: claude\nreview:\n  harness: codex\nfinish:\n  harness: codex\n"
           "engineer:\n  harness: claude\nreviewer:\n  harness: codex\ncloser:\n  harness: codex\n")
ROLES = KV(ROLES_TEXT)

FLOW = """default: my-flow

my-flow:
  start: implement
  implement:
    role: implement
    prompt: "i {change}"
    next: review
    max_round: 5
  review:
    role: review
    prompt: "r {change}"
    worktree: new
    failure: implement
    next: end
  finish:
    role: finish
    prompt: "f {change}"
    next: end
"""


class Files(unittest.TestCase):
    def setUp(self):
        self.main = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(self.main, ignore_errors=True))

    def example(self):
        """The project file as the installer creates it: a copy of the skill's example."""
        self.write((handoffcases.SKILL / "workflows.example.yaml").read_text(encoding="utf-8"))

    def write(self, text):
        os.makedirs(self.main + "/.agent-handoff", exist_ok=True)
        with open(self.main + "/.agent-handoff/workflows.yaml", "w", encoding="utf-8") as f:
            f.write(text)

    def refused(self, text, *phrases, name=""):
        self.write(text)
        with self.assertRaises(HandoffError) as e:
            workflows.select(self.main, name, ROLES)
        for p in phrases:
            self.assertIn(p, str(e.exception))
        return str(e.exception)


class ReadTest(Files):
    def test_missing_file(self):
        """no workflows.yaml: refused, naming the missing path, the example file and the installer"""
        with self.assertRaises(HandoffError) as e:
            workflows.load(self.main)
        for part in (self.main + "/.agent-handoff/workflows.yaml", "workflows.example.yaml", "installer"):
            self.assertIn(part, str(e.exception))

    def test_example_workflows(self):
        """the example file: coding-review-flow is the default, and the shapes of the earlier built-in workflows"""
        self.example()
        wf = workflows.load(self.main)
        self.assertEqual(wf.default, "coding-review-flow")
        review = wf.flows["coding-review-flow"]
        self.assertEqual([(n, s.role, s.next, s.failure, s.max_round, s.worktree) for n, s in review.stages.items()], [
            ("implement", "engineer", "review", "", "3", ""),
            ("review", "reviewer", "end", "implement", "", ""),
            ("finish", "closer", "end", "", "", "")])
        design = wf.flows["design-review-flow"]
        self.assertEqual([(n, s.role, s.next, s.failure, s.max_round, s.blocked) for n, s in design.stages.items()], [
            ("implement", "starter", "review", "", "3", ""),
            ("review", "design_review", "end", "implement", "", "starter")])

    def test_file_defines_the_workflows(self):
        """the project file defines every workflow; no other one is known"""
        self.write(FLOW)
        wf = workflows.load(self.main)
        self.assertEqual((wf.default, list(wf.flows)), ("my-flow", ["my-flow"]))
        s = wf.flows["my-flow"].stages
        self.assertEqual((s["implement"].max_round, s["review"].worktree), ("5", "new"))
        msg = self.refused(FLOW, "coding-auto-flow", "my-flow", name="coding-auto-flow")
        self.assertNotIn("coding-review-flow", msg)

    def test_select_default_and_named(self):
        """select gives the default without a name and the named workflow otherwise"""
        self.example()
        self.assertEqual(workflows.select(self.main, "", ROLES).name, "coding-review-flow")
        self.assertEqual(workflows.select(self.main, "coding-auto-flow", ROLES).name, "coding-auto-flow")

    def test_unknown_workflow(self):
        """an unknown name lists the defined workflows"""
        self.example()
        with self.assertRaises(HandoffError) as e:
            workflows.select(self.main, "nightly", ROLES)
        self.assertIn("nightly", str(e.exception))
        self.assertIn("coding-review-flow, coding-auto-flow, design-review-flow, task-review-flow", str(e.exception))

    def test_default_names_unknown_workflow(self):
        """a default that names no defined workflow is refused, naming the value"""
        self.refused(FLOW.replace("default: my-flow", "default: other"), "default", "other")


class ValidateTest(Files):
    def test_example_workflows_pass(self):
        """the example workflows pass validation with the roles they name"""
        self.example()
        roles = KV(ROLES_TEXT + "design_review:\n  harness: codex\n")
        for name in ("coding-review-flow", "coding-auto-flow", "design-review-flow"):
            self.assertEqual(workflows.select(self.main, name, roles).name, name)

    def test_refusals(self):
        """each unsupported shape is refused, naming the workflow, the stage and the key or value"""
        cases = [
            ("unknown stage", FLOW.replace("  finish:\n", "  deploy:\n    role: finish\n    next: end\n  finish:\n"),
             ("my-flow", "deploy", "implement, review, and finish")),
            ("missing stage", FLOW.split("  review:\n")[0] + "  finish:\n    role: finish\n    next: end\n",
             ("my-flow", "review")),
            ("start is not implement", FLOW.replace("start: implement", "start: review"), ("my-flow", "start", "review")),
            ("unknown key", FLOW.replace("    next: end\n  finish:", "    next: end\n    success: review\n  finish:"),
             ("my-flow", "review", "success")),
            ("finish.max_round", FLOW + "    max_round: 1\n", ("my-flow", "finish", "max_round")),
            ("implement.failure", FLOW.replace("    max_round: 5\n", "    max_round: 5\n    failure: review\n"),
             ("my-flow", "implement", "failure")),
            ("implement.worktree", FLOW.replace("    max_round: 5\n", "    max_round: 5\n    worktree: new\n"),
             ("my-flow", "implement", "worktree")),
            ("review.next", FLOW.replace("    next: end\n  finish:", "    next: deploy\n  finish:"),
             ("my-flow", "review", "next", "deploy")),
            ("review.failure", FLOW.replace("failure: implement", "failure: finish"), ("my-flow", "review", "failure")),
            ("implement.next", FLOW.replace("next: review", "next: finish"), ("my-flow", "implement", "next")),
            ("finish.next", FLOW.rstrip("\n").rsplit("\n", 1)[0] + "\n    next: review\n", ("my-flow", "finish", "next")),
            ("worktree", FLOW.replace("worktree: new", "worktree: separate"), ("my-flow", "review", "shared", "new")),
            ("missing implement.max_round", FLOW.replace("    max_round: 5\n", ""), ("my-flow", "implement", "max_round")),
            ("max_round not an integer", FLOW.replace("max_round: 5", "max_round: ten"), ("my-flow", "implement", "ten")),
            ("review.max_round 0", FLOW.replace("    failure: implement\n", "    failure: implement\n    max_round: 0\n"),
             ("my-flow", "review", "max_round", "0")),
            ("missing role", FLOW.replace("    role: review\n", ""), ("my-flow", "review", "role")),
            ("role not in roles.yaml", FLOW.replace("role: implement", "role: builder"), ("my-flow", "implement", "builder")),
        ]
        for name, text, phrases in cases:
            with self.subTest(name):
                self.refused(text, *phrases)

    def test_malformed_structure(self):
        """lines the parser would otherwise drop or merge are refused, naming the workflow, the stage and the key
        (codex-add-handoff-workflows-r01/F-02)"""
        cases = [
            ("missing colon", FLOW.replace("    failure: implement\n", "    failure: implement\n    max_round 1\n"),
             ("my-flow", "review", "max_round 1")),
            ("duplicate key", FLOW.replace("    next: end\n  finish:", "    next: end\n    next: finish\n  finish:"),
             ("my-flow", "review", "next")),
            ("extra indentation", FLOW.replace("    next: end\n  finish:", "      next: end\n  finish:"),
             ("my-flow", "review", "next")),
            ("duplicate stage", FLOW + "  review:\n    role: review\n", ("my-flow", "review")),
            ("duplicate workflow", FLOW + "\nmy-flow:\n  start: implement\n", ("my-flow",)),
            ("max_round past 40", FLOW.replace("max_round: 5", "max_round: 41"), ("my-flow", "implement", "max_round", "40")),
            ("max_round 9999", FLOW.replace("max_round: 5", "max_round: 9999"), ("my-flow", "implement", "40")),
        ]
        for name, text, phrases in cases:
            with self.subTest(name):
                self.refused(text, *phrases)

    def test_blocked_and_end(self):
        """every stage accepts blocked and a workflow accepts end, each starter or user; unset is "" (user)"""
        self.write(FLOW)
        wf = workflows.select(self.main, "", ROLES)
        self.assertEqual(([s.blocked for s in wf.stages.values()], wf.end), (["", "", ""], ""))
        for v in ("starter", "user"):
            text = FLOW.replace("  start: implement\n", "  start: implement\n  end: %s\n" % v)
            for st in ("    max_round: 5\n", "    failure: implement\n", "    role: finish\n"):
                text = text.replace(st, st + "    blocked: %s\n" % v)
            self.write(text)
            wf = workflows.select(self.main, "", ROLES)
            self.assertEqual(([s.blocked for s in wf.stages.values()], wf.end), ([v, v, v], v))

    def test_blocked_and_end_refused(self):
        """blocked and end other than starter or user are refused, naming where and the value"""
        for stage, anchor in (("implement", "    max_round: 5\n"), ("review", "    failure: implement\n"),
                              ("finish", "    role: finish\n")):
            for v in ("implement", "end"):
                with self.subTest(stage=stage, value=v):
                    self.refused(FLOW.replace(anchor, anchor + "    blocked: %s\n" % v), "my-flow", stage, "blocked", v)
        self.refused(FLOW.replace("  start: implement\n", "  start: implement\n  end: finish\n"),
                     "my-flow", "end", "finish")

    def test_max_round_upper_bound(self):
        """40 is the largest max_round accepted: 40 rounds fill 80 of a loop's 99 records"""
        self.write(FLOW.replace("max_round: 5", "max_round: 40"))
        self.assertEqual(workflows.select(self.main, "", ROLES).stages["implement"].max_round, "40")

    def test_dotted_role_name(self):
        """a role section whose name holds a dot is found and copied whole (codex-add-handoff-workflows-r01/F-03)"""
        roles = KV("codex.impl:\n  harness: codex\n  model: m\nreview:\n  harness: codex\nfinish:\n  harness: codex\n")
        self.write(FLOW.replace("role: implement", "role: codex.impl"))
        wf = workflows.select(self.main, "", roles)
        path = self.main + "/scratch.yaml"
        workflows.stage_roles(roles, wf, path, host="xirp")
        got = KV(open(path, encoding="utf-8").read()).section("implement")
        self.assertEqual({k: v for k, v in got.items() if k != "prompt"}, {"harness": "codex", "model": "m", "host": "xirp"})

    def test_stage_name_keeps_delivery_check(self):
        """a stage name override does not hide a {delivery} left in the finish role's own name
        (codex-add-handoff-workflows-r01/F-04)"""
        roles = KV('implement:\n  harness: claude\nreview:\n  harness: codex\n'
                   'closer:\n  name: "codex - finish {delivery}"\n')
        self.write(FLOW.replace("    role: finish\n", '    role: closer\n    name: "codex - close - {change}"\n'))
        wf = workflows.select(self.main, "", roles)
        with self.assertRaises(HandoffError) as e:
            workflows.stage_roles(roles, wf, self.main + "/scratch.yaml", host="xirp")
        self.assertIn("{delivery} from closer.name", str(e.exception))

    def test_delivery_check_follows_the_selected_role(self):
        """the delivery check reads only the role the finish stage names, whatever its name ends with
        (codex-add-handoff-workflows-r03/F-04)"""
        flow = FLOW.replace("    role: finish\n", "    role: closer_template\n")
        self.write(flow)
        clean = KV('implement:\n  harness: claude\nreview:\n  harness: codex\nfinish:\n  delivery: local\n'
                   'closer_template:\n  name: "c - {change}"\n')
        workflows.stage_roles(clean, workflows.select(self.main, "", clean), self.main + "/scratch.yaml", host="xirp")
        dirty = KV('implement:\n  harness: claude\nreview:\n  harness: codex\n'
                   'closer_template:\n  delivery: local\n')
        with self.assertRaises(HandoffError) as e:
            workflows.stage_roles(dirty, workflows.select(self.main, "", dirty), self.main + "/scratch.yaml", host="xirp")
        self.assertIn("In roles.yaml, delete the delivery key under closer_template", str(e.exception))

    def test_custom_role(self):
        """a stage may name any section of roles.yaml"""
        self.write(FLOW.replace("role: implement", "role: engineer"))
        self.assertEqual(workflows.select(self.main, "", ROLES).stages["implement"].role, "engineer")

    def test_old_role_names_without_project_workflow(self):
        """a roles file with only implement, review and finish is refused by the example workflows, naming engineer"""
        self.example()
        old = KV("implement:\n  harness: claude\nreview:\n  harness: codex\nfinish:\n  harness: codex\n")
        with self.assertRaises(HandoffError) as e:
            workflows.select(self.main, "", old)
        self.assertIn("role 'engineer' is not defined", str(e.exception))
        self.assertIn("stage 'implement'", str(e.exception))

    def test_stage_prompt_key(self):
        """every stage accepts prompt"""
        self.write(re.sub(r'prompt: "[^"]*"', 'prompt: "/x {change}"', FLOW))
        self.assertEqual([s.prompt for s in workflows.select(self.main, "", ROLES).stages.values()], ["/x {change}"] * 3)

    def test_shape_checked_without_roles(self):
        """without roles.yaml the shape is still checked, the roles are not"""
        self.write(FLOW.replace("role: implement", "role: closer"))
        self.assertEqual(workflows.select(self.main, "", None).stages["implement"].role, "closer")


NO_FINISH = FLOW.split("  finish:\n")[0]
STARTER = """default: plain

plain:
  start: implement
  implement:
    role: engineer
    prompt: "i {change}"
    next: review
    max_round: 3
  review:
    role: reviewer
    prompt: "r {change}"
    failure: implement
    next: end

design:
  start: implement
  end: starter
  implement:
    role: starter
    prompt: "i {change}"
    next: review
    max_round: 5
  review:
    role: review
    prompt: "r {change}"
    failure: implement
    blocked: starter
    next: end
"""


class ShapeTest(Files):
    """move-design-review-to-workflow D1, D2: an optional finish stage and the starter on the implement stage."""

    def test_without_finish(self):
        """a workflow without finish is accepted when review.next is end, and has no finish stage"""
        self.write(NO_FINISH)
        self.assertEqual(list(workflows.select(self.main, "", ROLES).stages), ["implement", "review"])

    def test_without_finish_review_next_finish(self):
        """review.next finish without a finish stage is refused, naming the workflow and the missing stage"""
        self.refused(NO_FINISH.replace("    next: end\n", "    next: finish\n"), "my-flow", "finish")

    def test_starter_without_role_section(self):
        """implement.role starter is accepted with no starter section in roles.yaml"""
        self.write(STARTER)
        wf = workflows.select(self.main, "design", ROLES)
        self.assertEqual((wf.stages["implement"].role, wf.stages["implement"].max_round), ("starter", "5"))

    def test_starter_refusals(self):
        """a starter workflow refuses a finish stage, review.worktree new, name/blocked on implement and max_round on
        review, naming the stage and the key"""
        cases = [
            ("finish stage", STARTER + "  finish:\n    role: finish\n    next: end\n", ("design", "finish")),
            ("review.worktree new", STARTER.replace("    role: review\n", "    role: review\n    worktree: new\n"),
             ("design", "review", "worktree")),
            ("implement.name", STARTER.replace("    role: starter\n", '    role: starter\n    name: "a"\n'),
             ("design", "implement", "name")),
            ("implement.blocked", STARTER.replace("    role: starter\n", "    role: starter\n    blocked: user\n"),
             ("design", "implement", "blocked")),
            ("review.max_round", STARTER.replace("    role: review\n", "    role: review\n    max_round: 2\n"),
             ("design", "review", "max_round")),
            ("starter on review", FLOW.replace("    role: review\n", "    role: starter\n"),
             ("my-flow", "review", "starter")),
            ("starter on finish", FLOW.replace("    role: finish\n", "    role: starter\n"),
             ("my-flow", "finish", "starter")),
        ]
        for name, text, phrases in cases:
            with self.subTest(name):
                self.refused(text, *phrases)

    def test_starter_stage_prompts(self):
        """both stages of a starter workflow take a prompt (design D6, D7)"""
        self.write(STARTER)
        wf = workflows.select(self.main, "design", ROLES)
        self.assertEqual((wf.stages["implement"].prompt, wf.stages["review"].prompt), ("i {change}", "r {change}"))

    def test_starter_review_worktree_shared(self):
        """review.worktree shared is accepted in a starter workflow"""
        self.write(STARTER.replace("    role: review\n", "    role: review\n    worktree: shared\n"))
        self.assertEqual(workflows.select(self.main, "design", ROLES).stages["review"].worktree, "shared")

    def test_starter_default_refused(self):
        """default naming a starter workflow is refused when the file is read, naming the workflow and --workflow
        (design D9)"""
        self.refused(STARTER.replace("default: plain", "default: design"), "default", "'design'", "--workflow")


class ComposeTest(Files):
    """stage_roles writes each stage's prompt followed by the role's instructions, as written (design D1, D4)."""

    def staged(self, roles, flow=None, name=""):
        if flow is not None:
            self.write(flow)
        path = self.main + "/scratch.yaml"
        workflows.stage_roles(roles, workflows.select(self.main, name, roles), path, host="xirp")
        return KV(open(path, encoding="utf-8").read())

    def test_example_files(self):
        """the example files: each stage's prompt followed by its role's instructions"""
        self.example()
        example = KV((handoffcases.SKILL / "roles.example.yaml").read_text(encoding="utf-8"))
        got = self.staged(example)
        wf = workflows.select(self.main, "", example)
        for stage, role in (("implement", "engineer"), ("review", "reviewer"), ("finish", "closer")):
            with self.subTest(stage):
                self.assertTrue(example.value(role + ".instructions"))
                self.assertEqual(got.value(stage + ".prompt"),
                                 wf.stages[stage].prompt + " " + example.value(role + ".instructions"))
        design = self.staged(example, name="design-review-flow")
        self.assertTrue(design.value("design_review.prompt").startswith(
            workflows.select(self.main, "design-review-flow", example).stages["review"].prompt))

    def test_without_instructions(self):
        """a role without instructions gets the stage prompt alone"""
        self.assertEqual(self.staged(ROLES, FLOW).value("implement.prompt"), "i {change}")

    def test_skill_call_not_rewritten(self):
        """a stage prompt is used as written whatever the role's tool, followed by the role's instructions"""
        roles = KV(ROLES_TEXT.replace("review:\n  harness: codex\n", "review:\n  harness: codex\n  instructions: Be brief.\n", 1))
        flow = FLOW.replace('prompt: "r {change}"', 'prompt: "/change-impl-review {change} round {round}"')
        self.assertEqual(self.staged(roles, flow).value("review.prompt"), "/change-impl-review {change} round {round} Be brief.")

    def test_no_design_review_section_in_other_loops(self):
        """a loop that is not a design loop stages no design_review section"""
        roles = KV(ROLES_TEXT + "design_review:\n  harness: claude\n  instructions: Check the risks.\n")
        self.assertEqual(self.staged(roles, FLOW).section("design_review"), {})

    def test_role_prompt_refused(self):
        """a role that sets prompt is refused naming <role>.prompt, instructions and workflows.yaml"""
        self.example()
        roles = KV(ROLES_TEXT.replace("reviewer:\n", 'reviewer:\n  prompt: "$change-impl-review {change}"\n'))
        with self.assertRaises(HandoffError) as e:
            self.staged(roles)
        for part in ("reviewer.prompt", "instructions", "workflows.yaml"):
            self.assertIn(part, str(e.exception))

    def test_design_review_prompt_refused(self):
        """a design_review that sets prompt is refused naming design_review.prompt, instructions and workflows.yaml"""
        self.example()
        roles = KV(ROLES_TEXT + 'design_review:\n  harness: codex\n  prompt: "$change-design-review {change}"\n')
        with self.assertRaises(HandoffError) as e:
            self.staged(roles, name="design-review-flow")
        for part in ("design_review.prompt", "instructions", "workflows.yaml"):
            self.assertIn(part, str(e.exception))
        self.assertNotIn("built in", str(e.exception))

    def test_delivery_check_first(self):
        """the {delivery} check runs before the prompt check, so its message is unchanged"""
        self.example()
        roles = KV(ROLES_TEXT.replace("closer:\n", 'closer:\n  prompt: "$openspec-commit {delivery}"\n'))
        with self.assertRaises(HandoffError) as e:
            self.staged(roles)
        self.assertIn("finish.delivery was removed", str(e.exception))


class PromptRequiredTest(Files):
    """Every stage sets a non-empty prompt (move-handoff-task-text-to-config D6)."""

    def flow(self):
        return FLOW

    def test_complete_flow_accepted(self):
        self.write(self.flow())
        self.assertEqual(workflows.select(self.main, "", ROLES).stages["review"].prompt, "r {change}")

    def test_stage_without_prompt(self):
        self.refused(self.flow().replace('    prompt: "r {change}"\n', ""), "my-flow", "review", "prompt")

    def test_empty_prompt(self):
        self.refused(self.flow().replace('    prompt: "r {change}"\n', '    prompt: ""\n'), "my-flow", "review", "prompt")

    def test_other_workflow_incomplete(self):
        """an incomplete workflow refuses the whole file, also when another one is selected"""
        other = self.flow().replace("default: my-flow", "default: good") + self.flow().split("\n", 2)[2].replace(
            "my-flow:", "good:")
        self.refused(other.replace('    prompt: "f {change}"\n', "", 1), "my-flow", "finish", "prompt", name="good")

    def test_starter_stages_need_prompts(self):
        for stage in ("implement", "review"):
            with self.subTest(stage):
                plain, design = STARTER.split("\ndesign:\n")
                text = plain + "\ndesign:\n" + design.replace('    prompt: "%s {change}"\n' % stage[0], "")
                self.refused(text, "design", stage, "prompt", name="design")


class TaskDefaultTest(Files):
    """task_default: the workflow of task loops (move-handoff-task-text-to-config D8)."""

    TASK = FLOW.replace("    worktree: new\n", "") + """
my-task-flow:
  start: implement
  implement:
    role: implement
    prompt: "t {change}"
    next: review
    max_round: 2
  review:
    role: review
    prompt: "tr {change}"
    failure: implement
    next: end
"""

    def test_unknown_workflow(self):
        msg = self.refused(self.TASK.replace("default: my-flow", "default: my-flow\ntask_default: nightly"),
                           "task_default", "nightly")
        self.assertIn("my-task-flow", msg)

    def test_both_settings(self):
        """default and task_default beside custom workflows: both can be selected"""
        self.write(self.TASK.replace("default: my-flow", "default: my-flow\ntask_default: my-task-flow"))
        self.assertEqual(workflows.select(self.main, "", ROLES).name, "my-flow")
        self.assertEqual(workflows.select(self.main, "", ROLES, True).name, "my-task-flow")

    def test_unknown_top_level_setting(self):
        self.refused(self.TASK.replace("default: my-flow", "default: my-flow\nreview_default: my-flow"),
                     "review_default")

    def test_task_default_that_finishes(self):
        """a task_default whose review leads to finish is refused, naming the key and that the review must lead to end"""
        flow = self.TASK.replace("default: my-flow", "default: my-flow\ntask_default: my-flow").replace(
            "    next: end\n  finish:", "    next: finish\n  finish:")
        self.refused(flow, "task_default", "end")

    def test_no_task_default(self):
        """without task_default or a name, a task loop is refused naming both"""
        self.write(self.TASK)
        with self.assertRaises(HandoffError) as e:
            workflows.select(self.main, "", ROLES, True)
        for part in ("task_default", "--workflow"):
            self.assertIn(part, str(e.exception))


class ExampleFilesTest(unittest.TestCase):
    """The skill's example files (design D9): accepted together, in the shapes of the earlier built-in workflows."""

    def setUp(self):
        self.example = handoffcases.SKILL / "workflows.example.yaml"
        self.wfs = workflows.parse(self.example.read_text(encoding="utf-8"), str(self.example))
        self.roles = KV((handoffcases.SKILL / "roles.example.yaml").read_text(encoding="utf-8"))

    def test_settings(self):
        self.assertEqual((self.wfs.default, self.wfs.task_default), ("coding-review-flow", "task-review-flow"))
        self.assertEqual(sorted(self.wfs.flows), ["coding-auto-flow", "coding-review-flow", "design-review-flow",
                                                  "task-review-flow"])

    def test_shapes(self):
        f = self.wfs.flows
        self.assertEqual((f["coding-review-flow"].stages["review"].next, f["coding-auto-flow"].stages["review"].next),
                         ("end", "finish"))
        for name in ("coding-review-flow", "coding-auto-flow"):
            self.assertEqual([s.role for s in f[name].stages.values()], ["engineer", "reviewer", "closer"])
        self.assertEqual((f["design-review-flow"].stages["implement"].role, f["design-review-flow"].stages["review"].role),
                         ("starter", "design_review"))
        task = f["task-review-flow"].stages
        self.assertEqual((task["implement"].role, task["review"].role, task["review"].next),
                         ("task_engineer", "task_reviewer", "end"))
        for wf in f.values():
            self.assertEqual(wf.end, "starter", wf.name)
            self.assertEqual(wf.stages["implement"].max_round, "3", wf.name)
            for name, st in wf.stages.items():
                self.assertTrue(st.prompt, (wf.name, name))
                if not (wf.design and name == "implement"):
                    self.assertEqual(st.blocked, "starter", (wf.name, name))

    def test_staged_with_example_roles(self):
        """every example workflow stages with the example roles"""
        path = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(path, ignore_errors=True))
        for name, wf in self.wfs.flows.items():
            with self.subTest(name):
                task = name == "task-review-flow"
                workflows.check_roles(workflows.for_task(wf) if task else wf, str(self.example), self.roles)
                workflows.stage_roles(self.roles, workflows.for_task(wf) if task else wf, path + "/scratch", host="xirp")
                staged = KV(open(path + "/scratch", encoding="utf-8").read())
                for stage, st in wf.stages.items():
                    if (wf.design and stage == "implement") or (task and stage == "finish"):
                        continue
                    sec = st.role if wf.design else stage
                    self.assertTrue(staged.value(sec + ".prompt").startswith(st.prompt), (name, stage))


if __name__ == "__main__":
    unittest.main()
