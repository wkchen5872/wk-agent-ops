"""installer and branch hooks: scripts/workflow/install.sh and the openspec-branch-creator installer and uninstaller.

Cases run in the original order in one class; the first install into the fake HOME serves the later cases. Install
runs whose exit code the Bash file ignored (`|| true`) still ignore it. jq reads are json reads: a read with a
`|| printf 0` fallback gives 0 when the file cannot be read, one without gives None (which never equals a number).
"""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from workflowcases import ROOT, contents, new_repo

BRANCH_NAME = "OpenSpec 規劃分支檢查"
UNRELATED_HOOK = 'bash "/tmp/keep-hook.sh"'


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def dump(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)


def items(value):
    """jq `[]?`: the elements of an array or the values of an object; nothing for anything else."""
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        return list(value.values())
    return []


def get(value, key):
    return value.get(key) if isinstance(value, dict) else None


def handlers(data, event):
    """.hooks.<event>[]?.hooks[]?"""
    return [h for group in items(get(get(data, "hooks"), event)) for h in items(get(group, "hooks"))]


def count(path, event, cmd, fallback=0):
    """[.hooks.<event>[]?.hooks[]? | select(.command == $cmd)] | length"""
    data = load(path)
    if data is None:
        return fallback
    return sum(1 for h in handlers(data, event) if get(h, "command") == cmd)


def name_of(path, cmd):
    """[.hooks.PostToolUse[]?.hooks[]? | select(.command == $cmd) | .statusMessage] | join("|")"""
    names = [get(h, "statusMessage") for h in handlers(load(path), "PostToolUse") if get(h, "command") == cmd]
    return "|".join("" if n is None else n if isinstance(n, str) else json.dumps(n) for n in names)


def objects(value):
    """.. | objects"""
    if isinstance(value, dict):
        yield value
        for v in value.values():
            yield from objects(v)
    elif isinstance(value, list):
        for v in value:
            yield from objects(v)


def with_status(path):
    """[.. | objects | select(has("statusMessage"))] | length"""
    return sum(1 for o in objects(load(path)) if "statusMessage" in o)


def without_names(value):
    """walk(if type == "object" then del(.statusMessage) else . end)"""
    if isinstance(value, dict):
        return {k: without_names(v) for k, v in value.items() if k != "statusMessage"}
    if isinstance(value, list):
        return [without_names(v) for v in value]
    return value


def hooks_file(cmd, **handler):
    return {"hooks": {"PostToolUse": [{"matcher": "Bash", "hooks": [dict({"type": "command", "command": cmd, "timeout": 10},
                                                                         **handler)]}]}}


class InstallerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="wk-workflow-installer.")
        cls.repo = os.path.join(cls.tmp, "install-repo")
        new_repo(cls.repo)
        shutil.copytree(os.path.join(ROOT, "scripts"), os.path.join(cls.repo, "scripts"), symlinks=True)
        subprocess.run(["git", "-C", cls.repo, "add", "scripts"], check=True)
        subprocess.run(["git", "-C", cls.repo, "commit", "-qm", "scripts"], check=True)
        home = cls.home = os.path.join(cls.tmp, "home")
        cls.legacy_hook = os.path.join(home, ".config/wk-workflow/hooks/entropy-counter.sh")
        cls.legacy_cmd = 'bash "%s"' % cls.legacy_hook
        for d in [".claude", ".gemini", ".config/wk-workflow/hooks"]:
            os.makedirs(os.path.join(home, d), exist_ok=True)
        os.makedirs(os.path.join(cls.repo, ".github/hooks"))
        open(cls.legacy_hook, "w").close()
        open(os.path.join(cls.repo, ".github/hooks/entropy-counter.json"), "w").close()
        for path, event, matcher in [(".claude/settings.json", "PostToolUse", "Bash"), (".gemini/settings.json", "AfterTool", "bash")]:
            dump(os.path.join(home, path), {"hooks": {event: [
                {"matcher": matcher, "hooks": [{"type": "command", "command": cls.legacy_cmd, "timeout": 10}]},
                {"matcher": matcher, "hooks": [{"type": "command", "command": UNRELATED_HOOK, "timeout": 10}]}]}})
        cls.hook_cmd = 'bash "%s"' % os.path.join(home, ".config/wk-workflow/hooks/openspec-branch-creator.sh")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def install(self, home=None):
        return subprocess.run(["bash", "scripts/workflow/install.sh"], cwd=self.repo,
                              env=dict(os.environ, HOME=home or self.home, SHELL="/bin/zsh"),
                              stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode

    def branch_script(self, script, home):
        """(cd install_repo && HOME=<home> bash scripts/workflow/openspec-branch-creator/<script>) || true"""
        subprocess.run(["bash", "scripts/workflow/openspec-branch-creator/" + script], cwd=self.repo,
                       env=dict(os.environ, HOME=home), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL)

    def h(self, *parts):
        return os.path.join(self.home, *parts)

    def test_009(self):
        """installer deploys opsx-branch and its completion"""
        self.assertEqual(0, self.install())
        bin_path = self.h(".local/bin/opsx-branch")
        self.assertTrue(os.path.isfile(bin_path) and os.access(bin_path, os.X_OK))
        self.assertTrue(os.path.isfile(self.h(".local/share/zsh/site-functions/_opsx-branch")))

    def test_010(self):
        """installer is idempotent across two runs"""
        files = [self.h(".local/bin/opsx-branch"), self.h(".local/share/zsh/site-functions/_opsx-branch")]
        first = contents(*files)
        self.install()  # || true
        try:
            with open(self.h(".zshrc"), encoding="utf-8") as f:
                markers = sum(1 for line in f.read().split("\n") if "# wk-agent-ops workflow helpers PATH" in line)
        except OSError:
            markers = None
        self.assertEqual(first, contents(*files))
        self.assertEqual(1, markers)

    def test_011(self):
        """installer registers Claude, Codex, and Copilot without an Antigravity hook"""
        self.assertEqual(1, count(self.h(".claude/settings.json"), "PostToolUse", self.hook_cmd))
        self.assertEqual(1, count(self.h(".codex/hooks.json"), "PostToolUse", self.hook_cmd))
        self.assertTrue(os.path.isfile(os.path.join(self.repo, ".github/hooks/openspec-branch-creator.json")))
        self.assertEqual(0, count(self.h(".gemini/settings.json"), "AfterTool", self.hook_cmd))
        self.assertFalse(os.path.exists(self.h(".agent/hooks")))

    def test_012(self):
        """installer removes legacy entropy hooks without changing unrelated hooks"""
        self.assertEqual(0, count(self.h(".claude/settings.json"), "PostToolUse", self.legacy_cmd, fallback=None))
        self.assertEqual(0, count(self.h(".gemini/settings.json"), "AfterTool", self.legacy_cmd, fallback=None))
        # [.hooks[][]?.hooks[]? | select(.command == $cmd)] | length, summed over both files
        unrelated = sum(1 for path in [self.h(".claude/settings.json"), self.h(".gemini/settings.json")]
                        for groups in items(get(load(path), "hooks")) for group in items(groups)
                        for hh in items(get(group, "hooks")) if get(hh, "command") == UNRELATED_HOOK)
        self.assertEqual(2, unrelated)
        self.assertFalse(os.path.exists(self.legacy_hook))
        self.assertFalse(os.path.exists(os.path.join(self.repo, ".github/hooks/entropy-counter.json")))

    def test_013(self):
        """installer preserves one migrated Codex registration"""
        home = type(self).migrated_home = os.path.join(self.tmp, "migrated-home")
        cmd = type(self).migrated_cmd = 'bash "%s"' % os.path.join(home, ".config/wk-workflow/hooks/openspec-branch-creator.sh")
        dump(os.path.join(home, ".codex/hooks.json"), hooks_file(cmd))
        self.branch_script("install.sh", home)
        self.assertEqual(1, count(os.path.join(home, ".codex/hooks.json"), "PostToolUse", cmd, fallback=None))

    def test_014(self):
        """new Codex branch hook is named; Claude and Copilot formats are unchanged"""
        self.assertEqual(BRANCH_NAME, name_of(self.h(".codex/hooks.json"), self.hook_cmd))
        self.assertEqual(0, with_status(self.h(".claude/settings.json")))
        self.assertEqual(0, with_status(os.path.join(self.repo, ".github/hooks/openspec-branch-creator.json")))

    def test_015(self):
        """migrated Codex branch entry gets its name in place"""
        data = load(os.path.join(self.migrated_home, ".codex/hooks.json"))
        first = data["hooks"]["PostToolUse"][0]["hooks"][0]
        # .hooks.PostToolUse[0].hooks[0] | select(.command == $cmd) | .statusMessage // empty
        name = first.get("statusMessage") if first.get("command") == self.migrated_cmd else None
        self.assertEqual(BRANCH_NAME, name if name not in (None, False) else "")
        self.assertEqual(10, first.get("timeout"))

    def test_016(self):
        """null, empty, and whitespace branch names are filled"""
        failures = []
        for label, blank in [("null", None), ('""', ""), ('"   "', "   ")]:
            home = os.path.join(self.tmp, "blank-home")
            shutil.rmtree(home, ignore_errors=True)
            cmd = 'bash "%s"' % os.path.join(home, ".config/wk-workflow/hooks/openspec-branch-creator.sh")
            dump(os.path.join(home, ".codex/hooks.json"), hooks_file(cmd, statusMessage=blank))
            self.branch_script("install.sh", home)
            if name_of(os.path.join(home, ".codex/hooks.json"), cmd) != BRANCH_NAME:
                failures.append(label)
        self.assertEqual([], failures, "failed: %s" % " ".join(failures))

    def test_017(self):
        """custom branch name and same-group third-party handler survive two installs unchanged"""
        home = os.path.join(self.tmp, "custom-name-home")
        cmd = 'bash "%s"' % os.path.join(home, ".config/wk-workflow/hooks/openspec-branch-creator.sh")
        before = {"model": "keep", "hooks": {"PostToolUse": [{"matcher": "Bash", "note": "keep", "hooks": [
            {"type": "command", "command": UNRELATED_HOOK, "statusMessage": "第三方"},
            {"type": "command", "command": cmd, "timeout": 10, "statusMessage": "我的分支檢查"}]}]}}
        dump(os.path.join(home, ".codex/hooks.json"), before)
        self.branch_script("install.sh", home)
        first = load(os.path.join(home, ".codex/hooks.json"))
        self.branch_script("install.sh", home)
        self.assertEqual(first, load(os.path.join(home, ".codex/hooks.json")))
        self.assertEqual(before, first)

    def test_018(self):
        """filling a branch name changes only that handler's statusMessage"""
        home = os.path.join(self.tmp, "shared-group-home")
        cmd = 'bash "%s"' % os.path.join(home, ".config/wk-workflow/hooks/openspec-branch-creator.sh")
        expected = {"hooks": {"PostToolUse": [{"matcher": "Bash", "note": "keep", "hooks": [
            {"type": "command", "command": UNRELATED_HOOK}, {"type": "command", "command": cmd, "timeout": 10, "extra": "keep"}]}]}}
        dump(os.path.join(home, ".codex/hooks.json"), expected)
        self.branch_script("install.sh", home)
        path = os.path.join(home, ".codex/hooks.json")
        self.assertEqual(BRANCH_NAME, name_of(path, cmd))
        self.assertEqual("", name_of(path, UNRELATED_HOOK))
        self.assertEqual(expected, without_names(load(path)))

    def test_018a(self):
        """a settings file that is not valid JSON is left as it is; the other hosts are still registered"""
        home = os.path.join(self.tmp, "invalid-json-home")
        cmd = 'bash "%s"' % os.path.join(home, ".config/wk-workflow/hooks/openspec-branch-creator.sh")
        broken = os.path.join(home, ".claude/settings.json")
        os.makedirs(os.path.dirname(broken))
        with open(broken, "w", encoding="utf-8") as f:
            f.write('{"model": "keep",}\n')
        before = contents(broken)
        self.branch_script("install.sh", home)
        self.assertEqual(before, contents(broken))
        self.assertEqual(1, count(os.path.join(home, ".codex/hooks.json"), "PostToolUse", cmd))

    def test_018b(self):
        """run from a subdirectory, the Copilot hook file is still written at the repository root"""
        home = os.path.join(self.tmp, "subdir-home")
        sub = os.path.join(self.repo, "scripts")
        subprocess.run(["bash", "workflow/openspec-branch-creator/install.sh"], cwd=sub, env=dict(os.environ, HOME=home),
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.assertFalse(os.path.exists(os.path.join(sub, ".github")))
        subprocess.run(["bash", "workflow/openspec-branch-creator/uninstall.sh"], cwd=sub, env=dict(os.environ, HOME=home),
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.assertFalse(os.path.exists(os.path.join(self.repo, ".github/hooks/openspec-branch-creator.json")))

    def test_019(self):
        """uninstaller removes Codex and Copilot registrations"""
        os.makedirs(self.h(".codex"), exist_ok=True)
        if not os.path.isfile(self.h(".codex/hooks.json")):
            dump(self.h(".codex/hooks.json"), hooks_file(self.hook_cmd))
        self.branch_script("uninstall.sh", self.home)
        self.assertEqual(0, count(self.h(".codex/hooks.json"), "PostToolUse", self.hook_cmd))
        self.assertFalse(os.path.exists(os.path.join(self.repo, ".github/hooks/openspec-branch-creator.json")))
