"""The harness layer and the template checks. Cases moved from the former bash section harness.sh and from
tests/handoff/start.sh and pi.sh keep their names and expected values."""
import json
import os
import re
import unittest

from handoffcases import ROOT as REPO_ROOT, SKILL
from handoff_runtime import HandoffError, harness, kvfile, prompts
from handoff_runtime.harness import HARNESSES, Override, parse_override
from handoff_runtime.model import RoleTemplate

ROOT = str(REPO_ROOT)
EXAMPLE = SKILL / "roles.example.yaml"

ROLES = kvfile.KV("""implement:
  harness: claude
  model: opus
  effort: high
review:
  harness: codex
  model: gpt-6.1-sol
  effort: xhigh
finish:
  harness: codex
  model: gpt-5.6-terra
  effort: medium
  profile: work
other:
  harness: pi
  provider: openai-codex
  model: gpt-6.2-sol
  effort: high
bad:
  harness: gemini
  model: m
  effort: e
impl2:
  harness: claude
  model: opus
  effort: high
  profile: work
""")


def tpl(sec):
    return RoleTemplate.from_kv(ROLES, sec)


class HarnessLayerTest(unittest.TestCase):
    def test_valid_harnesses(self):
        for h in ("claude", "codex", "pi", "agy"):
            with self.subTest("%s is a valid harness" % h):
                self.assertIn(h, HARNESSES)
        for h in ("gemini", "", "Claude"):
            with self.subTest("'%s' is not a valid harness" % h):
                self.assertNotIn(h, HARNESSES)

    def test_overrides(self):
        for ov in ("claude:opus:high", "codex:gpt-6.1-sol:xhigh", "pi:openai-codex/gpt-6.2-sol:high:subscription"):
            with self.subTest("override %s is accepted" % ov):
                self.assertIsNotNone(parse_override(ov))
        for ov in ("claude:opus", "codex:a:b:c", "pi:gpt-6.2-sol:high:api", "pi:a/b/c:high:api", "gemini:m:e", "claude::high"):
            with self.subTest("override %s is refused" % ov):
                self.assertIsNone(parse_override(ov))
        with self.subTest("a codex override sets no provider or billing"):
            self.assertEqual(parse_override("codex:gpt-6.1-sol:xhigh"), Override("codex", "gpt-6.1-sol", "xhigh", "", ""))
        with self.subTest("a pi override splits provider from model and keeps billing"):
            self.assertEqual(parse_override("pi:openai-codex/gpt-6.2-sol:high:api"),
                             Override("pi", "gpt-6.2-sol", "high", "openai-codex", "api"))
        with self.subTest("an Antigravity override sets model and effort"):
            self.assertEqual(parse_override("agy:gemini-4-neon-high:high"),
                             Override("agy", "gemini-4-neon-high", "high"))

    def test_antigravity_templates(self):
        """Antigravity accepts each role on both herdr hosts and launches with model and effort"""
        for host in ("herdr", "herdr-app"):
            for role in ("implement", "review", "finish"):
                with self.subTest("%s on %s" % (role, host)):
                    template = self.agy_template(role, "host: %s\n" % host)
                    args = harness.argv(template, "role name", os.path.join(ROOT, "tests", ".."))
                    self.assertEqual(args[:6], ["agy", "--model", "m", "--effort", "e", "--settings"])
                    self.assertEqual(json.loads(args[6]), {"trustedWorkspaces": [os.path.realpath(ROOT)]})
                    self.assertEqual(args[7:], ["-i"] if host == "herdr-app" else [])
                    self.assertEqual(HARNESSES["agy"].skill("change-impl-review"), "/change-impl-review")
                    self.assertEqual(HARNESSES["agy"].tool, "Antigravity")

    @staticmethod
    def agy_template(role, top="", extra=""):
        kv = kvfile.KV(top + role + ":\n  harness: agy\n  model: m\n  effort: e\n  name: n\n  prompt: p\n" + extra)
        return harness.parse_template(kv, role)

    def test_antigravity_rejects_xirp(self):
        """Antigravity refuses explicit and default Xirp hosts"""
        for top in ("", "host: xirp\n"):
            with self.subTest("Antigravity refuses %s Xirp" % ("explicit" if top else "default")):
                with self.assertRaisesRegex(HandoffError, r"implement.*xirp.*herdr.*herdr-app"):
                    self.agy_template("implement", top)

    def test_antigravity_rejects_other_harness_fields(self):
        """Antigravity reports fields reserved for Pi and Codex"""
        for key in ("provider", "billing", "profile"):
            with self.subTest("Antigravity refuses %s" % key):
                with self.assertRaisesRegex(HandoffError, key):
                    self.agy_template("review", "host: herdr-app\n", "  %s: value\n" % key)

    def test_names(self):
        rows = [
            ("claude shows as Claude Code", HARNESSES["claude"].tool, "Claude Code"),
            ("codex shows as Codex", HARNESSES["codex"].tool, "Codex"),
            ("pi shows as Pi", HARNESSES["pi"].tool, "Pi"),
            ("a Claude Code skill call is /skill", HARNESSES["claude"].skill("change-impl-review"), "/change-impl-review"),
            ("a Codex skill call is $skill", HARNESSES["codex"].skill("change-impl-review"), "$change-impl-review"),
            ("a Pi skill call is /skill:skill", HARNESSES["pi"].skill("change-impl-review"), "/skill:change-impl-review"),
            ("xirp gets claude's effort as effort", HARNESSES["claude"].xirp_effort_key, "effort"),
            ("xirp gets codex's effort as reasoning_effort", HARNESSES["codex"].xirp_effort_key, "reasoning_effort"),
            ("xirp gets pi's effort as thinking", HARNESSES["pi"].xirp_effort_key, "thinking"),
            ("Xirp's claude shows as Claude in notices", harness.xirp_label("claude"), "Claude"),
            ("an agent Xirp reports that has no label keeps its name", harness.xirp_label("pi"), "pi"),
            ("a Pi template also needs provider and billing", HARNESSES["pi"].fields, ("provider", "billing")),
            ("claude and codex templates need no extra fields", (HARNESSES["claude"].fields, HARNESSES["codex"].fields), ((), ())),
        ]
        for name, got, want in rows:
            with self.subTest(name):
                self.assertEqual(got, want)
        with self.subTest("xirp has no effort field for an unknown harness"):
            self.assertIsNone(HARNESSES.get("gemini"))

    def test_argv(self):
        rows = [
            ("claude argv carries model, effort and the whole name", "implement", "claude - impl - add-export",
             '["claude","--model","opus","--effort","high","--name","claude - impl - add-export"]'),
            ("codex argv carries model and reasoning effort", "review", "codex - review - add-export",
             '["codex","-m","gpt-6.1-sol","-c","model_reasoning_effort=xhigh"]'),
            ("codex argv adds the profile when set", "finish", "codex - finish - add-export",
             '["codex","-m","gpt-5.6-terra","-c","model_reasoning_effort=medium","-p","work"]'),
            ("pi argv carries provider, model and thinking", "other", "pi - other - add-export",
             '["pi","--provider","openai-codex","--model","gpt-6.2-sol","--thinking","high"]'),
        ]
        for name, sec, title, want in rows:
            with self.subTest(name):
                self.assertEqual(harness.argv(tpl(sec), title, ROOT), json.loads(want))
        with self.subTest("argv for an unknown harness fails"):
            with self.assertRaisesRegex(HandoffError, "^unsupported harness: gemini$"):
                harness.argv(tpl("bad"), "x", ROOT)

    def test_harness_template_rules(self):
        with self.subTest("a Codex template may set profile"):
            harness.check_template(tpl("finish"), "finish")
        with self.subTest("a non-Codex template that sets profile is refused"):
            with self.assertRaises(HandoffError) as e:
                harness.check_template(tpl("impl2"), "impl2")
            self.assertEqual(str(e.exception), "impl2 template sets profile, which only Codex supports")
        with self.subTest("a claude role can open in any worktree"):
            self.assertIsNone(HARNESSES["claude"].worktree_error(tpl("implement"), "/nowhere", "/nowhere"))


def example_lines():
    with open(EXAMPLE) as f:
        return f.read().split("\n")


def between(lines, start, end):
    """sed -n '/start/,/end/p': every range from a start line to the next end line after it."""
    out, on = [], False
    for line in lines:
        if on:
            out.append(line)
            on = not re.search(end, line)
        elif re.search(start, line):
            out.append(line)
            on = True
    return out


def staged(body):
    """The reviewer section of the lines as a loop's review template: its built-in review prompt composed in."""
    kv = kvfile.KV("\n".join(body) + "\n")
    t = RoleTemplate.from_kv(kv, "reviewer")
    prompt = prompts.compose("review", "", t.harness, t.instructions)
    return kvfile.KV("\n".join(body).replace("reviewer:", "review:", 1) + '\n  prompt: "%s"\n' % prompt)


class ExampleTemplateTest(unittest.TestCase):
    def test_antigravity_example_block(self):
        """the commented Antigravity reviewer, with the built-in review prompt, passes the template check"""
        block = between(example_lines(), r"^# --- Antigravity role example ---$", r"^# --- end of Antigravity role example ---$")
        body = [line[2:] for line in block if line.startswith(("# reviewer:", "#   "))]
        template = harness.parse_template(staged(body), "review")
        self.assertEqual((template.harness, template.host), ("agy", "herdr-app"))
        self.assertTrue(template.prompt.startswith("/change-impl-review {change}"))
        self.assertIn("{handoff_write}", template.prompt)

    def test_pi_review_example_uncommented(self):
        """the Pi reviewer example, uncommented with its two-space indent kept, passes the template check"""
        body = [l[2:] for l in between(example_lines(), r"^# reviewer:", r"^# --- end") if l.startswith("#   ")]
        kv = staged(["reviewer:"] + body)
        harness.parse_template(kv, "review")
        self.assertTrue(kv.value("review.prompt").startswith("/skill:change-impl-review {change}"))

    def test_pi_example_block(self):
        """the commented Pi example in roles.example.yaml passes the template check"""
        block = between(example_lines(), r"^# --- Pi role example ---$", r"^# --- end of Pi role example ---$")
        body = [re.sub(r"^# ?", "", l, count=1) for l in block if re.match(r"^# ?(reviewer:|  )", l)]
        self.assertTrue(body)
        harness.parse_template(staged(body), "review")


class TemplateCheckTest(unittest.TestCase):
    """ho_template_check's messages, word for word."""

    def check(self, text, sec):
        with self.assertRaises(HandoffError) as e:
            harness.parse_template(kvfile.KV(text), sec)
        return str(e.exception)

    GOOD = 'review:\n  harness: codex\n  model: m\n  effort: high\n  name: "n"\n  prompt: "p"\n'

    def test_messages(self):
        rows = [
            ("missing fields are listed in order", "review:\n  harness: pi\n  model: m\n", "review",
             "review template is missing: effort name prompt provider billing"),
            ("an unknown harness is refused", self.GOOD.replace("codex", "gemini"), "review",
             "review template harness must be one of claude, codex, pi, agy, got 'gemini'"),
            ("an unknown host is refused", "host: tmux\n" + self.GOOD, "review",
             "review host must be one of xirp, herdr, herdr-app, got 'tmux'"),
            ("a review worktree is shared or new", self.GOOD + "  worktree: mine\n", "review",
             "review worktree must be shared or new, got 'mine'"),
            ("a non-Pi template may not set billing", self.GOOD + "  billing: api\n", "review",
             "review template sets billing, which only Pi supports"),
            ("Pi billing is subscription or api",
             self.GOOD.replace("codex", "pi") + "  provider: p\n  billing: free\n", "review",
             "review template billing must be subscription or api, got 'free'"),
            ("Pi effort is a Pi thinking level",
             self.GOOD.replace("codex", "pi").replace("high", "huge") + "  provider: p\n  billing: api\n", "review",
             "review template effort must be one of off, minimal, low, medium, high, xhigh, max for Pi, got 'huge'"),
            ("a Pi model has no provider prefix",
             self.GOOD.replace("codex", "pi").replace("model: m", "model: p/m") + "  provider: p\n  billing: api\n",
             "review", "review template model must be the model ID without a provider/ prefix, got 'p/m'"),
            ("roles.yaml finish.delivery was removed", self.GOOD.replace("review:", "finish:") + "  delivery: pr\n", "finish",
             "finish.delivery was removed. In roles.yaml, delete the delivery key under finish, remove {delivery} from "
             "finish.name and finish.prompt, and delete any 交付方式 sentence that used it. See roles.example.yaml."),
        ]
        for name, text, sec, want in rows:
            with self.subTest("template check: " + name):
                self.assertEqual(self.check(text, sec), want)
        with self.subTest("template check: a good template parses, with host xirp by default"):
            t = harness.parse_template(kvfile.KV(self.GOOD), "review")
            self.assertEqual((t.harness, t.host, t.prompt), ("codex", "xirp", "p"))


if __name__ == "__main__":
    unittest.main()
