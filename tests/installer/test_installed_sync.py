"""This repository's installed agent configuration matches what the installer produces from template/common.

Catches a template edit committed without re-running scripts/skills/install.sh (AGENTS.md workflow). Compares every
file the installer writes under .claude/, .agents/ and .codex/agents/, plus its MANAGED_FILES; seed files (written only
when missing) and third-party content in this repository are not compared.
"""
import os
import subprocess
import unittest

from installcases import INSTALLER, ROOT, Sandbox, install


def managed_files():
    """awk '/^MANAGED_FILES=\\(/{f=1; next} f&&/^\\)/{exit} f{print $1}' install.sh"""
    out, f = [], False
    with open(INSTALLER, encoding="utf-8") as fh:
        for line in fh.read().split("\n"):
            if not f and line.startswith("MANAGED_FILES=("):
                f = True
                continue
            if f and line.startswith(")"):
                break
            if f and line.split():
                out.append(line.split()[0])
    return out


def executable(path):
    return os.path.isfile(path) and os.access(path, os.X_OK)


class InstalledSyncTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.t = cls.box.path("repo")
        subprocess.run(["git", "init", "-q", "-b", "main", cls.t], check=True)
        cls.rc, cls.output = install(cls.t)

    @classmethod
    def tearDownClass(cls):
        cls.box.close()

    def test_001(self):
        """installer runs into a fresh target"""
        self.assertEqual(0, self.rc, self.output)

    def test_002(self):
        """installer MANAGED_FILES list is readable"""
        self.assertTrue(managed_files())

    def files(self):
        """find .claude .agents .codex/agents -type f, plus MANAGED_FILES, as sort -u gives them."""
        found = []
        for top in [".claude", ".agents", ".codex/agents"]:
            for d, _, names in os.walk(os.path.join(self.t, top)):
                for n in names:
                    path = os.path.join(d, n)
                    if os.path.isfile(path) and not os.path.islink(path):
                        found.append(os.path.relpath(path, self.t))
        return sorted(set(found + managed_files()), key=os.fsencode)

    def compared(self):
        return [f for f in self.files() if f and os.path.isfile(os.path.join(self.t, f))]

    def test_003(self):
        """compared {…} installed files"""
        self.assertGreater(len(self.compared()), 0)

    def test_004(self):
        """every installed file matches this repository's copy"""
        stale = []
        for f in self.compared():
            with open(os.path.join(self.t, f), "rb") as a:
                ours = a.read()
            try:
                with open(os.path.join(ROOT, f), "rb") as b:
                    same = b.read() == ours
            except OSError:
                same = False
            if not same:
                stale.append(f)
        self.assertEqual([], stale, "installed files differ from this repository's copy (run scripts/skills/install.sh)")

    def test_005(self):
        """installed executables are executable here too"""
        modes = [f for f in self.compared() if executable(os.path.join(self.t, f)) and not executable(os.path.join(ROOT, f))]
        self.assertEqual([], modes, "installed executables lost their mode here")
