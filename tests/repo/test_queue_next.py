"""Offline contract tests for template/common/skills/repo-issue/scripts/queue-next: stdin/stdout JSON fixtures,
numeric ordering, completeness evidence, malformed input handling, and strict read-only / no-external-tool execution."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from repocases import ROOT, TEMPLATE, fake_bin

SCRIPT = os.path.join(TEMPLATE, "skills", "repo-issue", "scripts", "queue-next")
FIX = os.path.join(ROOT, "tests", "fixtures", "queue-next")
BAD_INPUTS = [
    "not json",
    "[]",
    '{"issues": []}',
    '{"list_complete": "yes", "issues": []}',
    '{"list_complete": true}',
    '{"list_complete": true, "issues": [{"number": "2", "title": "t", "url": "u", "state": "OPEN"}]}',
]


class QueueNextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.work = os.path.join(cls.tmp, "work")
        cls.fakebin = os.path.join(cls.tmp, "fakebin")
        cls.mark = os.path.join(cls.tmp, "invoked")
        os.makedirs(cls.work)
        fake_bin(cls.fakebin, ["gh", "git", "curl", "ssh"], cls.mark)
        # Keep python3 available on PATH alongside the trap fakes.
        os.symlink(shutil.which("python3"), os.path.join(cls.fakebin, "python3"))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def snap_work(self):
        return sorted(os.path.relpath(os.path.join(d, n), self.work)
                      for d, dirs, files in os.walk(self.work) for n in dirs + files)

    def run_qn(self, infile):
        """Run queue-next on infile; the working directory stays unchanged and no external tool starts."""
        if os.path.exists(self.mark):
            os.remove(self.mark)
        before = self.snap_work()
        with open(infile, "rb") as stdin:
            done = subprocess.run([SCRIPT], cwd=self.work, stdin=stdin, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  env=dict(os.environ, PATH=self.fakebin + ":/usr/bin:/bin"))
        self.assertEqual(before, self.snap_work(), "side-effect check (%s): working directory changed" % infile)
        self.assertFalse(os.path.exists(self.mark), "side-effect check (%s): invoked external tool" % infile)
        return done

    def check_fixture(self, name):
        done = self.run_qn(os.path.join(FIX, name + ".in.json"))
        self.assertEqual(0, done.returncode, done.stderr)
        with open(os.path.join(FIX, name + ".out.json")) as f:
            self.assertEqual(json.load(f), json.loads(done.stdout))

    def test_001(self):
        """queue-next exists and is executable"""
        self.assertTrue(os.path.isfile(SCRIPT) and os.access(SCRIPT, os.X_OK))

    def test_002(self):
        """complete-mixed matches expected JSON contract"""
        self.check_fixture("complete-mixed")

    def test_003(self):
        """incomplete-fields matches expected JSON contract"""
        self.check_fixture("incomplete-fields")

    def test_004(self):
        """partial-empty reports list_complete=false with empty takeable list"""
        self.check_fixture("partial-empty")

    def test_005(self):
        """gh and MCP equivalent observations yield byte-identical output"""
        gh = self.run_qn(os.path.join(FIX, "equiv-gh.in.json"))
        mcp = self.run_qn(os.path.join(FIX, "equiv-mcp.in.json"))
        self.assertEqual((0, 0), (gh.returncode, mcp.returncode))
        self.assertEqual(gh.stdout, mcp.stdout)

    def check_malformed(self, bad_in):
        path = os.path.join(self.tmp, "bad.json")
        with open(path, "w") as f:
            f.write(bad_in + "\n")
        done = self.run_qn(path)
        self.assertNotEqual(0, done.returncode)
        self.assertEqual(b"", done.stdout)
        self.assertNotEqual(b"", done.stderr)


for _i, _bad in enumerate(BAD_INPUTS):
    def _test(self, bad_in=_bad):
        self.check_malformed(bad_in)
    _test.__doc__ = "malformed input rejected: " + _bad[:45]
    _test.__name__ = "test_%03d" % (6 + _i)
    setattr(QueueNextTests, _test.__name__, _test)
