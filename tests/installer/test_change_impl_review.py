"""Verifies the change-impl-review skill's installation and the installer's warnings for role prompts that name the
earlier change-review skill (openspec/changes/split-change-review). Structure and installer behaviour only: no
assertion checks the skill's wording.
"""
import os
import re
import signal
import stat
import subprocess
import unittest

from installcases import INSTALLER, ROOT, TEMPLATE, Sandbox, install

EXAMPLES = os.path.join(TEMPLATE, "skills/change-impl-review/references/examples.md")
ROLES_EXAMPLE = os.path.join(TEMPLATE, "skills/agent-handoff/roles.example.yaml")


def read(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return None


def diff_r(a, b):
    return subprocess.run(["diff", "-r", a, b], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0


def lines_with(text, fixed):
    """grep -F fixed"""
    return [line for line in text.split("\n") if fixed in line]


def window(text, fixed, after):
    """grep -A<after> -F fixed: each matching line and the lines after it."""
    lines, keep = text.split("\n"), set()
    for i, line in enumerate(lines):
        if fixed in line:
            keep.update(range(i, min(i + after + 1, len(lines))))
    return "\n".join(lines[i] for i in sorted(keep))


class InstallationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.t = cls.box.path("repo")
        subprocess.run(["git", "init", "-q", "-b", "main", cls.t], check=True)
        os.makedirs(os.path.join(cls.t, ".claude/skills/third-party"))
        with open(os.path.join(cls.t, ".claude/skills/third-party/SKILL.md"), "w") as f:
            f.write("third\n")
        install(cls.t)

    @classmethod
    def tearDownClass(cls):
        cls.box.close()

    def reaches(self, s):
        src = os.path.join(TEMPLATE, "skills", s)
        self.assertTrue(diff_r(src, os.path.join(self.t, ".claude/skills", s)))
        self.assertTrue(diff_r(src, os.path.join(self.t, ".agents/skills", s)))

    def test_001(self):
        """change-impl-review reaches both skill directories"""
        self.reaches("change-impl-review")

    def test_002(self):
        """change-design-review reaches both skill directories"""
        self.reaches("change-design-review")

    def test_003(self):
        """a second install refreshes the examples"""
        path = os.path.join(self.t, ".claude/skills/change-impl-review/references/examples.md")
        with open(path, "w") as f:
            f.write("stale\n")
        install(self.t)
        self.assertEqual(read(EXAMPLES), read(path))

    def test_004(self):
        """unrelated skills are untouched"""
        self.assertEqual(b"third\n", read(os.path.join(self.t, ".claude/skills/third-party/SKILL.md")))


class RolePromptTests(unittest.TestCase):
    """5.2 role prompts that name the earlier change-review skill. The earlier skill directory itself is covered by
    tests/installer/test_retired_cleanup.py. Projects sit directly under one root by name, so two forms whose names map
    to the same directory share it, as before."""

    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()

    @classmethod
    def tearDownClass(cls):
        cls.box.close()

    def newproj(self, name, roles=None):
        """git init -q -b main <root>/<name>; with roles, write .agent-handoff/roles.yaml (bytes or text)."""
        d = self.box.path(name)
        subprocess.run(["git", "init", "-q", "-b", "main", d], stderr=subprocess.DEVNULL, check=True)
        if roles is not None:
            os.makedirs(os.path.join(d, ".agent-handoff"), exist_ok=True)
            with open(os.path.join(d, ".agent-handoff/roles.yaml"), "wb") as f:
                f.write(roles if isinstance(roles, bytes) else roles.encode())
        return d

    def inst(self, d):
        """$(bash install.sh --target d 2>&1)"""
        rc, out = install(d, log=os.devnull)
        return rc, out.rstrip("\n")

    def roles(self, d):
        return read(os.path.join(d, ".agent-handoff/roles.yaml"))

    def test_005(self):
        """roles.yaml that calls change-review is reported with change-impl-review and left unchanged"""
        before = 'review:\n  harness: codex\n  prompt: "$change-review {change}：第 {round} 輪"\n'
        r = self.newproj("roles-old", before)
        _, out = self.inst(r)
        self.assertTrue([line for line in lines_with(out, "roles.yaml") if "change-impl-review" in line], out)
        self.assertEqual(before.encode(), self.roles(r))

    def form_reported(self, form):
        # codex-split-change-review-r01/F-02: every shipped call syntax of the earlier name is reported.
        text = 'review:\n  prompt: "%s {change}"\n' % form
        r = self.newproj("roles-form-" + re.sub("[^a-z]", "x", form + "\n"), text)
        _, out = self.inst(r)
        self.assertTrue([line for line in lines_with(out, "calls change-review") if "change-impl-review" in line], out)
        self.assertEqual(text.encode(), self.roles(r))

    def test_006(self):
        """roles.yaml calling $change-review is reported and left unchanged"""
        self.form_reported("$change-review")

    def test_007(self):
        """roles.yaml calling /change-review is reported and left unchanged"""
        self.form_reported("/change-review")

    def test_008(self):
        """roles.yaml calling /skill:change-review is reported and left unchanged"""
        self.form_reported("/skill:change-review")

    def form_near(self, form):
        # Near names are not reported.
        r = self.newproj("roles-near-" + re.sub("[^a-z]", "x", form + "\n"),
                         'review:\n  prompt: "%s {change} .agent-handoff/{change}/reviews/ {report}"\n' % form)
        _, out = self.inst(r)
        self.assertNotIn("calls change-review", out)

    def test_009(self):
        """roles.yaml calling /skill:change-impl-review gives no earlier-name warning"""
        self.form_near("/skill:change-impl-review")

    def test_010(self):
        """roles.yaml calling $change-review-extra gives no earlier-name warning"""
        self.form_near("$change-review-extra")

    def test_011(self):
        """roles.yaml calling /skill:change-reviewer gives no earlier-name warning"""
        self.form_near("/skill:change-reviewer")

    def renamed(self, line):
        # codex-split-change-review-r01/F-01: a shipped earlier review prompt renamed only still lacks what a loop
        # round needs.
        old = subprocess.run(["git", "-C", ROOT, "show", "a86fcfa:template/common/skills/agent-handoff/roles.example.yaml"],
                             stdout=subprocess.PIPE, check=True).stdout.decode().split("\n")[line - 1]
        oldp = re.sub(r"^#   ", "  ", old, count=1).replace("change-review", "change-impl-review", 1)
        text = "review:\n  harness: codex\n%s\n" % oldp
        r = self.newproj("roles-renamed-%d" % line, text)
        _, out = self.inst(r)
        w = window(out, "review prompt", 2)
        for part in [".agent-handoff/{change}/reviews/", "{report}", "roles.example.yaml"]:
            self.assertIn(part, w)
        self.assertEqual(text.encode(), self.roles(r))
        self.assertNotIn("calls change-review", out)

    def test_012(self):
        """a shipped earlier review prompt renamed only (line 35) is reported as missing the report directory and {report}"""
        self.renamed(35)

    def test_013(self):
        """a shipped earlier review prompt renamed only (line 75) is reported as missing the report directory and {report}"""
        self.renamed(75)

    def example_prompt(self):
        """grep -E '^  prompt: "\\$change-impl-review' roles.example.yaml"""
        with open(ROLES_EXAMPLE, encoding="utf-8") as f:
            return "\n".join(line for line in f.read().split("\n") if line.startswith('  prompt: "$change-impl-review'))

    def test_014(self):
        """an earlier name only in a comment gives no warning"""
        # codex-split-change-review-r02/F-01: only real role prompts count — not comments, not other roles' prompts.
        r = self.newproj("roles-comment", "# old migration note: /skill:change-review\nreview:\n  harness: codex\n%s\n"
                         % self.example_prompt())
        _, out = self.inst(r)
        self.assertNotIn("calls change-review", out)
        self.assertNotIn("review prompt", out)

    def test_015(self):
        """another role's prompt mentioning change-impl-review gives no missing-part warning"""
        r = self.newproj("roles-other-role", 'implement:\n  harness: claude\n  prompt: "/openspec-apply-change {change}，'
                         '之後由 $change-impl-review 審查"\nreview:\n  harness: codex\n%s\n' % self.example_prompt())
        _, out = self.inst(r)
        self.assertNotIn("review prompt", out)

    def test_016(self):
        """the missing-part warning says how to convert the example for each tool"""
        r = self.newproj("roles-review-missing", 'review:\n  harness: claude\n  prompt: "/change-impl-review {change} commit {head}"\n')
        _, out = self.inst(r)
        w = window(out, "review prompt", 4)
        for part in ["Claude Code", "/skill:", "scripts/handoff/README.md"]:
            self.assertIn(part, w)

    def test_017(self):
        """an unreadable roles.yaml is reported as not checked, the install completes and the file is untouched"""
        # codex-split-change-review-r03/F-01: the role checks are warnings only — they never stop the install.
        text = 'review:\n  prompt: "$change-review {change}"\n'
        r = self.newproj("roles-unreadable", text)
        path = os.path.join(r, ".agent-handoff/roles.yaml")
        os.chmod(path, 0o000)
        try:
            rc, out = self.inst(r)
            mode = stat.filemode(os.stat(path).st_mode)  # ls -l | cut -c1-10
        finally:
            os.chmod(path, 0o644)
        self.assertEqual(0, rc, out)
        self.assertIn("Done. Installed profiles", out)
        self.assertIn("無法檢查 .agent-handoff/roles.yaml", out)
        self.assertEqual("----------", mode)
        self.assertEqual(text.encode(), self.roles(r))

    def test_018(self):
        """a named-pipe roles.yaml is not read: one warning, the install completes within 30 s, the pipe stays"""
        # codex-split-change-review-r04/F-01: a roles.yaml that is not a regular file (a pipe with no writer) is not read.
        r = self.newproj("roles-fifo")
        os.makedirs(os.path.join(r, ".agent-handoff"))
        os.mkfifo(os.path.join(r, ".agent-handoff/roles.yaml"))
        proc = subprocess.Popen(["bash", INSTALLER, "--target", r], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, start_new_session=True)
        try:
            out, hung = proc.communicate(timeout=30)[0], False
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)  # the whole process group, as killtree did
            out, hung = proc.communicate()[0], True
        out = out.decode("utf-8", "surrogateescape")
        self.assertFalse(hung)
        self.assertEqual(0, proc.returncode, out)
        self.assertIn("Done. Installed profiles", out)
        self.assertIn("無法檢查 .agent-handoff/roles.yaml", out)
        self.assertTrue(stat.S_ISFIFO(os.lstat(os.path.join(r, ".agent-handoff/roles.yaml")).st_mode))

    def test_019(self):
        """an earlier review call is still reported when a 1 MiB prompt follows it"""
        r = self.newproj("roles-long", b'review:\n  prompt: "$change-review {change}"\nfinish:\n  prompt: "'
                         + b"x" * 1048576 + b'"\n')
        rc, out = self.inst(r)
        self.assertEqual(0, rc)
        self.assertIn("calls change-review", out)

    def test_020(self):
        """a review prompt copied from the example gives no warning"""
        with open(ROLES_EXAMPLE, encoding="utf-8") as f:
            prompt = next(re.sub(r"^#   ", "  ", line, count=1) for line in f.read().split("\n")
                          if re.match(r'(#   |  )prompt: "(\$|/skill:)change-impl-review', line))
        r = self.newproj("roles-new", "review:\n  harness: codex\n%s\n" % prompt)
        _, out = self.inst(r)
        self.assertNotIn("review prompt", out)
        self.assertFalse([line for line in lines_with(out, "roles.yaml") if "change-impl-review" in line])

    def test_021(self):
        """without roles.yaml there is no warning and the example uses change-impl-review"""
        r = self.newproj("roles-none")
        _, out = self.inst(r)
        self.assertFalse([line for line in lines_with(out, "roles.yaml") if "change-impl-review" in line])
        self.assertNotIn("review prompt", out)
        roles = (self.roles(r) or b"").decode()
        self.assertIn("$change-impl-review", roles)
        self.assertFalse(re.search(r"(\$|/)change-review", roles))
