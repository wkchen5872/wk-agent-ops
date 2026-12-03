"""Pi extension install and status, and the extension's behavior under Node with a fake Pi API, moved from
the former Bash suite. The install steps run in order once; the tests check what each step left."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import time
import unittest

from shellcases import ENV, PATH, ROOT, ShellCase, add_case, flag, grep

PI_SOURCE = ROOT / "pi/ai-notify.ts"
PI_MARKER = "// managed by wk-agent-ops ai-notify"


def same_file(first: Path, second: Path) -> str:
    """cmp -s as true or false."""
    try:
        return flag(first.read_bytes() == second.read_bytes())
    except OSError:
        return "false"


def count_ai_notify(directory: Path) -> str:
    """ls <directory> | grep -c ai-notify"""
    return str(sum("ai-notify" in name for name in os.listdir(directory))) if directory.is_dir() else "0"


def text(path: Path) -> str:
    """$(cat path)"""
    return path.read_text().rstrip("\n")


class PiRegistryTests(ShellCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.repo = cls.tmp / "fix-hooks-repo"
        cls.repo.mkdir()
        subprocess.run(["git", "-C", str(cls.repo), "init", "-q"], env=ENV, check=True)
        r = cls.results = {}

        home_a = cls.pi_home("installed", agent=True)
        cls.pi_registry(home_a, "no-pi", "register_hook", "register_hook")
        ext_a = home_a / ".pi/agent/extensions/ai-notify.ts"
        r["installed"] = f"{same_file(PI_SOURCE, ext_a)} {count_ai_notify(ext_a.parent)}"
        r["status_installed"] = "\n".join(grep(cls.pi_registry(home_a, "all", "show_hook_status"), "^Pi:"))

        cls.pi_command = shutil.which("pi", path=PATH)
        if cls.pi_command:
            home = cls.pi_home("command-only")
            cls.pi_registry(home, "all", "register_hook")
            r["command"] = same_file(PI_SOURCE, home / ".pi/agent/extensions/ai-notify.ts")

        home = cls.pi_home("none")
        cls.pi_registry(home, "no-pi", "register_hook")
        r["none"] = flag((home / ".pi").exists())
        r["status_none"] = "\n".join(grep(cls.pi_registry(home, "no-pi", "show_hook_status"), "^Pi:"))

        home = cls.pi_home("conflict", agent=True)
        own = home / ".pi/agent/extensions/ai-notify.ts"
        own.parent.mkdir(parents=True)
        own.write_text("// my own notifier\n")
        error = cls.pi_registry(home, "no-pi", "register_hook", stderr_only=True)
        r["conflict_kept"] = text(own)
        r["conflict_reported"] = flag(grep(error, "Pi") and grep(error, "ai-notify.ts"))
        cls.pi_registry(home, "no-pi", "unregister_hook")
        r["conflict_unregister"] = text(own)
        (home / ".config/ai-notify/config").write_text(
            'TELEGRAM_ENABLED=true\nTELEGRAM_BOT_TOKEN="never-print-pi-token"\nTELEGRAM_CHAT_ID="98765"\n')
        status = cls.notify_setup(cls.repo, home, "update", "status")
        r["status_conflict"] = " ".join(flag(grep(status, word)) for word in
                                        ("^Pi: unavailable", "never-print-pi-token", "98765"))

        (home_a / ".pi/agent/extensions/other.ts").write_text("export default function () {}\n")
        cls.pi_registry(home_a, "no-pi", "unregister_hook")
        r["unregister"] = f"{flag(ext_a.exists())} {flag((home_a / '.pi/agent/extensions/other.ts').exists())}"

        home = cls.pi_home("custom")
        (home / "custom-agent").mkdir()
        cls.pi_registry(home, "no-pi", "register_hook", env={"PI_CODING_AGENT_DIR": str(home / "custom-agent")})
        r["custom"] = f"{same_file(PI_SOURCE, home / 'custom-agent/extensions/ai-notify.ts')} {flag((home / '.pi').exists())}"

        home = cls.pi_home("fix", agent=True)
        cls.notify_setup(cls.repo, home, "update", "fix-hooks")
        r["fix"] = same_file(PI_SOURCE, home / ".pi/agent/extensions/ai-notify.ts")
        r["reload"] = flag(grep(cls.notify_setup(cls.repo, home, "update", "fix-hooks"), "/reload"))
        r["fix_twice"] = count_ai_notify(home / ".pi/agent/extensions")

        # An owned regular file with stale content is refreshed (review pi-notify-review01-r01/F-02).
        home = cls.pi_home("stale", agent=True)
        stale = home / ".pi/agent/extensions/ai-notify.ts"
        stale.parent.mkdir(parents=True)
        stale.write_text(f"{PI_MARKER}\n// old version\n")
        cls.pi_registry(home, "no-pi", "register_hook")
        r["stale"] = same_file(PI_SOURCE, stale)

        # A symbolic link, broken or not, is never managed (review pi-notify-review01-r01/F-02).
        home = cls.pi_home("broken-link", agent=True)
        link = home / ".pi/agent/extensions/ai-notify.ts"
        link.parent.mkdir(parents=True)
        link.symlink_to(home / "outside/target.ts")
        error = cls.pi_registry(home, "no-pi", "register_hook", stderr_only=True)
        r["broken_link"] = f"{flag(grep(error, 'ai-notify.ts'))} {os.readlink(link)} " \
                           f"{flag((home / 'outside/target.ts').exists())}"
        r["status_broken_link"] = flag(grep(cls.pi_registry(home, "no-pi", "show_hook_status"), "^Pi: unavailable"))
        cls.broken_target = home / "outside/target.ts"

        home = cls.pi_home("marker-link", agent=True)
        link = home / ".pi/agent/extensions/ai-notify.ts"
        link.parent.mkdir(parents=True)
        (home / "mine").mkdir()
        target = home / "mine/notify.ts"
        target.write_text(f"{PI_MARKER}\n// a file the user keeps elsewhere\n")
        link.symlink_to(target)
        error = cls.pi_registry(home, "no-pi", "register_hook", stderr_only=True)
        r["marker_link"] = f"{flag(grep(error, 'ai-notify.ts'))} {target.read_text().split(chr(10))[1]}"
        r["status_marker_link"] = flag(grep(cls.pi_registry(home, "no-pi", "show_hook_status"), "^Pi: unavailable"))
        cls.pi_registry(home, "no-pi", "unregister_hook")
        r["marker_link_kept"] = f"{flag(link.is_symlink())} {flag(target.is_file())}"

    @classmethod
    def pi_home(cls, name, agent=False):
        """A fresh HOME with a deployed hook."""
        home = cls.tmp / f"pi-reg-{name}"
        (home / ".config/ai-notify/hooks").mkdir(parents=True)
        (home / ".config/ai-notify/hooks/telegram-notify.py").touch()
        if agent:
            (home / ".pi/agent").mkdir(parents=True)
        return home

    @classmethod
    def pi_registry(cls, home, detection, *operations, **kwargs):
        """detection all keeps PATH; no-pi leaves only git on it."""
        return cls.notify_registry(home, home / ".config/ai-notify/hooks/telegram-notify.py", *operations,
                                   path=str(cls.no_hosts_bin) if detection == "no-pi" else PATH, **kwargs)

    def test_pi_reg_01(self):
        """PI-REG-00: the extension source starts with the ownership marker"""
        self.assertEqual(PI_MARKER, PI_SOURCE.read_text().split("\n")[0])

    def test_pi_reg_02(self):
        """PI-REG-01: Pi agent directory alone triggers one installed copy identical to the source"""
        self.assertEqual("true 1", self.results["installed"])

    def test_pi_status_01(self):
        """PI-STATUS-01: an installed extension is reported registered"""
        self.assertEqual("Pi: registered", self.results["status_installed"])

    def test_pi_reg_03(self):
        """PI-REG-02: the pi command alone installs into the default directory"""
        if not self.pi_command:
            self.skipTest("the pi command is not on PATH; the Bash suite ran this case only when it was")
        self.assertEqual("true", self.results["command"])

    def test_pi_reg_04(self):
        """PI-REG-03: without Pi no Pi directory or file is created"""
        self.assertEqual("false", self.results["none"])

    def test_pi_status_02(self):
        """PI-STATUS-02: status says Pi is not detected"""
        self.assertEqual("Pi: not detected", self.results["status_none"])

    def test_pi_reg_05(self):
        """PI-REG-04: a same-named file without the marker is left unchanged"""
        self.assertEqual("// my own notifier", self.results["conflict_kept"])

    def test_pi_reg_06(self):
        """PI-REG-04: the conflict is reported on stderr"""
        self.assertEqual("true", self.results["conflict_reported"])

    def test_pi_reg_07(self):
        """PI-REG-04: unregister keeps a file without the marker"""
        self.assertEqual("// my own notifier", self.results["conflict_unregister"])

    def test_pi_status_03(self):
        """PI-STATUS-03: update status reports the conflict without credentials"""
        self.assertEqual("true false false", self.results["status_conflict"])

    def test_pi_reg_08(self):
        """PI-REG-05: unregister removes the owned file and keeps other extensions"""
        self.assertEqual("false true", self.results["unregister"])

    def test_pi_reg_09(self):
        """PI-REG-06: PI_CODING_AGENT_DIR chooses the extension directory"""
        self.assertEqual("true false", self.results["custom"])

    def test_pi_reg_10(self):
        """PI-REG-07: fix-hooks installs the extension"""
        self.assertEqual("true", self.results["fix"])

    def test_pi_reg_11(self):
        """PI-REG-07: setup tells open Pi sessions to /reload"""
        self.assertEqual("true", self.results["reload"])

    def test_pi_reg_12(self):
        """PI-REG-07: fix-hooks twice leaves one copy"""
        self.assertEqual("1", self.results["fix_twice"])

    def test_pi_reg_13(self):
        """PI-REG-08: an owned file is updated to the source"""
        self.assertEqual("true", self.results["stale"])

    def test_pi_reg_14(self):
        """PI-REG-09: a broken link is reported and nothing is written through it"""
        self.assertEqual(f"true {self.broken_target} false", self.results["broken_link"])

    def test_pi_status_04(self):
        """PI-STATUS-04: status reports a broken link as unavailable"""
        self.assertEqual("true", self.results["status_broken_link"])

    def test_pi_reg_15(self):
        """PI-REG-09: a link to a marker file is reported and its target is not overwritten"""
        self.assertEqual("true // a file the user keeps elsewhere", self.results["marker_link"])

    def test_pi_status_05(self):
        """PI-STATUS-04: status reports a link to a marker file as unavailable"""
        self.assertEqual("true", self.results["status_marker_link"])

    def test_pi_reg_16(self):
        """PI-REG-09: unregister keeps the link and its target"""
        self.assertEqual("true true", self.results["marker_link_kept"])


PI_DRIVER = """\
const [ext, mode, scenario] = process.argv.slice(2);
const { default: register } = await import(ext);
const on = {};
register({ on: (name, fn) => { on[name] = fn; } });
const ctx = {
  mode, hasUI: mode === "tui" || mode === "rpc", cwd: "/tmp/pi-project",
  model: { id: "gpt-6.1-sol", provider: "openai-codex" },
  sessionManager: { getSessionId: () => "c0ffee12-3456-7890-abcd-ef1234567890" },
};
const prompt = { reason: "ui_prompt", kind: "select", title: "PRIVATE-PROMPT-TITLE" };
const reply = (stopReason) => ({ messages: [{ role: "user" }, { role: "assistant", stopReason, errorMessage: "PRIVATE-ERROR" }] });
if (scenario === "idle-prompt") { await on.ui_prompt_start(prompt, ctx); process.exit(0); }
await on.agent_start({}, ctx);
if (scenario === "turn") await on.ui_prompt_start(prompt, ctx);
if (scenario === "retry-ok") { await on.agent_end(reply("error"), ctx); await on.agent_start({}, ctx); }
await on.agent_end(reply(scenario === "error" ? "error" : "stop"), ctx);
await on.agent_settled({ aborted: scenario === "abort" }, ctx);
"""


class PiExtensionBehaviorTests(ShellCase):
    """The real extension file runs under Node's type stripping with a recorded fake hook in a temporary HOME.
    A Node without type stripping cannot run them: they are reported as skipped, never as passing."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.skip_reason = None
        if not cls.node_imports_ts():
            version = subprocess.run(["node", "--version"], capture_output=True, text=True, env=ENV).stdout.strip() \
                if shutil.which("node", path=PATH) else ""
            cls.skip_reason = (f"Pi extension behavior tests (PI-EXT-*) NOT RUN: {version or 'node not found'} "
                               "cannot import TypeScript; use Node 22.18+ or 23.6+ (type stripping)")
            return
        cls.driver = cls.tmp / "pi-driver.mjs"
        cls.driver.write_text(PI_DRIVER)
        cls.turn = cls.drive("tui", "turn")

    def setUp(self):
        if self.skip_reason:
            self.skipTest(self.skip_reason)

    @classmethod
    def node_imports_ts(cls):
        if not shutil.which("node", path=PATH):
            return False
        (cls.tmp / "ts-probe.ts").write_text("const value: number = 1;\nexport default value;\n")
        (cls.tmp / "ts-probe.mjs").write_text(
            "const m = await import(process.argv[2]);\nif (m.default !== 1) process.exit(1);\n")
        return subprocess.run(["node", cls.tmp / "ts-probe.mjs", cls.tmp / "ts-probe.ts"], env=ENV,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0

    @classmethod
    def drive(cls, mode, scenario, subagent=False):
        """Recorded hook calls, one per line: "<event> <tool> <stdin>". A driver that fails prints DRIVER-FAILED,
        so no assertion (not even an expected silence) can pass."""
        home = cls.tmp / f"pi-drive-{mode}-{scenario}-{'subagent' if subagent else 'main'}"
        log = home / "calls"
        (home / ".config/ai-notify/hooks").mkdir(parents=True)
        (home / ".config/ai-notify/hooks/telegram-notify.py").write_text(
            f"import sys\nwith open('{log}', \"a\") as f: f.write(\" \".join(sys.argv[1:3]) + \" \" + sys.stdin.read() "
            '+ "\\n")\n')
        env = {**ENV, "HOME": str(home)}
        if subagent:
            env["PI_SUBAGENT_PARENT_SESSION"] = "parent"
        with open(home / "driver.err", "w") as errors:
            rc = subprocess.run(["node", cls.driver, PI_SOURCE.resolve(), mode, scenario], env=env,
                                stdout=subprocess.DEVNULL, stderr=errors).returncode
        if rc:
            return f"DRIVER-FAILED exit={rc}: {(home / 'driver.err').read_text().split(chr(10))[0]}"
        time.sleep(1)  # the hook runs detached; give it time to record
        return log.read_text().rstrip("\n") if log.exists() else ""

    def test_pi_ext_01(self):
        """PI-EXT-01: a TUI turn sends one question and one completion with the model"""
        calls = self.turn
        self.assertEqual("2 true true true", " ".join((
            str(len(grep(calls, "."))),
            flag(grep(calls, '^pi-question Pi .*"hook_event_name":"UserInputWaiting"')),
            flag(grep(calls, '^pi-stop Pi .*"stop_reason":"completed"')),
            flag(grep(calls, '"model":"gpt-6.1-sol"')))))

    def test_pi_ext_02(self):
        """PI-EXT-01: the prompt title and error text never reach the hook"""
        self.assertEqual("false false", f"{flag(grep(self.turn, 'DRIVER-FAILED'))} {flag(grep(self.turn, 'PRIVATE-'))}")

    def test_pi_ext_06(self):
        """PI-EXT-02: a subagent TUI sends nothing"""
        self.assertEqual("", self.drive("tui", "turn", subagent=True))

    def test_pi_ext_07(self):
        """PI-EXT-03: an error settles as stop_reason error"""
        self.assertEqual("true", flag(grep(self.drive("tui", "error"), '^pi-stop Pi .*"stop_reason":"error"')))

    def test_pi_ext_08(self):
        """PI-EXT-03: a retry that succeeds settles as completed only"""
        calls = self.drive("tui", "retry-ok")
        completed = flag(grep(calls, '"stop_reason":"completed"'))
        self.assertEqual("1 true", f"{len(grep(calls, '.'))} {completed}")

    def test_pi_ext_09(self):
        """PI-EXT-03: an abort settles as stop_reason aborted"""
        self.assertEqual("true", flag(grep(self.drive("tui", "abort"), '"stop_reason":"aborted"')))

    def test_pi_ext_10(self):
        """PI-EXT-04: a prompt opened while idle sends nothing"""
        self.assertEqual("", self.drive("tui", "idle-prompt"))


for number, mode in enumerate(("rpc", "print", "json"), 3):
    @add_case(PiExtensionBehaviorTests, f"test_pi_ext_{number:02d}", f"PI-EXT-02: {mode} mode sends nothing")
    def _(self, mode=mode):
        self.assertEqual("", self.drive(mode, "turn"))


if __name__ == "__main__":
    unittest.main()
