"""Text that template/common deliberately keeps in several places, because each skill and agent must stand alone,
stays identical. No installer syncs these copies; this test is the only guard."""
import filecmp
import os
import re
import unittest

from repocases import TEMPLATE

SKILLS = os.path.join(TEMPLATE, "skills")
ISSUE_SKILL = os.path.join(SKILLS, "repo-issue")
PR_SKILL = os.path.join(SKILLS, "repo-pr")
COMMIT_WRITER = os.path.join(SKILLS, "git-commit-writer", "SKILL.md")


def lines(path):
    """The file's lines as awk reads them; a missing file has none."""
    try:
        with open(path, encoding="utf-8", errors="surrogateescape") as f:
            text = f.read()
    except OSError:
        return []
    out = text.split("\n")
    return out[:-1] if out[-1] == "" else out


def out(selected):
    """awk output: each selected line plus a newline."""
    return "".join(line + "\n" for line in selected)


def block(path, name):
    """awk '/<!-- name:start/{f=1} f; /<!-- name:end/{f=0}': the marked block, start and end comments included."""
    selected, f = [], False
    for line in lines(path):
        if "<!-- %s:start" % name in line:
            f = True
        if f:
            selected.append(line)
        if "<!-- %s:end" % name in line:
            f = False
    return out(selected)


def sub(text):
    """$(...): the output without trailing newlines."""
    return text.rstrip("\n")


def ref_action(path, action):
    """The section of a tool reference for that action: after the exact heading, up to the next #, ## or ### heading."""
    heading, selected, f = "### `%s`" % action, [], False
    for line in lines(path):
        if line == heading:
            f = True
            continue
        if f and re.match(r"#{1,3} ", line):
            break
        if f:
            selected.append(line)
    return out(selected)


def ops_of(path):
    """grep -oE '^operation=<[^>]*>'."""
    return out(m.group(0) for m in (re.match(r"operation=<[^>]*>", line) for line in lines(path)) if m)


def claude_body(path):
    """The Claude agent body after the frontmatter, leading empty lines removed."""
    selected, c = [], 0
    for line in lines(path):
        if line == "---":
            c += 1
            continue
        if c >= 2:
            selected.append(line)
    while selected and selected[0] == "":
        selected.pop(0)
    return out(selected)


def codex_body(path):
    """The Codex developer_instructions string: after its opening line, up to a line holding only '''."""
    selected, f = [], False
    for line in lines(path):
        if line.startswith("developer_instructions = "):
            f = True
            continue
        if f and line == "'''":
            break
        if f:
            selected.append(line)
    return out(selected)


class TemplateCopiesTests(unittest.TestCase):
    def test_001(self):
        """repo-issue and repo-pr hold an identical shared frame"""
        issue = block(os.path.join(ISSUE_SKILL, "SKILL.md"), "shared-frame")
        self.assertNotEqual("", sub(issue))
        self.assertEqual(issue, block(os.path.join(PR_SKILL, "SKILL.md"), "shared-frame"))

    def test_002(self):
        """repo-pr, change-design-review and change-impl-review hold identical review-identity blocks"""
        r_pr = sub(block(os.path.join(PR_SKILL, "references", "reply.md"), "review-identity"))
        self.assertNotEqual("", r_pr)
        self.assertEqual(r_pr, sub(block(os.path.join(SKILLS, "change-design-review", "SKILL.md"), "review-identity")))
        self.assertEqual(r_pr, sub(block(os.path.join(SKILLS, "change-impl-review", "SKILL.md"), "review-identity")))

    def check_trailer_block(self, skill):
        b = sub(block(os.path.join(skill, "SKILL.md"), "attribution-trailers"))
        self.assertNotEqual("", b)
        self.assertEqual(sub(block(COMMIT_WRITER, "attribution-trailers")), b)

    def test_003(self):
        """template/common/skills/repo-issue/SKILL.md trailer block matches git-commit-writer"""
        self.check_trailer_block(ISSUE_SKILL)

    def test_004(self):
        """template/common/skills/repo-pr/SKILL.md trailer block matches git-commit-writer"""
        self.check_trailer_block(PR_SKILL)

    def test_005(self):
        """the two target-and-tool blocks are byte-identical and non-empty"""
        issue = sub(block(os.path.join(ISSUE_SKILL, "SKILL.md"), "target-and-tool"))
        self.assertNotEqual("", issue)
        self.assertEqual(issue, sub(block(os.path.join(PR_SKILL, "SKILL.md"), "target-and-tool")))

    def test_006(self):
        """the two tool-gh.md issue.closer sections are identical"""
        issue = sub(ref_action(os.path.join(ISSUE_SKILL, "references", "tool-gh.md"), "issue.closer"))
        self.assertNotEqual("", issue)
        self.assertEqual(issue, sub(ref_action(os.path.join(PR_SKILL, "references", "tool-gh.md"), "issue.closer")))

    def check_bundled_trailer(self, skill):
        copy = os.path.join(SKILLS, skill, "scripts", "trailer")
        self.assertTrue(os.path.isfile(copy) and os.access(copy, os.X_OK))
        self.assertTrue(filecmp.cmp(os.path.join(SKILLS, "git-commit-writer", "scripts", "trailer"), copy, shallow=False))

    def test_007(self):
        """repo-issue/scripts/trailer is executable and identical to git-commit-writer's"""
        self.check_bundled_trailer("repo-issue")

    def test_008(self):
        """repo-pr/scripts/trailer is executable and identical to git-commit-writer's"""
        self.check_bundled_trailer("repo-pr")

    def test_009(self):
        """Claude and Codex repo-issue-agent list the same operations"""
        cl = sub(ops_of(os.path.join(TEMPLATE, ".claude", "agents", "repo-issue-agent.md")))
        self.assertNotEqual("", cl)
        self.assertEqual(cl, sub(ops_of(os.path.join(TEMPLATE, ".codex", "agents", "repo-issue-agent.toml"))))

    def check_bodies(self, agent):
        cl = sub(claude_body(os.path.join(TEMPLATE, ".claude", "agents", agent + ".md")))
        self.assertNotEqual("", cl)
        self.assertEqual(cl, sub(codex_body(os.path.join(TEMPLATE, ".codex", "agents", agent + ".toml"))))

    def test_010(self):
        """Claude and Codex repo-issue-agent bodies are identical"""
        self.check_bodies("repo-issue-agent")

    def test_011(self):
        """Claude and Codex repo-pr-agent bodies are identical"""
        self.check_bodies("repo-pr-agent")

