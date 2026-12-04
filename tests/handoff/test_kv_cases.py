import shutil
import subprocess
import unittest

from handoffcases import ROOT, SKILL, Sandbox, read
from handoff_runtime import kvfile

KV = SKILL / "scripts/kv.sh"
FIXTURES = ROOT / "tests/handoff/kv-fixtures"
COMMENTS = FIXTURES / "comments.yaml"


class KvCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        cls.addClassCleanup(cls.box.close)
        cls.sample = cls.box.tmp / "sample.yaml"
        cls.sample.write_text("""# comment line
change: add-export
note: review says: fix the time zone
empty:
implement:
  harness: claude
  prompt: "/openspec-apply-change {change}: then commit"
review:
  harness: codex
  model: gpt-6.1-sol
""", encoding="utf-8")
        cls.box.run(["bash", "-c", 'source "$1"', "_", KV], stderr=subprocess.STDOUT, check=True)

    def shell_get(self, path, key):
        return self.box.run(["bash", "-c", 'source "$1"; kv_get "$2" "$3"', "_", KV, path, key],
                            stderr=subprocess.DEVNULL)

    def get(self, path, key):
        return self.shell_get(path, key).stdout

    def shell_keys(self, path, *keys):
        code = """source "$1"; f="$2"; shift 2
for k in "$@"; do
  if v="$(kv_get "$f" "$k")"; then printf '%s\t1\t%s\n' "$k" "$v"; else printf '%s\t0\n' "$k"; fi
done"""
        return self.box.run(["bash", "-c", code, "_", KV, path, *keys], check=True).stdout

    def set_from(self, source, key, value):
        path = self.box.tmp / "kvw.yaml"
        shutil.copy(source, path)
        self.box.lset(path, key, value)
        return path

    def test_kv_01(self):
        """reads a top-level value"""
        self.assertEqual(self.get(self.sample, "change"), "add-export")

    def test_kv_02(self):
        """keeps colons inside a value"""
        self.assertEqual(self.get(self.sample, "note"), "review says: fix the time zone")

    def test_kv_03(self):
        """reads a nested value"""
        self.assertEqual(self.get(self.sample, "implement.harness"), "claude")

    def test_kv_04(self):
        """keeps sections apart"""
        self.assertEqual(self.get(self.sample, "review.harness"), "codex")

    def test_kv_05(self):
        """strips surrounding double quotes"""
        self.assertEqual(self.get(self.sample, "implement.prompt"), "/openspec-apply-change {change}: then commit")

    def test_kv_06(self):
        """missing key fails"""
        self.assertNotEqual(self.shell_get(self.sample, "missing").returncode, 0)

    def test_kv_07(self):
        """missing nested key fails"""
        self.assertNotEqual(self.shell_get(self.sample, "implement.model").returncode, 0)

    def test_kv_08(self):
        """empty value reads as empty"""
        self.assertEqual(self.get(self.sample, "empty"), "")

    def test_kv_09(self):
        """every key of the 7 fixtures reads the same value, or is absent, in kv_get and python"""
        fixtures = sorted(FIXTURES.glob("*.yaml"))
        self.assertEqual(len(fixtures), 7)
        for path in fixtures:
            keys, last = [], ""
            for line in read(path).split("\n"):
                key, sep, _ = line.lstrip().partition(":")
                if not sep:
                    continue
                if line[:1].isspace():
                    keys.append(f"{last}.{key}")
                else:
                    keys.extend((key, f"{key}.nosuch"))
                    last = key
            keys.append("nosuch")
            parsed = kvfile.load(str(path))
            rows = []
            for key in keys:
                value = parsed.get(key)
                rows.append(key + ("\t0" if value is None else "\t1\t" + value))
            self.assertEqual(self.shell_keys(path, *keys), "\n".join(rows).rstrip("\n"), path)

    def test_kv_10(self):
        """python updates a key in place and leaves every other line where it was"""
        path = self.set_from(COMMENTS, "implementer.session", "impl-9")
        self.assertEqual(self.get(path, "implementer.session"), "impl-9")
        before = read(COMMENTS).splitlines(keepends=True)
        after = read(path).splitlines(keepends=True)
        self.assertEqual(len(after), len(before))
        self.assertEqual([i for i, pair in enumerate(zip(before, after), 1) if pair[0] != pair[1]], [7])

    def test_kv_11(self):
        """python adds a key to its section and only adds that line"""
        path = self.set_from(COMMENTS, "implementer.worktree", "/w/impl")
        self.assertEqual(self.get(path, "implementer.worktree"), "/w/impl")
        self.assertEqual("".join(line for line in read(path).splitlines(keepends=True)
                                 if line.rstrip("\n") != "  worktree: /w/impl"), read(COMMENTS))
        keys = ("implementer.session", "reviewer.session", "note")
        self.assertEqual(self.shell_keys(path, *keys), self.shell_keys(COMMENTS, *keys))

    def test_kv_12(self):
        """python adds a missing section at the end of the file"""
        path = self.set_from(COMMENTS, "finish.trigger", "ask")
        self.assertEqual(self.get(path, "finish.trigger"), "ask")
        lines = read(path).splitlines(keepends=True)
        self.assertEqual("".join(lines[:read(COMMENTS).count("\n")]), read(COMMENTS))
        self.assertEqual("".join(lines[-2:]).rstrip("\n"), "finish:\n  trigger: ask")

    def test_kv_13(self):
        """python writes backslashes as they are and kv_get reads them back"""
        path = self.set_from(FIXTURES / "backslash.yaml", "note", r"C:\temp\new")
        self.box.lset(path, "finish.path", r"a\tb\\c")
        self.box.lset(path, "finish.re", r"^x\n$")
        self.assertEqual(self.get(path, "note"), r"C:\temp\new")
        self.assertEqual(self.get(path, "finish.path"), r"a\tb\\c")
        self.assertEqual(self.get(path, "finish.re"), r"^x\n$")
